// 硅基世界 PC 画质预设构建器（2026-12-08）。
// 作用：复制 URP asset 为 4 档变体，并绑定到 QualitySettings。
// 用法：菜单 subsidiaries/cph4/tools/PC Quality/Build Presets；幂等，可重复执行。
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SiliconEarth.Quality.EditorTools
{
    public static class PCQualityPresetBuilder
    {
        private const string SourceAsset = "Assets/Settings/VoxelForgeURP.asset";
        private const string OutputFolder = "Assets/Settings/PCQuality";

        private struct Preset
        {
            public string assetName;
            public int msaa;
            public float renderScale;
            public float shadowDistance;
            public int mainShadowRes;
            public int additionalLights;
            public int cascades;
            public bool softShadows;
            public float lodBias;
            public int particleBudget;
            public bool reflections;
            public bool softParticles;
            public SkinWeights skinWeights;
        }

        private static readonly Preset Low = new Preset
        {
            assetName = "PC_Low", msaa = 1, renderScale = 0.8f, shadowDistance = 45f,
            mainShadowRes = 1024, additionalLights = 4, cascades = 2, softShadows = false,
            lodBias = 0.7f, particleBudget = 256, reflections = false, softParticles = false,
            skinWeights = SkinWeights.TwoBones
        };

        private static readonly Preset Medium = new Preset
        {
            assetName = "PC_Medium", msaa = 2, renderScale = 1f, shadowDistance = 80f,
            mainShadowRes = 2048, additionalLights = 6, cascades = 3, softShadows = true,
            lodBias = 1f, particleBudget = 512, reflections = true, softParticles = true,
            skinWeights = SkinWeights.FourBones
        };

        private static readonly Preset High = new Preset
        {
            assetName = "PC_High", msaa = 2, renderScale = 1f, shadowDistance = 120f,
            mainShadowRes = 2048, additionalLights = 8, cascades = 4, softShadows = true,
            lodBias = 1f, particleBudget = 1024, reflections = true, softParticles = true,
            skinWeights = SkinWeights.FourBones
        };

        private static readonly Preset Ultra = new Preset
        {
            assetName = "PC_Ultra", msaa = 1, renderScale = 1f, shadowDistance = 150f,
            mainShadowRes = 2048, additionalLights = 8, cascades = 4, softShadows = true,
            lodBias = 2f, particleBudget = 2048, reflections = true, softParticles = true,
            skinWeights = SkinWeights.Unlimited
        };

        [MenuItem("subsidiaries/cph4/tools/PC Quality/Build Presets")]
        public static void Build()
        {
            if (!AssetDatabase.IsValidFolder(OutputFolder))
                AssetDatabase.CreateFolder("Assets/Settings", "PCQuality");

            CreateVariant(Low);
            CreateVariant(Medium);
            CreateVariant(High);
            CreateVariant(Ultra);
            AssetDatabase.Refresh();

            BindQuality("Very Low", Low);
            BindQuality("Low", Low);
            BindQuality("Medium", Medium);
            BindQuality("High", High);
            BindQuality("Very High", Ultra);
            BindQuality("Ultra", Ultra);

            AssetDatabase.SaveAssets();
            Debug.Log("[PCQuality] Build complete: PC_Low / PC_Medium / PC_High / PC_Ultra bound to QualitySettings.");
        }

        private static void CreateVariant(Preset preset)
        {
            string dst = OutputFolder + "/" + preset.assetName + ".asset";
            if (AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(dst) != null)
                AssetDatabase.DeleteAsset(dst);
            if (!AssetDatabase.CopyAsset(SourceAsset, dst))
            {
                Debug.LogError("[PCQuality] Copy failed: " + dst);
                return;
            }
            AssetDatabase.ImportAsset(dst, ImportAssetOptions.ForceSynchronousImport);
            var asset = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(dst);
            Apply(asset, preset);
        }

        private static void Apply(UniversalRenderPipelineAsset asset, Preset preset)
        {
            var so = new SerializedObject(asset);
            SetInt(so, "m_MSAA", preset.msaa);
            SetFloat(so, "m_RenderScale", preset.renderScale);
            SetFloat(so, "m_ShadowDistance", preset.shadowDistance);
            SetInt(so, "m_MainLightShadowmapResolution", preset.mainShadowRes);
            SetInt(so, "m_AdditionalLightsPerObjectLimit", preset.additionalLights);
            SetInt(so, "m_ShadowCascadeCount", preset.cascades);
            SetBool(so, "m_SoftShadowsSupported", preset.softShadows);
            SetBool(so, "m_SupportsHDR", true);
            SetInt(so, "m_ColorGradingMode", 1);
            so.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(asset);
        }

        private static void BindQuality(string qualityName, Preset preset)
        {
            string[] names = QualitySettings.names;
            int index = System.Array.IndexOf(names, qualityName);
            if (index < 0) return;
            var asset = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(OutputFolder + "/" + preset.assetName + ".asset");
            if (asset == null) return;

            QualitySettings.SetQualityLevel(index, false);
            QualitySettings.renderPipeline = asset;
            QualitySettings.lodBias = preset.lodBias;
            QualitySettings.particleRaycastBudget = preset.particleBudget;
            QualitySettings.softParticles = preset.softParticles;
            QualitySettings.realtimeReflectionProbes = preset.reflections;
            QualitySettings.skinWeights = preset.skinWeights;
            QualitySettings.vSyncCount = 1;
            QualitySettings.antiAliasing = 0;
            QualitySettings.anisotropicFiltering = preset.msaa == 1 ? AnisotropicFiltering.Disable : AnisotropicFiltering.ForceEnable;
            QualitySettings.shadowDistance = preset.shadowDistance;
        }

        private static void SetInt(SerializedObject so, string name, int value)
        {
            var p = so.FindProperty(name);
            if (p != null) p.intValue = value;
        }

        private static void SetFloat(SerializedObject so, string name, float value)
        {
            var p = so.FindProperty(name);
            if (p != null) p.floatValue = value;
        }

        private static void SetBool(SerializedObject so, string name, bool value)
        {
            var p = so.FindProperty(name);
            if (p != null) p.boolValue = value;
        }
    }
}
