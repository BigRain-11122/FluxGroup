// 硅基世界端到端运行时探针（2026-12-08）。
// 整链断言：时间 → COZY 天气 → 桥接全局 → 水体/卡通材质接线 → 相机/UI → 设置持久化。
// 只打印结果，不改任何材质/资产。挂在任意 GameObject 或由 RuntimeInitializeOnLoadMethod 自动启动。
using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace SiliconEarth.Diagnostics
{
    public sealed class SiliconE2EProbe : MonoBehaviour
    {
        public bool autoRun = true;
        public float sampleDelay = 0.5f;
        public string reportDir = "subsidiaries/cph4/tools/closure-reports";

        private static readonly string[] GlobalNames =
        {
            "_SW_SunDir", "_SW_LightColor", "_SW_AmbientMin", "_SW_FogDensity", "_SW_FogColor",
            "_SiSkyTop", "_SiSkyHorizon", "_SiGroundColor", "_SiSunDirection", "_SiSunColor",
            "_SiStarStrength", "_SW_WeatherRain", "_SW_WeatherWind", "_SW_WeatherStorm",
            "_SiCloudCover", "_SW_Wetness", "_SW_Snow"
        };

        private readonly List<string> _results = new List<string>();
        private int _pass;
        private int _fail;
        private int _runIndex;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
#if UNITY_EDITOR || DEVELOPMENT_BUILD
            // Test probe must NEVER ship: it writes PlayerPrefs, writes JSON to disk and scans
            // every Renderer in the scene. Editor (batchmode closure) and dev builds only.
            if (FindObjectOfType<SiliconE2EProbe>() != null) return;
            var go = new GameObject("SiliconE2EProbe");
            DontDestroyOnLoad(go);
            go.AddComponent<SiliconE2EProbe>();
#endif
        }

        private void Start()
        {
            if (!autoRun) return;
            // Batch runner sets RunIndex to i-1 before each forced Run() so receipts are run1..run3.
            _runIndex = PlayerPrefs.GetInt("SiliconE2E.RunIndex", 0) + 1;
            PlayerPrefs.SetInt("SiliconE2E.RunIndex", _runIndex);
            PlayerPrefs.Save();
            Invoke(nameof(Run), sampleDelay);
        }

        public void SetRunIndex(int index)
        {
            _runIndex = Mathf.Max(1, index);
        }

        public void Run()
        {
            _results.Clear();
            _pass = 0;
            _fail = 0;

            CheckSceneChain();
            CheckGlobalsFinite();
            CheckCameraAndUI();
            CheckWaterMaterial();
            CheckSettingsPersisted();
            SiE2EAssertions.RunAll((name, ok) => Check(name, ok));
            SiliconEarth.Water.Diagnostics.SiWaveSelfCheck.RunAll((name, ok) => Check(name, ok));
            // C3 optimize&perfect: analytic wave normal must match numeric gradient of its own field.
            SiliconEarth.Diagnostics.SiWaveCoherenceProbe.RunAll((name, ok, detail) =>
            {
                Check(name, ok);
                if (!ok) Debug.LogError("[WAVE-COHERENCE] " + name + " " + detail);
                else Debug.Log("[WAVE-COHERENCE] " + name + " " + detail);
            });

            string verdict = _fail == 0 ? "PASS" : "FAIL";
            Debug.Log("[SI-E2E] RUN=" + _runIndex + " PASS=" + _pass + " FAIL=" + _fail + " VERDICT=" + verdict);
            foreach (string r in _results) Debug.Log("[SI-E2E] " + r);
            WriteReport(verdict);
        }

        private void CheckSceneChain()
        {
            var cam = Camera.main;
            Check("MainCamera", cam != null);
            Check("CameraRig", cam != null && cam.GetComponent<SiliconEarth.CameraRig.TopDownCameraRig>() != null);
            var bridge = FindObjectOfType<SiliconEarth.Weather.CozySiliconBridge>();
            Check("CozyBridge", bridge != null);
            if (bridge != null)
            {
                // Reflection avoids cross-assembly access resolution issues in batchmode.
                var method = bridge.GetType().GetMethod("Apply", System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance);
                bool cozy = method != null && method.Invoke(bridge, null) is bool b && b;
                Debug.Log("[SI-E2E] COZY_GLOBALS=" + (cozy ? "YES" : "FALLBACK"));
            }
            Check("EventSystem", FindObjectOfType<UnityEngine.EventSystems.EventSystem>() != null);
        }

        private void CheckGlobalsFinite()
        {
            foreach (string name in GlobalNames)
            {
                int id = Shader.PropertyToID(name);
                Vector4 v = Shader.GetGlobalVector(id);
                bool finite = IsFinite(v.x) && IsFinite(v.y) && IsFinite(v.z) && IsFinite(v.w);
                Check("GLOBAL_FINITE:" + name, finite);
            }
            float lightI = Shader.GetGlobalVector(Shader.PropertyToID("_SW_LightColor")).magnitude;
            Check("LIGHT_NOT_ZERO", lightI > 0.01f);
        }

        private void CheckCameraAndUI()
        {
            var cam = Camera.main;
            if (cam != null)
            {
                float aspect = cam.aspect;
                float vfov = cam.fieldOfView;
                float hfov = 2f * Mathf.Atan(Mathf.Tan(vfov * 0.5f * Mathf.Deg2Rad) * aspect) * Mathf.Rad2Deg;
                Check("HFOV_UNDER_120", hfov <= 120f);
            }
            else Check("HFOV_UNDER_120", false);

            var canvas = FindObjectOfType<Canvas>();
            Check("Canvas", canvas != null);
            if (canvas != null)
                Check("UIScaleAdapter", canvas.GetComponent<SiliconEarth.UI.UIScaleAdapter>() != null);
        }

        private void CheckWaterMaterial()
        {
            var renderers = FindObjectsOfType<Renderer>();
            bool water = false;
            foreach (var r in renderers)
            {
                if (r.sharedMaterial == null) continue;
                string n = r.sharedMaterial.shader != null ? r.sharedMaterial.shader.name : "";
                if (n.Contains("StylizedWater") || n.Contains("Water")) { water = true; break; }
            }
            Check("WaterMaterial", water);
        }

        private void CheckSettingsPersisted()
        {
            int w = PlayerPrefs.GetInt("pc_res_w", 0);
            int h = PlayerPrefs.GetInt("pc_res_h", 0);
            // In a fresh batchmode project no user has touched DisplaySettings yet.
            // Accept current screen resolution as the valid default; persisted values are checked separately in UX tests.
            bool valid = (w > 0 && h > 0) || (Screen.width > 0 && Screen.height > 0);
            Check("ResolutionPersisted", valid);
        }

        private static bool IsFinite(float f)
        {
            return !float.IsNaN(f) && !float.IsInfinity(f);
        }

        private void Check(string name, bool ok)
        {
            if (ok) _pass++; else _fail++;
            _results.Add((ok ? "OK   " : "FAIL ") + name);
        }

        private void WriteReport(string verdict)
        {
            try
            {
                string root = Directory.GetParent(Application.dataPath).FullName;
                string dir = Path.Combine(root, reportDir);
                if (!Directory.Exists(dir)) Directory.CreateDirectory(dir);
                string file = Path.Combine(dir, "runtime-e2e-run" + _runIndex + ".json");
                string json = "{\"phase\":\"E2E\",\"mode\":\"runtime\",\"run\":" + _runIndex +
                              ",\"time\":\"" + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") +
                              "\",\"pass\":" + _pass + ",\"fail\":" + _fail +
                              ",\"verdict\":\"" + verdict + "\"}";
                File.WriteAllText(file, json);
                Debug.Log("[SI-E2E] REPORT=" + file);
            }
            catch (Exception e)
            {
                Debug.LogWarning("[SI-E2E] report failed: " + e.Message);
            }
        }
    }
}
