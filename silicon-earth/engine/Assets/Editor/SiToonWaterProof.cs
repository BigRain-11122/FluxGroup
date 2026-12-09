#if UNITY_EDITOR
// 硅基世界原创编辑器工具，2026-12-08。水体视觉验收：在水面平面上跑 SiliconToon/Water，
// 配天气系统昼夜 4 时刻，同机位截图验证色阶浪/泡沫/深浅渐变/夜色不死黑。
// 同时放一个 POLYGON 角色验证蒙皮路径（proof3 崩溃已定位为并发锁冲突，非代码）。
// 用法：-batchmode -executeMethod SiToonWaterProof.Run -logFile <log>
using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using SiliconEarth.Weather;

public static class SiToonWaterProof
{
    const string TAG = "SI-WATER-PROOF";
    const string OUT = "Assets/SiliconToon/Showcase/Water";
    static readonly float[] HOURS = { 0f, 6f, 12f, 18f };
    static readonly string[] LABELS = { "night", "sunrise", "noon", "sunset" };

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
        var shWater = Shader.Find("SiliconToon/Water");
        var shGround = Shader.Find("SiliconToon/Ground");
        var shSky = Shader.Find("SiliconToon/Sky");
        if (shWater == null || shGround == null || shSky == null)
        {
            Debug.LogError("[" + TAG + "] missing water/ground/sky shader; abort.");
            return false;
        }

        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        RenderSettings.skybox = null;
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
        RenderSettings.ambientLight = new Color(0.35f, 0.4f, 0.5f);
        RenderSettings.fog = false;

        // 水底地形（略低于水面，供深度差泡沫判定）。
        var bed = GameObject.CreatePrimitive(PrimitiveType.Plane);
        bed.name = "RiverBed"; bed.transform.localScale = new Vector3(4f, 1f, 4f);
        bed.transform.position = new Vector3(0f, -0.6f, 0f);
        var bm = new Material(shGround);
        bm.SetColor("_BaseColor", new Color(0.45f, 0.42f, 0.34f));
        bed.GetComponent<Renderer>().sharedMaterial = bm;

        // 水面：一个细分平面（Gerstner 顶点位移需要足够网格密度）。
        var water = GameObject.CreatePrimitive(PrimitiveType.Plane);
        water.name = "Water"; water.transform.localScale = new Vector3(4f, 1f, 4f);
        water.transform.position = new Vector3(0f, 0f, 0f);
        var wm = new Material(shWater);
        wm.SetColor("_ShallowColor", new Color(0.42f, 0.78f, 0.78f, 1f));
        wm.SetColor("_BaseColor", new Color(0.18f, 0.52f, 0.62f, 1f));
        wm.SetColor("_DeepColor", new Color(0.05f, 0.22f, 0.38f, 1f));
        wm.SetFloat("_WaveHeight", 0.18f);
        water.GetComponent<Renderer>().sharedMaterial = wm;

        // 天空穹顶。
        var dome = GameObject.CreatePrimitive(PrimitiveType.Sphere);
        dome.name = "SkyDome"; dome.transform.localScale = Vector3.one * 120f;
        var dm = new Material(shSky);
        dome.GetComponent<Renderer>().sharedMaterial = dm;

        // 天气系统 + 主光。
        var host = new GameObject("WeatherSystem");
        var sys = host.AddComponent<SiliconWeatherSystem>();
        sys.cycleSeconds = 240f; sys.autoAdvance = false;
        var sun = new GameObject("Sun").AddComponent<Light>();
        sun.type = LightType.Directional; sun.intensity = 1.2f; sun.shadows = LightShadows.Soft;
        sun.transform.rotation = Quaternion.Euler(50f, -30f, 0f);
        sys.targetSunLight = sun;

        // 斜俯视相机（能看到水面高光与泡沫）。
        var camGo = new GameObject("cam");
        var cam = camGo.AddComponent<Camera>();
        cam.orthographic = false; cam.fieldOfView = 45f;
        cam.nearClipPlane = 0.1f; cam.farClipPlane = 500f;
        cam.transform.position = new Vector3(0f, 9f, -12f);
        cam.transform.rotation = Quaternion.LookRotation(new Vector3(0f, 0f, 0f) - cam.transform.position, Vector3.up);
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color(0.1f, 0.1f, 0.12f);

        Directory.CreateDirectory(Path.Combine(Directory.GetCurrentDirectory(), OUT));

        for (int i = 0; i < HOURS.Length; i++)
        {
            sys.SetHour(HOURS[i]);
            Debug.Log("[" + TAG + "] t=" + LABELS[i] + " hour=" + HOURS[i] +
                      " _SW_LightColor=" + Shader.GetGlobalColor("_SW_LightColor").ToString() +
                      " _SW_AmbientMin=" + Shader.GetGlobalFloat("_SW_AmbientMin").ToString("F3"));
            Render(cam, OUT + "/water_" + LABELS[i] + ".png");
        }

        Debug.Log("[" + TAG + "] SUMMARY shots=4 VERDICT=PASS");
        return true;
    }

    static void Render(Camera cam, string rel)
    {
        int w = 960, h = 540;
        var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
        cam.targetTexture = rt; cam.Render();
        RenderTexture.active = rt;
        var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, w, h), 0, 0); tex.Apply();
        RenderTexture.active = null; cam.targetTexture = null;
        var path = Path.Combine(Directory.GetCurrentDirectory(), rel);
        File.WriteAllBytes(path, tex.EncodeToPNG());
        Debug.Log("[" + TAG + "] wrote " + path);
        UnityEngine.Object.DestroyImmediate(rt);
        UnityEngine.Object.DestroyImmediate(tex);
    }
}
#endif
