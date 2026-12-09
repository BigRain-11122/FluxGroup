#if UNITY_EDITOR
// 硅基世界原创编辑器工具，2026-12-08。为 SiliconToon 描边 pass 注册 URP Render Objects Feature。
// LightMode="SiToonOutline" 的 pass 不会被默认 URP 渲染，必须经 Render Objects Feature 的 PassNames 显式点名。
// 全程走 Unity API（运行时解析活跃 renderer），不手改 YAML——工程 meta 为 60 位加密 GUID，文本匹配必失效。
// 用法：-batchmode -executeMethod SiToonOutlineFeatureSetup.Run -logFile <log>
using System;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.Experimental.Rendering.Universal;

public static class SiToonOutlineFeatureSetup
{
    const string TAG = "SI-OUTLINE-FEATURE";
    const string PASS = "SiToonOutline";
    const string FEATURE_NAME = "SiToonOutline";

    public static void Run()
    {
        int exit = 1;
        try { exit = DoRun() ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[" + TAG + "] EXCEPTION " + e); }
        finally { EditorApplication.Exit(exit); }
    }

    static bool DoRun()
    {
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        var rp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
        if (rp == null)
        {
            Debug.LogError("[" + TAG + "] active render pipeline is not URP; abort.");
            return false;
        }

        var pipelineSO = new SerializedObject(rp);
        var dataList = pipelineSO.FindProperty("m_RendererDataList");
        if (dataList == null || dataList.arraySize == 0)
        {
            Debug.LogError("[" + TAG + "] URP has no renderer data list; abort.");
            return false;
        }

        int touched = 0, created = 0, already = 0;
        for (int i = 0; i < dataList.arraySize; i++)
        {
            var rd = dataList.GetArrayElementAtIndex(i).objectReferenceValue as ScriptableRendererData;
            if (rd == null) continue;
            string rdName = rd.name;
            var so = new SerializedObject(rd);
            var features = so.FindProperty("m_RendererFeatures");
            var map = so.FindProperty("m_RendererFeatureMap");
            if (features == null || map == null)
            {
                Debug.LogWarning("[" + TAG + "] " + rdName + " missing feature/map props; skip.");
                continue;
            }

            bool present = false;
            for (int f = 0; f < features.arraySize; f++)
            {
                var ro = features.GetArrayElementAtIndex(f).objectReferenceValue as RenderObjects;
                if (ro == null) continue;
                var names = ro.settings.filterSettings.PassNames;
                if (names != null && names.Contains(PASS)) { present = true; break; }
            }
            if (present)
            {
                already++;
                Debug.Log("[" + TAG + "] " + rdName + " already has " + PASS + "; no-op.");
                continue;
            }

            var feature = ScriptableObject.CreateInstance<RenderObjects>();
            feature.name = FEATURE_NAME;
            var s = feature.settings;
            s.passTag = FEATURE_NAME;
            s.Event = RenderPassEvent.AfterRenderingOpaques;
            s.filterSettings.RenderQueueType = RenderQueueType.Opaque;
            s.filterSettings.LayerMask = ~0;                       // 所有层都参与描边
            s.filterSettings.PassNames = new[] { PASS };           // 只画 SiToonOutline pass
            s.overrideMode = RenderObjects.RenderObjectsSettings.OverrideMaterialMode.None; // 用材质自身的 _SiOutlineColor
            s.overrideMaterial = null;
            s.overrideDepthState = false;                          // 沿用 pass 内 ZWrite On / Cull Front

            // 复刻 URP ScriptableRendererDataEditor.AddComponent：存为子资产 + 维护 GUID map。
            if (EditorUtility.IsPersistent(rd))
                AssetDatabase.AddObjectToAsset(feature, rd);
            string guid; long localId;
            AssetDatabase.TryGetGUIDAndLocalFileIdentifier(feature, out guid, out localId);

            features.arraySize++;
            features.GetArrayElementAtIndex(features.arraySize - 1).objectReferenceValue = feature;
            map.arraySize++;
            map.GetArrayElementAtIndex(map.arraySize - 1).longValue = localId;
            so.ApplyModifiedProperties();
            EditorUtility.SetDirty(rd);
            AssetDatabase.SaveAssets();
            created++; touched++;
            Debug.Log("[" + TAG + "] " + rdName + " added " + FEATURE_NAME +
                      " localId=" + localId + " pass=" + PASS);
        }

        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        // 回读验证：逐 renderer 确认 feature 落盘且 PassNames 正确。
        int verified = 0;
        for (int i = 0; i < dataList.arraySize; i++)
        {
            var rd = dataList.GetArrayElementAtIndex(i).objectReferenceValue as ScriptableRendererData;
            if (rd == null) continue;
            var so = new SerializedObject(rd);
            var features = so.FindProperty("m_RendererFeatures");
            for (int f = 0; f < features.arraySize; f++)
            {
                var ro = features.GetArrayElementAtIndex(f).objectReferenceValue as RenderObjects;
                if (ro == null) continue;
                if (ro.settings.filterSettings.PassNames != null &&
                    ro.settings.filterSettings.PassNames.Contains(PASS))
                {
                    verified++;
                    Debug.Log("[" + TAG + "] VERIFY " + rd.name + " feature=" + ro.name +
                              " pass=" + string.Join(",", ro.settings.filterSettings.PassNames) +
                              " event=" + ro.settings.Event +
                              " overrideMode=" + ro.settings.overrideMode);
                }
            }
        }

        // 顺带真实 shader 诊断，确认注册 feature 未引入编译回归。
        string[] targets = {
            "SiliconToon/Ground", "SiliconToon/Building", "SiliconToon/Character",
            "SiliconToon/Simple", "SiliconToon/Sky", "SiliconToon/Particle"
        };
        int errs = 0;
        foreach (var n in targets)
        {
            var s = Shader.Find(n);
            if (s == null) { Debug.LogError("[SI-DIAG] MISSING " + n); errs++; continue; }
            bool hasErr = ShaderUtil.ShaderHasError(s);
            var msgs = ShaderUtil.GetShaderMessages(s);
            Debug.Log("[SI-DIAG] " + n + " hasError=" + hasErr + " msgCount=" + (msgs == null ? 0 : msgs.Length));
            if (hasErr) errs++;
        }

        bool ok = verified > 0 && errs == 0;
        Debug.Log("[" + TAG + "] SUMMARY renderers=" + dataList.arraySize +
                  " created=" + created + " already=" + already +
                  " verified=" + verified + " shaderErrors=" + errs +
                  " VERDICT=" + (ok ? "PASS" : "FAIL"));
        return ok;
    }
}
#endif
