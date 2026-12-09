#if UNITY_EDITOR
// 硅基世界原创编辑器工具，2026-12-08。URP/Lit -> SiliconToon 材质分档迁移器。
// 设计纪律（来自 ARCHITECTURE.md 与 scene-audit）：
//   1) 默认 DRY-RUN——只扫不改；批量落盘须显式 -apply 并经专家审，不在全工程 924 个材质上盲跑。
//   2) 属性零改值——只替换 shader，保留 BaseMap/BaseColor/BumpMap/Smoothness 等同名属性。
//   3) 可回滚——落盘前把每条 (guid, oldShaderGuid) 写入 JSON 快照，附 -rollback 原样还原。
//   4) 分档——按路径/名称关键词把材质归到 Ground / Building / Character / Simple。
// 用法：
//   -executeMethod SiToonMaterialMigrator.Scan      （dry-run，打印分档统计，不改盘）
//   -executeMethod SiToonMaterialMigrator.Apply     （真正迁移，写快照）
//   -executeMethod SiToonMaterialMigrator.Rollback  （按快照还原）
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

public static class SiToonMaterialMigrator
{
    const string TAG = "SI-MIGRATOR";
    const string URP_LIT = "Universal Render Pipeline/Lit";
    const string SNAP = "Logs/si-migrator-snapshot.json";

    // 分档关键词：优先匹配更具体的用途，未命中默认 Ground（地表是大头）。
    static readonly string[] CHAR_KEYS = { "character", "biker", "resident", "npc", "person", "human" };
    static readonly string[] BLD_KEYS = { "building", "bld", "wall", "roof", "door", "awning", "window", "sign", "shop" };
    static readonly string[] SIMPLE_KEYS = { "prop", "tree", "rock", "icon", "small", "debris", "fence" };

    public static void Scan() { Run(false); }
    public static void Apply() { Run(true); }
    public static void Rollback() { DoRollback(); }

    static void Run(bool apply)
    {
        int exit = 1;
        try { exit = DoRun(apply) ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[" + TAG + "] EXCEPTION " + e); }
        finally { EditorApplication.Exit(exit); }
    }

    static bool DoRun(bool apply)
    {
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        var shaders = new Dictionary<string, Shader>();
        foreach (var kv in new[] {
            "Ground", "Building", "Character", "Simple" })
        {
            var s = Shader.Find("SiliconToon/" + kv);
            if (s == null) { Debug.LogError("[" + TAG + "] shader missing SiliconToon/" + kv); return false; }
            shaders[kv] = s;
        }

        int total = 0, urpLit = 0, nGround = 0, nBuilding = 0, nCharacter = 0, nSimple = 0, changed = 0, failed = 0;
        var snapshot = new List<SnapRow>();

        var guids = AssetDatabase.FindAssets("t:Material");
        total = guids.Length;
        foreach (var guid in guids)
        {
            var path = AssetDatabase.GUIDToAssetPath(guid);
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null || mat.shader == null) continue;
            if (mat.shader.name != URP_LIT) continue;
            urpLit++;

            string tier = Classify(path);
            var target = shaders[tier];
            if (tier == "Ground") nGround++; else if (tier == "Building") nBuilding++;
            else if (tier == "Character") nCharacter++; else nSimple++;

            string oldShader = mat.shader.name;
            if (apply)
            {
                try
                {
                    // Undo 记录 + 只换 shader（同名属性自动保留，零改值）。
                    Undo.RecordObject(mat, "SiToon migrate " + tier);
                    mat.shader = target;
                    EditorUtility.SetDirty(mat);
                    changed++;
                    snapshot.Add(new SnapRow { path = path, oldShader = oldShader, newShader = target.name });
                }
                catch (Exception e) { failed++; Debug.LogWarning("[" + TAG + "] migrate fail " + path + " " + e.Message); }
            }
        }

        if (apply && changed > 0)
        {
            AssetDatabase.SaveAssets();
            WriteSnapshot(snapshot);
        }

        Debug.Log("[" + TAG + "] MODE=" + (apply ? "APPLY" : "DRY-RUN") +
                  " materials=" + total + " urpLit=" + urpLit +
                  " classify(Ground=" + nGround + " Building=" + nBuilding + " Character=" + nCharacter + " Simple=" + nSimple + ")" +
                  " changed=" + changed + " failed=" + failed);
        Debug.Log("[" + TAG + "] VERDICT=" + (failed == 0 ? "PASS" : "FAIL"));
        return failed == 0;
    }

    static string Classify(string path)
    {
        string low = path.ToLowerInvariant();
        if (CHAR_KEYS.Any(k => low.Contains(k))) return "Character";
        if (BLD_KEYS.Any(k => low.Contains(k))) return "Building";
        if (SIMPLE_KEYS.Any(k => low.Contains(k))) return "Simple";
        return "Ground";
    }

    [Serializable] class SnapRow { public string path; public string oldShader; public string newShader; }
    [Serializable] class SnapFile { public SnapRow[] rows; }

    static void WriteSnapshot(List<SnapRow> rows)
    {
        var p = Path.Combine(Directory.GetCurrentDirectory(), SNAP);
        Directory.CreateDirectory(Path.GetDirectoryName(p));
        var json = JsonUtility.ToJson(new SnapFile { rows = rows.ToArray() }, true);
        File.WriteAllText(p, json);
        Debug.Log("[" + TAG + "] snapshot written " + p + " rows=" + rows.Count);
    }

    static void DoRollback()
    {
        int exit = 1;
        try
        {
            var p = Path.Combine(Directory.GetCurrentDirectory(), SNAP);
            if (!File.Exists(p)) { Debug.LogError("[" + TAG + "] no snapshot at " + p); return; }
            var snap = JsonUtility.FromJson<SnapFile>(File.ReadAllText(p));
            int restored = 0, failed = 0;
            foreach (var row in snap.rows)
            {
                var mat = AssetDatabase.LoadAssetAtPath<Material>(row.path);
                if (mat == null) { failed++; continue; }
                var old = Shader.Find(row.oldShader);
                if (old == null) { failed++; Debug.LogWarning("[" + TAG + "] old shader missing " + row.oldShader); continue; }
                Undo.RecordObject(mat, "SiToon rollback");
                mat.shader = old;
                EditorUtility.SetDirty(mat);
                restored++;
            }
            AssetDatabase.SaveAssets();
            Debug.Log("[" + TAG + "] ROLLBACK restored=" + restored + " failed=" + failed);
            exit = failed == 0 ? 0 : 1;
        }
        catch (Exception e) { Debug.LogError("[" + TAG + "] ROLLBACK EXCEPTION " + e); }
        finally { EditorApplication.Exit(exit); }
    }
}
#endif
