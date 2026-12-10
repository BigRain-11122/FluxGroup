#if UNITY_EDITOR
// 硅基世界原创编辑器工具，2026-12-08。一次性真实编译诊断：全部 SiliconToon shader（含水体的新增分支）。
// 用 ShaderUtil.ShaderHasError/GetShaderMessages 真验（batchmode 日志零 error 是假绿）。
// 打印每个 shader 的 hasError / msgCount / 变体数，并给总判据。
// 用法：-batchmode -executeMethod SiToonVerifyAll.Run -logFile <log>
using System;
using UnityEditor;
using UnityEngine;

public static class SiToonVerifyAll
{
    const string TAG = "SI-VERIFY-ALL";

    public static void Run()
    {
        int exit = 1;
        try { exit = DoRun() ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[" + TAG + "] EXCEPTION " + e); }
        finally { EditorApplication.Exit(exit); }
    }

    static bool DoRun()
    {
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        string[] targets = {
            "SiliconToon/Ground", "SiliconToon/Building", "SiliconToon/Character",
            "SiliconToon/Simple", "SiliconToon/Sky", "SiliconToon/Particle",
            "SiliconToon/Water", "SiliconToon/Foliage", "SiliconToon/Terrain"
        };
        int errs = 0, missing = 0;
        foreach (var n in targets)
        {
            var s = Shader.Find(n);
            if (s == null)
            {
                Debug.LogError("[SI-DIAG] MISSING " + n);
                missing++;
                continue;
            }
            bool hasErr = ShaderUtil.ShaderHasError(s);
            var msgs = ShaderUtil.GetShaderMessages(s);
            int cnt = msgs == null ? 0 : msgs.Length;
            Debug.Log("[SI-DIAG] " + n + " hasError=" + hasErr + " msgCount=" + cnt);
            if (msgs != null)
            {
                foreach (var m in msgs)
                    Debug.Log("[SI-DIAG-MSG] " + n + " [" + m.severity + "] line=" + m.line + " " + m.message);
            }
            if (hasErr) errs++;
        }

        bool ok = errs == 0 && missing == 0;
        Debug.Log("[" + TAG + "] SUMMARY shaders=" + targets.Length +
                  " missing=" + missing + " withError=" + errs +
                  " VERDICT=" + (ok ? "PASS" : "FAIL"));
        return ok;
    }
}
#endif
