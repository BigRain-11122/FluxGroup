// 硅基宇宙原创实现，2026-12-09。地图出图探针（Editor）。
// 离屏 cam.Render() 需要真实图形设备：调用时不能带 -nographics。
#if UNITY_EDITOR
using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using SiliconEarth.World;
using Debug = UnityEngine.Debug;

namespace SiliconEarth.EditorTools
{
    public static class SiMapShot
    {
        private const string ScenePath = "Assets/Scenes/Map_01.unity";
        private const string OutDir = "subsidiaries/cph4/tools/closure-reports/map-shots";
        private const int W = 1920, H = 1080;

        public static void Run()
        {
            int exit = 1;
            try { exit = DoRun() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("[SIMAPSHOT] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        [MenuItem("subsidiaries/cph4/tools/Silicon Earth/Shot Map 01")]
        public static void RunFromMenu() => Run();

        private static bool DoRun()
        {
            Directory.CreateDirectory(OutDir);
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);

            var cam = Camera.main;
            if (cam == null) { Debug.LogError("[SIMAPSHOT] no Main Camera"); return false; }
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.42f, 0.55f, 0.70f);

            Light sun = null;
            foreach (var l in UnityEngine.Object.FindObjectsOfType<Light>())
                if (l.type == LightType.Directional) { sun = l; break; }
            if (sun != null)
            {
                sun.color = new Color(1f, 0.96f, 0.88f);
                sun.intensity = 1.25f;
                sun.transform.rotation = Quaternion.Euler(50f, -35f, 0f);
                RenderSettings.sun = sun;
            }
            RenderSettings.ambientLight = new Color(0.42f, 0.46f, 0.50f);
            RenderSettings.fog = false;

            Vector3 sd = sun != null ? sun.transform.forward : new Vector3(0.3f, -0.8f, 0.2f);
            Shader.SetGlobalColor("_SiSkyTop", new Color(0.16f, 0.36f, 0.68f));
            Shader.SetGlobalColor("_SiSkyHorizon", new Color(0.66f, 0.80f, 0.93f));
            Shader.SetGlobalColor("_SiGroundColor", new Color(0.24f, 0.26f, 0.27f));
            Shader.SetGlobalColor("_SiSunColor", new Color(1f, 0.97f, 0.90f));
            Shader.SetGlobalFloat("_SiSunSize", 0.03f);
            Shader.SetGlobalFloat("_SiStarStrength", 0f);
            Shader.SetGlobalFloat("_SiExposure", 1f);
            Shader.SetGlobalVector("_SiSunDirection", new Vector4(-sd.x, -sd.y, -sd.z, 1f));
            Shader.SetGlobalFloat("_SW_AmbientMin", 0.24f);
            Shader.SetGlobalFloat("_SiCloudCover", 0.25f);
            Shader.SetGlobalFloat("_SW_SnowCover", 0f);
            Shader.SetGlobalFloat("_SW_Snow", 0f);
            Shader.SetGlobalFloat("_SW_Wetness2", 0f);

            Vector3 c = SiMapLayout.MapCenter;
            int ok = 0;
            cam.transform.position = c + new Vector3(0f, 175f, -105f);
            cam.transform.rotation = Quaternion.LookRotation((c + new Vector3(0f, 0f, 30f)) - cam.transform.position, Vector3.up);
            if (Render(cam, Path.Combine(OutDir, "map01_wide.png"))) ok++;

            cam.transform.position = c + new Vector3(-40f, 42f, -68f);
            cam.transform.rotation = Quaternion.LookRotation((c + new Vector3(0f, 2f, 20f)) - cam.transform.position, Vector3.up);
            if (Render(cam, Path.Combine(OutDir, "map01_detail.png"))) ok++;

            Debug.Log("[SIMAPSHOT] DONE wrote=" + ok + " dir=" + OutDir);
            return ok > 0;
        }

        private static bool Render(Camera cam, string path)
        {
            var rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            cam.targetTexture = rt; cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(W, H, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
            RenderTexture.active = null; cam.targetTexture = null;
            File.WriteAllBytes(path, tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(rt);
            UnityEngine.Object.DestroyImmediate(tex);
            return File.Exists(path);
        }
    }
}
#endif
