#if UNITY_EDITOR
// POLYGON 资产风格化改造器（2026-12-08）。
// 把 _Reference 下的 URP 格式 POLYGON 材质重建为 SiliconToon 卡通材质，贴图引用全保留。
// 不动 _Reference 原件；改造产物写 Assets/Art/PolygonToon/。仅内部原型用途。
using System;
using System.IO;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Debug = UnityEngine.Debug;

public static class PolygonToonize
{
    const string RefRoot = "Assets/_External/Reference/_Reference/POLYGON";
    const string OutRoot = "Assets/Art/PolygonToon";
    const string ScenePath = "Assets/Scenes/PolygonToonShowcase.unity";
    const string ShotPath = @"D:\FluxGroup\subsidiaries\media\StylizedTerrain\_polygon_toon_showcase.png";

    // 全8包现役候选: AD-022试点已验证, 铺开到剩余7包
    static readonly string[] Pkgs = { "AD-022","AD-021","AD-015","AD-042","AD-039","AD-010","AD-048","AD-001" };

    static int Main()
    {
        int exit = 1;
        try { exit = Do() ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[Toonize] EXCEPTION " + e); }
        finally { EditorApplication.Exit(exit); }
        return exit;
    }

    static bool Do()
    {
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        var bld = Shader.Find("SiliconToon/Building");
        var simple = Shader.Find("SiliconToon/Simple");
        if (bld == null || simple == null) { Debug.LogError("[Toonize] SiliconToon shader missing"); return false; }

        // URP 管线(与现役一致)
        var pipe = AssetDatabase.LoadAssetAtPath<UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset>("Assets/Settings/VoxelForgeURP.asset");
        if (pipe != null) { GraphicsSettings.defaultRenderPipeline = pipe; QualitySettings.renderPipeline = pipe; }

        if (!Directory.Exists(OutRoot)) Directory.CreateDirectory(OutRoot);
        int converted = 0, skipped = 0;
        foreach (var ad in Pkgs)
        {
            var dirs = Directory.GetDirectories(RefRoot + "/" + ad);
            foreach (var rawDir in dirs)
            {
                string srcDir = rawDir.Replace('\\', '/');
                string nm = Path.GetFileName(srcDir);
                string outDir = OutRoot + "/" + ad + "_" + nm;
                if (!Directory.Exists(outDir)) Directory.CreateDirectory(outDir);
                foreach (var f in Directory.GetFiles(srcDir, "*.mat", SearchOption.AllDirectories))
                {
                    string srcPath = f.Replace('\\', '/');
                    string matName = Path.GetFileNameWithoutExtension(f);
                    string dstPath = outDir + "/" + matName + ".mat";
                    // 读源材质贴图引用(纯文本解析, 不依赖旧shader加载)
                    string yaml = File.ReadAllText(srcPath);
                    string baseGuid = ExtractTexGuid(yaml, "_BaseMap") ?? ExtractTexGuid(yaml, "_MainTex");
                    string bumpGuid = ExtractTexGuid(yaml, "_BumpMap");
                    string emisGuid = ExtractTexGuid(yaml, "_EmissionMap");
                    bool hasEmission = yaml.Contains("_EMISSION") || (emisGuid != null && emisGuid != "00000000000000000000000000000000");

                    // 用引擎API重建材质(SiliconToon shader), 贴图按guid Load
                    var mat = new Material(bld) { name = matName };
                    var baseTex = LoadByGuid(baseGuid);
                    if (baseTex != null) mat.SetTexture("_BaseMap", baseTex);
                    // 纯色材质无贴图, 必须拷源色否则在新shader里是默认白块
                    var srcCol = ExtractColor(yaml, "_BaseColor") ?? ExtractColor(yaml, "_Color");
                    if (srcCol.HasValue) mat.SetColor("_BaseColor", srcCol.Value);
                    var bump = LoadByGuid(bumpGuid);
                    if (bump != null) mat.SetTexture("_BumpMap", bump);
                    if (hasEmission)
                    {
                        var em = LoadByGuid(emisGuid);
                        if (em != null) mat.SetTexture("_EmissionMap", em);
                        mat.EnableKeyword("_EMISSION");
                        mat.SetColor("_EmissionColor", new Color(1f, 0.85f, 0.55f, 1f));
                        mat.SetFloat("_SiWindowIntensity", 2.2f);
                    }
                    // 卡通风格化参数
                    mat.SetFloat("_SiBands", 4f);
                    mat.SetFloat("_SiBandSoftness", 0.06f);
                    mat.SetColor("_SiShadowTint", new Color(0.40f, 0.46f, 0.56f, 1f));
                    mat.SetColor("_SiMidTint", new Color(0.84f, 0.87f, 0.91f, 1f));
                    mat.SetFloat("_SiAmbientMin", 0.26f);
                    mat.SetFloat("_Metallic", 0f);
                    mat.SetFloat("_Smoothness", 0.35f);
                    mat.SetFloat("_Cull", 0f);
                    var existMat = AssetDatabase.LoadAssetAtPath<Material>(dstPath);
                    if (existMat != null) { EditorUtility.CopySerialized(mat, existMat); UnityEngine.Object.DestroyImmediate(mat); }
                    else AssetDatabase.CreateAsset(mat, dstPath);
                    converted++;
                }
            }
        }
        AssetDatabase.SaveAssets();
        Debug.Log("[Toonize] converted=" + converted + " skipped=" + skipped);
        if (converted == 0) return false;

        // 示范场景: 取第一个有材质的输出子目录(不硬编码包名)
        string demoDir = null;
        foreach (var d in Directory.GetDirectories(OutRoot))
            if (Directory.GetFiles(d, "*.mat").Length > 0) { demoDir = d.Replace('\\','/'); break; }
        if (demoDir != null) BuildShowcase(outDir: demoDir);
        return true;
    }

    static string ExtractTexGuid(string yaml, string prop)
    {
        var m = Regex.Match(yaml, prop + @":\s*\n\s*m_Texture:\s*\{fileID:\s*\d+,\s*guid:\s*([0-9a-fA-F]+)");
        return m.Success ? m.Groups[1].Value : null;
    }

    static Color? ExtractColor(string yaml, string prop)
    {
        // 单行格式: "- _BaseColor: {r: 0.5, g: 0.6, b: 0.7, a: 1}"
        var m = Regex.Match(yaml, @"- " + Regex.Escape(prop) + @":\s*\{r:\s*([\d.eE+-]+)\s*,\s*g:\s*([\d.eE+-]+)\s*,\s*b:\s*([\d.eE+-]+)\s*,\s*a:\s*([\d.eE+-]+)\}");
        if (!m.Success) return null;
        float r,g,b,a;
        if (!float.TryParse(m.Groups[1].Value, out r) || !float.TryParse(m.Groups[2].Value, out g)
            || !float.TryParse(m.Groups[3].Value, out b) || !float.TryParse(m.Groups[4].Value, out a)) return null;
        return new Color(r,g,b,a);
    }

    static Texture LoadByGuid(string guid)
    {
        if (string.IsNullOrEmpty(guid) || guid == "00000000000000000000000000000000") return null;
        string p = AssetDatabase.GUIDToAssetPath(guid);
        if (string.IsNullOrEmpty(p)) return null;
        return AssetDatabase.LoadAssetAtPath<Texture2D>(p);
    }

    static void BuildShowcase(string outDir)
    {
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        RenderSettings.skybox = null;
        RenderSettings.ambientMode = AmbientMode.Flat;
        RenderSettings.ambientLight = new Color(0.78f, 0.79f, 0.82f);
        var mats = new System.Collections.Generic.List<Material>();
        foreach (var f in Directory.GetFiles(outDir, "*.mat"))
        {
            var m = AssetDatabase.LoadAssetAtPath<Material>(f.Replace('\\', '/'));
            if (m != null) mats.Add(m);
        }
        int n = Mathf.Min(mats.Count, 24);
        for (int i = 0; i < n; i++)
        {
            var q = GameObject.CreatePrimitive(PrimitiveType.Quad);
            q.name = mats[i].name;
            q.GetComponent<Renderer>().sharedMaterial = mats[i];
            int col = i % 6, row = i / 6;
            q.transform.position = new Vector3((col - 2.5f) * 2.4f, (1.5f - row) * 2.4f, 0f);
            q.transform.localScale = new Vector3(2.2f, 2.2f, 1f);
        }
        var light = new GameObject("key").AddComponent<Light>();
        light.type = LightType.Directional; light.intensity = 1.4f;
        light.color = new Color(1f, 0.95f, 0.88f);
        light.transform.rotation = Quaternion.Euler(55f, 140f, 0f);
        var cam = new GameObject("cam").AddComponent<Camera>();
        cam.transform.position = new Vector3(0, 0, 30);
        cam.transform.LookAt(Vector3.zero);
        cam.orthographic = true; cam.orthographicSize = 6.5f;
        cam.backgroundColor = new Color(0.16f, 0.17f, 0.19f);
        cam.clearFlags = CameraClearFlags.SolidColor;
        Shader.WarmupAllShaders();
        int w = 1440, h = 960;
        var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
        cam.targetTexture = rt; cam.Render();
        RenderTexture.active = rt;
        var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, w, h), 0, 0); tex.Apply();
        RenderTexture.active = null; cam.targetTexture = null;
        File.WriteAllBytes(ShotPath, tex.EncodeToPNG());
        EditorSceneManager.SaveScene(scene, ScenePath);
        Debug.Log("[Toonize] showcase wrote " + ShotPath + " quads=" + n);
        UnityEngine.Object.DestroyImmediate(rt);
        UnityEngine.Object.DestroyImmediate(tex);
    }
}
#endif
