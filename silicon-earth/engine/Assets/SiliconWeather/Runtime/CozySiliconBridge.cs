// 硅基世界原创适配桥（2026-12-08）：COZY 3.6.23 → SiliconToon 的 _SW_*/*_Si* 全局契约。
// 不修改 COZY 源码、不复制商业资产代码；只读取 COZY 已写入的全局 shader 变量（CZY_*），
// 映射到我方 SiliconToon/Sky/Water 读的全局。这样不依赖 COZY 的 C# API 版本，跨版本最稳。
using UnityEngine;

namespace SiliconEarth.Weather
{
    [DisallowMultipleComponent]
    public sealed class CozySiliconBridge : MonoBehaviour
    {
        [Header("开关")]
        [Tooltip("默认关：桥接只观察/上报，不主动抢写我方全局；手动开启后才随时写回 COZY 映射")]
        public bool autoUpdate = false;
        [Tooltip("找不到 COZY 全局时是否回退到系统时间；关掉则保持上一帧值")]
        public bool fallbackToSystemTime = true;

        [Header("默认色卡（COZY 不可用时回退）")]
        public Gradient zenith = new Gradient();
        public Gradient horizon = new Gradient();
        public Gradient sunlight = new Gradient();
        [Min(0f)] public float sunlightIntensity = 1.2f;

        // 我方输出
        private static readonly int SID_SunDir = Shader.PropertyToID("_SW_SunDir");
        private static readonly int SID_LightColor = Shader.PropertyToID("_SW_LightColor");
        private static readonly int SID_AmbientMin = Shader.PropertyToID("_SW_AmbientMin");
        private static readonly int SID_FogDensity = Shader.PropertyToID("_SW_FogDensity");
        private static readonly int SID_FogColor = Shader.PropertyToID("_SW_FogColor");
        private static readonly int SID_SkyTop = Shader.PropertyToID("_SiSkyTop");
        private static readonly int SID_SkyHorizon = Shader.PropertyToID("_SiSkyHorizon");
        private static readonly int SID_GroundColor = Shader.PropertyToID("_SiGroundColor");
        private static readonly int SID_SunDirection = Shader.PropertyToID("_SiSunDirection");
        private static readonly int SID_SunColor = Shader.PropertyToID("_SiSunColor");
        private static readonly int SID_SunSize = Shader.PropertyToID("_SiSunSize");
        private static readonly int SID_StarStrength = Shader.PropertyToID("_SiStarStrength");
        private static readonly int SID_Exposure = Shader.PropertyToID("_SiExposure");
        private static readonly int SID_WRain = Shader.PropertyToID("_SW_WeatherRain");
        private static readonly int SID_WWind = Shader.PropertyToID("_SW_WeatherWind");
        private static readonly int SID_WStorm = Shader.PropertyToID("_SW_WeatherStorm");
        private static readonly int SID_CloudCover = Shader.PropertyToID("_SiCloudCover");
        // MUST match the names the cel shaders actually read (_SiClimateVisualBridge writes these
        // too). The old _SW_Wetness/_SW_Snow pair had zero shader consumers, so snow/wet ground
        // never appeared in game even though tests were green.
        private static readonly int SID_Wetness = Shader.PropertyToID("_SW_Wetness2");
        private static readonly int SID_Snow = Shader.PropertyToID("_SW_SnowCover");

        // COZY 只读输入（字符串常量来自 COZY 自己的 CozyShaderIDs.cs，非我方复制代码）
        private static readonly int CID_SunDir = Shader.PropertyToID("CZY_SunDirection");
        private static readonly int CID_SunColor = Shader.PropertyToID("CZY_SunColor");
        private static readonly int CID_Fog = Shader.PropertyToID("CZY_FogIntensity");
        private static readonly int CID_Zenith = Shader.PropertyToID("CZY_ZenithColor");
        private static readonly int CID_Horizon = Shader.PropertyToID("CZY_HorizonColor");
        private static readonly int CID_Cloud = Shader.PropertyToID("CZY_CumulusCoverageMultiplier");
        private static readonly int CID_Nimbus = Shader.PropertyToID("CZY_NimbusMultiplier");
        private static readonly int CID_SunSize = Shader.PropertyToID("CZY_SunSize");
        private static readonly int CID_WindTime = Shader.PropertyToID("CZY_WindTime");

        private void Awake() { InitGradients(); }
        private void OnEnable() { if (autoUpdate) Apply(); }
        private void Update() { if (autoUpdate) Apply(); }

        /// <summary>由闭环测试/剧情手动触发；返回是否真的读到了 COZY 全局。</summary>
        public bool Apply()
        {
            Vector4 sun4 = Shader.GetGlobalVector(CID_SunDir);
            Vector4 sunCol4 = Shader.GetGlobalVector(CID_SunColor);
            Vector3 lightRGB = new Vector3(sunCol4.x, sunCol4.y, sunCol4.z);
            bool hasCozy = Mathf.Abs(sun4.w) > 0.001f || sun4.x != 0f || sun4.y != 0f || sun4.z != 0f || lightRGB.magnitude > 0.001f;

            if (!hasCozy)
            {
                if (!fallbackToSystemTime) return false;
                ApplyFallback();
                return false;
            }

            Vector3 sun = new Vector3(sun4.x, sun4.y, sun4.z).normalized;
            if (sun.sqrMagnitude < 0.5f) sun = new Vector3(0.3f, 0.8f, 0.2f).normalized;

            Color sunCol = new Color(lightRGB.x, lightRGB.y, lightRGB.z, 1f);
            if (sunCol.maxColorComponent < 0.001f) sunCol = sunlight.Evaluate(0.5f);
            float day = Mathf.Clamp01(sun.y * 0.5f + 0.5f);
            float intensity = sunlightIntensity * Mathf.Lerp(0.12f, 1f, day);
            float ambient = Mathf.Lerp(0.22f, 0.06f, day);

            Color zen = Shader.GetGlobalVector(CID_Zenith);
            Color hor = Shader.GetGlobalVector(CID_Horizon);
            if (zen.maxColorComponent < 0.001f) zen = zenith.Evaluate(Mathf.Lerp(0f, 0.5f, day));
            if (hor.maxColorComponent < 0.001f) hor = horizon.Evaluate(Mathf.Lerp(0f, 0.5f, day));

            // COZY 内部按 0.003*fogDensity 写入场景雾；桥接按同一量级换算成我方 0..1 契约。
            float fog = Mathf.Clamp01(0.003f * Shader.GetGlobalFloat(CID_Fog));
            float cloud = Mathf.Clamp01(Mathf.Max(Shader.GetGlobalFloat(CID_Cloud), Shader.GetGlobalFloat(CID_Nimbus)));
            float rain = Mathf.Clamp01(cloud - 0.55f) * 2f;
            float storm = Mathf.Clamp01(cloud - 0.8f) * 5f;
            float wet = Mathf.Clamp01(rain * 0.8f + storm * 0.2f);
            float snow = Mathf.Clamp01((1f - day) * Mathf.Max(0f, cloud - 0.7f) * 3f);

            WriteGlobals(sun, sunCol, intensity, day, ambient, zen, hor, fog, cloud, rain, storm, wet, snow);
            return true;
        }

        private void ApplyFallback()
        {
            float hour = Mathf.Repeat((float)System.DateTime.Now.TimeOfDay.TotalHours, 24f);
            float t = hour / 24f;
            float elev = Mathf.Sin((hour - 6f) / 12f * Mathf.PI);
            float day = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(elev * 2.5f + 0.18f));
            float azi = (hour - 12f) / 12f * Mathf.PI;
            float r = Mathf.Cos(elev * Mathf.PI * 0.5f);
            Vector3 sun = new Vector3(Mathf.Sin(azi) * r, elev, Mathf.Cos(azi) * r).normalized;
            Color sunCol = sunlight.Evaluate(t);
            float intensity = sunlightIntensity * Mathf.Lerp(0.12f, 1f, day);
            WriteGlobals(sun, sunCol, intensity, day, Mathf.Lerp(0.22f, 0.06f, day),
                zenith.Evaluate(t), horizon.Evaluate(t), 0f, 0f, 0f, 0f, 0f, 0f);
        }

        private void WriteGlobals(Vector3 sun, Color sunCol, float intensity, float day, float ambient,
            Color zen, Color hor, float fog, float cloud, float rain, float storm, float wet, float snow)
        {
            Shader.SetGlobalVector(SID_SunDir, new Vector4(sun.x, sun.y, sun.z, 1f));
            Shader.SetGlobalColor(SID_LightColor, new Color(sunCol.r * intensity, sunCol.g * intensity, sunCol.b * intensity, 1f));
            Shader.SetGlobalFloat(SID_AmbientMin, ambient);
            Shader.SetGlobalFloat(SID_FogDensity, fog);
            Shader.SetGlobalColor(SID_FogColor, Color.Lerp(hor, Color.gray, 0.35f));
            Shader.SetGlobalColor(SID_SkyTop, zen);
            Shader.SetGlobalColor(SID_SkyHorizon, hor);
            Shader.SetGlobalColor(SID_GroundColor, Color.Lerp(new Color(0.10f, 0.13f, 0.18f), new Color(0.28f, 0.27f, 0.25f), day));
            Shader.SetGlobalVector(SID_SunDirection, new Vector4(sun.x, sun.y, sun.z, 0f));
            Shader.SetGlobalColor(SID_SunColor, sunCol);
            float sunSize = Shader.GetGlobalFloat(CID_SunSize);
            Shader.SetGlobalFloat(SID_SunSize, sunSize > 0.001f ? sunSize * 0.03f : 0.03f);
            Shader.SetGlobalFloat(SID_StarStrength, Mathf.Clamp01(1f - day * 1.6f) * 0.9f);
            Shader.SetGlobalFloat(SID_Exposure, 1f);
            Shader.SetGlobalFloat(SID_WRain, rain);
            Shader.SetGlobalFloat(SID_WWind, Mathf.Clamp01(cloud * 0.6f + storm * 0.4f));
            Shader.SetGlobalFloat(SID_WStorm, storm);
            Shader.SetGlobalFloat(SID_CloudCover, cloud);
            Shader.SetGlobalFloat(SID_Wetness, wet);
            Shader.SetGlobalFloat(SID_Snow, snow);
        }

        private void InitGradients()
        {
            if (zenith.colorKeys.Length < 2)
                zenith.SetKeys(new[] {
                    new GradientColorKey(new Color(0.06f,0.09f,0.20f),0f),
                    new GradientColorKey(new Color(0.22f,0.45f,0.72f),0.5f),
                    new GradientColorKey(new Color(0.06f,0.09f,0.20f),1f)
                }, new[] { new GradientAlphaKey(1f,0f), new GradientAlphaKey(1f,1f) });
            if (horizon.colorKeys.Length < 2)
                horizon.SetKeys(new[] {
                    new GradientColorKey(new Color(0.10f,0.14f,0.24f),0f),
                    new GradientColorKey(new Color(0.85f,0.55f,0.38f),0.25f),
                    new GradientColorKey(new Color(0.63f,0.72f,0.78f),0.5f),
                    new GradientColorKey(new Color(0.90f,0.52f,0.32f),0.75f),
                    new GradientColorKey(new Color(0.10f,0.14f,0.24f),1f)
                }, new[] { new GradientAlphaKey(1f,0f), new GradientAlphaKey(1f,1f) });
            if (sunlight.colorKeys.Length < 2)
                sunlight.SetKeys(new[] {
                    new GradientColorKey(new Color(0.45f,0.55f,0.85f),0f),
                    new GradientColorKey(new Color(1f,0.76f,0.52f),0.25f),
                    new GradientColorKey(new Color(1f,0.97f,0.90f),0.5f),
                    new GradientColorKey(new Color(1f,0.72f,0.45f),0.75f),
                    new GradientColorKey(new Color(0.45f,0.55f,0.85f),1f)
                }, new[] { new GradientAlphaKey(1f,0f), new GradientAlphaKey(1f,1f) });
        }
    }
}
