// Silicon Earth original quality-asset splitter (2026-12-09).
// Problem: all six QualitySettings levels pointed at ONE URP asset, and PCQualityAutoSelect
// mutated that shared asset at runtime. Result: "quality levels" only differed by a line of C#
// (any other path that set quality level got no change), and editor Play dirtied the project
// asset. This tool creates one URP asset per tier and binds each quality level to its own.
// Usage: -executeMethod SiliconEarth.EditorTools.PCQualityAssetSplitter.Run
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SiliconEarth.EditorTools
{
    public static class PCQualityAssetSplitter
    {
        private const string TEMPLATE = "Assets/Settings/VoxelForgeURP.asset";
        private const string OUT_DIR = "Assets/Settings/URP";
        private const string REPORT = "subsidiaries/cph4/tools/closure-reports/pc-quality-assets.json";

        // tier name -> (msaa, renderScale, shadowDistance, cascades)
        private struct TierCfg { public string name; public int msaa; public float scale, shadow; public int cascades;
            public TierCfg(string n, int m, float s, float sh, int c){name=n;msaa=m;scale=s;shadow=sh;cascades=c;} }
        private static readonly TierCfg[] TIERS = {
            new TierCfg("PC_Low",    1, 0.8f,  45f, 2),
            new TierCfg("PC_Medium", 2, 1.0f,  80f, 3),
            new TierCfg("PC_High",   2, 1.0f, 120f, 4),
            new TierCfg("PC_Ultra",  4, 1.0f, 150f, 4),
        };

        public static void Run()
        {
            int exit = 1;
            try { exit = DoRun() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("[PCSPLIT] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        [MenuItem("subsidiaries/cph4/tools/Closure/Split PC Quality Assets")]
        public static void RunFromMenu() { Run(); }

        private static bool DoRun()
        {
            string root = Directory.GetCurrentDirectory();
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            if (!AssetDatabase.IsValidFolder(OUT_DIR))
            {
                if (!AssetDatabase.IsValidFolder("Assets/Settings")) AssetDatabase.CreateFolder("Assets", "Settings");
                AssetDatabase.CreateFolder("Assets/Settings", "URP");
            }

            var created = new Dictionary<string, UniversalRenderPipelineAsset>();
            int made = 0;
            foreach (var t in TIERS)
            {
                string path = OUT_DIR + "/" + t.name + ".asset";
                var asset = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(path);
                if (asset == null)
                {
                    bool copied = AssetDatabase.CopyAsset(TEMPLATE, path);
                    if (!copied) { Debug.LogError("[PCSPLIT] copy failed " + path); return false; }
                    AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
                    asset = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(path);
                    made++;
                }
                if (asset == null) { Debug.LogError("[PCSPLIT] load failed " + path); return false; }

                var so = new SerializedObject(asset);
                SetInt(so, "m_MSAA", t.msaa);
                SetFloat(so, "m_RenderScale", t.scale);
                SetFloat(so, "m_ShadowDistance", t.shadow);
                SetInt(so, "m_ShadowCascadeCount", t.cascades);
                so.ApplyModifiedProperties();
                EditorUtility.SetDirty(asset);
                created[t.name] = asset;
                Debug.Log("[PCSPLIT] " + t.name + " msaa=" + t.msaa + " scale=" + t.scale +
                          " shadow=" + t.shadow + " cascades=" + t.cascades);
            }
            AssetDatabase.SaveAssets();

            // Bind each quality level to its own URP asset.
            var qsAssets = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/QualitySettings.asset");
            if (qsAssets == null || qsAssets.Length == 0) { Debug.LogError("[PCSPLIT] no QualitySettings"); return false; }
            var qso = new SerializedObject(qsAssets[0]);
            var arr = qso.FindProperty("m_QualitySettings");
            if (arr == null) { Debug.LogError("[PCSPLIT] m_QualitySettings missing"); return false; }

            int bound = 0;
            var names = new List<string>();
            for (int i = 0; i < arr.arraySize; i++)
            {
                var el = arr.GetArrayElementAtIndex(i);
                var nameProp = el.FindPropertyRelative("name");
                string qn = nameProp != null ? nameProp.stringValue : ("Level" + i);
                names.Add(qn);

                string tierName = MapQualityToTier(qn, i, arr.arraySize);
                if (tierName == null) continue;
                var pipe = el.FindPropertyRelative("customRenderPipeline");
                if (pipe == null) continue;
                pipe.objectReferenceValue = created[tierName];
                bound++;
            }
            qso.ApplyModifiedProperties();
            AssetDatabase.SaveAssets();

            // Verify: each bound level must reference a distinct asset (not all the same).
            var qso2 = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/QualitySettings.asset")[0]);
            var arr2 = qso2.FindProperty("m_QualitySettings");
            var seen = new HashSet<UnityEngine.Object>();
            int distinct = 0;
            for (int i = 0; i < arr2.arraySize; i++)
            {
                var pipe = arr2.GetArrayElementAtIndex(i).FindPropertyRelative("customRenderPipeline");
                if (pipe != null && pipe.objectReferenceValue != null && seen.Add(pipe.objectReferenceValue)) distinct++;
            }

            string json = "{\"phase\":\"PC-QUALITY-ASSETS\",\"time\":\"" + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") +
                          "\",\"assetsCreated\":" + made + ",\"levelsBound\":" + bound +
                          ",\"distinctPipelines\":" + distinct + ",\"qualityNames\":\"" + string.Join("|", names) +
                          "\",\"verdict\":\"" + (distinct >= 3 ? "PASS" : "FAIL") + "\"}";
            string outPath = Path.Combine(root, REPORT);
            Directory.CreateDirectory(Path.GetDirectoryName(outPath));
            File.WriteAllText(outPath, json);
            Debug.Log("[PCSPLIT] SUMMARY " + json);
            return distinct >= 3;
        }

        private static string MapQualityToTier(string qn, int index, int total)
        {
            string n = (qn ?? "").ToLowerInvariant();
            if (n.Contains("ultra")) return "PC_Ultra";
            if (n.Contains("very high") || n.Contains("high")) return "PC_High";
            if (n.Contains("medium")) return "PC_Medium";
            if (n.Contains("low")) return "PC_Low";
            // Fallback by position for renamed levels.
            if (index >= total - 1) return "PC_Ultra";
            if (index >= total - 3) return "PC_High";
            if (index >= total - 4) return "PC_Medium";
            return "PC_Low";
        }

        private static void SetInt(SerializedObject so, string prop, int v)
        { var p = so.FindProperty(prop); if (p != null) p.intValue = v; }
        private static void SetFloat(SerializedObject so, string prop, float v)
        { var p = so.FindProperty(prop); if (p != null) p.floatValue = v; }
    }
}
#endif
