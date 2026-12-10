// 硅基世界闭环测试执行器（2026-12-08）。
// 菜单 subsidiaries/cph4/tools/Closure/Run Phase 0；连续 3 次全绿才算闭环。
using System;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace SiliconEarth.Closure
{
    public static class SiliconClosureRunner
    {
        private const string ReportDir = "subsidiaries/cph4/tools/closure-reports";
        private const string StreakKey = "SiliconEarth.Closure.Phase0.Streak";

        private static readonly string[] ScriptPaths =
        {
            "Assets/SiliconWeather/Runtime/SiliconWeatherSystem.cs",
            "Assets/SiliconWeather/Runtime/SiliconWeatherDirector.cs",
            "Assets/SiliconWeather/Runtime/SiliconWeatherParticles.cs",
            "Assets/Scripts/Quality/PCQualityAutoSelect.cs",
            "Assets/Scripts/Quality/PCQualityMenu.cs",
            "Assets/Scripts/CameraRig/TopDownCameraRig.cs",
            "Assets/Scripts/UI/UIScaleAdapter.cs",
            "Assets/Scripts/Settings/DisplaySettings.cs",
            "Assets/Editor/PCQualityPresetBuilder.cs",
            "Assets/Editor/PCProjectSettingsApplier.cs"
        };

        private static readonly string[] ShaderPaths =
        {
            "Assets/SiliconToon/Shaders/SiliconToon_Ground.shader",
            "Assets/SiliconToon/Shaders/SiliconToon_Building.shader",
            "Assets/SiliconToon/Shaders/SiliconToon_Character.shader",
            "Assets/SiliconToon/Shaders/SiliconToon_Simple.shader",
            "Assets/SiliconToon/Shaders/SiliconToon_Sky.shader",
            "Assets/SiliconToon/Shaders/SiliconToon_Particle.shader",
            "Assets/SiliconToon/Shaders/SiliconToon_Water.shader"
        };

        [MenuItem("subsidiaries/cph4/tools/Closure/Run Phase 0")]
        public static void RunPhase0()
        {
            int pass = 0;
            int fail = 0;
            CheckScripts(ref pass, ref fail);
            CheckShaders(ref pass, ref fail);
            CheckConfig(ref pass, ref fail);

            bool ok = fail == 0;
            int streak = ok ? PlayerPrefs.GetInt(StreakKey, 0) + 1 : 0;
            PlayerPrefs.SetInt(StreakKey, streak);
            PlayerPrefs.Save();

            string verdict = ok ? "PASS" : "FAIL";
            string state = streak >= 3 ? "CLOSED" : "OPEN";
            Debug.Log("[CLOSURE] Phase0 verdict=" + verdict + " pass=" + pass +
                      " fail=" + fail + " streak=" + streak + " state=" + state);
            WriteReport(verdict, streak, pass, fail);
        }

        private static void CheckScripts(ref int pass, ref int fail)
        {
            foreach (string p in ScriptPaths)
            {
                var script = AssetDatabase.LoadAssetAtPath<MonoScript>(p);
                bool ok = script != null && script.GetClass() != null;
                Record("script:" + Path.GetFileName(p), ok, ref pass, ref fail);
            }
        }

        private static void CheckShaders(ref int pass, ref int fail)
        {
            foreach (string p in ShaderPaths)
            {
                var shader = AssetDatabase.LoadAssetAtPath<Shader>(p);
                bool ok = shader != null && !ShaderUtil.ShaderHasError(shader);
                Record("shader:" + Path.GetFileName(p), ok, ref pass, ref fail);
            }
        }

        private static void CheckConfig(ref int pass, ref int fail)
        {
            Record("colorSpace=Linear", PlayerSettings.colorSpace == ColorSpace.Linear, ref pass, ref fail);
            int index = Array.IndexOf(QualitySettings.names, "High");
            Record("quality=High", index >= 0 && QualitySettings.GetQualityLevel() == index, ref pass, ref fail);
            Record("renderPipeline=URP", GraphicsSettings.currentRenderPipeline != null, ref pass, ref fail);
        }

        private static void Record(string name, bool ok, ref int pass, ref int fail)
        {
            if (ok) pass++; else fail++;
            Debug.Log("[CLOSURE] " + (ok ? "OK  " : "FAIL") + " " + name);
        }

        private static void WriteReport(string verdict, int streak, int pass, int fail)
        {
            string root = Directory.GetParent(Application.dataPath).FullName;
            string dir = Path.Combine(root, ReportDir);
            if (!Directory.Exists(dir)) Directory.CreateDirectory(dir);
            string file = Path.Combine(dir, "phase0-editor.json");
            string json = "{\"phase\":\"0\",\"mode\":\"editor\",\"time\":\"" + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") +
                          "\",\"pass\":" + pass + ",\"fail\":" + fail +
                          ",\"verdict\":\"" + verdict + "\",\"streak\":" + streak +
                          ",\"closed\":" + (streak >= 3 ? "true" : "false") + "}";
            File.WriteAllText(file, json);
        }
    }
}
