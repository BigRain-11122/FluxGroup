#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace SiliconEarth.Ugc.Editor
{
    /// <summary>地块校验入口：把场景里的 UgcModuleInstance 收成一份 UgcPlot，跑唯一判据 UgcPlotValidator，写回执。
    /// 无头入口有两个：RunBatchValidateScene（需 UGC_PLOT_SCENE）与 RunBatchSelfCheck（不依赖场景）。</summary>
    public static class UgcPlotChecks
    {
        public const string CatalogPath = "Assets/UGC/Catalog/polygon-catalog.json";
        public const string ReceiptPath = "Logs/ugc-plot-receipt.json";

        [Serializable]
        sealed class Receipt
        {
            public string schema = "silicon-earth.ugc.plot-receipt/1";
            public string generatedAt;
            public string mode;
            public string catalog;
            public int modules;
            public int placements;
            public int issues;
            public string[] issueLines = new string[0];
        }

        [MenuItem("Silicon Earth/UGC/2. Validate Scene Plot")]
        public static void ValidateSceneMenu()
        {
            var catalog = LoadCatalog(out string err);
            if (catalog == null) { Debug.LogError("[UGC-CHECK] " + err); return; }
            var plot = BuildPlotFromScene(64f, 2, Vector3.zero, "scene/" + EditorSceneManager.GetActiveScene().name);
            var issues = UgcPlotValidator.Validate(plot, catalog);
            var receipt = MakeReceipt("scene", catalog, plot.placements.Length, issues);
            WriteReceipt(receipt);
            Debug.Log("[UGC-CHECK] placements=" + plot.placements.Length + " issues=" + issues.Length + " receipt=" + ReceiptPath);
            for (int i = 0; i < issues.Length; i++) Debug.LogWarning("[UGC-CHECK] " + issues[i]);
        }

        /// <summary>无头：UGC_PLOT_SCENE 指定场景 → 收地块 → 校验 → 回执；退出码 0=无问题。</summary>
        public static void RunBatchValidateScene()
        {
            int exit = 1;
            try
            {
                string scenePath = Environment.GetEnvironmentVariable("UGC_PLOT_SCENE");
                if (!string.IsNullOrEmpty(scenePath)) EditorSceneManager.OpenScene(scenePath);
                var catalog = LoadCatalog(out string err);
                if (catalog == null) { Debug.LogError("[UGC-CHECK] " + err); }
                else
                {
                    var scene = EditorSceneManager.GetActiveScene();
                    var plot = BuildPlotFromScene(64f, 2, Vector3.zero, "scene/" + scene.name);
                    var issues = UgcPlotValidator.Validate(plot, catalog);
                    WriteReceipt(MakeReceipt("scene", catalog, plot.placements.Length, issues));
                    Debug.Log("[UGC-CHECK] scene=" + scene.name + " placements=" + plot.placements.Length + " issues=" + issues.Length);
                    exit = issues.Length == 0 ? 0 : 1;
                }
            }
            catch (Exception e) { Debug.LogError("[UGC-CHECK] EXCEPTION " + e); }
            EditorApplication.Exit(exit);
        }

        /// <summary>无头自检：用真实目录造「合法/非法」两块地，验证判据真的能判红（负控）。
        /// 退出码 0 = 合法零问题 且 非法至少命中 OUT_OF_BOUNDS/OVERLAP/MODULE_UNKNOWN/PLOT_EDGE_VALUE。</summary>
        public static void RunBatchSelfCheck()
        {
            int exit = 1;
            try
            {
                var catalog = LoadCatalog(out string err);
                if (catalog == null) { Debug.LogError("[UGC-SELFCHECK] " + err); }
                else
                {
                    var module = SmallestModule(catalog);
                    if (module == null) Debug.LogError("[UGC-SELFCHECK] 目录里没有可用模块");
                    else
                    {
                        var legal = new UgcPlot
                        {
                            id = "selfcheck/legal",
                            tileMeters = 64,
                            gridMeters = 2,
                            edges = new UgcEdgeSet { n = "road", e = "sidewalk", s = "wall", w = "open" },
                            placements = new[]
                            {
                                new UgcPlacement { moduleId = module.id, position = new Vector3(32f, 0f, 32f), yaw = 0 }
                            }
                        };
                        var legalIssues = UgcPlotValidator.Validate(legal, catalog);

                        var bad = new UgcPlot
                        {
                            id = "selfcheck/bad",
                            tileMeters = 64,
                            gridMeters = 2,
                            edges = new UgcEdgeSet { n = "lava", e = "road", s = "road", w = "road" },
                            placements = new[]
                            {
                                new UgcPlacement { moduleId = "no-such-module", position = new Vector3(4f, 0f, 4f), yaw = 0 },
                                new UgcPlacement { moduleId = module.id, position = new Vector3(200f, 0f, 200f), yaw = 0 },
                                new UgcPlacement { moduleId = module.id, position = new Vector3(32f, 0f, 32f), yaw = 0 },
                                new UgcPlacement { moduleId = module.id, position = new Vector3(32f, 0f, 32f), yaw = 0 }
                            }
                        };
                        var badIssues = UgcPlotValidator.Validate(bad, catalog);

                        var codes = new HashSet<string>();
                        for (int i = 0; i < badIssues.Length; i++) codes.Add(badIssues[i].code);
                        bool ok = legalIssues.Length == 0
                                  && codes.Contains("PLOT_EDGE_VALUE")
                                  && codes.Contains("MODULE_UNKNOWN")
                                  && codes.Contains("OUT_OF_BOUNDS")
                                  && codes.Contains("OVERLAP");

                        var receipt = MakeReceipt("self-check", catalog, bad.placements.Length, badIssues);
                        receipt.issueLines = AppendLine(receipt.issueLines, "legal.issues=" + legalIssues.Length + " (期望 0)");
                        receipt.issueLines = AppendLine(receipt.issueLines, "bad.codes=" + string.Join(",", new List<string>(codes).ToArray()));
                        WriteReceipt(receipt);

                        Debug.Log("[UGC-SELFCHECK] legal=0? " + (legalIssues.Length == 0) + " badCodes=" + string.Join(",", new List<string>(codes).ToArray()) + " VERDICT=" + (ok ? "PASS" : "FAIL"));
                        exit = ok ? 0 : 1;
                    }
                }
            }
            catch (Exception e) { Debug.LogError("[UGC-SELFCHECK] EXCEPTION " + e); }
            EditorApplication.Exit(exit);
        }

        // ── 场景 → 地块 ─────────────────────────────────────────────
        public static UgcPlot BuildPlotFromScene(float tileMeters, int gridMeters, Vector3 origin, string id)
        {
            var found = UnityEngine.Object.FindObjectsOfType<UgcModuleInstance>();
            var list = new List<UgcPlacement>(found.Length);
            for (int i = 0; i < found.Length; i++)
            {
                var t = found[i];
                if (t == null) continue;
                var p = t.transform.position - origin;
                list.Add(new UgcPlacement
                {
                    moduleId = t.moduleId,
                    position = new Vector3(p.x, 0f, p.z),
                    baseY = t.baseY,
                    yaw = ((t.yaw % 360) + 360) % 360,
                    scaleStep = Mathf.Clamp(t.scaleStep, 0, 2)
                });
            }
            return new UgcPlot
            {
                id = id,
                tileMeters = Mathf.RoundToInt(tileMeters),
                gridMeters = gridMeters,
                edges = new UgcEdgeSet { n = "open", e = "open", s = "open", w = "open" },
                placements = list.ToArray()
            };
        }

        static PolygonModule SmallestModule(PolygonModuleCatalog catalog)
        {
            PolygonModule best = null;
            float bestArea = float.MaxValue;
            var modules = catalog.modules ?? new PolygonModule[0];
            for (int i = 0; i < modules.Length; i++)
            {
                var m = modules[i];
                if (m == null || m.size.x <= 0f || m.size.z <= 0f) continue;
                float area = m.size.x * m.size.z;
                if (area < bestArea) { bestArea = area; best = m; }
            }
            return best;
        }

        static PolygonModuleCatalog LoadCatalog(out string error)
        {
            error = "";
            var text = AssetDatabase.LoadAssetAtPath<TextAsset>(CatalogPath);
            if (text == null) { error = "没有目录：" + CatalogPath; return null; }
            if (!PolygonModuleCatalog.TryParse(text.text, out PolygonModuleCatalog c, out error)) return null;
            return c;
        }

        static Receipt MakeReceipt(string mode, PolygonModuleCatalog catalog, int placements, UgcPlotValidator.Issue[] issues)
        {
            var lines = new string[issues.Length];
            for (int i = 0; i < issues.Length; i++) lines[i] = issues[i].ToString();
            return new Receipt
            {
                generatedAt = DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ"),
                mode = mode,
                catalog = CatalogPath,
                modules = catalog == null ? 0 : catalog.Count,
                placements = placements,
                issues = issues.Length,
                issueLines = lines
            };
        }

        static string[] AppendLine(string[] src, string line)
        {
            var list = new List<string>(src ?? new string[0]) { line };
            return list.ToArray();
        }

        static void WriteReceipt(Receipt receipt)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(ReceiptPath));
            File.WriteAllText(ReceiptPath, JsonUtility.ToJson(receipt, true), new UTF8Encoding(false));
        }
    }
}
#endif
