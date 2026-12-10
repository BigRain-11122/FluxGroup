// AssetBulkImporter — ThirdParty 资产入库刷新 + URP 材质转换 + 统计。
// 用法（batchmode -executeMethod）：
//   AssetBulkImporter.RefreshAll — 强制扫描 Assets/_External/Vendor/ThirdParty，等待导入完成并出统计
//   AssetBulkImporter.ConvertURP — 把 ThirdParty 下 Built-in 材质迁到 URP/Lit（幂等）
//   AssetBulkImporter.Status     — 打印导入统计
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class AssetBulkImporter
{
    public const string ThirdPartyRoot = "Assets/_External/Vendor/ThirdParty";

    static string ProjectRoot { get { return Directory.GetParent(Application.dataPath).FullName; } }

    public static void RefreshAll()
    {
        var t0 = DateTime.Now;
        Debug.Log("[BULK] RefreshAll start");
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        Status();
        Debug.Log("[BULK] RefreshAll done sec=" + (DateTime.Now - t0).TotalSeconds.ToString("F0"));
        ConvertURP();
    }

    public static void Status()
    {
        var all = AssetDatabase.FindAssets("t:Object", new[] { ThirdPartyRoot });
        var mats = AssetDatabase.FindAssets("t:Material", new[] { ThirdPartyRoot });
        var prefabs = AssetDatabase.FindAssets("t:Prefab", new[] { ThirdPartyRoot });
        var models = AssetDatabase.FindAssets("t:Model", new[] { ThirdPartyRoot });
        var shaders = AssetDatabase.FindAssets("t:Shader", new[] { ThirdPartyRoot });
        int builtin = 0;
        foreach (var g in mats)
        {
            var mat = AssetDatabase.LoadAssetAtPath<Material>(AssetDatabase.GUIDToAssetPath(g));
            if (mat == null || mat.shader == null) continue;
            var n = mat.shader.name;
            if (n == "Standard" || n == "Standard (Specular setup)" || n.StartsWith("Legacy Shaders/") || n == "Diffuse")
                builtin++;
        }
        Debug.Log("[BULK] Status objects=" + all.Length + " mats=" + mats.Length +
                  " builtinMats=" + builtin + " prefabs=" + prefabs.Length +
                  " models=" + models.Length + " shaders=" + shaders.Length);
    }

    const string BuiltinGuid = "0000000000000000f000000000000000"; // Unity 内置 shader 的伪 guid
    const string UrpUnlitGuid = "650dd9526735d5b46b79224bc6e94025";  // URP/Unlit
    const string UrpParticlesGuid = "0406db5a14f94604a8c57ccfbc9f3b46"; // URP/Particles/Unlit

    // Built-in -> URP。Standard 系转 Lit；其它内置（Unlit/粒子/天空）按 fileID 映射。
    // 判据用 shader 的 GUID==BuiltinGuid（内置伪 guid），不靠 name 字符串。
    public static void ConvertURP()
    {
        var lit = AssetDatabase.LoadAssetAtPath<Shader>("Packages/com.unity.render-pipelines.universal/Shaders/Lit.shader");
        var unlit = AssetDatabase.LoadAssetAtPath<Shader>(AssetDatabase.GUIDToAssetPath(UrpUnlitGuid));
        var particles = AssetDatabase.LoadAssetAtPath<Shader>(AssetDatabase.GUIDToAssetPath(UrpParticlesGuid));
        if (lit == null) { Debug.LogError("[BULK] URP Lit shader not found"); return; }

        int converted = 0, skipped = 0, failed = 0, rest = 0;
        var log = new StringBuilder();
        var guids = AssetDatabase.FindAssets("t:Material", new[] { ThirdPartyRoot });
        foreach (var g in guids)
        {
            var path = AssetDatabase.GUIDToAssetPath(g);
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null) continue;
            var sh = mat.shader;
            if (sh == null) { failed++; log.AppendLine("NOSHADER\t" + path); continue; }
            string sguid, spath;
            long sfid;
            AssetDatabase.TryGetGUIDAndLocalFileIdentifier(sh, out sguid, out sfid);
            bool isBuiltin = sguid == BuiltinGuid;
            if (!isBuiltin) { skipped++; continue; } // 已是 URP 或第三方 shader
            try
            {
                var color = mat.HasProperty("_Color") ? mat.GetColor("_Color") : Color.white;
                var tex = mat.HasProperty("_MainTex") ? mat.GetTexture("_MainTex") : null;
                Shader target;
                string kind;
                if (sfid == 46 || sfid == 45) // Standard / Standard Specular
                {
                    target = lit; kind = "Lit";
                    var metallic = mat.HasProperty("_Metallic") ? mat.GetFloat("_Metallic") : 0f;
                    var gloss = mat.HasProperty("_Glossiness") ? mat.GetFloat("_Glossiness") : 0.5f;
                    var emission = mat.HasProperty("_EmissionColor") ? mat.GetColor("_EmissionColor") : Color.black;
                    if (mat.HasProperty("_Metallic")) mat.SetFloat("_Metallic", metallic);
                    if (mat.HasProperty("_Smoothness")) mat.SetFloat("_Smoothness", gloss);
                    if (emission.maxColorComponent > 0.001f)
                    {
                        mat.EnableKeyword("_EMISSION");
                        if (mat.HasProperty("_EmissionColor")) mat.SetColor("_EmissionColor", emission);
                    }
                }
                else if (sfid == 10723 || sfid == 10724 || sfid == 200 || sfid == 210 || sfid == 211) // 粒子
                {
                    target = particles != null ? particles : unlit; kind = "ParticlesUnlit";
                }
                else // Unlit/透明/天空/其它内置 → URP/Unlit（保证不品红）
                {
                    target = unlit != null ? unlit : lit; kind = "Unlit";
                }
                if (target == null) { failed++; log.AppendLine("NOTARGET\t" + path + "\tfid=" + sfid); continue; }
                mat.shader = target;
                if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", color);
                if (mat.HasProperty("_BaseMap") && tex != null) mat.SetTexture("_BaseMap", tex);
                if (mat.HasProperty("_Color")) mat.SetColor("_Color", color);
                if (mat.HasProperty("_MainTex") && tex != null) mat.SetTexture("_MainTex", tex);
                EditorUtility.SetDirty(mat);
                converted++;
                if (kind != "Lit") rest++;
                log.AppendLine("CONVERT\t" + path + "\tfromID=" + sfid + "\tto=" + kind);
            }
            catch (Exception ex)
            {
                failed++;
                log.AppendLine("FAIL\t" + path + "\t" + ex.Message);
            }
        }
        AssetDatabase.SaveAssets();
        var report = Path.Combine(ProjectRoot, "Logs", "bulk-urp-convert.log");
        Directory.CreateDirectory(Path.GetDirectoryName(report));
        File.WriteAllText(report, log.ToString(), Encoding.UTF8);
        Debug.Log("[BULK] ConvertURP converted=" + converted + " (rest=" + rest + ") skipped=" + skipped +
                  " failed=" + failed + " report=" + report);
        Status();
    }
}
#endif
