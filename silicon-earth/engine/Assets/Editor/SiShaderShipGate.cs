// Silicon Earth original shader ship gate (2026-12-09).
// Problem it fixes: the 9 SiliconToon shaders had ZERO material references in the project and
// were missing from m_AlwaysIncludedShaders, so a player build would strip them and render
// magenta. This tool (a) registers every SiliconToon shader as always-included, (b) creates a
// real material library so artists/CI have concrete assets, (c) writes a receipt and fails if
// any shader is still not registered.
// Usage: -executeMethod SiliconEarth.EditorTools.SiShaderShipGate.Run
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace SiliconEarth.EditorTools
{
    public static class SiShaderShipGate
    {
        private const string SHADER_DIR = "Assets/SiliconToon/Shaders";
        private const string MAT_DIR = "Assets/SiliconToon/Materials";
        private const string REPORT = "subsidiaries/cph4/tools/closure-reports/shader-ship-gate.json";

        public static void Run()
        {
            int exit = 1;
            try { exit = DoRun() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("[SISHIP] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        [MenuItem("subsidiaries/cph4/tools/Closure/Shader Ship Gate")]
        public static void RunFromMenu() { Run(); }

        private static bool DoRun()
        {
            string root = Directory.GetCurrentDirectory();
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

            // 1) Collect all SiliconToon shaders.
            var guids = AssetDatabase.FindAssets("t:Shader", new[] { SHADER_DIR });
            var shaders = new List<Shader>();
            var names = new List<string>();
            foreach (var g in guids)
            {
                var path = AssetDatabase.GUIDToAssetPath(g);
                var sh = AssetDatabase.LoadAssetAtPath<Shader>(path);
                if (sh != null && sh.name.StartsWith("SiliconToon/"))
                {
                    shaders.Add(sh);
                    names.Add(sh.name);
                }
            }
            Debug.Log("[SISHIP] found shaders=" + shaders.Count);

            // 2) Register them in GraphicsSettings.m_AlwaysIncludedShaders.
            var graphicsAssets = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset");
            if (graphicsAssets == null || graphicsAssets.Length == 0)
            { Debug.LogError("[SISHIP] cannot load GraphicsSettings.asset"); return false; }
            var so = new SerializedObject(graphicsAssets[0]);
            var arr = so.FindProperty("m_AlwaysIncludedShaders");
            if (arr == null) { Debug.LogError("[SISHIP] m_AlwaysIncludedShaders not found"); return false; }

            int added = 0;
            foreach (var sh in shaders)
            {
                bool present = false;
                for (int i = 0; i < arr.arraySize; i++)
                    if (arr.GetArrayElementAtIndex(i).objectReferenceValue == sh) { present = true; break; }
                if (!present)
                {
                    arr.InsertArrayElementAtIndex(arr.arraySize);
                    arr.GetArrayElementAtIndex(arr.arraySize - 1).objectReferenceValue = sh;
                    added++;
                }
            }
            so.ApplyModifiedProperties();
            AssetDatabase.SaveAssets();
            Debug.Log("[SISHIP] alwaysIncluded added=" + added + " total=" + arr.arraySize);

            // 3) Create a real material per shader (so the library exists and is inspectable).
            if (!AssetDatabase.IsValidFolder(MAT_DIR))
            {
                AssetDatabase.CreateFolder("Assets/SiliconToon", "Materials");
            }
            int matsCreated = 0;
            foreach (var sh in shaders)
            {
                string safe = sh.name.Replace("SiliconToon/", "").Replace("/", "_");
                string matPath = MAT_DIR + "/SI_" + safe + ".mat";
                if (AssetDatabase.LoadAssetAtPath<Material>(matPath) == null)
                {
                    var m = new Material(sh);
                    AssetDatabase.CreateAsset(m, matPath);
                    matsCreated++;
                }
            }
            AssetDatabase.SaveAssets();

            // 4) Verify registration (re-read, do not trust the write).
            var so2 = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset")[0]);
            var arr2 = so2.FindProperty("m_AlwaysIncludedShaders");
            int missing = 0;
            var missingNames = new List<string>();
            foreach (var sh in shaders)
            {
                bool present = false;
                for (int i = 0; i < arr2.arraySize; i++)
                    if (arr2.GetArrayElementAtIndex(i).objectReferenceValue == sh) { present = true; break; }
                if (!present) { missing++; missingNames.Add(sh.name); }
            }

            string json = "{\"phase\":\"SHADER-SHIP-GATE\",\"time\":\"" +
                          DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") +
                          "\",\"shaders\":" + shaders.Count +
                          ",\"addedToAlwaysIncluded\":" + added +
                          ",\"materialsCreated\":" + matsCreated +
                          ",\"missing\":" + missing +
                          ",\"missingNames\":\"" + string.Join(",", missingNames) + "\"" +
                          ",\"verdict\":\"" + (missing == 0 && shaders.Count > 0 ? "PASS" : "FAIL") + "\"}";
            string outPath = Path.Combine(root, REPORT);
            Directory.CreateDirectory(Path.GetDirectoryName(outPath));
            File.WriteAllText(outPath, json);
            Debug.Log("[SISHIP] SUMMARY " + json);
            return missing == 0 && shaders.Count > 0;
        }
    }
}
#endif
