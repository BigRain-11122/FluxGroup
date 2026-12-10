// 硅基宇宙原创实现，2026-12-10。对标通用天气管线思路后的 clean-room 内核。
// 只实现"有序帧阶段 + 连续权重 + 主导态边沿 + FX 权重分发"四件事：
// 不持有第三方类型、不写 Shader 全局、不抽签天气。世界快照仍是唯一权威。
using System;
using UnityEngine;

namespace SiliconEarth.Weather
{
    /// <summary>自研帧阶段。顺序固定，禁止模块各自抢写渲染状态。</summary>
    public enum SiFrameStage
    {
        Reset = 0,
        Decide = 1,
        Blend = 2,
        Propagate = 3,
        Dispatch = 4
    }

    /// <summary>FX 消费者只接收一份归一化权重，自己决定怎么表现。</summary>
    public interface ISiWeatherEffect
    {
        void ApplyWeather(SiWeatherWeights weights);
    }

    /// <summary>极简 FX 权重总线：注册/退订/分发，不持有渲染组件类型。</summary>
    public sealed class SiWeatherFxBus
    {
        private readonly System.Collections.Generic.List<ISiWeatherEffect> _effects =
            new System.Collections.Generic.List<ISiWeatherEffect>();

        public int Count => _effects.Count;

        public void Register(ISiWeatherEffect effect)
        {
            if (effect == null || _effects.Contains(effect)) return;
            _effects.Add(effect);
        }

        public void Unregister(ISiWeatherEffect effect)
        {
            if (effect != null) _effects.Remove(effect);
        }

        public void Dispatch(SiWeatherWeights weights)
        {
            for (int i = 0; i < _effects.Count; i++) _effects[i].ApplyWeather(weights);
        }
    }

    /// <summary>
    /// 世界快照 → 六通道权重 + 独立风速的帧内核。Reset/Decide/Blend/Propagate/Dispatch 五段顺序固定；
    /// 主导态事件按"目标态"边沿触发一次，不被过渡中的中间态重复触发。
    /// 风是 [0,1] 强度量，不进六通道归一化，单独沿同一条 smoothstep 曲线过渡。
    /// </summary>
    [Serializable]
    public sealed class SiWeatherFrame
    {
        [SerializeField] private SiWeatherWeights _current;
        [SerializeField] private SiWeatherWeights _from;
        [SerializeField] private SiWeatherWeights _target;
        [SerializeField] private float _transitionSeconds = 12f;
        [SerializeField] private float _elapsed;
        [SerializeField] private bool _started;
        [SerializeField] private SiWeatherKind _dominant = SiWeatherKind.Clear;
        [SerializeField] private SiFrameStage _stage = SiFrameStage.Reset;
        [SerializeField] private float _wind;
        [SerializeField] private float _windFrom;
        [SerializeField] private float _windTarget;

        public SiWeatherWeights Current => _current;
        public SiWeatherKind Dominant => _dominant;
        public SiFrameStage Stage => _stage;
        /// <summary>平滑后的风速 [0,1]；宿主只读它，禁止直接读 region.wind 造成瞬切。</summary>
        public float CurrentWind => _wind;

        /// <summary>(旧主导态, 新主导态)；只在目标主导态真正变化时触发一次。</summary>
        public event Action<SiWeatherKind, SiWeatherKind> DominantChanged;

        public void Configure(float transitionSeconds)
        {
            _transitionSeconds = Mathf.Max(0.1f, transitionSeconds);
        }

        /// <summary>首次装载/读档用：不做过渡，直接落在快照态。</summary>
        public void Snap(SiWeatherRegion region)
        {
            _target = FromRegion(region);
            _current = _target;
            _from = _target;
            _windTarget = WindOf(region);
            _wind = _windTarget;
            _windFrom = _windTarget;
            _dominant = DominantOf(_target);
            _elapsed = _transitionSeconds;
            _started = true;
            _stage = SiFrameStage.Propagate;
        }

        /// <summary>一帧推进。deltaSeconds 必须来自宿主，内核自己不读时间。</summary>
        public void Tick(float deltaSeconds, SiWeatherRegion region)
        {
            // 1) Reset：阶段状态每帧清零，不保留跨帧脏标记。
            _stage = SiFrameStage.Reset;
            bool targetChanged = false;

            // 2) Decide：世界快照决定目标权重；无快照时保持上一目标，绝不发明天气。
            _stage = SiFrameStage.Decide;
            if (region != null)
            {
                SiWeatherWeights desired = FromRegion(region);
                float desiredWind = WindOf(region);
                bool windChanged = Mathf.Abs(desiredWind - _windTarget) > 0.0001f;
                if (!Same(desired, _target) || windChanged)
                {
                    SiWeatherKind previous = _dominant;
                    _from = _started ? _current : desired;
                    _target = desired;
                    _windFrom = _started ? _wind : desiredWind;
                    _windTarget = desiredWind;
                    _elapsed = 0f;
                    _started = true;
                    _stage = SiFrameStage.Decide;
                    SiWeatherKind next = DominantOf(_target);
                    if (next != previous && DominantChanged != null) DominantChanged(previous, next);
                    _dominant = next;
                    targetChanged = true;
                }
            }
            if (!_started) Snap(region);

            // 3) Blend：线性时间 + smoothstep 权重，目标不变时不重复写。
            // 风与六通道共用同一条 k 曲线，同一帧起、同一帧止，不出现风瞬切。
            _stage = SiFrameStage.Blend;
            if (_elapsed < _transitionSeconds)
            {
                _elapsed = Mathf.Min(_transitionSeconds, _elapsed + Mathf.Max(0f, deltaSeconds));
                float t = _transitionSeconds <= 0f ? 1f : _elapsed / _transitionSeconds;
                float k = t * t * (3f - 2f * t);
                _current = SiWeatherWeights.Lerp(in _from, in _target, k);
                _wind = Mathf.Lerp(_windFrom, _windTarget, k);
            }
            else if (targetChanged || !Same(_current, _target))
            {
                _current = _target;
                _wind = _windTarget;
            }

            // 4) Propagate：归一化到和为 1，防止浮点漂移把权重推到 >1。
            _stage = SiFrameStage.Propagate;
            Normalize(ref _current);

            // 5) Dispatch：由宿主在阶段完成后读取 Current 分发给 FX，内核不直接调组件。
            _stage = SiFrameStage.Dispatch;
        }

        /// <summary>快照六通道 → 归一化权重。主导态严格跟世界 kind，不让云量盖过雨/雪。</summary>
        public static SiWeatherWeights FromRegion(SiWeatherRegion region)
        {
            var w = new SiWeatherWeights();
            if (region == null) { w.clear = 1f; return w; }

            SiWeatherKind kind = KindFromName(region.kind);
            switch (kind)
            {
                case SiWeatherKind.Clear: w.clear = 1f; break;
                case SiWeatherKind.Cloudy: w.cloudy = 1f; break;
                case SiWeatherKind.Rain: w.rain = 1f; break;
                case SiWeatherKind.Snow: w.snow = 1f; break;
                case SiWeatherKind.Fog: w.fog = 1f; break;
                default: w.storm = 1f; break;
            }

            // 保留少量 cloudy 交叠，避免晴/雨切换时云量从 0 硬跳。
            float cloud = Mathf.Clamp01(region.cloud);
            w.cloudy = Mathf.Max(w.cloudy, cloud * 0.25f);
            if (kind == SiWeatherKind.Storm) w.rain = Mathf.Max(w.rain, 0.2f);
            Normalize(ref w);
            return w;
        }

        /// <summary>风速目标值 [0,1]。缺快照按无风，不发明天气。</summary>
        public static float WindOf(SiWeatherRegion region)
        {
            return region == null ? 0f : Mathf.Clamp01(region.wind);
        }

        public static SiWeatherKind KindFromName(string name)
        {
            switch (name)
            {
                case "cloudy": return SiWeatherKind.Cloudy;
                case "rain": return SiWeatherKind.Rain;
                case "snow": return SiWeatherKind.Snow;
                case "fog": return SiWeatherKind.Fog;
                case "storm": return SiWeatherKind.Storm;
                default: return SiWeatherKind.Clear;
            }
        }

        public static SiWeatherKind DominantOf(SiWeatherWeights w)
        {
            SiWeatherKind best = SiWeatherKind.Clear;
            float value = w.clear;
            if (w.cloudy > value) { best = SiWeatherKind.Cloudy; value = w.cloudy; }
            if (w.rain > value) { best = SiWeatherKind.Rain; value = w.rain; }
            if (w.snow > value) { best = SiWeatherKind.Snow; value = w.snow; }
            if (w.fog > value) { best = SiWeatherKind.Fog; value = w.fog; }
            if (w.storm > value) { best = SiWeatherKind.Storm; value = w.storm; }
            return best;
        }

        private static void Normalize(ref SiWeatherWeights w)
        {
            float sum = w.clear + w.cloudy + w.rain + w.snow + w.fog + w.storm;
            if (sum <= 0.0001f) { w = new SiWeatherWeights { clear = 1f }; return; }
            float inv = 1f / sum;
            w.clear *= inv; w.cloudy *= inv; w.rain *= inv;
            w.snow *= inv; w.fog *= inv; w.storm *= inv;
        }

        private static bool Same(SiWeatherWeights a, SiWeatherWeights b)
        {
            return Mathf.Abs(a.clear - b.clear) < 0.0001f &&
                   Mathf.Abs(a.cloudy - b.cloudy) < 0.0001f &&
                   Mathf.Abs(a.rain - b.rain) < 0.0001f &&
                   Mathf.Abs(a.snow - b.snow) < 0.0001f &&
                   Mathf.Abs(a.fog - b.fog) < 0.0001f &&
                   Mathf.Abs(a.storm - b.storm) < 0.0001f;
        }
    }
}
