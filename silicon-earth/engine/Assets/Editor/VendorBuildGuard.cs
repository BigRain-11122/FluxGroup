#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace SiliconEarth.Editor
{
    /// <summary>
    /// 存储层 / 发行层边界（ADR-20261210 ADR-2 勘正）：付费资产可以入库暂存，但不得进玩家包体。
    /// 用「构建前依赖扫描」实现（AssetDatabase.GetDependencies + Resources 目录），
    /// 命中即抛 BuildFailedException 直接拦下出包，并把命中清单写进 vendor-boundary-receipt.json。
    /// 注意：这里只判「资产」（贴图/模型/材质/预制体等）；代码是否随包由 asmdef 与许可条款决定。
    /// </summary>
    public sealed class VendorBuildGuard : IPreprocessBuildWithReport
    {
        private const string VendorRoot = "Assets/_External/";

        public int callbackOrder => -1000;

        public void OnPreprocessBuild(BuildReport report)
        {
            var hits = new SortedSet<string>(StringComparer.OrdinalIgnoreCase);

            // 1) 全部启用场景的递归依赖
            foreach (EditorBuildSettingsScene s in EditorBuildSettings.scenes)
            {
                if (s == null || !s.enabled || string.IsNullOrEmpty(s.path)) continue;
                foreach (string dep in AssetDatabase.GetDependencies(s.path, true))
                    if (IsVendorAsset(dep)) hits.Add(dep);
            }

            // 2) Resources 目录会被无条件打进包
            string dataRoot = Application.dataPath;
            foreach (string dir in Directory.GetDirectories(dataRoot, "Resources", SearchOption.AllDirectories))
                foreach (string f in Directory.GetFiles(dir, "*", SearchOption.AllDirectories))
                    if (IsVendorAsset(ToProjectPath(f))) hits.Add(ToProjectPath(f));

            string outDir = string.IsNullOrEmpty(report.summary.outputPath)
                ? Path.Combine(dataRoot, "..")
                : Path.GetDirectoryName(report.summary.outputPath);
            WriteReceipt(outDir, report, hits);

            if (hits.Count > 0)
            {
                Debug.LogError("[VENDOR-BOUNDARY] 玩家包体会含 " + hits.Count + " 个外部素材，首个：" + new List<string>(hits)[0]);
                throw new BuildFailedException("[VENDOR-BOUNDARY] 付费资产不得进玩家包体（ADR-20261210 ADR-2）；清单见 vendor-boundary-receipt.json");
            }
        }

        private static bool IsVendorAsset(string p)
        {
            if (string.IsNullOrEmpty(p)) return false;
            string n = p.Replace('\\', '/');
            if (!n.StartsWith(VendorRoot, StringComparison.OrdinalIgnoreCase)) return false;
            return !n.EndsWith(".cs", StringComparison.OrdinalIgnoreCase)
                && !n.EndsWith(".asmdef", StringComparison.OrdinalIgnoreCase)
                && !n.EndsWith(".meta", StringComparison.OrdinalIgnoreCase);
        }

        private static string ToProjectPath(string abs)
        {
            string n = abs.Replace('\\', '/');
            int i = n.IndexOf("/Assets/", StringComparison.Ordinal);
            return i >= 0 ? n.Substring(i + 1) : n;
        }

        private static void WriteReceipt(string outDir, BuildReport report, SortedSet<string> hits)
        {
            try
            {
                var receipt = new Receipt
                {
                    target = report.summary.platform.ToString(),
                    output = report.summary.outputPath,
                    vendor_hits = new List<string>(hits),
                    rc = hits.Count == 0 ? 0 : 1,
                    checked_at_utc = DateTime.UtcNow.ToString("o"),
                    method = "preprocess-dependency-scan"
                };
                Directory.CreateDirectory(outDir);
                File.WriteAllText(Path.Combine(outDir, "vendor-boundary-receipt.json"),
                                  JsonUtility.ToJson(receipt, true));
            }
            catch (Exception e)
            {
                Debug.LogWarning("[VENDOR-BOUNDARY] 回执写入失败：" + e.Message);
            }
        }

        [Serializable]
        private class Receipt
        {
            public string target;
            public string output;
            public string method;
            public List<string> vendor_hits;
            public int rc;
            public string checked_at_utc;
        }
    }
}
#endif
