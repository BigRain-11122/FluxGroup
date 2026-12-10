#if UNITY_EDITOR
// 硅基世界原创编辑器工具，2026-12-08。用真实 POLYGON prefab 验证 SiliconToon 卡通 PBR 体系。
// 不碰生产场景：新建空场景 → 实例化 POLYGON 建筑/地表/道具/角色 → 克隆材质并把 shader 换成
// SiliconToon 对应分支（属性名与 URP/Lit 一致，换 shader 保留贴图/颜色/数值）→ 同机位渲染昼夜 4 张。
// 用法：-batchmode -executeMethod SiToonPolygonProof.Run -logFile <log>
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using SiliconEarth.Weather;

public static class SiToonPolygonProof
{
    const string TAG = "SI-POLY-PROOF";
    const string OUT = "Assets/SiliconToon/Showcase/Polygon";

    // 路径来自 subsidiaries/cph4/tools/silicon-toon-scene-audit.md §6，已逐一核实存在。
    static readonly string[] GROUND = {
        "Assets/_External/Reference/_Reference/POLYGON/AD-048/PolygonStarter/Prefabs/SM_Generic_Ground_01.prefab",
        "Assets/_External/Reference/_Reference/POLYGON/AD-048/PolygonStarter/Prefabs/SM_Generic_Ground_Flat_01.prefab",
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

        Shader shGround = Shader.Find("SiliconToon/Ground");
        Shader shBuilding = Shader.Find("SiliconToon/Building");
        Shader shSimple = Shader.Find("SiliconToon/Simple");
        Shader shCharacter = Shader.Find("SiliconToon/Character");
        Shader shSky = Shader.Find("SiliconToon/Sky");
        if (shGround == null || shBuilding == null || shSimple == null || shCharacter == null || shSky == null)
        {
            Debug.LogError("[" + TAG + "] missing shader; abort.");
            return false;
        }

        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        RenderSettings.skybox = null;
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
        RenderSettings.fog = false;

        int instantiated = 0, skipped = 0, swapped = 0;
        var tempMats = new List<Material>();

        // 地表放中央；建筑/道具/角色分列，保证一张俯视图能看到四类分支。
        // 所有 prefab 保持原始尺度（POLYGON 套件已按真实米制建模），不再放大地表吞掉主体。
        PlaceGroup(GROUND, shGround, new Vector3(0f, 0f, 0f), 1f, "Ground", ref instantiated, ref skipped, ref swapped, tempMats);
        PlaceGroup(BUILDING, shBuilding, new Vector3(-4f, 0f, -1f), 1f, "Building", ref instantiated, ref skipped, ref swapped, tempMats);
        PlaceGroup(PROP, shSimple, new Vector3(4f, 0f, -1f), 1f, "Simple", ref instantiated, ref skipped, ref swapped, tempMats);
        PlaceGroup(CHARACTER, shCharacter, new Vector3(1.5f, 0f, 1f), 1f, "Character", ref instantiated, ref skipped, ref swapped, tempMats);

        // 天空穹顶（反面球，T0 Unlit）。
        var dome = GameObject.CreatePrimitive(PrimitiveType.Sphere);
        dome.name = "SkyDome"; dome.transform.localScale = Vector3.one * 80f;
        var dm = new Material(shSky);
        dome.GetComponent<Renderer>().sharedMaterial = dm;
        tempMats.Add(dm);

        // 天气系统 + 主光。
        var host = new GameObject("WeatherSystem");
        var sys = host.AddComponent<SiliconWeatherSystem>();
        sys.cycleSeconds = 240f; sys.autoAdvance = false;
        var sun = new GameObject("Sun").AddComponent<Light>();
        sun.type = LightType.Directional; sun.intensity = 1.2f; sun.shadows = LightShadows.Soft;
        sys.targetSunLight = sun;

        // 按实例化物体的真实包围盒自动取景（固定 56° 正交俯视，与 ART-DIRECTION 一致）。
        // 不用硬编码机位——POLYGON 各 prefab 原生尺寸差异大，硬编码会让主体出框。
        var camGo = new GameObject("cam");
        var cam = camGo.AddComponent<Camera>();
        cam.orthographic = true;
        cam.nearClipPlane = 0.1f; cam.farClipPlane = 500f;
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color(0.1f, 0.1f, 0.12f);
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
        Debug.Log("[" + TAG + "] frame center=" + center + " radius=" + radius.ToString("F2") +
                  " orthoSize=" + cam.orthographicSize.ToString("F2"));

        Directory.CreateDirectory(Path.Combine(Directory.GetCurrentDirectory(), OUT));

        for (int i = 0; i < HOURS.Length; i++)
        {
            sys.SetHour(HOURS[i]);
            Debug.Log("[" + TAG + "] t=" + LABELS[i] + " hour=" + HOURS[i] +
                      " _SW_AmbientMin=" + Shader.GetGlobalFloat("_SW_AmbientMin").ToString("F3") +
                      " _SW_LightColor=" + Shader.GetGlobalColor("_SW_LightColor").ToString());
            Render(cam, OUT + "/polygon_" + LABELS[i] + ".png");
        }

        // 清理运行时克隆材质，避免污染资产库。
        foreach (var m in tempMats)
            if (m != null) UnityEngine.Object.DestroyImmediate(m);

        Debug.Log("[" + TAG + "] SUMMARY instantiated=" + instantiated + " skipped=" + skipped +
                  " swapped=" + swapped + " shots=4 VERDICT=" + (instantiated > 0 && swapped > 0 ? "PASS" : "FAIL"));
        return instantiated > 0 && swapped > 0;
    }

    static void PlaceGroup(string[] paths, Shader target, Vector3 origin, float scale,
                           string label, ref int instantiated, ref int skipped, ref int swapped,
                           List<Material> tempMats)
    {
        for (int i = 0; i < paths.Length; i++)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(paths[i]);
            if (prefab == null)
            {
                Debug.LogWarning("[" + TAG + "] prefab missing: " + paths[i]);
                skipped++;
                continue;
            }
            var go = PrefabUtility.InstantiatePrefab(prefab) as GameObject;
            if (go == null) { skipped++; continue; }
            go.name = label + "_" + Path.GetFileNameWithoutExtension(paths[i]);
            go.transform.position = origin + new Vector3(i * 3.2f, 0f, 0f);
            go.transform.localScale = Vector3.one * scale;
            instantiated++;

            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                var src = r.sharedMaterials;
                var dst = new Material[src.Length];
                for (int m = 0; m < src.Length; m++)
                {
                    if (src[m] == null) { dst[m] = src[m]; continue; }
                    var clone = new Material(src[m]);           // 克隆，不动 prefab/磁盘 .mat
                    clone.shader = target;                      // 同名属性自动保留：BaseMap/BaseColor/BumpMap/…/Smoothness
                    clone.name = "SI_" + target.name + "_" + src[m].name;
                    dst[m] = clone;
                    tempMats.Add(clone);
                    swapped++;
                }
                r.sharedMaterials = dst;
            }
            Debug.Log("[" + TAG + "] placed " + label + " <- " + paths[i]);
        }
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
