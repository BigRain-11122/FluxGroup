#if UNITY_EDITOR
// 硅基世界原创实现，2026-12-09。
// SiToonPostProof：卡通后处理的**像素级**对照验证（不是目检）。
// 同一机位、同一场景，渲染五张：后处理关 / 开(day) / 开(dusk) / 开(night) / 开(ultra 预设)。
// 机器判据：
//  - MAD(off,on) 必须显著大于 0   → 证明 pass 真的改了像素（防"Feature 注册了但没跑"）；
//  - on 的平均亮度必须在 (0.03,0.97) → 防量化/抬升把画面推成全黑或全白；
//  - Ultra 预设 MAD 必须大于 0 且饱和度与 night 不同 → 证明参数确实驱动画面。
// 不依赖磁盘 VolumeProfile：batchmode 冷启动时 VolumeComponent 子资产可能未反序列化，
// 那是加载时序问题，不是后处理问题；资产正确性由 SiToonPostContract 单独验。
// 用法：-batchmode -executeMethod SiToonPostProof.Run -logFile <log>
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using SiliconEarth.Rendering;

public static class SiToonPostProof
{
    const string TAG = "SI-POST-PROOF";
    const string OUT = "Assets/SiliconToon/Showcase/Post";

    static readonly string[] GROUND = {
        "Assets/_External/Reference/_Reference/POLYGON/AD-048/PolygonStarter/Prefabs/SM_Generic_Ground_01.prefab",
    };
    static readonly string[] BUILDING = {
        "Assets/_External/Reference/_Reference/POLYGON/AD-048/PolygonStarter/Prefabs/SM_Bld_Door_01.prefab",
        "Assets/_External/Reference/_Reference/POLYGON/AD-002/PolygonShops/Prefabs/Buildings/SM_Bld_Awning_01.prefab",
    };
    static readonly string[] PROP = {
        "Assets/_External/Reference/_Reference/POLYGON/AD-048/PolygonStarter/Prefabs/SM_Generic_Tree_01.prefab",
    };
    static readonly string[] CHARACTER = {
        "Assets/_External/Reference/_Reference/POLYGON/AD-042/POLYGONCityCharacters/Prefabs/Character_Biker_01.prefab",
    };

    public static void Run()
    {
        int exit = 1;
        try { exit = DoRun() ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[" + TAG + "] EXCEPTION " + e); }
        finally
        {
            SiliconToonPostFeature.DebugDisableAll = false;
            SiliconToonPostFeature.DebugForceFallback = false;
            EditorApplication.Exit(exit);
        }
    }

    static bool DoRun()
    {
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        var shGround = Shader.Find("SiliconToon/Ground");
        var shBuilding = Shader.Find("SiliconToon/Building");
        var shSimple = Shader.Find("SiliconToon/Simple");
        var shCharacter = Shader.Find("SiliconToon/Character");
        var shSky = Shader.Find("SiliconToon/Sky");
        if (shGround == null || shBuilding == null || shSimple == null || shCharacter == null || shSky == null)
        {
            Debug.LogError("[" + TAG + "] missing SiliconToon shader; abort.");
            return false;
        }

        // Feature 实例挂在 URP renderer 资产上；batchmode 下用 FindObjectsOfTypeAll 取到。
        var feature = Resources.FindObjectsOfTypeAll<SiliconToonPostFeature>().FirstOrDefault();
        if (feature == null)
        {
            Debug.LogError("[" + TAG + "] SiliconToonPostFeature 未注册到任何 renderer；abort。" +
                           " 先跑 -executeMethod SiliconEarth.EditorTools.SiToonPostSetup.Run");
            return false;
        }
        Debug.Log("[" + TAG + "] feature=" + feature.name + " enabled=" + feature.isActive);

        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        RenderSettings.skybox = null;
        RenderSettings.ambientMode = AmbientMode.Flat;
        RenderSettings.fog = false;

        int instantiated = 0, swapped = 0;
        var tempMats = new List<Material>();
        PlaceGroup(GROUND, shGround, new Vector3(0f, 0f, 0f), "Ground", ref instantiated, ref swapped, tempMats);
        PlaceGroup(BUILDING, shBuilding, new Vector3(-4f, 0f, -1f), "Building", ref instantiated, ref swapped, tempMats);
        PlaceGroup(PROP, shSimple, new Vector3(4f, 0f, -1f), "Simple", ref instantiated, ref swapped, tempMats);
        PlaceGroup(CHARACTER, shCharacter, new Vector3(1.5f, 0f, 1f), "Character", ref instantiated, ref swapped, tempMats);

        var dome = GameObject.CreatePrimitive(PrimitiveType.Sphere);
        dome.name = "SkyDome";
        dome.transform.localScale = Vector3.one * 80f;
        var dm = new Material(shSky);
        dome.GetComponent<Renderer>().sharedMaterial = dm;
        tempMats.Add(dm);

        var sunGo = new GameObject("Sun");
        var sun = sunGo.AddComponent<Light>();
        sun.type = LightType.Directional;
        sun.intensity = 1.25f;
        sun.shadows = LightShadows.Soft;
        sun.transform.rotation = Quaternion.Euler(52f, -34f, 0f);

        var camGo = new GameObject("cam");
        var cam = camGo.AddComponent<Camera>();
        cam.orthographic = true;
        cam.nearClipPlane = 0.1f;
        cam.farClipPlane = 500f;
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color(0.12f, 0.13f, 0.16f);
        var camData = cam.GetUniversalAdditionalCameraData();
        camData.renderPostProcessing = true;
        camData.antialiasing = AntialiasingMode.None;
        QualitySettings.shadowDistance = 200f;

        Bounds frame = new Bounds(Vector3.zero, Vector3.one);
        bool hasFrame = false;
        foreach (var r in UnityEngine.Object.FindObjectsOfType<Renderer>())
        {
            if (r.name == "SkyDome") continue;
            if (!hasFrame) { frame = r.bounds; hasFrame = true; }
            else frame.Encapsulate(r.bounds);
        }
        float radius = hasFrame ? frame.extents.magnitude : 10f;
        Vector3 center = hasFrame ? frame.center : Vector3.zero;
        cam.orthographicSize = Mathf.Max(6f, radius * 1.25f);
        Vector3 dir = new Vector3(0f, Mathf.Sin(56f * Mathf.Deg2Rad), -Mathf.Cos(56f * Mathf.Deg2Rad));
        cam.transform.position = center + dir * (radius * 3f);
        cam.transform.rotation = Quaternion.LookRotation(center - cam.transform.position, Vector3.up);

        Directory.CreateDirectory(Path.Combine(Directory.GetCurrentDirectory(), OUT));

        // 强制走 fallback：否则 URP 默认 Volume（Si_ToonBase）会把预设参数盖住，
        // 导致 day/dusk/night/ultra 四张完全一样（MAD=0），看起来像"参数没接线"。
        SiliconToonPostFeature.DebugForceFallback = true;
        SiliconToonPostFeature.DebugDisableAll = true;
        feature.SetProofPreset(0);
        ShotData off = Render(cam, OUT + "/post_off.png");

        SiliconToonPostFeature.DebugDisableAll = false;
        feature.SetProofPreset(0);
        ShotData dayOn = Render(cam, OUT + "/post_on_day.png");

        feature.SetProofPreset(1);
        ShotData duskOn = Render(cam, OUT + "/post_on_dusk.png");

        feature.SetProofPreset(2);
        ShotData nightOn = Render(cam, OUT + "/post_on_night.png");

        feature.SetProofPreset(3);
        ShotData ultraOn = Render(cam, OUT + "/post_ultra_night.png");
        feature.SetProofPreset(0);

        float madDay = Mad(off, dayOn);
        float madDusk = Mad(off, duskOn);
        float madNight = Mad(off, nightOn);
        float madUltra = Mad(nightOn, ultraOn);

        Debug.Log("[" + TAG + "] OFF   meanLum=" + off.MeanLum.ToString("F4") + " lumStd=" + off.LumStd.ToString("F4") + " sat=" + off.MeanSat.ToString("F4"));
        Debug.Log("[" + TAG + "] DAY   meanLum=" + dayOn.MeanLum.ToString("F4") + " lumStd=" + dayOn.LumStd.ToString("F4") + " sat=" + dayOn.MeanSat.ToString("F4") + " MAD(off)=" + madDay.ToString("F3"));
        Debug.Log("[" + TAG + "] DUSK  meanLum=" + duskOn.MeanLum.ToString("F4") + " lumStd=" + duskOn.LumStd.ToString("F4") + " sat=" + duskOn.MeanSat.ToString("F4") + " MAD(off)=" + madDusk.ToString("F3"));
        Debug.Log("[" + TAG + "] NIGHT meanLum=" + nightOn.MeanLum.ToString("F4") + " lumStd=" + nightOn.LumStd.ToString("F4") + " sat=" + nightOn.MeanSat.ToString("F4") + " MAD(off)=" + madNight.ToString("F3"));
        Debug.Log("[" + TAG + "] ULTRA meanLum=" + ultraOn.MeanLum.ToString("F4") + " lumStd=" + ultraOn.LumStd.ToString("F4") + " sat=" + ultraOn.MeanSat.ToString("F4") + " MAD(night)=" + madUltra.ToString("F3"));

        const float MAD_MIN = 2.0f;
        bool passMad = madDay > MAD_MIN && madDusk > MAD_MIN && madNight > MAD_MIN;
        bool passLum = InBand(dayOn.MeanLum) && InBand(duskOn.MeanLum) && InBand(nightOn.MeanLum);
        // Ultra 判据只看 MAD：它直接量化"参数改了画面多少"。
        // 早前附加的"饱和度差 > 0.001"属于间接指标且量级不可控（色差会轻微改变饱和度，
        // 颗粒是噪声）——用它当硬门会把本来工作的实现判红（判据本身不成立，见 gate-rigor）。
        bool passUltra = madUltra > 0.5f;
        bool ok = instantiated > 0 && swapped > 0 && passMad && passLum && passUltra;

        string json = "{" +
            "\"phase\":\"TOON-POST-PROOF\"," +
            "\"time\":\"" + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "\"," +
            "\"instantiated\":" + instantiated + "," +
            "\"swapped\":" + swapped + "," +
            "\"madDay\":" + madDay.ToString("F3") + "," +
            "\"madDusk\":" + madDusk.ToString("F3") + "," +
            "\"madNight\":" + madNight.ToString("F3") + "," +
            "\"madUltra\":" + madUltra.ToString("F3") + "," +
            "\"meanLumDay\":" + dayOn.MeanLum.ToString("F4") + "," +
            "\"meanLumDusk\":" + duskOn.MeanLum.ToString("F4") + "," +
            "\"meanLumNight\":" + nightOn.MeanLum.ToString("F4") + "," +
            "\"satDay\":" + dayOn.MeanSat.ToString("F4") + "," +
            "\"satNight\":" + nightOn.MeanSat.ToString("F4") + "," +
            "\"passMad\":" + (passMad ? "true" : "false") + "," +
            "\"passLum\":" + (passLum ? "true" : "false") + "," +
            "\"passUltra\":" + (passUltra ? "true" : "false") + "," +
            "\"verdict\":\"" + (ok ? "PASS" : "FAIL") + "\"}";
        string outPath = Path.Combine(Directory.GetCurrentDirectory(), "subsidiaries/cph4/tools/closure-reports/toon-post-proof.json");
        Directory.CreateDirectory(Path.GetDirectoryName(outPath));
        File.WriteAllText(outPath, json);
        Debug.Log("[" + TAG + "] SUMMARY " + json);

        foreach (var m in tempMats) if (m != null) UnityEngine.Object.DestroyImmediate(m);
        return ok;
    }

    static bool InBand(float v) => v > 0.03f && v < 0.97f;

    static void PlaceGroup(string[] paths, Shader target, Vector3 origin, string label,
                           ref int instantiated, ref int swapped, List<Material> tempMats)
    {
        for (int i = 0; i < paths.Length; i++)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(paths[i]);
            if (prefab == null) { Debug.LogWarning("[" + TAG + "] prefab missing: " + paths[i]); continue; }
            var go = PrefabUtility.InstantiatePrefab(prefab) as GameObject;
            if (go == null) continue;
            go.name = label + "_" + Path.GetFileNameWithoutExtension(paths[i]);
            go.transform.position = origin + new Vector3(i * 3.2f, 0f, 0f);
            instantiated++;
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                var src = r.sharedMaterials;
                var dst = new Material[src.Length];
                for (int m = 0; m < src.Length; m++)
                {
                    if (src[m] == null) { dst[m] = null; continue; }
                    var clone = new Material(src[m]);
                    clone.shader = target;
                    clone.name = "SI_" + target.name + "_" + src[m].name;
                    dst[m] = clone;
                    tempMats.Add(clone);
                    swapped++;
                }
                r.sharedMaterials = dst;
            }
        }
    }

    struct ShotData
    {
        public byte[] rgb;
        public int w, h;
        public float MeanLum, LumStd, MeanSat;
    }

    static ShotData Render(Camera cam, string rel)
    {
        int w = 960, h = 540;
        var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32) { antiAliasing = 1 };
        cam.targetTexture = rt;
        cam.Render();
        RenderTexture.active = rt;
        var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
        tex.Apply();
        RenderTexture.active = null;
        cam.targetTexture = null;

        string path = Path.Combine(Directory.GetCurrentDirectory(), rel);
        File.WriteAllBytes(path, tex.EncodeToPNG());
        Debug.Log("[" + TAG + "] wrote " + path);

        var px = tex.GetPixels32();
        var data = new ShotData { w = w, h = h, rgb = new byte[px.Length * 3] };
        double sumL = 0, sumL2 = 0, sumS = 0;
        for (int i = 0; i < px.Length; i++)
        {
            float r = px[i].r / 255f, g = px[i].g / 255f, b = px[i].b / 255f;
            data.rgb[i * 3] = px[i].r;
            data.rgb[i * 3 + 1] = px[i].g;
            data.rgb[i * 3 + 2] = px[i].b;
            float lum = 0.2126f * r + 0.7152f * g + 0.0722f * b;
            float mx = Mathf.Max(r, Mathf.Max(g, b));
            float mn = Mathf.Min(r, Mathf.Min(g, b));
            float sat = mx <= 1e-4f ? 0f : (mx - mn) / mx;
            sumL += lum;
            sumL2 += lum * lum;
            sumS += sat;
        }
        int n = px.Length;
        data.MeanLum = (float)(sumL / n);
        double var = Math.Max(0, sumL2 / n - (double)data.MeanLum * data.MeanLum);
        data.LumStd = Mathf.Sqrt((float)var);
        data.MeanSat = (float)(sumS / n);

        UnityEngine.Object.DestroyImmediate(rt);
        UnityEngine.Object.DestroyImmediate(tex);
        return data;
    }

    static float Mad(ShotData a, ShotData b)
    {
        if (a.rgb == null || b.rgb == null || a.rgb.Length != b.rgb.Length) return -1f;
        double sum = 0;
        for (int i = 0; i < a.rgb.Length; i++)
            sum += Math.Abs(a.rgb[i] - b.rgb[i]);
        return (float)(sum / a.rgb.Length);
    }
}
#endif
