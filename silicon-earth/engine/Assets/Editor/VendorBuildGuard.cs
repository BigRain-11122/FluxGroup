#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace SiliconEarth.Editor
{
    /// <summary>
    /// 存储层 / 发行层边界（ADR-20261210 ADR-2 勘正）：付费资产可以入库暂存，但不得进玩家包体。
    /// 出包后扫 BuildReport.summary.usedAssets，凡 Asset 路径落在 Assets/_External/ 即 rc=1，
    /// 并写 vendor-boundary-receipt.json 供 silicon-earth/tools/vendor_boundary_check.py --receipt 复核。
    /// 需要 BuildOptions.DetailedBuildReport 才会填 usedAssets；未填时回执记 0 并在日志提示。
    /// </summary>
    public sealed class VendorBuildGuard : IPostprocessBuildWithReport
    {
        private const string VendorRoot = "Assets/_External/";

        public int callbackOrder => 1000;

        public void OnPostprocessBuild(BuildReport report)
        {
            string[] used = report.summary.usedAssets ?? Array.Empty<string>();
            string[] hits = used
                .Where(p => p.Replace('\\', '/').StartsWith(VendorRoot, StringComparison.OrdinalIgnoreCase))
                .ToArray();

            string outDir = Path.GetDirectoryName(report.summary.outputPath) ?? ".";
            string receiptPath = Path.Combine(outDir, "vendor-boundary-receipt.json");

            var receipt = new Receipt
            {
                target = report.summary.platform.ToString(),
                output = report.summary.outputPath,
                used_assets = used.Length,
                vendor_hits = hits,
                rc = hits.Length == 0 ? 0 : 1,
                built_at_utc = DateTime.UtcNow.ToString("o")
            };
            try
            {
                File.WriteAllText(receiptPath, JsonUtility.ToJson(receipt, true));
            }
            catch (Exception e)
            {
                Debug.LogWarning("[VENDOR-BOUNDARY] 回执写入失败：" + e.Message);
            }

            if (used.Length == 0)
            {
                Debug.LogWarning("[VENDOR-BOUNDARY] BuildReport 未提供 usedAssets（需要 DetailedBuildReport），本回执不能作为判据");
            }
            if (hits.Length > 0)
            {
                Debug.LogError("[VENDOR-BOUNDARY] 玩家包体含 " + hits.Length + " 个外部素材，首个：" + hits[0]);
            }
        }

        [Serializable]
        private class Receipt
        {
            public string target;
            public string output;
            public int used_assets;
            public string[] vendor_hits;
            public int rc;
            public string built_at_utc;
        }
    }
}
#endif
