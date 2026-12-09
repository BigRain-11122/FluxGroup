#if UNITY_EDITOR
// 硅基世界原创编辑器工具，2026-12-08。确保色彩空间为 Linear（幂等）+ 全链路机器诊断。
// 权威判据走 PlayerSettings.colorSpace（Unity/团结 ColorSpace 枚举：Gamma=0 / Linear=1）。
// 用法：-batchmode -executeMethod SiToonLinearize.Run -logFile <log>
using System;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class SiToonLinearize
{
    const string TAG = "SI-LINEARIZE";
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

        var cur = PlayerSettings.colorSpace;
        Debug.Log("[" + TAG + "] CURRENT_COLORSPACE=" + cur + " (enum Gamma=0/Linear=1)");
        bool wasLinear = cur == ColorSpace.Linear;
        if (!wasLinear)
        {
            PlayerSettings.colorSpace = ColorSpace.Linear;
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            Debug.Log("[" + TAG + "] SWITCHED to Linear (was " + cur + ")");
        }
        else
        {
            Debug.Log("[" + TAG + "] ALREADY Linear — no switch needed");
        }

        // 全链路 shader 诊断（真验，不信 batchmode 日志零 error）
        string[] shaders = {
            "SiliconToon/Ground", "SiliconToon/Building", "SiliconToon/Character",
            "SiliconToon/Simple", "SiliconToon/Sky", "SiliconToon/Particle", "SiliconToon/Water"
        };
        int errs = 0;
        foreach (var n in shaders)
        {
            var s = Shader.Find(n);
            if (s == null) { Debug.LogError("[SI-DIAG] MISSING " + n); errs++; continue; }
            bool he = ShaderUtil.ShaderHasError(s);
            var msgs = ShaderUtil.GetShaderMessages(s);
            int c = msgs == null ? 0 : msgs.Length;
            Debug.Log("[SI-DIAG] " + n + " hasError=" + he + " msg=" + c);
            if (he) errs++;
        }

        int mats = AssetDatabase.FindAssets("t:Material").Length;
        var vp = AssetDatabase.LoadAssetAtPath<VolumeProfile>("Assets/Art/StylizedTerrain/ShowcaseVolumeProfile.asset");
        int vcomp = vp == null ? -1 : vp.components.Count;
        var rp = GraphicsSettings.currentRenderPipeline;
        Debug.Log("[" + TAG + "] materials=" + mats + " volumeComponents=" + vcomp + " pipeline=" + (rp != null ? rp.name : "null"));

        bool ok = PlayerSettings.colorSpace == ColorSpace.Linear && errs == 0;
        Debug.Log("[" + TAG + "] SUMMARY colorspace=" + PlayerSettings.colorSpace + " shaderErrors=" + errs + " VERDICT=" + (ok ? "PASS" : "FAIL"));
        return ok;
    }
}
#endif
