// Silicon Earth original shader-variant budget gate (2026-12-09).
// Large-scale (MMO) URP projects must cap shader variant counts: variant blowup inflates
// build time, first-download size and runtime memory. This tool statically parses every
// SiliconToon shader, computes a theoretical variant count per pass and in total, then
// enforces a budget. It does NOT modify shaders (removing pragmas blindly breaks skinning
// and shadow quality); it gives a measurable gate so stripping can be done deliberately.
// Usage (batchmode): -executeMethod SiliconEarth.EditorTools.SiShaderVariantBudget.Run
// Usage (menu): subsidiaries/cph4/tools/Closure/Shader Variant Budget
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

namespace SiliconEarth.EditorTools
{
    public static class SiShaderVariantBudget
    {
        private const string SHADER_DIR = "Assets/SiliconToon/Shaders";
        private const string REPORT = "subsidiaries/cph4/tools/closure-reports/shader-variant-budget.json";
        // Budget per shader (theoretical variants). Character/Building legitimately carry URP
        // shadow+fog+instancing; the cap is set well above one quality tier but far below blowup.
        private const int PER_SHADER_WARN = 8192;
        private const int PER_SHADER_FAIL = 32768;

        public static void Run()
        {
            int exit = 1;
            try { exit = DoRun() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("[SIVAR] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        [MenuItem("subsidiaries/cph4/tools/Closure/Shader Variant Budget")]
        public static void RunFromMenu() { Run(); }

        private static bool DoRun()
        {
            string root = Directory.GetCurrentDirectory();
            string[] files = Directory.GetFiles(Path.Combine(root, SHADER_DIR), "*.shader", SearchOption.AllDirectories);
            Array.Sort(files, StringComparer.OrdinalIgnoreCase);

            var items = new List<string>();
            int failCount = 0, warnCount = 0;

            foreach (string f in files)
            {
                string text = File.ReadAllText(f);
                // Split into passes by HLSLPROGRAM..ENDHLSL so each pass multiplies independently.
                var passMatches = Regex.Matches(text, "(?s)HLSLPROGRAM(.*?)ENDHLSL");
                long total = 0;
                int passCount = 0;
                var detail = new List<string>();
                foreach (Match pm in passMatches)
                {
                    passCount++;
                    string body = pm.Groups[1].Value;
                    long passVariants = 1;
                    foreach (Match m in Regex.Matches(body, @"#pragma\s+(multi_compile|shader_feature)[^\r\n]*"))
                    {
                        string line = m.Value;
                        // Count option tokens after the directive (ignore _fragment/_vertex suffixes
                        // and keywords like _FOO; keep leading '_' empty option as one variant).
                        var tokens = line.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
                        int options = 0;
                        for (int i = 1; i < tokens.Length; i++)
                        {
                            string t = tokens[i];
                            if (t.StartsWith("_fragment") || t.StartsWith("_vertex")) continue;
                            if (t == "instancing" || t == "fog" || t == "dither") { options = Math.Max(options, 2); continue; }
                            // multi_compile_fragment_xxx style suffixes handled by first-token check above
                            options++;
                        }
                        if (options < 1) options = 1;
                        // fog/instancing macros expand to 2 states each even without explicit tokens.
                        if (line.Contains("multi_compile_fog") || line.Contains("multi_compile_instancing")) options = Math.Max(options, 2);
                        // CORRECT accounting: a multi_compile/shader_feature line yields ONE variant
                        // per option token (linear), e.g. "multi_compile _ A B C" = 4 variants,
                        // NOT 2^4. shader_feature options are additionally strippable at build time,
                        // so this remains an upper bound but keeps the right order of magnitude.
                        passVariants *= options;
                        if (passVariants > int.MaxValue) { passVariants = int.MaxValue; break; }
                    }
                    detail.Add("pass" + passCount + "=" + passVariants);
                    total += passVariants;
                    if (total > int.MaxValue) { total = int.MaxValue; break; }
                }

                string name = Path.GetFileName(f);
                string verdict = total >= PER_SHADER_FAIL ? "FAIL" : total >= PER_SHADER_WARN ? "WARN" : "OK";
                if (verdict == "FAIL") failCount++;
                else if (verdict == "WARN") warnCount++;

                items.Add("{\"shader\":\"" + name + "\",\"passes\":" + passCount +
                          ",\"variants\":" + total + ",\"verdict\":\"" + verdict +
                          "\",\"detail\":\"" + string.Join(",", detail) + "\"}");
                Debug.Log("[SIVAR] " + name + " passes=" + passCount + " variants=" + total + " " + verdict);
            }

            string json = "{\"phase\":\"SHADER-VARIANT-BUDGET\",\"time\":\"" +
                          DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") +
                          "\",\"shaders\":" + files.Length + ",\"warn\":" + warnCount +
                          ",\"fail\":" + failCount +
                          ",\"warnThreshold\":" + PER_SHADER_WARN + ",\"failThreshold\":" + PER_SHADER_FAIL +
                          ",\"verdict\":\"" + (failCount == 0 ? "PASS" : "FAIL") +
                          "\",\"items\":[" + string.Join(",", items) + "]}";
            string outPath = Path.Combine(root, REPORT);
            Directory.CreateDirectory(Path.GetDirectoryName(outPath));
            File.WriteAllText(outPath, json);
            Debug.Log("[SIVAR] SUMMARY shaders=" + files.Length + " warn=" + warnCount + " fail=" + failCount +
                      " -> " + (failCount == 0 ? "PASS" : "FAIL"));
            return failCount == 0;
        }
    }
}
#endif
