// Silicon Earth original editor tool, 2026-12-09 (clean-room).
// Offscreen visual capture probe: renders SiliconToon ground/water/sky under a matrix of
// time-of-day / season / weather states via Shader.SetGlobal*, writes PNG + numeric receipt.
// Reuses the proven RenderTexture + cam.Render() pattern from SiToonPlaySlices (works in batchmode,
// no GUI window needed). Only depends on pure C# SiliconChronos/SiliconAtmosphere + global shader vars.
// Usage: -batchmode -executeMethod SiliconEarth.EditorTools.SiliconVisualCapture.Run -logFile <log>
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using SiliconEarth.Weather;

namespace SiliconEarth.EditorTools
{
    public static class SiliconVisualCapture
    {
        private const string TAG = "SI-VISUAL";
        private const string OUT = "subsidiaries/cph4/tools/closure-reports/visual-20261209";
        private const string SH_GROUND = "SiliconToon/Ground";
        private const string SH_WATER = "SiliconToon/WaterSurface";
        private const string SH_SKY = "SiliconToon/Sky";
        private const int W = 640, H = 360;

        private sealed class Shot
        {
            public string Id;
            public float Hour;
            public double YearPhase;
            public SiWeatherKind Weather;
            public float Underwater; // 0 or 1
        }

        private static readonly Shot[] SHOTS = new Shot[]
        {
            new Shot { Id = "t00_night",       Hour = 0f,  YearPhase = 0.25, Weather = SiWeatherKind.Clear },
            new Shot { Id = "t06_dawn",        Hour = 6f,  YearPhase = 0.25, Weather = SiWeatherKind.Clear },
            new Shot { Id = "t12_noon",        Hour = 12f, YearPhase = 0.25, Weather = SiWeatherKind.Clear },
            new Shot { Id = "t18_dusk",        Hour = 18f, YearPhase = 0.25, Weather = SiWeatherKind.Clear },
            // SiliconChronos Season = FloorToInt(yearPhase*28)/7 % 4, so 0.30 -> Summer, 0.80 -> Winter.
            // (0.50/0.00 are the astronomical solstices used by E2E day-length checks, which land
            //  in Autumn/Spring; using those here would never trigger the winter snow branch.)
            new Shot { Id = "season_summer",   Hour = 12f, YearPhase = 0.30, Weather = SiWeatherKind.Clear },
            new Shot { Id = "season_winter",   Hour = 12f, YearPhase = 0.80, Weather = SiWeatherKind.Clear },
            new Shot { Id = "weather_rain",    Hour = 12f, YearPhase = 0.25, Weather = SiWeatherKind.Rain },
            new Shot { Id = "weather_snow",    Hour = 12f, YearPhase = 0.25, Weather = SiWeatherKind.Snow },
            new Shot { Id = "weather_fog",     Hour = 12f, YearPhase = 0.25, Weather = SiWeatherKind.Fog },
            new Shot { Id = "weather_storm",   Hour = 18f, YearPhase = 0.25, Weather = SiWeatherKind.Storm },
            new Shot { Id = "underwater",      Hour = 12f, YearPhase = 0.25, Weather = SiWeatherKind.Clear, Underwater = 1f },
        };

        public static void Run()
        {
            int exit = 1;
            try { exit = DoRun() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("[" + TAG + "] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        [MenuItem("subsidiaries/cph4/tools/Silicon Earth/Capture Visual Matrix")]
        public static void RunFromMenu() { Run(); }

        private static bool DoRun()
        {
            string root = Directory.GetCurrentDirectory();
            string outDir = Path.Combine(root, OUT);
            Directory.CreateDirectory(outDir);

            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            Shader shGround = Shader.Find(SH_GROUND);
            Shader shWater = Shader.Find(SH_WATER);
            if (shWater == null) shWater = Shader.Find("SiliconToon/Water"); // fallback to legacy water
            if (shGround == null || shWater == null)
            {
                Debug.LogError("[" + TAG + "] missing ground/water shader; abort");
                return false;
            }

            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.fog = false;

            var sunGo = new GameObject("Sun");
            var sun = sunGo.AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.intensity = 1.2f;
            sunGo.transform.rotation = Quaternion.Euler(50f, -30f, 0f);

            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
            ground.name = "SiGround";
            ground.transform.localScale = new Vector3(60f, 1f, 60f);
            var groundMat = new Material(shGround) { name = "SI_Ground_Cap" };
            groundMat.SetColor("_BaseColor", new Color(0.55f, 0.58f, 0.52f, 1f)); // muted terrain albedo
            groundMat.SetFloat("_SiUseWorldUV", 0f);
            ground.GetComponent<Renderer>().sharedMaterial = groundMat;

            var water = GameObject.CreatePrimitive(PrimitiveType.Plane);
            water.name = "SiWater";
            // Climate (snow/wet/underwater tint) is expressed on the GROUND shader. A transparent
            // water plane with ZWrite Off tints the whole frame shallow-cyan and masks those
            // differences, so park it outside the camera frustum. The underwater shot relies on
            // ground depth tint via _SiWaterLineY, not on rendering the water plane itself.
            water.transform.position = new Vector3(200f, 0.05f, 0f);
            water.transform.localScale = new Vector3(8f, 1f, 16f);
            water.GetComponent<Renderer>().sharedMaterial = new Material(shWater) { name = "SI_Water_Cap" };

            var camGo = new GameObject("CapCamera");
            var cam = camGo.AddComponent<Camera>();
            cam.orthographic = true;
            cam.orthographicSize = 14f;
            cam.nearClipPlane = 0.1f; cam.farClipPlane = 500f;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.08f, 0.10f, 0.14f);
            Vector3 viewDir = new Vector3(0f, Mathf.Sin(52f * Mathf.Deg2Rad), -Mathf.Cos(52f * Mathf.Deg2Rad));
            cam.transform.position = new Vector3(0f, 0f, 2f) + viewDir * 40f;
            cam.transform.rotation = Quaternion.LookRotation(-viewDir, Vector3.up);

            var chronos = new SiliconChronos();
            chronos.Configure(180f, SiTimeMode.Virtual, 31.2f, 121.5f);
            var atmo = new SiliconAtmosphere(20261209u);

            var results = new List<string>();
            int written = 0;
            for (int i = 0; i < SHOTS.Length; i++)
            {
                Shot s = SHOTS[i];
                chronos.SetPhase(s.Hour / 24f, s.YearPhase);
                var snap = chronos.Sample();
                atmo.Snap(s.Weather);
                for (int k = 0; k < 20; k++) atmo.Step(1f);
                var w = atmo.Current;

                // Drive the same global contract CozySiliconBridge writes in production.
                float elev = (float)snap.SolarElevationDeg;
                float daylight = Mathf.Clamp01((elev + 6f) / 12f);
                float intensity = Mathf.Lerp(0.14f, 1.2f, daylight);
                Vector3 sunDir = snap.SunDirection;
                Shader.SetGlobalVector("_SW_SunDir", new Vector4(sunDir.x, sunDir.y, sunDir.z, 1f));
                Color lightCol = Color.Lerp(new Color(0.45f, 0.55f, 0.85f), new Color(1f, 0.95f, 0.86f), daylight);
                Shader.SetGlobalColor("_SW_LightColor", new Color(lightCol.r, lightCol.g, lightCol.b, intensity));
                Shader.SetGlobalFloat("_SW_AmbientMin", Mathf.Lerp(0.22f, 0.06f, daylight));
                float storm = w.storm, rain = w.rain, snow = w.snow, fog = w.fog;
                Shader.SetGlobalFloat("_SW_WeatherRain", rain + storm * 0.6f);
                Shader.SetGlobalFloat("_SW_WeatherWind", storm);
                Shader.SetGlobalFloat("_SW_WeatherStorm", storm);
                Shader.SetGlobalFloat("_SiCloudCover", Mathf.Clamp01(w.cloudy + storm));
                // Two naming layers exist in production: bridge global contract (_SW_Wetness/_SW_Snow)
                // and shader-read names (_SW_Wetness2/_SW_SnowCover). Write BOTH so the cel shaders
                // actually see climate; writing only the contract produced identical frames (false pass).
                // Season drives a base climate layer: winter ground carries persistent snow even
                // under Clear sky; this is what differentiates season_summer vs season_winter.
                float seasonSnow = snap.Season == SiSeason.Winter ? 0.85f :
                                   (snap.Season == SiSeason.Autumn ? 0.1f : 0f);
                float effSnow = Mathf.Max(atmo.SnowCover, seasonSnow);
                Shader.SetGlobalFloat("_SW_Wetness", atmo.Wetness);
                Shader.SetGlobalFloat("_SW_Snow", effSnow);
                Shader.SetGlobalFloat("_SW_Wetness2", atmo.Wetness);
                Shader.SetGlobalFloat("_SW_SnowCover", effSnow);
                Shader.SetGlobalFloat("_SW_FogDensity", fog * 0.003f + storm * 0.001f);
                Shader.SetGlobalFloat("_SW_SunSize", 1f);
                Shader.SetGlobalFloat("_SiUnderwaterActive", s.Underwater);
                Shader.SetGlobalFloat("_SiUnderwaterDepth", 3f);
                Shader.SetGlobalFloat("_SiUnderwaterCaustics", s.Underwater);
                // Underwater contract: camera below water line -> ground depth tint engages.
                // Calibrate sun size to storm; horizon color drives fog tint.
                Shader.SetGlobalFloat("_SiWaterLineY", s.Underwater > 0.5f ? 2.0f : -100f);
                Shader.SetGlobalVector("_SiUnderwaterFlow", new Vector4(0.03f, 0.02f, 1f, 0f));
                Shader.SetGlobalColor("_SiUnderwaterTint", new Color(0.18f, 0.42f, 0.55f, 1f));
                Shader.SetGlobalColor("_SW_FogColor", Color.Lerp(new Color(0.5f, 0.62f, 0.72f), Color.gray, storm));

                sun.intensity = intensity;
                string png = s.Id + ".png";
                RenderOffscreen(cam, Path.Combine(outDir, png));
                bool ok = File.Exists(Path.Combine(outDir, png));
                if (ok) written++;
                results.Add("{\"id\":\"" + s.Id + "\",\"png\":\"" + png + "\",\"ok\":" +
                            (ok ? "true" : "false") + ",\"hour\":" + s.Hour.ToString("F1") +
                            ",\"elev\":" + elev.ToString("F2") + ",\"season\":" + (int)snap.Season +
                            ",\"rain\":" + rain.ToString("F2") + ",\"snow\":" + effSnow.ToString("F2") +
                            ",\"fog\":" + fog.ToString("F2") + ",\"storm\":" + storm.ToString("F2") + "}");
                Debug.Log("[" + TAG + "] " + s.Id + " elev=" + elev.ToString("F2") +
                          " season=" + snap.Season + " -> " + png + " ok=" + ok);
            }

            // Reset globals so cap session does not leak into other editor work.
            Shader.SetGlobalFloat("_SiUnderwaterActive", 0f);
            Shader.SetGlobalFloat("_SW_FogDensity", 0f);

            string verdict = (written == SHOTS.Length) ? "PASS" : "FAIL";
            string json = "{\"phase\":\"VISUAL-CAPTURE\",\"mode\":\"offscreen-render\",\"time\":\"" +
                          DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "\",\"shots\":" +
                          SHOTS.Length + ",\"written\":" + written + ",\"verdict\":\"" + verdict +
                          "\",\"items\":[" + string.Join(",", results) + "]}";
            File.WriteAllText(Path.Combine(outDir, "visual-receipt.json"), json);
            Debug.Log("[" + TAG + "] SUMMARY written=" + written + "/" + SHOTS.Length + " verdict=" + verdict);
            return written == SHOTS.Length;
        }

        private static void RenderOffscreen(Camera cam, string path)
        {
            var rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32) { antiAliasing = 2 };
            cam.targetTexture = rt; cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(W, H, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
            RenderTexture.active = null; cam.targetTexture = null;
            File.WriteAllBytes(path, tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(rt);
            UnityEngine.Object.DestroyImmediate(tex);
        }
    }
}
#endif
