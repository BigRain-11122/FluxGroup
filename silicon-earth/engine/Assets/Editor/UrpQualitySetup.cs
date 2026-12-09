// UrpQualitySetup — 把 URP 管线升到高质量档并保证首街场景有全局 Volume（幂等）。
// 可由 batchmode -executeMethod UrpQualitySetup.Apply 调用；字段从 UniversalRenderPipelineAsset 序列化名读取。
#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public static class UrpQualitySetup
{
    public const string PipelinePath = "Assets/Settings/VoxelForgeURP.asset";
    public const string RendererPath = "Assets/Settings/VoxelForgeRenderer.asset";
    public const string ScenePath = "Assets/Scenes/FirstStreet.unity";
    public const string VolumePrefab = "Assets/VoxelForge/Art/DesktopThemeVolume.prefab";

    public static void Apply()
    {
        var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(PipelinePath);
        if (pipeline == null)
        {
            Debug.LogError("[URP-QUALITY] FAIL pipeline missing: " + PipelinePath);
            return;
        }

        var so = new SerializedObject(pipeline);
        // 抗锯齿与 HDR：4x MSAA + FP16 HDR 缓冲
        SetInt(so, "m_MSAA", 4);
        SetInt(so, "m_MSAAHighQuality", 4);
        SetBool(so, "m_SupportsHDR", true);
        SetInt(so, "m_HDRColorBufferPrecision", 1);
        // 后处理/软阴影所需纹理
        SetBool(so, "m_RequireDepthTexture", true);
        SetBool(so, "m_RequireOpaqueTexture", true);
        // 阴影：软阴影 + 4 级级联 + 附加光阴影
        SetBool(so, "m_SoftShadowsSupported", true);
        SetBool(so, "m_AdditionalLightShadowsSupported", true);
        SetInt(so, "m_ShadowCascadeCount", 4);
        SetInt(so, "m_MainLightShadowmapResolution", 2048);
        SetInt(so, "m_AdditionalLightsShadowmapResolution", 2048);
        SetInt(so, "m_AdditionalLightsPerObjectLimit", 8);
        SetInt(so, "m_ShadowDistance", 100);
        // 色彩：64 级 LUT（高质量调色）+ 反射探针混合/盒投影
        SetInt(so, "m_ColorGradingLutSize", 64);
        SetBool(so, "m_ReflectionProbeBlending", true);
        SetBool(so, "m_ReflectionProbeBoxProjection", true);
        // CEO 令：不做 LOD（俯视角固定距离），关掉 URP 的 LOD 交叉淡入
        SetBool(so, "m_EnableLODCrossFade", false);
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(pipeline);

        GraphicsSettings.defaultRenderPipeline = pipeline;
        QualitySettings.renderPipeline = pipeline;

        // 后处理链前提：渲染器必须挂官方 PostProcessData
        var renderer = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(RendererPath);
        bool postOk = renderer != null && renderer.postProcessData != null;
        if (!postOk && renderer != null)
        {
            var post = AssetDatabase.LoadAssetAtPath<PostProcessData>(
                "Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset");
            if (post != null)
            {
                renderer.postProcessData = post;
                postOk = true;
                EditorUtility.SetDirty(renderer);
            }
        }

        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh();

        // 首街场景幂等挂一个全局 Volume（后处理真生效）。失败不影响管线配置。
        bool volumeReady = false;
        try
        {
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            foreach (var v in Object.FindObjectsOfType<Volume>())
                if (v.isGlobal) { volumeReady = true; break; }
            if (!volumeReady)
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(VolumePrefab);
                if (prefab != null)
                {
                    var inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
                    inst.name = "Global Volume (High Quality)";
                    EditorSceneManager.MarkSceneDirty(scene);
                    EditorSceneManager.SaveScene(scene);
                    volumeReady = true;
                }
            }
        }
        catch (System.Exception ex)
        {
            Debug.LogWarning("[URP-QUALITY] scene volume skipped: " + ex.Message);
        }

        var verify = new SerializedObject(pipeline);
        Debug.Log("[URP-QUALITY] msaa=" + GetInt(verify, "m_MSAA")
            + " cascade=" + GetInt(verify, "m_ShadowCascadeCount")
            + " soft=" + GetBool(verify, "m_SoftShadowsSupported")
            + " lut=" + GetInt(verify, "m_ColorGradingLutSize")
            + " hdr=" + GetBool(verify, "m_SupportsHDR")
            + " depth=" + GetBool(verify, "m_RequireDepthTexture")
            + " opaque=" + GetBool(verify, "m_RequireOpaqueTexture")
            + " lodCrossfade=" + GetBool(verify, "m_EnableLODCrossFade")
            + " defaultRP=" + (GraphicsSettings.defaultRenderPipeline != null)
            + " qualityRP=" + (QualitySettings.renderPipeline != null)
            + " postData=" + postOk
            + " globalVolume=" + volumeReady);
    }

    static void SetInt(SerializedObject so, string name, int value)
    {
        var p = so.FindProperty(name);
        if (p != null) p.intValue = value;
        else Debug.LogWarning("[URP-QUALITY] field missing: " + name);
    }

    static void SetBool(SerializedObject so, string name, bool value)
    {
        var p = so.FindProperty(name);
        if (p != null) p.boolValue = value;
        else Debug.LogWarning("[URP-QUALITY] field missing: " + name);
    }

    static int GetInt(SerializedObject so, string name)
    {
        var p = so.FindProperty(name);
        return p != null ? p.intValue : -1;
    }

    static bool GetBool(SerializedObject so, string name)
    {
        var p = so.FindProperty(name);
        return p != null && p.boolValue;
    }
}
#endif
