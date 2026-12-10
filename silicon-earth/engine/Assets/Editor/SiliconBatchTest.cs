// Silicon Earth batchmode test entry (2026-12-08).
// Runs from CLI: Tuanjie.exe -batchmode -nographics -quit -projectPath <path> -executeMethod SiliconEarth.EditorTools.SiliconBatchTest.Run
// Builds main scene, verifies shaders, runs the E2E assertions three times and writes receipts.
using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using SiliconEarth.Diagnostics;

namespace SiliconEarth.EditorTools
{
    public static class SiliconBatchTest
    {
        private const string ScenePath = "Assets/Scenes/SiliconEarth_Main.unity";
        private const string ReportDir = "subsidiaries/cph4/tools/closure-reports";

        public static void Run()
        {
            string root = Directory.GetCurrentDirectory();
            string dir = Path.Combine(root, ReportDir);
            if (!Directory.Exists(dir)) Directory.CreateDirectory(dir);

            Debug.Log("[SIBATCH] START root=" + root);

            // 1. Build main scene through the same path the user would use
            SiMapSceneBuilder.BuildMap01();
            if (!File.Exists(Path.Combine(root, ScenePath)))
            {
                Debug.LogError("[SIBATCH] FATAL scene not created");
                WriteReceipt(dir, "FATAL", 0, 0, "scene not created");
                return;
            }

            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            Debug.Log("[SIBATCH] scene opened: " + scene.path);

            // 2. Force asset refresh and shader compilation
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

            // 3. Shader真验：所有 SiliconToon + SW2 watershader
            int shaderErrors = 0;
            foreach (string guid in AssetDatabase.FindAssets("t:Shader", new[] { "Assets/SiliconToon" }))
            {
                var shader = AssetDatabase.LoadAssetAtPath<Shader>(AssetDatabase.GUIDToAssetPath(guid));
                if (shader != null && ShaderUtil.ShaderHasError(shader))
                {
                    shaderErrors++;
                    Debug.LogError("[SIBATCH] SHADER ERROR " + shader.name);
                }
            }
            Debug.Log("[SIBATCH] SHADER_ERRORS=" + shaderErrors);

            // 4. E2E assertions x3 in a single editor session
            int passRuns = 0;
            for (int i = 1; i <= 3; i++)
            {
                var go = new GameObject("Probe_Run" + i);
                var probe = go.AddComponent<SiliconE2EProbe>();
                probe.autoRun = false;
                probe.reportDir = ReportDir;
                // Run() reads PlayerPrefs run index; force distinct run number for receipts
                PlayerPrefs.SetInt("SiliconE2E.RunIndex", i - 1);
                probe.SetRunIndex(i);
                probe.Run();
                // Probe writes runN.json where N = RunIndex+1; we set RunIndex=i-1, so N=i.
                string latest = Path.Combine(dir, "runtime-e2e-run" + i + ".json");
                if (File.Exists(latest) && File.ReadAllText(latest).Contains("\"verdict\":\"PASS\"")) passRuns++;
                UnityEngine.Object.DestroyImmediate(go);
            }

            string verdict = (shaderErrors == 0 && passRuns == 3) ? "PASS" : "FAIL";
            WriteReceipt(dir, verdict, shaderErrors, passRuns, "batchmode editor+e2e");
            Debug.Log("[SIBATCH] FINAL verdict=" + verdict + " shaderErrors=" + shaderErrors + " passRuns=" + passRuns);
        }

        private static void WriteReceipt(string dir, string verdict, int shaderErrors, int passRuns, string note)
        {
            string file = Path.Combine(dir, "batchmode-final.json");
            string json = "{\"phase\":\"BATCH-E2E\",\"mode\":\"editor+runtime-assert\",\"time\":\"" +
                          DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") +
                          "\",\"shaderErrors\":" + shaderErrors + ",\"passRuns\":" + passRuns +
                          ",\"verdict\":\"" + verdict + "\",\"note\":\"" + note + "\"}";
            File.WriteAllText(file, json);
        }
    }
}
