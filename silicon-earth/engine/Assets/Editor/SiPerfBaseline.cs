// Silicon Earth performance baseline probe (2026-12-09, B7).
// Batchmode-safe: validates resolution presets, quality-tier settings and render-pipeline config.
// Real FPS/1% low must be measured in GUI Play; this tool produces the machine-checkable part.
using System;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SiliconEarth.EditorTools
{
    public static class SiPerfBaseline
    {
        private static readonly int[] Widths = { 1920, 2560, 3840 };
        private static readonly int[] Heights = { 1080, 1440, 2160 };
        private static readonly string[] Tiers = { "Low", "Medium", "High", "Ultra" };

        public static void RunBatch()
        {
            string root = Directory.GetCurrentDirectory();
            string dir = Path.Combine(root, "Tools", "closure-reports");
            if (!Directory.Exists(dir)) Directory.CreateDirectory(dir);
            string file = Path.Combine(dir, "performance-baseline.json");

            int pass = 0, fail = 0, skip = 0;
            // Headless hosts may expose no display modes at all. That is a SKIP, never a PASS.
            bool enumerable = Screen.resolutions != null && Screen.resolutions.Length > 0;
            for (int r = 0; r < 3; r++)
            {
                for (int i = 0; i < Widths.Length; i++)
                {
                    if (!enumerable)
                    {
                        skip++;
                        Debug.Log("[SIPERF] run" + (r + 1) + " " + Widths[i] + "x" + Heights[i] + " SKIP(no display modes)");
                        continue;
                    }
                    bool ok = CheckResolution(Widths[i], Heights[i]);
                    if (ok) pass++; else fail++;
                    Debug.Log("[SIPERF] run" + (r + 1) + " " + Widths[i] + "x" + Heights[i] + " " + (ok ? "OK" : "FAIL"));
                }
            }
            for (int t = 0; t < Tiers.Length; t++)
            {
                bool ok = Array.IndexOf(QualitySettings.names, Tiers[t]) >= 0;
                if (ok) pass++; else fail++;
                Debug.Log("[SIPERF] tier " + Tiers[t] + " " + (ok ? "OK" : "MISSING"));
            }
            var rp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            bool urp = rp != null;
            if (urp) pass++; else fail++;
            Debug.Log("[SIPERF] URP=" + urp + " msaa=" + (urp ? rp.msaaSampleCount : -1) +
                      " shadowDist=" + (urp ? rp.shadowDistance : -1));

            string verdict = fail > 0 ? "FAIL" : (skip > 0 ? "CONFIG-ONLY" : "PASS");
            string json = "{\"phase\":\"B7\",\"mode\":\"editor-config\",\"pass\":" + pass +
                          ",\"fail\":" + fail + ",\"skip\":" + skip + ",\"verdict\":\"" + verdict +
                          "\",\"note\":\"FPS/1% low require GUI Play measurement\"}";
            File.WriteAllText(file, json);
            Debug.Log("[SIPERF] DONE " + json);
        }

        private static bool CheckResolution(int w, int h)
        {
            foreach (var res in Screen.resolutions)
                if (res.width == w && res.height == h) return true;
            // Removed the 16:9 aspect fallback: it made 9 of 14 checks true by construction
            // (any 16:9 request "passed" even when the host listed no modes at all).
            return false;
        }
    }
}
