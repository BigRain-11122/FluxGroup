// 硅基世界原创实现，2026-12-08。天气状态机：离散天气种类 + 连续强度权重 + 数据驱动转移。
// 仅参考公开状态机设计思路，不复制任何第三方代码或配置资源。
using System;
using UnityEngine;

namespace SiliconEarth.Weather
{
    /// <summary>天气种类。每种是可独立混合的权重通道，不做"排他唯一状态"。</summary>
    public enum WeatherKind
    {
        Clear = 0,
        Cloudy = 1,
        Rain = 2,
        Snow = 3,
        Fog = 4,
        Storm = 5
    }

    /// <summary>
    /// 一组天气权重。各分量 [0,1]，可同时非零（如小雨+薄雾），由控制器按权重混合表现。
    /// 权重和不必为 1——这是"强度"语义而非"概率分布"，便于叠加天气。
    /// </summary>
    [Serializable]
    public struct WeatherWeights
    {
        [Range(0f, 1f)] public float clear;
        [Range(0f, 1f)] public float cloudy;
        [Range(0f, 1f)] public float rain;
        [Range(0f, 1f)] public float snow;
        [Range(0f, 1f)] public float fog;
        [Range(0f, 1f)] public float storm;

        public float this[WeatherKind kind]
        {
            get
            {
                switch (kind)
                {
                    case WeatherKind.Clear: return clear;
                    case WeatherKind.Cloudy: return cloudy;
                    case WeatherKind.Rain: return rain;
                    case WeatherKind.Snow: return snow;
                    case WeatherKind.Fog: return fog;
                    case WeatherKind.Storm: return storm;
                    default: return 0f;
                }
            }
            set
            {
                switch (kind)
                {
                    case WeatherKind.Clear: clear = value; break;
                    case WeatherKind.Cloudy: cloudy = value; break;
                    case WeatherKind.Rain: rain = value; break;
                    case WeatherKind.Snow: snow = value; break;
                    case WeatherKind.Fog: fog = value; break;
                    case WeatherKind.Storm: storm = value; break;
                }
            }
        }

        public static WeatherWeights Lerp(WeatherWeights a, WeatherWeights b, float t)
        {
            float k = Mathf.Clamp01(t);
            return new WeatherWeights
            {
                clear = Mathf.Lerp(a.clear, b.clear, k),
                cloudy = Mathf.Lerp(a.cloudy, b.cloudy, k),
                rain = Mathf.Lerp(a.rain, b.rain, k),
                snow = Mathf.Lerp(a.snow, b.snow, k),
                fog = Mathf.Lerp(a.fog, b.fog, k),
                storm = Mathf.Lerp(a.storm, b.storm, k),
            };
        }

        /// <summary>找出权重最高的天气，供 UI/调试显示主状态。</summary>
        public WeatherKind Dominant()
        {
            WeatherKind best = WeatherKind.Clear;
            float bestVal = clear;
            if (cloudy > bestVal) { best = WeatherKind.Cloudy; bestVal = cloudy; }
            if (rain > bestVal) { best = WeatherKind.Rain; bestVal = rain; }
            if (snow > bestVal) { best = WeatherKind.Snow; bestVal = snow; }
            if (fog > bestVal) { best = WeatherKind.Fog; bestVal = fog; }
            if (storm > bestVal) { best = WeatherKind.Storm; bestVal = storm; }
            return best;
        }
    }

    /// <summary>
    /// 天气状态机：当前权重向目标权重平滑过渡。转移只改"目标"，不瞬间跳变，
    /// 避免俯视角城市里天气突变造成的视觉突兀。
    /// </summary>
    public sealed class SiliconWeatherStateMachine
    {
        private WeatherWeights _current;
        private WeatherWeights _target;
        private float _transitionSeconds = 8f;

        public WeatherWeights Current => _current;
        public WeatherWeights Target => _target;
        public float TransitionSeconds => _transitionSeconds;
        public WeatherKind Dominant => _current.Dominant();

        public SiliconWeatherStateMachine(float transitionSeconds = 8f)
        {
            _current = new WeatherWeights { clear = 1f };
            _target = _current;
            _transitionSeconds = Mathf.Max(0.1f, transitionSeconds);
        }

        public void Configure(float transitionSeconds)
        {
            _transitionSeconds = Mathf.Max(0.1f, transitionSeconds);
        }

        /// <summary>请求转移到新目标权重（平滑过渡由此开始）。</summary>
        public void TransitionTo(WeatherWeights target)
        {
            _target = target;
        }

        /// <summary>立即设定权重（编辑器/剧情跳转用，无过渡）。</summary>
        public void SnapTo(WeatherWeights weights)
        {
            _current = weights;
            _target = weights;
        }

        /// <summary>推进过渡。deltaTime 为真实秒。</summary>
        public void Tick(float deltaTime)
        {
            if (deltaTime <= 0f) return;
            float t = Mathf.Clamp01(deltaTime / _transitionSeconds);
            _current = WeatherWeights.Lerp(_current, _target, t);
        }
    }
}
