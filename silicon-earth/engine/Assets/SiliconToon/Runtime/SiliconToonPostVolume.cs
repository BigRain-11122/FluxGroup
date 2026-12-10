// 硅基世界原创实现，2026-12-09。
// SiliconToon 卡通后处理 Volume 组件：四个参数面（色阶/色彩/氛围/镜头）集中一处，
// 按画质档只改数值不改代码，保证 Low 与 Ultra 共用同一条管线、同一套视觉语言。
using System;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SiliconEarth.Rendering
{
    [Serializable]
    [VolumeComponentMenu("Silicon Toon/Toon Post")]
    public sealed class SiliconToonPostVolume : VolumeComponent, IPostProcessComponent
    {
        [Tooltip("总开关与总强度：0 = 完全旁路（仍会走一次直通 blit）。")]
        public BoolParameter enabled = new BoolParameter(true);
        public ClampedFloatParameter strength = new ClampedFloatParameter(1f, 0f, 1f);

        [Tooltip("亮度色阶数。卡通画面的骨架；4~6 档通常最好，1 = 关闭。")]
        public ClampedIntParameter bands = new ClampedIntParameter(5, 1, 16);
        [Tooltip("色阶边界柔化（抗锯齿）。0 = 纯硬边。")]
        public ClampedFloatParameter bandSoftness = new ClampedFloatParameter(0.02f, 0f, 0.5f);
        [Tooltip("色阶强度，与总强度相乘。")]
        public ClampedFloatParameter bandStrength = new ClampedFloatParameter(0.55f, 0f, 1f);

        [Tooltip("暗部色偏（乘性）。默认冷蓝，让阴影不死黑且统一。")]
        public ColorParameter shadowTint = new ColorParameter(new Color(0.92f, 0.96f, 1.08f, 1f), true, false, true);
        [Tooltip("亮部色偏（乘性）。默认暖白，让受光面有温度。")]
        public ColorParameter highlightTint = new ColorParameter(new Color(1.06f, 1.02f, 0.95f, 1f), true, false, true);
        [Tooltip("冷暖分离强度。")]
        public ClampedFloatParameter tintStrength = new ClampedFloatParameter(0.5f, 0f, 1f);

        [Tooltip("对比度，1 = 不改。")]
        public ClampedFloatParameter contrast = new ClampedFloatParameter(1.04f, 0.5f, 2f);
        [Tooltip("饱和度，1 = 不改。")]
        public ClampedFloatParameter saturation = new ClampedFloatParameter(1.04f, 0f, 2f);
        [Tooltip("暗部抬升，防止夜色糊成黑块。")]
        public ClampedFloatParameter lift = new ClampedFloatParameter(0.04f, 0f, 0.3f);

        [Tooltip("径向色差。Low 档设 0；High/Ultra 0.2~0.5。")]
        public ClampedFloatParameter chromaticAberration = new ClampedFloatParameter(0f, 0f, 2f);
        [Tooltip("暗角强度。")]
        public ClampedFloatParameter vignette = new ClampedFloatParameter(0.18f, 0f, 1f);
        [Tooltip("胶片颗粒。Ultra 档 0.008~0.02，其它档 0。")]
        public ClampedFloatParameter grain = new ClampedFloatParameter(0f, 0f, 0.1f);

        [Tooltip("高度雾颜色（随昼夜由天气系统全局色过渡）。")]
        public ColorParameter fogColor = new ColorParameter(new Color(0.78f, 0.84f, 0.92f, 1f), true, false, true);
        [Tooltip("高度雾总密度，0 = 关闭。")]
        public ClampedFloatParameter fogDensity = new ClampedFloatParameter(0f, 0f, 1f);
        [Tooltip("雾起始世界高度（米）。")]
        public FloatParameter fogHeight = new FloatParameter(0f);
        [Tooltip("雾随高度衰减系数，越大高地越干净。")]
        public ClampedFloatParameter fogFalloff = new ClampedFloatParameter(0.06f, 0f, 1f);
        [Tooltip("雾的距离起步（米），近处不起雾。")]
        public ClampedFloatParameter fogStart = new ClampedFloatParameter(30f, 0f, 500f);

        public bool IsActive()
        {
            return enabled.value && strength.value > 0.0001f;
        }

        // URP 14 仍声明该成员；未使用 tile 兼容布局，返回 false。
        public bool IsTileCompatible() => false;

        // 把参数推给材质。集中在此，避免 Pass 里散落 SetFloat 造成漂移。
        public void Apply(Material m)
        {
            if (m == null) return;
            m.SetFloat(IDs.Strength, strength.value);
            m.SetFloat(IDs.Bands, bands.value);
            m.SetFloat(IDs.BandSoftness, bandSoftness.value);
            m.SetFloat(IDs.BandStrength, bandStrength.value);
            m.SetColor(IDs.ShadowTint, shadowTint.value);
            m.SetColor(IDs.HighlightTint, highlightTint.value);
            m.SetFloat(IDs.TintStrength, tintStrength.value);
            m.SetFloat(IDs.Contrast, contrast.value);
            m.SetFloat(IDs.Saturation, saturation.value);
            m.SetFloat(IDs.Lift, lift.value);
            m.SetFloat(IDs.Ca, chromaticAberration.value);
            m.SetFloat(IDs.Vignette, vignette.value);
            m.SetFloat(IDs.Grain, grain.value);
            m.SetColor(IDs.FogColor, fogColor.value);
            m.SetFloat(IDs.FogDensity, fogDensity.value);
            m.SetFloat(IDs.FogHeight, fogHeight.value);
            m.SetFloat(IDs.FogFalloff, fogFalloff.value);
            m.SetFloat(IDs.FogStart, fogStart.value);
        }

        private static class IDs
        {
            public static readonly int Strength = Shader.PropertyToID("_SiStrength");
            public static readonly int Bands = Shader.PropertyToID("_SiBands");
            public static readonly int BandSoftness = Shader.PropertyToID("_SiBandSoftness");
            public static readonly int BandStrength = Shader.PropertyToID("_SiBandStrength");
            public static readonly int ShadowTint = Shader.PropertyToID("_SiShadowTint");
            public static readonly int HighlightTint = Shader.PropertyToID("_SiHighlightTint");
            public static readonly int TintStrength = Shader.PropertyToID("_SiTintStrength");
            public static readonly int Contrast = Shader.PropertyToID("_SiContrast");
            public static readonly int Saturation = Shader.PropertyToID("_SiSaturation");
            public static readonly int Lift = Shader.PropertyToID("_SiLift");
            public static readonly int Ca = Shader.PropertyToID("_SiCa");
            public static readonly int Vignette = Shader.PropertyToID("_SiVignette");
            public static readonly int Grain = Shader.PropertyToID("_SiGrain");
            public static readonly int FogColor = Shader.PropertyToID("_SiFogColor");
            public static readonly int FogDensity = Shader.PropertyToID("_SiFogDensity");
            public static readonly int FogHeight = Shader.PropertyToID("_SiFogHeight");
            public static readonly int FogFalloff = Shader.PropertyToID("_SiFogFalloff");
            public static readonly int FogStart = Shader.PropertyToID("_SiFogStart");
        }
    }
}
