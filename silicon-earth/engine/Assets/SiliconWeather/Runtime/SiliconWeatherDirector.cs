// 硅基世界原创实现，2026-12-08。天气导演：自动天气循环 + 季节驱动。
// 挂在 SiliconWeatherSystem 同物体；不依赖第三方天气资产。
using UnityEngine;

namespace SiliconEarth.Weather
{
    public enum Season { Spring = 0, Summer = 1, Autumn = 2, Winter = 3 }

    [RequireComponent(typeof(SiliconWeatherSystem))]
    public sealed class SiliconWeatherDirector : MonoBehaviour
    {
        public bool autoCycle = true;
        [Min(10f)] public float minChangeSeconds = 120f;
        [Min(10f)] public float maxChangeSeconds = 300f;
        [Min(0.1f)] public float seasonDays = 1f;
        public Season startSeason = Season.Spring;

        private SiliconWeatherSystem _system;
        private float _nextChange;
        private Season _season;
        private float _seasonTimer;
        private static readonly int SID_Season = Shader.PropertyToID("_SW_Season");

        private void Awake()
        {
            _system = GetComponent<SiliconWeatherSystem>();
            _season = startSeason;
            ApplySeason();
            ScheduleNext();
        }

        private void Update()
        {
            if (!autoCycle || _system == null) return;

            _seasonTimer += Time.deltaTime;
            float seasonLength = seasonDays * Mathf.Max(1f, _system.cycleSeconds);
            if (_seasonTimer >= seasonLength)
            {
                _seasonTimer = 0f;
                _season = (Season)(((int)_season + 1) % 4);
                ApplySeason();
            }

            if (Time.time >= _nextChange)
            {
                _system.RequestWeather(RollWeather(_season));
                ScheduleNext();
            }
        }

        private void ScheduleNext()
        {
            _nextChange = Time.time + Random.Range(minChangeSeconds, Mathf.Max(minChangeSeconds, maxChangeSeconds));
        }

        private void ApplySeason()
        {
            Shader.SetGlobalFloat(SID_Season, (float)_season);
        }

        private static WeatherWeights RollWeather(Season season)
        {
            float r = Random.value;
            switch (season)
            {
                case Season.Spring:
                    return r < 0.35f ? Clear() : r < 0.65f ? Cloudy() : r < 0.9f ? Rain() : Storm();
                case Season.Summer:
                    return r < 0.55f ? Clear() : r < 0.8f ? Cloudy() : r < 0.95f ? Rain() : Storm();
                case Season.Autumn:
                    return r < 0.25f ? Clear() : r < 0.55f ? Cloudy() : r < 0.8f ? Rain() : Fog();
                default:
                    return r < 0.2f ? Clear() : r < 0.5f ? Cloudy() : r < 0.85f ? Snow() : Fog();
            }
        }

        private static WeatherWeights Clear() { return new WeatherWeights { clear = 1f }; }
        private static WeatherWeights Cloudy() { return new WeatherWeights { cloudy = 1f }; }
        private static WeatherWeights Rain() { return new WeatherWeights { rain = 1f }; }
        private static WeatherWeights Snow() { return new WeatherWeights { snow = 1f }; }
        private static WeatherWeights Fog() { return new WeatherWeights { fog = 1f }; }
        private static WeatherWeights Storm() { return new WeatherWeights { storm = 1f }; }
    }
}
