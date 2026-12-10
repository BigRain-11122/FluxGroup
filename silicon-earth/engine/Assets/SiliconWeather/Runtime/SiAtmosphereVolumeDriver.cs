// 硅基世界原创实现，2026-12-09 / 风格化改造 2026-12-10。
// 体积后处理与 GI 的"风格化档"：不用连续物理曲线，而是**四个相位的关键帧**
// （黎明/白天/黄昏/夜晚），每个键是一位美术意图（曝光/饱和/对比/Bloom/白平衡/GI 分项权重）。
// 团结自带的 TuanjieGI 照用，但它的四路权重（直射/天光/自发光/间接）在这里被按相位染色，
// 避免"中性灰反弹"把卡通平涂染成写实照片。
using System;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SiliconEarth.Weather
{
    [Serializable]
    public sealed class SiGradeKey
    {
        [Tooltip("该键对应的小时（0-24）")] [Range(0f, 24f)] public float hour;
        [Tooltip("曝光（0=不动）")] public float exposure;
        [Tooltip("饱和度（1=原色）")] public float saturation = 1f;
        [Tooltip("对比（ColorAdjustments.contrast）")] public float contrast = 12f;
        [Tooltip("Bloom 强度")] public float bloom = 0.5f;
        [Tooltip("Bloom 阈值（卡通要抬高一档，别让平涂发光）")] public float bloomThreshold = 1f;
        [Tooltip("暗角")] public float vignette = 0.2f;
        [Tooltip("白平衡偏移，夜晚负值偏冷")] public float whiteBalance;
        [Header("TuanjieGI 分项权重（HDR 颜色=乘子）")]
        public Color giDirect = Color.white;
        public Color giSky = Color.white;
        public Color giEmissive = Color.white;
        public Color giIndirect = Color.white;

        [Header("卡通后处理（SiliconToonPostVolume）")]
        [Tooltip("亮度色阶数：夜晚更少（更块面），白天更多（保细节）")] [Range(2, 16)] public int bands = 5;
        [Range(0f, 1f)] public float tintStrength = 0.5f;
        public Color shadowTint = new Color(0.92f, 0.96f, 1.08f, 1f);
        public Color highlightTint = new Color(1.06f, 1.02f, 0.95f, 1f);
        [Range(0.5f, 2f)] public float toonContrast = 1.04f;
        [Range(0f, 2f)] public float toonSaturation = 1.04f;
        [Range(0f, 0.3f)] public float toonLift = 0.04f;
    }

    [DisallowMultipleComponent]
    [DefaultExecutionOrder(60)]
    public sealed class SiAtmosphereVolumeDriver : MonoBehaviour
    {
        [Tooltip("全局 Volume；留空则运行时查找")]
        public Volume volume;
        public SiWorldAtmosphere atmosphere;

        [Header("四相位风格化档（黎明/白天/黄昏/夜晚）")]
        public SiGradeKey[] keys = new SiGradeKey[0];

        [Tooltip("勾上=按最近相位硬切（更风格化）；不勾=相位之间平滑过渡")]
        public bool quantizeToNearestKey;

        [Header("天气修正（叠加在相位档之上）")]
        [Tooltip("阴雨天整体压曝光")] public float overcastExposure = -0.22f;
        [Tooltip("阴雨天降饱和")] public float overcastSaturation = 0.86f;
        [Tooltip("阴雨天 Bloom 放大（湿地面反光）")] public float overcastBloom = 1.25f;

        private ColorAdjustments _color;
        private Bloom _bloom;
        private Vignette _vignette;
        private WhiteBalance _whiteBalance;
        private VolumeComponent _tjgi;
        private VolumeComponent _toonPost;
        private bool _overridesStolen;

        private void Awake()
        {
            if (keys == null || keys.Length == 0) keys = DefaultKeys();
            if (volume == null) volume = FindObjectOfType<Volume>();
            if (atmosphere == null) atmosphere = FindObjectOfType<SiWorldAtmosphere>();
            GrabOverrides();
        }

        private void OnEnable() { GrabOverrides(); }

        /// <summary>
        /// 拿运行时副本：直接改 volume.sharedProfile 会把参数写进盘上资产，
        /// 出包后每次呼吸都在改资产——所以这里显式克隆一次。
        /// </summary>
        private void GrabOverrides()
        {
            if (_overridesStolen) return;
            if (volume == null) return;
            if (volume.sharedProfile == null) return;
            if (volume.profile == null || volume.profile == volume.sharedProfile)
                volume.profile = Instantiate(volume.sharedProfile);
            VolumeProfile profile = volume.profile;
            profile.TryGet(out _color);
            profile.TryGet(out _bloom);
            profile.TryGet(out _vignette);
            profile.TryGet(out _whiteBalance);
            _tjgi = FindByTypeName(profile, "TuanjieGlobalIllumination");
            _toonPost = FindByTypeName(profile, "SiliconToonPostVolume");
            if (_toonPost == null)
                Debug.LogWarning("[SI-VOLUME] profile 里没有 SiliconToonPostVolume：卡通收口那一段不生效（先用 SiToonPostSetup 建档）");
            _overridesStolen = _color != null || _bloom != null || _vignette != null;
            if (!_overridesStolen)
                Debug.LogWarning("[SI-VOLUME] 全局 Volume 缺 ColorAdjustments/Bloom/Vignette 覆盖，后处理驱动空转");
        }

        private static VolumeComponent FindByTypeName(VolumeProfile profile, string typeName)
        {
            if (profile == null || profile.components == null) return null;
            for (int i = 0; i < profile.components.Count; i++)
            {
                var c = profile.components[i];
                if (c != null && c.GetType().Name.IndexOf(typeName, StringComparison.Ordinal) >= 0) return c;
            }
            return null;
        }

        private void Update()
        {
            if (!_overridesStolen) { GrabOverrides(); if (!_overridesStolen) return; }
            if (atmosphere == null) { atmosphere = FindObjectOfType<SiWorldAtmosphere>(); if (atmosphere == null) return; }

            SiGradeKey k = SampleKey(atmosphere.Hour);
            if (k == null) return;

            float day = atmosphere.DaylightFactor;
            // 与粒子/渲染共用权威宿主的平滑权重；不再直接读瞬变快照，避免后处理先跳、天空后跳。
            SiWeatherWeights w = atmosphere.Weights;
            float cloud = Mathf.Clamp01(w.cloudy + w.clear * 0.1f);
            float precip = Mathf.Clamp01(w.rain + w.snow + w.fog * 0.5f + w.storm * 0.6f);

            if (_color != null)
            {
                _color.postExposure.Override(k.exposure + overcastExposure * precip + overcastExposure * 0.5f * cloud);
                _color.saturation.Override(k.saturation * Mathf.Lerp(1f, overcastSaturation, precip));
                _color.contrast.Override(k.contrast);
            }
            if (_bloom != null)
            {
                _bloom.intensity.Override(k.bloom * Mathf.Lerp(1f, overcastBloom, precip));
                _bloom.threshold.Override(k.bloomThreshold);
                _bloom.scatter.Override(0.62f);
            }
            if (_vignette != null)
            {
                _vignette.intensity.Override(k.vignette);
                _vignette.smoothness.Override(0.42f);
            }
            if (_whiteBalance != null)
                _whiteBalance.temperature.Override(k.whiteBalance);

            ApplyGiFactors(k, Mathf.Lerp(0.85f, 1f, day));
            ApplyToonPost(k, precip);
        }

        /// <summary>
        /// 相位采样：默认在相邻两键之间平滑插值；quantizeToNearestKey 打开则硬切到最近键。
        /// 硬切是给"分镜式"切换用的（过场/直播镜头），常规游玩保持平滑。
        /// </summary>
        private SiGradeKey SampleKey(float hour)
        {
            if (keys == null || keys.Length == 0) return null;
            if (keys.Length == 1 || quantizeToNearestKey) return Nearest(hour);

            SiGradeKey a = null, b = null;
            float bestGap = float.MaxValue;
            for (int i = 0; i < keys.Length; i++)
            {
                for (int j = 0; j < keys.Length; j++)
                {
                    if (i == j) continue;
                    float from = keys[i].hour, to = keys[j].hour;
                    if (to < from) to += 24f;          // 跨午夜
                    float h = hour < from ? hour + 24f : hour;
                    if (h >= from && h <= to)
                    {
                        float gap = to - from;
                        if (gap < bestGap) { bestGap = gap; a = keys[i]; b = keys[j]; }
                    }
                }
            }
            if (a == null || b == null) return Nearest(hour);
            float span = Mathf.Repeat(b.hour - a.hour + 24f, 24f);
            float t = span <= 0.0001f ? 0f : Mathf.Repeat(hour - a.hour + 24f, 24f) / span;
            return Lerp(a, b, t);
        }

        private SiGradeKey Nearest(float hour)
        {
            SiGradeKey best = keys[0];
            float bestDelta = float.MaxValue;
            for (int i = 0; i < keys.Length; i++)
            {
                float d = Mathf.Abs(Mathf.Repeat(keys[i].hour - hour + 12f, 24f) - 12f);
                if (d < bestDelta) { bestDelta = d; best = keys[i]; }
            }
            return best;
        }

        private static SiGradeKey Lerp(SiGradeKey a, SiGradeKey b, float t)
        {
            return new SiGradeKey
            {
                hour = Mathf.Lerp(a.hour, b.hour, t),
                exposure = Mathf.Lerp(a.exposure, b.exposure, t),
                saturation = Mathf.Lerp(a.saturation, b.saturation, t),
                contrast = Mathf.Lerp(a.contrast, b.contrast, t),
                bloom = Mathf.Lerp(a.bloom, b.bloom, t),
                bloomThreshold = Mathf.Lerp(a.bloomThreshold, b.bloomThreshold, t),
                vignette = Mathf.Lerp(a.vignette, b.vignette, t),
                whiteBalance = Mathf.Lerp(a.whiteBalance, b.whiteBalance, t),
                giDirect = Color.Lerp(a.giDirect, b.giDirect, t),
                giSky = Color.Lerp(a.giSky, b.giSky, t),
                giEmissive = Color.Lerp(a.giEmissive, b.giEmissive, t),
                giIndirect = Color.Lerp(a.giIndirect, b.giIndirect, t),
                bands = Mathf.RoundToInt(Mathf.Lerp(a.bands, b.bands, t)),
                tintStrength = Mathf.Lerp(a.tintStrength, b.tintStrength, t),
                shadowTint = Color.Lerp(a.shadowTint, b.shadowTint, t),
                highlightTint = Color.Lerp(a.highlightTint, b.highlightTint, t),
                toonContrast = Mathf.Lerp(a.toonContrast, b.toonContrast, t),
                toonSaturation = Mathf.Lerp(a.toonSaturation, b.toonSaturation, t),
                toonLift = Mathf.Lerp(a.toonLift, b.toonLift, t),
            };
        }

        /// <summary>
        /// 把昼夜相位与天气喂给卡通后处理：色阶数、冷暖分离、雾色（对齐天空）、雾浓度。
        /// 雾色不另配色卡——直接取地平线色，避免"天是蓝的、雾是灰的"这种最廉价的穿帮。
        /// </summary>
        private void ApplyToonPost(SiGradeKey k, float precip)
        {
            if (_toonPost == null) return;
            SetFloat(_toonPost, "strength", 1f);
            SetInt(_toonPost, "bands", k.bands);
            SetFloat(_toonPost, "bandStrength", Mathf.Lerp(0.45f, 0.7f, 1f - atmosphere.DaylightFactor));
            SetFloat(_toonPost, "tintStrength", k.tintStrength);
            SetColor(_toonPost, "shadowTint", k.shadowTint);
            SetColor(_toonPost, "highlightTint", k.highlightTint);
            SetFloat(_toonPost, "contrast", k.toonContrast);
            SetFloat(_toonPost, "saturation", k.toonSaturation);
            SetFloat(_toonPost, "lift", k.toonLift);
            SetFloat(_toonPost, "vignette", k.vignette * 0.9f);

            Color horizon = atmosphere.HorizonColor;
            SetColor(_toonPost, "fogColor", Color.Lerp(horizon, Color.gray, 0.18f));
            SetFloat(_toonPost, "fogDensity", Mathf.Clamp01(atmosphere.FogAmount * 0.85f + precip * 0.15f));
            SetFloat(_toonPost, "grain", 0.012f);
        }

        private static void SetFloat(object component, string field, float value)
        {
            var f = component.GetType().GetField(field, System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance);
            var param = f?.GetValue(component);
            if (param == null) return;
            param.GetType().GetMethod("Override", new[] { typeof(float) })?.Invoke(param, new object[] { value });
        }

        private static void SetInt(object component, string field, int value)
        {
            var f = component.GetType().GetField(field, System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance);
            var param = f?.GetValue(component);
            if (param == null) return;
            param.GetType().GetMethod("Override", new[] { typeof(int) })?.Invoke(param, new object[] { value });
        }

        private void ApplyGiFactors(SiGradeKey k, float dayScale)
        {
            if (_tjgi == null) return;
            SetColor(_tjgi, "TJGI_DirectlightingFactor", k.giDirect * dayScale);
            SetColor(_tjgi, "TJGI_SkyLightingFactor", k.giSky);
            SetColor(_tjgi, "TJGI_EmissiveLightingFactor", k.giEmissive);
            SetColor(_tjgi, "TJGI_IndirectLightingFactor", k.giIndirect);
        }

        private static void SetColor(object component, string field, Color value)
        {
            var f = component.GetType().GetField(field, System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance);
            var param = f?.GetValue(component);
            if (param == null) return;
            var method = param.GetType().GetMethod("Override", new[] { typeof(Color) });
            method?.Invoke(param, new object[] { value });
        }

        /// <summary>
        /// 出厂风格化档：卡通优先——高阈值低强度 Bloom（只让灯与水面发光，不许平涂泛白）、
        /// 低对比（保住平涂色块）、GI 四路按相位染色（白天近中性，夜晚偏冷紫，黄昏偏橙）。
        /// </summary>
        public static SiGradeKey[] DefaultKeys()
        {
            return new[]
            {
                new SiGradeKey
                {
                    hour = 6f, exposure = -0.10f, saturation = 1.02f, contrast = 10f,
                    bloom = 0.30f, bloomThreshold = 1.15f, vignette = 0.16f, whiteBalance = -6f,
                    giDirect = new Color(1.00f, 0.94f, 0.86f),
                    giSky = new Color(0.92f, 0.90f, 1.00f),
                    giEmissive = new Color(0.90f, 0.85f, 0.95f),
                    giIndirect = new Color(0.95f, 0.90f, 0.95f),
                    bands = 6, tintStrength = 0.38f, toonContrast = 1.03f, toonSaturation = 1.02f, toonLift = 0.04f,
                    shadowTint = new Color(0.90f, 0.95f, 1.10f), highlightTint = new Color(1.08f, 0.99f, 0.92f)
                },
                new SiGradeKey
                {
                    hour = 12f, exposure = 0.06f, saturation = 1.08f, contrast = 13f,
                    bloom = 0.22f, bloomThreshold = 1.25f, vignette = 0.12f, whiteBalance = 4f,
                    giDirect = Color.white,
                    giSky = new Color(0.94f, 0.98f, 1.00f),
                    giEmissive = new Color(0.95f, 0.95f, 0.95f),
                    giIndirect = new Color(0.98f, 0.97f, 0.95f),
                    bands = 6, tintStrength = 0.30f, toonContrast = 1.05f, toonSaturation = 1.06f, toonLift = 0.03f,
                    shadowTint = new Color(0.93f, 0.97f, 1.06f), highlightTint = new Color(1.05f, 1.03f, 0.98f)
                },
                new SiGradeKey
                {
                    hour = 18f, exposure = -0.06f, saturation = 1.04f, contrast = 11f,
                    bloom = 0.42f, bloomThreshold = 1.10f, vignette = 0.20f, whiteBalance = 8f,
                    giDirect = new Color(1.00f, 0.88f, 0.74f),
                    giSky = new Color(1.00f, 0.86f, 0.78f),
                    giEmissive = new Color(1.00f, 0.82f, 0.62f),
                    giIndirect = new Color(1.00f, 0.88f, 0.80f),
                    bands = 5, tintStrength = 0.52f, toonContrast = 1.04f, toonSaturation = 1.05f, toonLift = 0.05f,
                    shadowTint = new Color(0.88f, 0.90f, 1.08f), highlightTint = new Color(1.12f, 0.98f, 0.86f)
                },
                new SiGradeKey
                {
                    hour = 0f, exposure = -0.48f, saturation = 0.86f, contrast = 8f,
                    bloom = 0.85f, bloomThreshold = 0.95f, vignette = 0.30f, whiteBalance = -20f,
                    giDirect = new Color(0.62f, 0.72f, 1.00f),
                    giSky = new Color(0.55f, 0.66f, 1.00f),
                    giEmissive = new Color(0.80f, 0.72f, 1.00f),
                    giIndirect = new Color(0.60f, 0.70f, 1.00f),
                    bands = 4, tintStrength = 0.62f, toonContrast = 1.02f, toonSaturation = 1.00f, toonLift = 0.07f,
                    shadowTint = new Color(0.80f, 0.86f, 1.16f), highlightTint = new Color(1.10f, 0.96f, 1.06f)
                },
            };
        }
    }
}
