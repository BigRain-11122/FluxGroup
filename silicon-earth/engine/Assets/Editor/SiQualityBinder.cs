// 硅基宇宙原创实现，2026-12-09。质量档绑定器（Editor）。
// 问题（性能席实测）：QualitySettings 6 个档位的 customRenderPipeline 全指向同一个 asset，
// 自研的 PC_Low/Medium/High/Ultra 是孤儿 → 实跑的不是 Medium 预算。
// 用法：-executeMethod SiliconEarth.EditorTools.SiQualityBinder.Run
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using Debug = UnityEngine.Debug;

namespace SiliconEarth.EditorTools
{
    public static class SiQualityBinder
    {
        private static readonly string[] TierTokens = { "Low", "Medium", "High", "Ultra" };

        public static void Run()
        {
            int exit = 1;
            try { exit = DoBind() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("[SIQ] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        [MenuItem("subsidiaries/cph4/tools/Silicon Earth/Bind Quality Tiers")]
        public static void RunFromMenu() => Run();

        private static bool DoBind()
        {
            // 找所有自研 URP asset（名字含 PC_），按 Low/Medium/High/Ultra 排序
            var found = AssetDatabase.FindAssets("t:UniversalRenderPipelineAsset", new[] { "Assets/Settings" })
                .Select(AssetDatabase.GUIDToAssetPath)
                .Distinct()
                .OrderBy(p => p)
                .ToList();

            if (found.Count == 0) { Debug.LogError("[SIQ] no URP assets under Assets/Settings"); return false; }
            foreach (var p in found) Debug.Log("[SIQ] found " + p);

            var tiers = new List<(string name, RenderPipelineAsset asset)>();
            foreach (var token in TierTokens)
            {
                var hit = found.FirstOrDefault(p => p.IndexOf(token, StringComparison.OrdinalIgnoreCase) >= 0);
                if (hit == null) Debug.LogWarning("[SIQ] missing tier asset for " + token);
                else tiers.Add((token, AssetDatabase.LoadAssetAtPath<RenderPipelineAsset>(hit)));
            }
            if (tiers.Count == 0) return false;

            var names = QualitySettings.names;
            int bound = 0;
            for (int i = 0; i < names.Length; i++)
            {
                var tier = tiers[Mathf.Min(i * tiers.Count / Mathf.Max(1, names.Length), tiers.Count - 1)];
                QualitySettings.SetQualityLevel(i, false);
                QualitySettings.renderPipeline = tier.asset;

                // 阴影距离走 URP asset（QualitySettings.shadowDistance 对 URP 无效）
                var so = new SerializedObject(tier.asset);
                var sd = so.FindProperty("m_ShadowDistance");
                float dist = sd != null ? sd.floatValue : -1f;
                if (dist > 0f) QualitySettings.shadowDistance = dist;

                bound++;
                Debug.Log("[SIQ] level=" + i + " (" + names[i] + ") -> " + tier.name + " shadowDist=" + dist);
            }
            QualitySettings.SetQualityLevel(0, false);

            AssetDatabase.SaveAssets();
            Debug.Log("[SIQ] DONE bound=" + bound + " tiers=" + tiers.Count);
            return bound > 0;
        }
    }
}
#endif
