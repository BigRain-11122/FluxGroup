// 硅基世界端到端闭环驱动（2026-12-08）。
// 菜单 subsidiaries/cph4/tools/Closure/Run E2E x3：连续进入 Play 3 次，每次由 SiliconE2EProbe 输出 runtime-e2e-runN.json。
// 任一次 FAIL 自动从 0 重计。静态检查不再冒充闭环。
using System.IO;
using UnityEditor;
using UnityEngine;

namespace SiliconEarth.EditorTools
{
    public static class SiliconE2EDriver
    {
        private const string ScenePath = "Assets/Scenes/SiliconEarth_Main.unity";
        private const string ReportDir = "subsidiaries/cph4/tools/closure-reports";
        private const string StreakKey = "SiliconE2E.Streak";

        [MenuItem("subsidiaries/cph4/tools/Closure/Run E2E x3")]
        public static void RunThree()
        {
            if (!File.Exists(Path.Combine(Directory.GetCurrentDirectory(), ScenePath)))
            {
                Debug.LogError("[SI-E2E-DRIVER] Scene missing: " + ScenePath + ". Run Build Main Scene first.");
                return;
            }
            PlayerPrefs.SetInt(StreakKey, 0);
            PlayerPrefs.SetInt("SiliconE2E.RunIndex", 0);
            PlayerPrefs.Save();
            EditorApplication.isPlaying = true;
            Debug.Log("[SI-E2E-DRIVER] Started. Probe will run on scene load; repeat Play 3 times.");
        }

        [MenuItem("subsidiaries/cph4/tools/Closure/Evaluate E2E Streak")]
        public static void Evaluate()
        {
            string root = Directory.GetCurrentDirectory();
            string dir = Path.Combine(root, ReportDir);
            int streak = 0;
            for (int i = 1; i <= 3; i++)
            {
                string file = Path.Combine(dir, "runtime-e2e-run" + i + ".json");
                if (!File.Exists(file)) { Debug.LogWarning("[SI-E2E-DRIVER] Missing run" + i); break; }
                string txt = File.ReadAllText(file);
                if (txt.Contains("\"verdict\":\"PASS\"")) streak++;
                else { Debug.LogError("[SI-E2E-DRIVER] run" + i + " FAIL; streak reset"); streak = 0; break; }
            }
            PlayerPrefs.SetInt(StreakKey, streak);
            PlayerPrefs.Save();
            string verdict = streak >= 3 ? "CLOSED" : "OPEN";
            Debug.Log("[SI-E2E-DRIVER] streak=" + streak + " verdict=" + verdict);
        }
    }
}
