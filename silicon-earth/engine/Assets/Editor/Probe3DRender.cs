#if UNITY_EDITOR
// Probe3DRender · 把 Assets/_External/Probes/Probe3D 下的生成模型按 PBR（Standard）装好，渲两张对比图。
// 只做这几件事：贴图导入设置 → 建材质（Standard + MetallicGloss/Normal）→ 摆一排 → 打三灯 → 渲图 → 报面数。
// 用法（无头）：
//   Tuanjie.exe -batchmode -projectPath <proj> -executeMethod Probe3DRender.Run -logFile <log>
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class Probe3DRender
{
    class Item { public string name; public string dir; }

    static readonly Item[] ITEMS = {
        new Item { name = "kiosk",         dir = "Assets/_External/Probes/Probe3D/kiosk" },
        new Item { name = "roof-full",     dir = "Assets/_External/Probes/Probe3D/roof-full" },
        new Item { name = "roof-generator",dir = "Assets/_External/Probes/Probe3D/roof-generator" },
        new Item { name = "roof-fans",     dir = "Assets/_External/Probes/Probe3D/roof-fans" },
    };

    [MenuItem("Probe3D/Render hero (batch)")]
    public static void RunHero()
    {
        int exit = 1;
        try { exit = DoHero() ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[Probe3D] HERO EXCEPTION " + e); }
        finally { EditorApplication.Exit(exit); }
    }

    // 整场景"目标效果图"对齐：等角、暖主光、白底、软阴影
    static bool DoHero()
    {
        const string dir = "Assets/_External/Probes/Probe3D/scene";
        Debug.Log("[Probe3D] hero start");
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        RenderSettings.skybox = null;
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
        RenderSettings.ambientLight = new Color(0.62f, 0.63f, 0.66f);   // 目标图是白底亮环境
        RenderSettings.fog = false;

        FixTextureSettings(dir);
        var mat = BuildMaterial(dir, "scene");
        var it = new Item { name = "scene", dir = dir };
        var go = Spawn(it, mat);
        if (go == null) { Debug.LogError("[Probe3D] scene fbx missing"); return false; }

        var b0 = MeshBounds(go);
        float longest = Mathf.Max(b0.size.x, Mathf.Max(b0.size.y, b0.size.z));
        if (longest < 0.0001f) return false;
        float k = 3.2f / longest;
        var s0 = go.transform.localScale;
        go.transform.localScale = s0 * k;
        var pos = new Vector3(-b0.center.x * k, -b0.min.y * k, -b0.center.z * k);
        go.transform.position = pos;
        var bounds = new Bounds(b0.center * k + pos, b0.size * k);
        Debug.Log(string.Format("[Probe3D] hero bounds size={0} center={1}", bounds.size, bounds.center));

        // 白底 + 接影地面
        var ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
        ground.transform.localScale = new Vector3(6f, 1f, 6f);
        var gm = new Material(Shader.Find("Standard"));
        gm.color = new Color(0.96f, 0.96f, 0.97f);
        gm.SetFloat("_Glossiness", 0.05f);
        ground.GetComponent<Renderer>().sharedMaterial = gm;

        // 目标图的光：左上偏前的暖主光 + 右侧冷补光
        var key = new GameObject("key").AddComponent<Light>();
        key.type = LightType.Directional; key.intensity = 1.25f;
        key.color = new Color(1f, 0.95f, 0.86f);
        key.transform.rotation = Quaternion.Euler(48f, -38f, 0f);
        key.shadows = LightShadows.Soft; key.shadowStrength = 0.55f;
        var fill = new GameObject("fill").AddComponent<Light>();
        fill.type = LightType.Directional; fill.intensity = 0.42f;
        fill.color = new Color(0.78f, 0.86f, 1f);
        fill.transform.rotation = Quaternion.Euler(20f, 135f, 0f);

        var cam = new GameObject("cam").AddComponent<Camera>();
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color(1f, 1f, 1f);
        cam.orthographic = true;
        cam.nearClipPlane = 0.05f; cam.farClipPlane = 300f;
        QualitySettings.shadowDistance = 60f;

        float radius = 0.5f * Mathf.Sqrt(bounds.size.x * bounds.size.x + bounds.size.y * bounds.size.y + bounds.size.z * bounds.size.z);
        // 四个方位都渲：单图生成的"正面"不一定朝哪儿，选最像目标图的那个
        for (int i = 0; i < 4; i++)
            ShotSphere(cam, Quaternion.Euler(32f, -45f + i * 90f, 0f), bounds.center, radius,
                       "Build/probe3d/hero-az" + (i * 90) + ".png", 1400, 1400);
        ShotSphere(cam, Quaternion.Euler(26f, -30f, 0f), bounds.center, radius,
                   "Build/probe3d/hero-close.png", 1600, 1200);
        Debug.Log("[Probe3D] hero done");
        return true;
    }

    // 用外接球定画幅：任何转角都框得下，不会切角
    static void ShotSphere(Camera cam, Quaternion rot, Vector3 center, float radius, string rel, int w, int h)
    {
        float aspect = (float)w / h;
        cam.aspect = aspect;
        cam.orthographicSize = Mathf.Max(radius * 1.06f, radius * 1.06f / aspect);
        cam.transform.rotation = rot;
        cam.transform.position = center - rot * Vector3.forward * 60f;
        cam.transform.LookAt(center);

        var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32) { antiAliasing = 8 };
        cam.targetTexture = rt;
        cam.Render();
        RenderTexture.active = rt;
        var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
        tex.Apply();
        RenderTexture.active = null;
        cam.targetTexture = null;
        var outPath = Path.Combine(Directory.GetCurrentDirectory(), rel);
        Directory.CreateDirectory(Path.GetDirectoryName(outPath));
        File.WriteAllBytes(outPath, tex.EncodeToPNG());
        Debug.Log("[Probe3D] wrote " + outPath);
        UnityEngine.Object.DestroyImmediate(rt);
        UnityEngine.Object.DestroyImmediate(tex);
    }

    [MenuItem("Probe3D/Render gallery (batch)")]
    public static void RunGallery()
    {
        int exit = 1;
        try { exit = DoGallery() ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[Probe3D] GALLERY EXCEPTION " + e); }
        finally { EditorApplication.Exit(exit); }
    }

    // 遍历 Assets/_External/Probes/Probe3D 下每个模型目录：白底、暖主光、等角，各渲一张整体 + 一张近景看 PBR
    static bool DoGallery()
    {
        Debug.Log("[Probe3D] gallery start");
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        string root = "Assets/_External/Probes/Probe3D";
        var dirs = Directory.GetDirectories(root);
        Array.Sort(dirs);
        int n = 0;
        foreach (var rawDir in dirs)
        {
            var dir = rawDir.Replace('\\', '/');
            string name = Path.GetFileName(dir);
            if (name.StartsWith("_")) continue;
            if (Directory.GetFiles(dir, "*.fbx").Length == 0) { Debug.Log("[Probe3D] skip " + name); continue; }

            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            RenderSettings.skybox = null;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(0.62f, 0.63f, 0.66f);
            RenderSettings.fog = false;

            FixTextureSettings(dir);
            var mat = BuildMaterial(dir, name);
            var go = Spawn(new Item { name = name, dir = dir }, mat);
            if (go == null) { Debug.LogError("[Probe3D] spawn failed " + name); continue; }

            var b0 = MeshBounds(go);
            float longest = Mathf.Max(b0.size.x, Mathf.Max(b0.size.y, b0.size.z));
            if (longest < 0.0001f) continue;
            float k = 3.2f / longest;
            var s0 = go.transform.localScale;
            go.transform.localScale = s0 * k;
            var pos = new Vector3(-b0.center.x * k, -b0.min.y * k, -b0.center.z * k);
            go.transform.position = pos;
            var bounds = new Bounds(b0.center * k + pos, b0.size * k);

            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
            ground.transform.localScale = new Vector3(6f, 1f, 6f);
            var gm = new Material(Shader.Find("Standard"));
            gm.color = new Color(0.96f, 0.96f, 0.97f);
            gm.SetFloat("_Glossiness", 0.05f);
            ground.GetComponent<Renderer>().sharedMaterial = gm;

            var key = new GameObject("key").AddComponent<Light>();
            key.type = LightType.Directional; key.intensity = 1.25f;
            key.color = new Color(1f, 0.95f, 0.86f);
            key.transform.rotation = Quaternion.Euler(48f, -38f, 0f);
            key.shadows = LightShadows.Soft; key.shadowStrength = 0.55f;
            var fill = new GameObject("fill").AddComponent<Light>();
            fill.type = LightType.Directional; fill.intensity = 0.42f;
            fill.color = new Color(0.78f, 0.86f, 1f);
            fill.transform.rotation = Quaternion.Euler(20f, 135f, 0f);

            var cam = new GameObject("cam").AddComponent<Camera>();
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = Color.white;
            cam.orthographic = true;
            cam.nearClipPlane = 0.05f; cam.farClipPlane = 300f;
            QualitySettings.shadowDistance = 60f;

            float radius = 0.5f * Mathf.Sqrt(bounds.size.x * bounds.size.x + bounds.size.y * bounds.size.y + bounds.size.z * bounds.size.z);
            ShotSphere(cam, Quaternion.Euler(32f, -45f, 0f), bounds.center, radius, "Build/probe3d/gallery-" + name + ".png", 1200, 1200);
            ShotSphere(cam, Quaternion.Euler(22f, -38f, 0f), bounds.center, radius * 0.62f, "Build/probe3d/pbr-" + name + ".png", 1400, 1050);
            n++;
        }
        Debug.Log("[Probe3D] gallery done, models=" + n);
        return n > 0;
    }

    [MenuItem("Probe3D/Render (batch)")]
    public static void Run()
    {
        int exit = 1;
        try { exit = DoRun() ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[Probe3D] EXCEPTION " + e); }
        finally { EditorApplication.Exit(exit); }
    }

    static bool DoRun()
    {
        Debug.Log("[Probe3D] start");
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        RenderSettings.skybox = null;
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
        RenderSettings.ambientLight = new Color(0.32f, 0.34f, 0.38f);
        RenderSettings.fog = false;

        var created = new List<GameObject>();
        var placed = new List<Bounds>();      // 解析算出来的世界包围盒（不读 Transform 缓存）
        float x = 0f;
        foreach (var it in ITEMS)
        {
            FixTextureSettings(it.dir);
            var mat = BuildMaterial(it.dir, it.name);
            var go = Spawn(it, mat);
            if (go == null) { Debug.LogError("[Probe3D] spawn failed: " + it.name); return false; }
            // 按最长边归一（扁平件按高度归一会变得巨宽）
            var b0 = MeshBounds(go);
            float longest = Mathf.Max(b0.size.x, Mathf.Max(b0.size.y, b0.size.z));
            if (longest < 0.0001f) { Debug.LogError("[Probe3D] empty bounds: " + it.name); return false; }
            float k = Mathf.Clamp(2.2f / longest, 0.0001f, 1000f);
            // 关键：FBX 预制的根节点自带导入缩放（本例是 100），必须"乘"上去，不能覆盖——
            // 第一版直接赋值 = 把 100 抹成 1，模型当场缩成 0.02，渲染出来只剩几个点。
            var s0 = go.transform.localScale;
            go.transform.localScale = s0 * k;
            float w = b0.size.x * k;
            var pos = new Vector3(x - b0.center.x * k, -b0.min.y * k, -b0.center.z * k);
            go.transform.position = pos;
            Debug.Log(string.Format("[Probe3D] {0} rawSize={1} k={2:F3} width={3:F2} pos={4}", it.name, b0.size, k, w, pos));
            placed.Add(new Bounds(b0.center * k + pos, b0.size * k));
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
                Debug.Log(string.Format("[Probe3D]   after-place {0} lossyScale={1} bounds={2}", r.name, r.transform.lossyScale, r.bounds.size));
            x += Mathf.Max(w, 1.8f) + 1.1f;
            created.Add(go);
        }

        var ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
        ground.name = "ground";
        ground.transform.localScale = new Vector3(6f, 1f, 6f);
        var gm = new Material(Shader.Find("Standard"));
        gm.color = new Color(0.20f, 0.21f, 0.23f);
        gm.SetFloat("_Glossiness", 0.15f);
        ground.GetComponent<Renderer>().sharedMaterial = gm;

        // 三灯：主光偏暖、补光偏冷、轮廓光压背面
        var key = new GameObject("key").AddComponent<Light>();
        key.type = LightType.Directional; key.intensity = 1.15f;
        key.color = new Color(1f, 0.96f, 0.90f);
        key.transform.rotation = Quaternion.Euler(42f, -35f, 0f);
        var fill = new GameObject("fill").AddComponent<Light>();
        fill.type = LightType.Directional; fill.intensity = 0.35f;
        fill.color = new Color(0.72f, 0.82f, 1f);
        fill.transform.rotation = Quaternion.Euler(18f, 130f, 0f);
        var rim = new GameObject("rim").AddComponent<Light>();
        rim.type = LightType.Directional; rim.intensity = 0.65f;
        rim.color = new Color(0.86f, 0.90f, 1f);
        rim.transform.rotation = Quaternion.Euler(-25f, 15f, 0f);

        var cam = new GameObject("cam").AddComponent<Camera>();
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color(0.10f, 0.11f, 0.13f);
        cam.orthographic = true;                 // 正交：不受焦距/距离猜测影响，排布多宽就框多宽
        cam.nearClipPlane = 0.05f;
        cam.farClipPlane = 200f;

        // 全部实例的真实包围盒：用放置时算好的解析值，不读 Transform/Renderer 缓存（批处理里它们不会及时刷新）
        Bounds all = placed[0];
        for (int i = 1; i < placed.Count; i++) all.Encapsulate(placed[i]);
        Debug.Log(string.Format("[Probe3D] scene bounds size={0} center={1}", all.size, all.center));

        // 全景一张（四件并排）
        Shot(cam, Quaternion.Euler(20f, -30f, 0f), all.center,
             Mathf.Max(all.size.x, all.size.z) * 0.5f, all.size.y * 0.5f, "Build/probe3d/shot-34.png", 1920, 1080);

        // 单件各两张：3/4 与侧面，框满、看得清 PBR 细节
        for (int i = 0; i < created.Count; i++)
        {
            for (int j = 0; j < created.Count; j++) created[j].SetActive(j == i);
            var b = placed[i];
            float half = Mathf.Max(b.size.x, Mathf.Max(b.size.y, b.size.z)) * 0.5f;
            Shot(cam, Quaternion.Euler(22f, -35f, 0f), b.center, half, half,
                 "Build/probe3d/" + ITEMS[i].name + "-a.png", 1200, 900);
            Shot(cam, Quaternion.Euler(8f, 90f, 0f), b.center, half, half,
                 "Build/probe3d/" + ITEMS[i].name + "-b.png", 1200, 900);
        }
        for (int j = 0; j < created.Count; j++) created[j].SetActive(true);

        Debug.Log("[Probe3D] done");
        return true;
    }

    static void Shot(Camera cam, Quaternion rot, Vector3 center, float halfW, float halfH, string rel, int w, int h)
    {
        float aspect = (float)w / h;
        cam.aspect = aspect;
        cam.orthographicSize = Mathf.Max(halfH * 1.18f, halfW / aspect * 1.10f) + 0.05f;
        cam.transform.rotation = rot;
        cam.transform.position = center - rot * Vector3.forward * 40f;   // 正交下距离只影响裁剪
        cam.transform.LookAt(center);

        var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32) { antiAliasing = 8 };
        cam.targetTexture = rt;
        cam.Render();
        RenderTexture.active = rt;
        var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
        tex.Apply();
        RenderTexture.active = null;
        cam.targetTexture = null;
        var outPath = Path.Combine(Directory.GetCurrentDirectory(), rel);
        Directory.CreateDirectory(Path.GetDirectoryName(outPath));
        File.WriteAllBytes(outPath, tex.EncodeToPNG());
        Debug.Log("[Probe3D] wrote " + outPath);
        UnityEngine.Object.DestroyImmediate(rt);
        UnityEngine.Object.DestroyImmediate(tex);
    }

    static void FixTextureSettings(string dir)
    {
        foreach (var f in Directory.GetFiles(dir, "*.png"))
        {
            var path = f.Replace('\\', '/');
            var ti = AssetImporter.GetAtPath(path) as TextureImporter;
            if (ti == null) continue;
            var n = Path.GetFileName(path).ToLowerInvariant();
            if (n.Contains("normal"))
            {
                ti.textureType = TextureImporterType.NormalMap;
                ti.sRGBTexture = false;
            }
            else if (n.Contains("metallic") || n.Contains("roughness") || n.Contains("metallicgloss"))
            {
                ti.textureType = TextureImporterType.Default;
                ti.sRGBTexture = false;            // 线性数据，别当颜色
                ti.alphaSource = TextureImporterAlphaSource.FromInput;
            }
            else
            {
                ti.textureType = TextureImporterType.Default;
                ti.sRGBTexture = true;
            }
            ti.alphaIsTransparency = false;
            ti.mipmapEnabled = true;
            ti.maxTextureSize = 2048;
            ti.SaveAndReimport();
        }
    }

    static Material BuildMaterial(string dir, string name)
    {
        var shader = Shader.Find("Standard");
        var m = new Material(shader) { name = name + "-pbr" };
        var diff = Path.Combine(dir, "tex_diffuse.png");
        var mg = Path.Combine(dir, "tex_metallicgloss.png");
        var nrm = Path.Combine(dir, "tex_normal.png");
        if (File.Exists(diff)) m.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture2D>(diff.Replace('\\', '/')));
        if (File.Exists(mg))
        {
            m.SetTexture("_MetallicGlossMap", AssetDatabase.LoadAssetAtPath<Texture2D>(mg.Replace('\\', '/')));
            m.EnableKeyword("_METALLICGLOSSMAP");
            m.SetFloat("_Metallic", 1f);
            m.SetFloat("_Glossiness", 1f);
        }
        if (File.Exists(nrm))
        {
            m.SetTexture("_BumpMap", AssetDatabase.LoadAssetAtPath<Texture2D>(nrm.Replace('\\', '/')));
            m.EnableKeyword("_NORMALMAP");
            m.SetFloat("_BumpScale", 1f);
        }
        var assetDir = "Assets/_External/Probes/Probe3D/_materials";
        if (!Directory.Exists(assetDir)) Directory.CreateDirectory(assetDir);
        AssetDatabase.CreateAsset(m, assetDir + "/" + name + "-pbr.mat");
        return m;
    }

    static GameObject Spawn(Item it, Material mat)
    {
        var fbx = Path.Combine(it.dir, it.name + ".fbx");
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(fbx.Replace('\\', '/'));
        if (prefab == null)
        {
            // 文件名不一定与目录同名：取目录里唯一的 fbx
            var f = Directory.GetFiles(it.dir, "*.fbx");
            if (f.Length == 1) prefab = AssetDatabase.LoadAssetAtPath<GameObject>(f[0].Replace('\\', '/'));
        }
        if (prefab == null) return null;
        var go = (GameObject)UnityEngine.Object.Instantiate(prefab);
        go.name = it.name;
        int tris = 0;
        foreach (var r in go.GetComponentsInChildren<Renderer>(true))
        {
            r.sharedMaterial = mat;
            var mf = r.GetComponent<MeshFilter>();
            if (mf != null && mf.sharedMesh != null) tris += mf.sharedMesh.triangles.Length / 3;
        }
        Debug.Log(string.Format("[Probe3D] {0} triangles={1}", it.name, tris));
        return go;
    }

    static Bounds MeshBounds(GameObject go)
    {
        // 调试：把每个渲染器的真实 bounds 与父级缩放打出来，定位"模型到底是多大"
        foreach (var r in go.GetComponentsInChildren<Renderer>(true))
        {
            var s = r.transform.lossyScale;
            Debug.Log(string.Format("[Probe3D]   renderer {0} type={1} lossyScale={2} bounds={3}",
                r.name, r.GetType().Name, s, r.bounds.size));
        }
        bool has = false;
        var b = new Bounds();
        foreach (var mf in go.GetComponentsInChildren<MeshFilter>(true))
        {
            var mesh = mf.sharedMesh;
            if (mesh == null) continue;
            var mb = mesh.bounds;
            var tr = mf.transform;
            for (int i = 0; i < 8; i++)
            {
                var c = mb.center + Vector3.Scale(mb.extents,
                    new Vector3((i & 1) == 0 ? -1f : 1f, (i & 2) == 0 ? -1f : 1f, (i & 4) == 0 ? -1f : 1f));
                var wpos = tr.TransformPoint(c);
                if (!has) { b = new Bounds(wpos, Vector3.zero); has = true; }
                else b.Encapsulate(wpos);
            }
        }
        return has ? b : new Bounds(go.transform.position, Vector3.zero);
    }

    static Bounds Bounds(GameObject go)
    {
        var rs = go.GetComponentsInChildren<Renderer>(true);
        if (rs.Length == 0) return new Bounds(go.transform.position, Vector3.one);
        var b = rs[0].bounds;
        for (int i = 1; i < rs.Length; i++) b.Encapsulate(rs[i].bounds);
        return b;
    }

    static void Shot(Camera cam, Vector3 pos, Vector3 look, string rel, int w, int h)
    {
        cam.transform.position = pos;
        cam.transform.LookAt(look);
        var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
        cam.targetTexture = rt;
        cam.Render();
        RenderTexture.active = rt;
        var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
        tex.Apply();
        RenderTexture.active = null;
        cam.targetTexture = null;
        var outPath = Path.Combine(Directory.GetCurrentDirectory(), rel);
        Directory.CreateDirectory(Path.GetDirectoryName(outPath));
        File.WriteAllBytes(outPath, tex.EncodeToPNG());
        Debug.Log("[Probe3D] wrote " + outPath);
        UnityEngine.Object.DestroyImmediate(rt);
        UnityEngine.Object.DestroyImmediate(tex);
    }
}
#endif
