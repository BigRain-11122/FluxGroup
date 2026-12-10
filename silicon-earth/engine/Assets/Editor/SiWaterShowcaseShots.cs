#if UNITY_EDITOR
// 硅基宇宙原创编辑器工具，2026-12-10。水体示例出图（验收用，固定机位 × 时刻）。
// 用法：-batchmode -executeMethod SiWaterShowcaseShots.Run -logFile <log>
// 产物：Assets/SiliconToon/Showcase/Water/*.png（1280×720）
using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using SiliconEarth.Water;
using SiliconEarth.Weather;

public static class SiWaterShowcaseShots
{
    const string TAG = "SI-WATER-SHOT";
    const string SCENE = "Assets/Scenes/WaterShowcase.unity";
    const string OUT = "Assets/SiliconToon/Showcase/Water";
    const int W = 1280, H = 720;

    struct Shot
    {
        public string name;
        public Vector3 pos;
        public Vector3 euler;
        public float hour;
        public float fov;
        public Shot(string n, Vector3 p, Vector3 e, float h, float f) { name = n; pos = p; euler = e; hour = h; fov = f; }
    }

    static readonly Shot[] Shots =
    {
        new Shot("01_hero_noon",     new Vector3(0f, 3.2f, -19f),   new Vector3(11f, 0f, 0f),   12f, 42f),
        new Shot("02_shore_macro",   new Vector3(13.5f, 1.0f, -12f),new Vector3(14f, 132f, 0f), 12f, 38f),
        new Shot("03_low_reflect",   new Vector3(0f, 0.55f, -12f),  new Vector3(2.5f, 0f, 0f),  17.2f, 46f),
        new Shot("04_dock_sunset",   new Vector3(-1.5f, 1.5f, -14.5f), new Vector3(6f, -8f, 0f), 18.4f, 40f),
        new Shot("05_night_moon",    new Vector3(6f, 2.2f, -16f),   new Vector3(9f, 20f, 0f),   22f, 42f),
    };

    public static void Run()
    {
        int exit = 1;
        try { exit = DoRun() ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[" + TAG + "] EXCEPTION " + e); }
        finally { EditorApplication.Exit(exit); }
    }

    static bool DoRun()
    {
        if (!File.Exists(SCENE)) { Debug.LogError("[" + TAG + "] 缺场景 " + SCENE + "，先跑 SiWaterShowcaseBuilder"); return false; }
        EditorSceneManager.OpenScene(SCENE, OpenSceneMode.Single);
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        var cam = Camera.main;
        if (cam == null) { Debug.LogError("[" + TAG + "] 场景里没有 MainCamera"); return false; }
        var sys = UnityEngine.Object.FindObjectOfType<SiliconWeatherSystem>();
        var refl = UnityEngine.Object.FindObjectOfType<SiPlanarReflection>();
        if (sys != null) sys.EnsureInitialized();

        Directory.CreateDirectory(Path.Combine(Directory.GetCurrentDirectory(), OUT));
        int ok = 0;
        foreach (var s in Shots)
        {
            if (sys != null) { sys.SetHour(s.hour); sys.EnsureInitialized(); }
            cam.transform.SetPositionAndRotation(s.pos, Quaternion.Euler(s.euler));
            cam.fieldOfView = s.fov;
            // 天气驱动要两帧才把全局写稳（时钟/状态机在同一帧里推），这里先空转一次渲染。
            Render(cam, refl, null);
            Render(cam, refl, OUT + "/" + s.name + ".png");
            ok++;
            Debug.Log("[" + TAG + "] " + s.name + " hour=" + s.hour +
                      " sun=" + (sys != null && sys.targetSunLight != null ? sys.targetSunLight.transform.eulerAngles.ToString() : "n/a") +
                      " refl=" + (refl != null ? refl.reflectionStrength.ToString("F2") : "none"));
        }
        AssetDatabase.Refresh();
        Debug.Log("[" + TAG + "] SUMMARY shots=" + ok + " VERDICT=" + (ok == Shots.Length ? "PASS" : "FAIL"));
        return ok == Shots.Length;
    }

    static void Render(Camera cam, SiPlanarReflection refl, string rel)
    {
        // 平面反射不走 LateUpdate：必须先显式渲一次倒影，否则水面拿到空 RT。
        if (refl != null) refl.RenderForCapture(cam);

        var rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
        cam.targetTexture = rt;
        cam.Render();
        RenderTexture.active = rt;
        if (!string.IsNullOrEmpty(rel))
        {
            var tex = new Texture2D(W, H, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, W, H), 0, 0);
            tex.Apply();
            var path = Path.Combine(Directory.GetCurrentDirectory(), rel);
            File.WriteAllBytes(path, tex.EncodeToPNG());
            Debug.Log("[" + TAG + "] wrote " + path);
            UnityEngine.Object.DestroyImmediate(tex);
        }
        RenderTexture.active = null;
        cam.targetTexture = null;
        UnityEngine.Object.DestroyImmediate(rt);
    }
}
#endif
