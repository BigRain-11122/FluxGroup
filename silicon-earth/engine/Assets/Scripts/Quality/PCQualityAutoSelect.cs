// 硅基世界 PC 画质自动选档（2026-12-08）。
// 默认原生分辨率 + High；Ultra 为 4K 像素量准备。按 GPU 型号优先、显存兜底。
// 玩家可用 PlayerPrefs["pc_quality_override"] 覆盖（0=Low,1=Medium,2=High,3=Ultra）。
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SiliconEarth.Quality
{
    public static class PCQualityAutoSelect
    {
        public const string OverrideKey = "pc_quality_override";

        private struct Tier
        {
            public string qualityName;
            public int msaa;
            public float renderScale;
            public float shadowDistance;
            public int cascades;
            public float lodBias;
            public int particleBudget;
            public bool reflections;
            public bool softParticles;
            public SkinWeights skinWeights;
            public AnisotropicFiltering aniso;
        }

        private static readonly Tier[] Tiers =
        {
            new Tier { qualityName = "Low", msaa = 1, renderScale = 0.8f, shadowDistance = 45f, cascades = 2, lodBias = 0.7f, particleBudget = 256, reflections = false, softParticles = false, skinWeights = SkinWeights.TwoBones, aniso = AnisotropicFiltering.Disable },
            new Tier { qualityName = "Medium", msaa = 2, renderScale = 1f, shadowDistance = 80f, cascades = 3, lodBias = 1f, particleBudget = 512, reflections = true, softParticles = true, skinWeights = SkinWeights.FourBones, aniso = AnisotropicFiltering.ForceEnable },
            new Tier { qualityName = "High", msaa = 2, renderScale = 1f, shadowDistance = 120f, cascades = 4, lodBias = 1f, particleBudget = 1024, reflections = true, softParticles = true, skinWeights = SkinWeights.FourBones, aniso = AnisotropicFiltering.ForceEnable },
            new Tier { qualityName = "Ultra", msaa = 1, renderScale = 1f, shadowDistance = 150f, cascades = 4, lodBias = 2f, particleBudget = 2048, reflections = true, softParticles = true, skinWeights = SkinWeights.Unlimited, aniso = AnisotropicFiltering.ForceEnable }
        };

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        private static void Apply()
        {
            int tier = PlayerPrefs.GetInt(OverrideKey, -1);
            if (tier < 0) tier = DetectTier();
            ApplyTier(tier);
        }

        public static int RecommendedTier() => DetectTier();

        public static void ApplyTier(int tierIndex)
        {
            tierIndex = Mathf.Clamp(tierIndex, 0, Tiers.Length - 1);
            Tier tier = Tiers[tierIndex];

            int quality = System.Array.IndexOf(QualitySettings.names, tier.qualityName);
            if (quality < 0) quality = Mathf.Clamp(tierIndex + 1, 0, QualitySettings.names.Length - 1);
            QualitySettings.SetQualityLevel(quality, true);
            QualitySettings.vSyncCount = 1;
            QualitySettings.antiAliasing = 0;
            QualitySettings.lodBias = tier.lodBias;
            QualitySettings.particleRaycastBudget = tier.particleBudget;
            QualitySettings.softParticles = tier.softParticles;
            QualitySettings.realtimeReflectionProbes = tier.reflections;
            QualitySettings.skinWeights = tier.skinWeights;
            QualitySettings.anisotropicFiltering = tier.aniso;
            QualitySettings.shadowDistance = tier.shadowDistance;

            var urp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            if (urp == null) urp = QualitySettings.renderPipeline as UniversalRenderPipelineAsset;
            if (urp != null)
            {
                urp.msaaSampleCount = tier.msaa;
                urp.renderScale = tier.renderScale;
                urp.shadowDistance = tier.shadowDistance;
                urp.shadowCascadeCount = tier.cascades;
                // URP 14.2-t1：mainLightShadowmapResolution / additionalLightsPerObjectLimit /
                // supportsSoftShadows 是资产级只读（或不存在）属性，运行时不可改——须在 URP Asset
                // 资产上预设（编辑器），或按档分别维护低/高 URP Asset；此处不做运行时赋值。
                urp.supportsHDR = true;
                urp.colorGradingMode = ColorGradingMode.HighDynamicRange;
            }

            Debug.Log("[PCQuality] GPU=" + SystemInfo.graphicsDeviceName +
                      " VRAM=" + SystemInfo.graphicsMemorySize + "MB" +
                      " Screen=" + Screen.width + "x" + Screen.height +
                      " Tier=" + tier.qualityName);
        }

        // Steam 2026-11 最常见：1080p + RTX 3060/4060 + 16GB。型号优先，显存兜底。
        private static int DetectTier()
        {
            int vram = SystemInfo.graphicsMemorySize;
            string gpu = (SystemInfo.graphicsDeviceName ?? string.Empty).ToLowerInvariant();
            string model = (SystemInfo.deviceModel ?? string.Empty).ToLowerInvariant();
            if (gpu.Contains("vangogh") || model.Contains("steam deck")) return 1;

            int tier;
            if (HasAny(gpu, UltraGpus)) tier = 3;
            else if (HasAny(gpu, HighGpus)) tier = 2;
            else if (HasAny(gpu, MediumGpus)) tier = 1;
            else if (HasAny(gpu, LowGpus)) tier = 0;
            else if (vram < 4096) tier = 0;
            else if (vram < 6144) tier = 1;
            else if (vram < 10240) tier = 2;
            else tier = 3;

            if (Screen.currentResolution.width >= 3840 && tier > 0 && !HasAny(gpu, UltraGpus)) tier--;
            return tier;
        }

        private static bool HasAny(string text, string[] keys)
        {
            for (int i = 0; i < keys.Length; i++)
                if (text.Contains(keys[i])) return true;
            return false;
        }

        private static readonly string[] UltraGpus = { "rtx 4090", "rtx 4080", "rtx 5090", "rtx 5080", "rtx 5070 ti", "rtx 5070", "rtx 4070 ti", "rtx 4070 super", "rx 7900", "rx 9070" };
        private static readonly string[] HighGpus = { "rtx 4070", "rtx 4060 ti", "rtx 4060", "rtx 3060 ti", "rtx 3070", "rtx 3060", "rx 6700", "rx 6750", "rx 7600", "rx 7700", "rx 7800" };
        private static readonly string[] MediumGpus = { "rtx 3050", "rtx 2060", "gtx 1660", "rx 6600", "rx 6500", "rx 6650", "arc a750", "arc a580" };
        private static readonly string[] LowGpus = { "gtx 1650", "gtx 1050", "gtx 1060", "gtx 1030", "rx 6400", "iris", "uhd", "vega 8", "vega 11", "radeon graphics" };
    }
}
