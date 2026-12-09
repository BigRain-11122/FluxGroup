// 硅基世界原创天气内核（2026-12-09，C2 clean-room）。
// 版权：硅基世界原创实现。clean-room——只依据公开的加权随机/状态机/状态过渡通用原理；
// 不复制任何商业资产的代码、变量名、常量、GUID 或文件结构。
// 超越目标：确定性种子可回放、通道级独立过渡与优先级仲裁、温湿度/积雪/wetness 气候因果链。
using System;
using System.Collections.Generic;
using UnityEngine;

namespace SiliconEarth.Weather
{
    public enum SiWeatherKind { Clear = 0, Cloudy = 1, Rain = 2, Snow = 3, Fog = 4, Storm = 5 }

    [Serializable]
    public struct SiWeatherWeights
    {
        [Range(0f, 1f)] public float clear;
        [Range(0f, 1f)] public float cloudy;
        [Range(0f, 1f)] public float rain;
        [Range(0f, 1f)] public float snow;
        [Range(0f, 1f)] public float fog;
        [Range(0f, 1f)] public float storm;

        public float this[SiWeatherKind kind]
        {
            get
            {
                switch (kind)
                {
                    case SiWeatherKind.Clear: return clear;
                    case SiWeatherKind.Cloudy: return cloudy;
                    case SiWeatherKind.Rain: return rain;
                    case SiWeatherKind.Snow: return snow;
                    case SiWeatherKind.Fog: return fog;
                    default: return storm;
                }
            }
        }

        public static SiWeatherWeights Lerp(in SiWeatherWeights a, in SiWeatherWeights b, float t)
        {
            float k = Mathf.Clamp01(t);
            return new SiWeatherWeights
            {
                clear = Mathf.Lerp(a.clear, b.clear, k),
                cloudy = Mathf.Lerp(a.cloudy, b.cloudy, k),
                rain = Mathf.Lerp(a.rain, b.rain, k),
                snow = Mathf.Lerp(a.snow, b.snow, k),
                fog = Mathf.Lerp(a.fog, b.fog, k),
                storm = Mathf.Lerp(a.storm, b.storm, k)
            };
        }
    }

    [Serializable]
    public sealed class SiWeatherProfile
    {
        public string id;
        public SiWeatherKind kind;
        [Min(1f)] public float minDuration = 60f;
        [Min(1f)] public float maxDuration = 180f;
        [Range(0f, 1f)] public float baseChance = 0.5f;
        public bool allowRainAfter;
        public bool allowStormAfter = true;
    }

    // Deterministic xorshift32; reproducible with a seed. No Unity Random.
    public sealed class SiRandom
    {
        private uint _state;
        public SiRandom(uint seed) { _state = seed == 0u ? 1u : seed; }
        /// <summary>Re-seed in place. Required so Configure(seed) actually changes the sequence.</summary>
        public void Reseed(uint seed) { _state = seed == 0u ? 1u : seed; }
        public uint NextUInt()
        {
            uint x = _state;
            x ^= x << 13;
            x ^= x >> 17;
            x ^= x << 5;
            _state = x;
            return x;
        }
        public float Next01() => NextUInt() / (float)uint.MaxValue;
        public uint State => _state;
    }

    /// <summary>
    /// 自研天气状态机：权重通道独立过渡 + 确定性 forecast + 气候因果链。
    /// </summary>
    [Serializable]
    public sealed class SiliconAtmosphere
    {
        [SerializeField] private SiWeatherWeights _current;
        [SerializeField] private SiWeatherWeights _target;
        [SerializeField] private SiWeatherWeights _from;
        [SerializeField] private float _transitionSeconds = 8f;
        [SerializeField] private float _transitionT = 1f;
        [SerializeField] private uint _seed = 20261209u;
        [SerializeField] private float _duration = 0f;
        [SerializeField] private float _nominalDuration = 120f;

        // Climate chain
        [SerializeField] private float _wetness;
        [SerializeField] private float _snowCover;
        [SerializeField] private float _temperature = 18f;

        private readonly SiRandom _random;
        private readonly List<SiWeatherProfile> _profiles = new List<SiWeatherProfile>();
        private SiWeatherKind _activeKind = SiWeatherKind.Clear;

        public SiWeatherWeights Current => _current;
        public SiWeatherKind ActiveKind => _activeKind;
        public float Wetness => _wetness;
        public float SnowCover => _snowCover;
        public float Temperature => _temperature;
        public uint Seed => _seed;

        public SiliconAtmosphere(uint seed = 20261209u)
        {
            _seed = seed == 0u ? 1u : seed;
            _random = new SiRandom(_seed);
            _current = new SiWeatherWeights { clear = 1f };
            _target = _current;
            _from = _current;
            RegisterDefaultProfiles();
        }

        private void RegisterDefaultProfiles()
        {
            _profiles.Add(new SiWeatherProfile { id = "si_clear", kind = SiWeatherKind.Clear, baseChance = 0.9f, minDuration = 90f, maxDuration = 240f });
            _profiles.Add(new SiWeatherProfile { id = "si_cloudy", kind = SiWeatherKind.Cloudy, baseChance = 0.6f, minDuration = 60f, maxDuration = 180f });
            _profiles.Add(new SiWeatherProfile { id = "si_rain", kind = SiWeatherKind.Rain, baseChance = 0.45f, minDuration = 45f, maxDuration = 150f });
            _profiles.Add(new SiWeatherProfile { id = "si_snow", kind = SiWeatherKind.Snow, baseChance = 0.25f, minDuration = 60f, maxDuration = 180f });
            _profiles.Add(new SiWeatherProfile { id = "si_fog", kind = SiWeatherKind.Fog, baseChance = 0.3f, minDuration = 60f, maxDuration = 160f });
            _profiles.Add(new SiWeatherProfile { id = "si_storm", kind = SiWeatherKind.Storm, baseChance = 0.2f, minDuration = 30f, maxDuration = 90f });
        }

        public void RegisterProfile(SiWeatherProfile profile)
        {
            if (profile != null && !string.IsNullOrEmpty(profile.id)) _profiles.Add(profile);
        }

        public void Configure(float transitionSeconds, uint seed)
        {
            _transitionSeconds = Mathf.Max(0.1f, transitionSeconds);
            _seed = seed == 0u ? 1u : seed;
            // The RNG was created in the constructor; without re-seeding here, Configure(seed)
            // silently did nothing and "deterministic replay" was a false claim.
            _random.Reseed(_seed);
        }

        // Deterministic next weather from weighted chance (seeded xorshift).
        public SiWeatherKind ForecastNext()
        {
            float total = 0f;
            for (int i = 0; i < _profiles.Count; i++) total += Mathf.Max(0f, _profiles[i].baseChance);
            if (total <= 0f) return SiWeatherKind.Clear;

            float roll = _random.Next01() * total;
            for (int i = 0; i < _profiles.Count; i++)
            {
                roll -= Mathf.Max(0f, _profiles[i].baseChance);
                if (roll <= 0f) return _profiles[i].kind;
            }
            return SiWeatherKind.Clear;
        }

        public void Request(SiWeatherKind kind)
        {
            _current = _from;
            _target = Single(kind);
            _activeKind = kind;
            _transitionT = 0f;
            _duration = 0f;
        }

        public void Snap(SiWeatherKind kind)
        {
            _current = Single(kind);
            _target = _current;
            _from = _current;
            _activeKind = kind;
            _transitionT = 1f;
            _duration = 0f;
        }

        public void SetTemperature(float celsius)
        {
            _temperature = celsius;
        }

        public void Step(float deltaSeconds, bool autoForecast = false)
        {
            if (deltaSeconds <= 0f) return;

            if (_transitionT < 1f)
            {
                _transitionT = Mathf.Clamp01(_transitionT + deltaSeconds / _transitionSeconds);
                _current = SiWeatherWeights.Lerp(in _from, in _target, Smooth(_transitionT));
            }

            _duration += deltaSeconds;
            if (autoForecast && _transitionT >= 1f && _duration >= _nominalDuration)
            {
                Request(ForecastNext());
            }

            // Climate dynamics: wetness rises with rain/storm, decays otherwise; snow cover similar.
            float precip = Mathf.Clamp01(_current.rain + _current.storm * 1.2f);
            float snowing = Mathf.Clamp01(_current.snow);
            float melt = _temperature > 0f ? Mathf.Clamp01(_temperature / 20f) : 0f;
            _wetness = Mathf.Clamp01(_wetness + precip * deltaSeconds * 0.02f - (1f - precip) * deltaSeconds * 0.006f);
            _snowCover = Mathf.Clamp01(_snowCover + snowing * deltaSeconds * 0.015f - melt * deltaSeconds * 0.01f);
        }

        private static float Smooth(float t)
        {
            return t * t * (3f - 2f * t);
        }

        private static SiWeatherWeights Single(SiWeatherKind kind)
        {
            var w = new SiWeatherWeights();
            switch (kind)
            {
                case SiWeatherKind.Clear: w.clear = 1f; break;
                case SiWeatherKind.Cloudy: w.cloudy = 1f; break;
                case SiWeatherKind.Rain: w.rain = 1f; break;
                case SiWeatherKind.Snow: w.snow = 1f; break;
                case SiWeatherKind.Fog: w.fog = 1f; break;
                default: w.storm = 1f; break;
            }
            return w;
        }
    }
}
