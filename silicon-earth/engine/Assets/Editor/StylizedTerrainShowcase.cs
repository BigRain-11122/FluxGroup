#if UNITY_EDITOR
using System;
using System.IO;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Debug = UnityEngine.Debug;

public static class StylizedTerrainShowcase
{
    const string TexRoot = "Assets/Art/StylizedTerrain/PBR";
    const string MatRoot = "Assets/Art/StylizedTerrain/Materials";
    const string ScenePath = "Assets/Scenes/StylizedTerrainShowcase.unity";
    const string PipelinePath = "Assets/Settings/VoxelForgeURP.asset";
    const string VolumeProfilePath = "Assets/Art/StylizedTerrain/ShowcaseVolumeProfile.asset";
    const string Channels = "BaseColor,Normal,MetallicRoughness,AO";
    const int Cols = 6;
    const float Gap = 2.45f;
    const float Tile = 2.2f;

    public static void Build()
    {
        int exit = 1;
        try { exit = DoBuild() ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[Showcase] EXCEPTION " + e); }
        finally { EditorApplication.Exit(exit); }
    }

    static bool DoBuild()
    {
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        var pipe = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(PipelinePath);
        if (pipe == null) { Debug.LogError("[Showcase] pipeline missing"); return false; }
        GraphicsSettings.defaultRenderPipeline = pipe;
        QualitySettings.renderPipeline = pipe;

        if (!Directory.Exists(MatRoot)) Directory.CreateDirectory(MatRoot);
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        // 中性 Flat 环境：不染材质色，保证 albedo 色相忠实呈现。
        RenderSettings.skybox = null;
        RenderSettings.ambientMode = AmbientMode.Flat;
        RenderSettings.ambientLight = new Color(0.78f, 0.79f, 0.82f);
        RenderSettings.fog = false;

        bool plain = Environment.GetEnvironmentVariable("SHOWCASE_LIT_PLAIN") == "1";
        bool unlit = Environment.GetEnvironmentVariable("SHOWCASE_UNLIT") == "1";
        bool mrMap = Environment.GetEnvironmentVariable("SHOWCASE_MR_MAP") == "1";
        float bump = 1f;
        float.TryParse(Environment.GetEnvironmentVariable("SHOWCASE_BUMP"), out bump);
        if (bump <= 0f) bump = 1f;
        Debug.Log("[Showcase] mode plain=" + plain + " unlit=" + unlit + " mrMap=" + mrMap + " bump=" + bump);
        if (mrMap) EnsureVariantKeeper();

        string[] dirs = Directory.GetDirectories(TexRoot);
        Array.Sort(dirs);
        int n = 0;
        foreach (var raw in dirs)
        {
            string dir = raw.Replace('\\', '/');
            string name = Path.GetFileName(dir);
            if (!Regex.IsMatch(name, @"^\d\d_")) continue;
            FixTextureSettings(dir);
            var mat = BuildMaterial(dir, name, plain, unlit, mrMap, bump);
            if (mat == null) continue;
            var quad = GameObject.CreatePrimitive(PrimitiveType.Quad);
            quad.name = name;
            int col = n % Cols, row = n / Cols;
            quad.transform.position = new Vector3((col - 2.5f) * Gap, (1.5f - row) * Gap, 0f);
            quad.transform.localScale = new Vector3(Tile, Tile, 1f);
            quad.GetComponent<Renderer>().sharedMaterial = mat;
            n++;
        }
        Debug.Log("[Showcase] quads=" + n);
        if (n == 0) return false;

        // 三灯：Quad 法线朝 +Z，主光 forward.z 必须 <0 才照得到正面。
        // Y=142 => forward.z≈-0.485；X=60 掠射角增强块面明暗。
        AddLight("key", LightType.Directional, 1.45f, new Color(1f, 0.95f, 0.87f), new Vector3(60f, 142f, 0f));
        AddLight("fill", LightType.Directional, 0.35f, new Color(0.76f, 0.85f, 1f), new Vector3(24f, -50f, 0f));

        var cam = new GameObject("Showcase Camera").AddComponent<Camera>();
        cam.tag = "MainCamera";
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color(0.11f, 0.12f, 0.14f);
        cam.orthographic = true;
        cam.nearClipPlane = 0.1f; cam.farClipPlane = 100f;
        cam.transform.position = new Vector3(0f, 0f, 30f);
        cam.transform.LookAt(Vector3.zero);
        var camData = cam.gameObject.GetComponent<UniversalAdditionalCameraData>();
        if (camData == null) camData = cam.gameObject.AddComponent<UniversalAdditionalCameraData>();
        camData.renderPostProcessing = true;
        SetupPostProcessing();
        QualitySettings.shadowDistance = 60f;

        float aspect = 16f / 9f;
        cam.aspect = aspect;
        cam.orthographicSize = Mathf.Max((4 * Gap) * 0.5f + 0.35f, (Cols * Gap) * 0.5f / aspect + 0.2f);
        Shader.WarmupAllShaders();

        int w = 1920, h = 1080;
        var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
        cam.targetTexture = rt;
        cam.Render();
        RenderTexture.active = rt;
        var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
        tex.Apply();
        RenderTexture.active = null;
        cam.targetTexture = null;
        string outPath = @"D:\FluxGroup\subsidiaries\media\StylizedTerrain\PBR\_engine_showcase.png";
        Directory.CreateDirectory(Path.GetDirectoryName(outPath));
        File.WriteAllBytes(outPath, tex.EncodeToPNG());
        Debug.Log("[Showcase] wrote bytes=" + new FileInfo(outPath).Length + " orthoSize=" + cam.orthographicSize
            + " camPos=" + cam.transform.position + " camFwd=" + cam.transform.forward);

        EditorSceneManager.SaveScene(scene, ScenePath);
        AssetDatabase.SaveAssets();
        UnityEngine.Object.DestroyImmediate(rt);
        UnityEngine.Object.DestroyImmediate(tex);
        return true;
    }

    static void EnsureVariantKeeper()
    {
        // shader_feature_local_fragment 变体会被 strip；用一个持久 .mat 资产
        // 引用该关键字组合，强制编译器保留 _METALLICSPECGLOSSMAP 变体。
        const string keeperPath = "Assets/Art/StylizedTerrain/Materials/_VariantKeeper_MR.mat";
        var shader = Shader.Find("Universal Render Pipeline/Lit");
        if (shader == null) return;
        var keeper = AssetDatabase.LoadAssetAtPath<Material>(keeperPath);
        if (keeper == null)
        {
            keeper = new Material(shader);
            AssetDatabase.CreateAsset(keeper, keeperPath);
        }
        var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(
            "Assets/Art/StylizedTerrain/PBR/04_cobblestone/04_cobblestone_MetallicRoughness.png");
        if (tex != null) keeper.SetTexture("_MetallicGlossMap", tex);
        keeper.EnableKeyword("_METALLICSPECGLOSSMAP");
        keeper.EnableKeyword("_NORMALMAP");
        keeper.EnableKeyword("_OCCLUSIONMAP");
        keeper.SetFloat("_Metallic", 0f);
        keeper.SetFloat("_Smoothness", 1f);
        keeper.SetFloat("_SmoothnessTextureChannel", 0f);
        EditorUtility.SetDirty(keeper);
        AssetDatabase.SaveAssets();
        AssetDatabase.ImportAsset(keeperPath, ImportAssetOptions.ForceUpdate);
        Debug.Log("[Showcase] variant keeper ready: " + keeperPath);
    }

    static void AddLight(string name, LightType type, float intensity, Color color, Vector3 euler)
    {
        var l = new GameObject(name).AddComponent<Light>();
        l.type = type; l.intensity = intensity; l.color = color;
        l.transform.rotation = Quaternion.Euler(euler);
    }

    static Material BuildMaterial(string dir, string name, bool plain, bool unlit, bool mrMap, float bump)
    {
        Shader shader;
        if (unlit) shader = Shader.Find("Universal Render Pipeline/Unlit");
        else shader = Shader.Find("Universal Render Pipeline/Lit");
        if (shader == null) { Debug.LogError("[Showcase] shader missing"); return null; }
        var m = new Material(shader) { name = name };
        m.SetFloat("_Cull", 0f); // 双面
        var baseTex = AssetDatabase.LoadAssetAtPath<Texture2D>(dir + "/" + name + "_BaseColor.png");
        if (baseTex != null) m.SetTexture("_BaseMap", baseTex);
        m.SetColor("_BaseColor", Color.white);

        if (unlit) { m.SetColor("_BaseColor", new Color(1f, 0f, 0f, 1f)); if (baseTex != null) m.SetTexture("_BaseMap", null); return m; }
        if (plain) { m.SetFloat("_Metallic", 0f); m.SetFloat("_Smoothness", 0.3f); return m; }

        var nrm = AssetDatabase.LoadAssetAtPath<Texture2D>(dir + "/" + name + "_Normal.png");
        if (nrm != null) { m.SetTexture("_BumpMap", nrm); m.EnableKeyword("_NORMALMAP"); m.SetFloat("_BumpScale", bump); }

        mrMap = false; // 展示棚无 HDRI 反射源，MR map 会让高粗糙材质全黑；用 AO 混合磨边替代
        if (mrMap)
        {
            // URP 专家方案①：贴图 A 已是 smoothness，_Metallic=0 保证回退不变黑，
            // _Smoothness=1 避免二次相乘，_SmoothnessTextureChannel=0 走 MetallicAlpha。
            var mr = AssetDatabase.LoadAssetAtPath<Texture2D>(dir + "/" + name + "_MetallicRoughness.png");
            if (mr != null)
            {
                m.SetTexture("_MetallicGlossMap", mr);
                m.EnableKeyword("_METALLICSPECGLOSSMAP");
                m.SetFloat("_Metallic", 0f);
                m.SetFloat("_Smoothness", 1f);
                m.SetFloat("_SmoothnessTextureChannel", 0f);
                m.SetFloat("_GlossMapScale", 1f);
            }
        }
        else
        {
            m.SetFloat("_Metallic", 0f);
            m.SetFloat("_Smoothness", SmoothnessFor(name));
        }
        var aoTex = AssetDatabase.LoadAssetAtPath<Texture2D>(dir + "/" + name + "_AO_rough.png");
        if (aoTex == null) aoTex = AssetDatabase.LoadAssetAtPath<Texture2D>(dir + "/" + name + "_AO.png");
        var ao = aoTex;
        if (ao != null) { m.SetTexture("_OcclusionMap", ao); m.EnableKeyword("_OCCLUSIONMAP"); m.SetFloat("_OcclusionStrength", 1f); }
        return m;
    }

    static void SetupPostProcessing()
    {
        var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(VolumeProfilePath);
        if (profile == null) { profile = ScriptableObject.CreateInstance<VolumeProfile>(); AssetDatabase.CreateAsset(profile, VolumeProfilePath); }
        var tm = GetOrAdd<Tonemapping>(profile); tm.active = true; tm.mode.Override(TonemappingMode.ACES);
        var bl = GetOrAdd<Bloom>(profile); bl.active = true; bl.intensity.Override(0.15f); bl.threshold.Override(1.1f); bl.scatter.Override(0.6f);
        var ca = GetOrAdd<ColorAdjustments>(profile); ca.active = true; ca.contrast.Override(6f); ca.saturation.Override(10f); ca.postExposure.Override(0.7f);
        var wb = GetOrAdd<WhiteBalance>(profile); wb.active = true; wb.temperature.Override(0f); wb.tint.Override(0f);
        var vg = GetOrAdd<Vignette>(profile); vg.active = true; vg.intensity.Override(0.14f); vg.smoothness.Override(0.5f);
        EditorUtility.SetDirty(profile);
        var go = new GameObject("Global Volume (Stylized Showcase)");
        var vol = go.AddComponent<Volume>();
        vol.isGlobal = true; vol.priority = 1f; vol.sharedProfile = profile;
        Debug.Log("[Showcase] post-processing ready");
    }

    static T GetOrAdd<T>(VolumeProfile p) where T : VolumeComponent
    {
        var c = p.components.Find(x => x is T) as T;
        if (c == null) c = p.Add<T>(true);
        return c;
    }

    static float SmoothnessFor(string name)
    {
        string n = name.ToLowerInvariant();
        if (n.Contains("water") || n.Contains("ice") || n.Contains("camo_ice")) return 0.72f;
        if (n.Contains("tile")) return 0.45f;
        if (n.Contains("snow")) return 0.35f;
        if (n.Contains("sand") || n.Contains("gravel") || n.Contains("earth") || n.Contains("moss")) return 0.12f;
        return 0.28f; // 草地/砖石默认
    }

    static void FixTextureSettings(string dir)
    {
        foreach (var f in Directory.GetFiles(dir, "*.png"))
        {
            var path = f.Replace('\\', '/');
            var ti = AssetImporter.GetAtPath(path) as TextureImporter;
            if (ti == null) continue;
            string n = Path.GetFileName(path).ToLowerInvariant();
            TextureImporterType type = n.Contains("normal") ? TextureImporterType.NormalMap : TextureImporterType.Default;
            bool srgb = n.Contains("basecolor");
            if (ti.textureType != type || ti.sRGBTexture != srgb)
            {
                ti.textureType = type; ti.sRGBTexture = srgb;
                if (type == TextureImporterType.Default && !srgb) ti.alphaSource = TextureImporterAlphaSource.FromInput;
                ti.alphaIsTransparency = false; ti.maxTextureSize = 2048;
                ti.SaveAndReimport();
            }
        }
    }
}
#endif
