#if UNITY_EDITOR
// 硅基宇宙原创编辑器工具，2026-12-10。SW2 示例场景对拍：
//   复制 StylizedWaterDemo → SW2 原版 + 自研版两份；自研版把水面材质换成 SiliconToon/WaterSurface，
//   同一相机机位各出一张 1280×720，可并排对比。
// 用法：-batchmode -executeMethod SiWaterCompare.Run -logFile <log>
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using SiliconEarth.Water;

public static class SiWaterCompare
{
    const string TAG = "SI-WATER-COMPARE";
    const string SRC = "Assets/_External/Vendor/ThirdParty/Water/StylizedWater2/_Demo/StylizedWaterDemo.unity";
    const string DIR = "Assets/Scenes/WaterCompare";
    const string DST_SW2 = DIR + "/SW2_Demo.unity";
    const string DST_SI = DIR + "/Si_Demo.unity";
    const string MAT = "Assets/SiliconToon/Materials/Showcase/M_WaterCompare.mat";
    const string OUT = "Assets/SiliconToon/Showcase/Water";

    public static void Run()
    {
        int exit = 1;
        try { exit = DoRun() ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[" + TAG + "] EXCEPTION " + e); }
        finally { EditorApplication.Exit(exit); }
    }

    static bool DoRun()
    {
        if (!File.Exists(SRC)) { Debug.LogError("[" + TAG + "] 缺 SW2 示例：" + SRC); return false; }
        Directory.CreateDirectory(DIR);
        AssetDatabase.Refresh();

        if (AssetDatabase.LoadAssetAtPath<SceneAsset>(DST_SW2) != null) AssetDatabase.DeleteAsset(DST_SW2);
        if (AssetDatabase.LoadAssetAtPath<SceneAsset>(DST_SI) != null) AssetDatabase.DeleteAsset(DST_SI);
        if (!AssetDatabase.CopyAsset(SRC, DST_SW2)) { Debug.LogError("[" + TAG + "] 复制 SW2 版失败"); return false; }
        if (!AssetDatabase.CopyAsset(SRC, DST_SI)) { Debug.LogError("[" + TAG + "] 复制自研版失败"); return false; }

        var mat = BuildCompareMaterial();

        EditorSceneManager.OpenScene(DST_SI, OpenSceneMode.Single);
        int swapped = 0;
        var waterRoots = new List<GameObject>();
        foreach (var r in UnityEngine.Object.FindObjectsOfType<Renderer>(true))
        {
            var mats = r.sharedMaterials;
            bool touched = false;
            for (int i = 0; i < mats.Length; i++)
            {
                if (mats[i] == null) continue;
                string sn = mats[i].shader != null ? mats[i].shader.name : "";
                if (sn.IndexOf("Stylized Water 2", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    mats[i].name.IndexOf("StylizedWater2_", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    mats[i] = mat; touched = true; swapped++;
                }
            }
            if (touched)
            {
                r.sharedMaterials = mats;
                var root = r.transform.parent != null ? r.transform.parent.gameObject : r.gameObject;
                if (!waterRoots.Contains(root)) waterRoots.Add(root);
            }
        }
        Debug.Log("[" + TAG + "] 自研版替换材质槽 " + swapped + " 个，水面根 " + waterRoots.Count + " 个");
        foreach (var r in UnityEngine.Object.FindObjectsOfType<Renderer>(true))
        {
            foreach (var mm in r.sharedMaterials)
            {
                string sn = mm != null && mm.shader != null ? mm.shader.name : "null";
                Debug.Log("[" + TAG + "] REN obj=" + r.name + " layer=" + r.gameObject.layer +
                          " mat=" + (mm != null ? mm.name : "null") + " shader=" + sn +
                          " y=" + r.bounds.center.y.ToString("F1"));
            }
        }
        if (swapped == 0) { Debug.LogError("[" + TAG + "] 没找到 SW2 水材质，场景结构可能不同"); return false; }

        var fieldGo = new GameObject("SiWaveField");
        var field = fieldGo.AddComponent<SiliconWaveField>();
        // 抄 SW2 的关键判断：示例水几乎不做几何位移（_WaveHeight=0.1、_WaveSteepness=0），
        // 水面感来自法线/反射/色带，不是靠把波做大。
        field.state.waveHeight = 0.10f;
        field.state.waveSpan = 38f;
        field.state.waveSpeed = 0.9f;
        field.state.waveSteepness = 0.0f;
        field.state.waveDirections = new Vector4(1f, 0.35f, -0.6f, 0.2f);
        foreach (var root in waterRoots)
        {
            var refl = root.GetComponent<SiPlanarReflection>();
            if (refl == null) refl = root.AddComponent<SiPlanarReflection>();
            refl.enabledReflection = false;
            MeshFilter mf = null;
            foreach (var rr in root.GetComponentsInChildren<Renderer>(true))
            {
                if (rr.sharedMaterial != mat) continue;
                mf = rr.GetComponent<MeshFilter>();
                if (mf != null) break;
            }
            if (mf != null && mf.sharedMesh != null)
            {
                var sz = mf.sharedMesh.bounds.size;
                Shader.SetGlobalVector("_WaterSize", new Vector4(sz.x, sz.z, 0f, 0f));
                Debug.Log("[" + TAG + "] WATER-SIZE=" + sz.x.ToString("F1") + "x" + sz.z.ToString("F1"));
            }
            refl.waterLevel = root.transform.position.y;
            refl.textureSize = new Vector2Int(1024, 576);
            // 抄对标：SW2 的 Desktop 材质 _PlanarReflectionsEnabled=0 —— 参考图压根不用平面反射，
            // 水色全部来自环境反射。这里同样关掉，保证对拍是"同一种做法"。
        }
        EditorSceneManager.SaveScene(UnityEngine.SceneManagement.SceneManager.GetActiveScene());
        AssetDatabase.SaveAssets();

        Directory.CreateDirectory(OUT);
        string suffix = Environment.GetEnvironmentVariable("SI_WATER_BARE") == "1" ? "_bare" : "";
        bool ok = Shot(DST_SW2, OUT + "/compare_sw2" + suffix + ".png", false)
               && Shot(DST_SI, OUT + "/compare_si" + suffix + ".png", true);
        ShotEdge(DST_SI, OUT + "/compare_edge" + suffix + ".png", mat);
        Debug.Log("[" + TAG + "] SUMMARY " + (ok ? "PASS" : "FAIL"));
        return ok;
    }

    static Material BuildCompareMaterial()
    {
        // 2026-12-10 结论：极简版 SiliconWaterSimple 的 albedo 恒为白（怀疑 depth01 NaN/采样异常），
        // 未修好前不用于对拍，回退到已能正确出图的 WaterSurface。Simple 版留在仓里作下一步基线。
        var sh = Shader.Find("SiliconToon/WaterSimple");
        if (sh == null) throw new Exception("缺 SiliconToon/WaterSimple");
        var m = AssetDatabase.LoadAssetAtPath<Material>(MAT);
        if (m == null) { m = new Material(sh); AssetDatabase.CreateAsset(m, MAT); }
        m.shader = sh;
        // 对拍配色：参考图是「热带饱和海蓝」，所以这里按参考取色，而不是沿用湖景的灰绿。
        // 对齐 SW2 参考图的亮度：深水不是近黑，而是中亮蓝（原 0.03/0.16/0.38 在实拍里偏黑）
        // 对齐对标 _BaseColor(0,0.165,0.34) / _ShallowColor(0,1,0.98)：更饱和、更深，靠反射提亮而不是靠基色发白
        m.SetColor("_SiSurfShallow", new Color(0.06f, 0.56f, 0.62f, 1f));
        m.SetColor("_SiSurfMid", new Color(0.03f, 0.30f, 0.52f, 1f));
        m.SetColor("_SiSurfDeep", new Color(0.01f, 0.13f, 0.32f, 1f));
        m.SetColor("_SiSurfHorizon", new Color(0.60f, 0.78f, 0.92f, 1f));
        m.SetColor("_SiSurfFoam", new Color(0.95f, 0.98f, 1f, 1f));
        // ==== 步骤②「先抄」：以下数值直接抄 SW2 StylizedWater2_Desktop.mat（见 WATER-PORT-MAP-v1.md）====
        m.SetFloat("_SiSurfDepthShallow", 0.6f);      // 对应 _DepthHorizontal=1 / _DepthVertical=8 的比值
        m.SetFloat("_SiSurfDepthDeep", 8.0f);         // _DepthVertical
        m.SetFloat("_SiSurfFoamWidth", 0.02f);        // 【隔离实验】先几乎关掉泡沫，确认白斑来源
        m.SetFloat("_SiRefractionStrength", 0.105f);  // _RefractionStrength
        m.SetFloat("_SiRefractionScale", 0.45f);
        m.SetFloat("_SiSurfDetailStrength", 0.34f);   // SW2 靠法线贴图，这里用程序化法线顶替
        m.SetFloat("_SiSurfNoiseScale", 2.6f);
        // 对标 _TranslucencyStrength=1 但被曲率遮罩(_TranslucencyCurvatureMask)乘掉；
        // 我方没有该遮罩，直接照抄 1.0 会把浅水青加满整片海 → 灰白。按等效观感取 0.22。
        bool bisect = Environment.GetEnvironmentVariable("SI_WATER_BISECT") == "1";
        m.SetFloat("_SiSurfSSSStrength", bisect ? 0f : 0.22f);
        if (bisect)
        {
            m.SetFloat("_SiSurfGlintStrength", 0f);
            m.SetFloat("_SiSurfHorizonAlpha", 0f);
            // 判据：三色全改洋红。若画面不变 → 这个材质根本没被渲染（替换没生效）
            m.SetColor("_SiSurfShallow", Color.magenta);
            m.SetColor("_SiSurfMid", Color.magenta);
            m.SetColor("_SiSurfDeep", Color.magenta);
        }
        m.SetFloat("_SiWhitecapStrength", 0f);   // 对标没有 whitecap 参数；之前的白斑就是它被小振幅打成满屏
        m.SetFloat("_SiSurfFresnelPower", 6f);        // _ReflectionFresnel=6
        m.SetFloat("_SiSurfGlintPower", 520f);        // 对应 _SunReflectionSize（更窄）
        m.SetFloat("_SiSurfGlintStrength", 6.0f);     // _SunReflectionStrength=10，先取 6 防过曝
        m.SetColor("_SiSurfHorizon", new Color(0.68f, 1f, 0.99f, 1f));  // _HorizonColor
        m.SetFloat("_SiSurfHorizonDist", 8f);                           // _HorizonDistance
        m.SetFloat("_SiSurfHorizonAlpha", 0.15f);                       // _HorizonColor.a（对齐对标，不再自己拍权重）
        m.SetFloat("_SiSurfOpacity", 0.95f);
        // ==== WaterSimple 参数（逐项抄 StylizedWater2_Desktop.mat）====
        m.SetColor("_SiShallowCol", new Color(0f, 1f, 0.98f, 1f));        // _ShallowColor
        m.SetColor("_SiBaseCol", new Color(0.02f, 0.18f, 0.44f, 1f));     // 夜班W2：补蓝（对标 -16B）
        m.SetColor("_SiHorizonCol", new Color(0.42f, 0.74f, 0.98f, 1f));  // 夜班W2：压红提蓝
        m.SetFloat("_HorizonDistance", 8f);                                // _HorizonDistance
        m.SetFloat("_HorizonWeight", 0.05f);                               // _HorizonColor.a
        m.SetFloat("_DepthVertical", 8f);                                  // _DepthVertical
        m.SetFloat("_DepthHorizontal", 1f);                                // _DepthHorizontal
        m.SetFloat("_NormalStrength", 0.22f);                              // 替代法线贴图（对标用贴图）
        m.SetFloat("_NormalScale", 2.0f);
        float reflStr = 1f;
        float.TryParse(Environment.GetEnvironmentVariable("SI_WATER_STR"), out reflStr);
        m.SetFloat("_ReflectionStrength", reflStr);
        m.SetFloat("_ReflectionFresnel", 6f);                               // _ReflectionFresnel
        m.SetFloat("_ReflectionDistortion", 0.146f);                        // _ReflectionDistortion
        m.SetColor("_SiFoamCol", new Color(1f, 1f, 1f, 0.93f));            // _FoamColor
        m.SetFloat("_FoamWidth", 0.35f);
        m.SetFloat("_FoamScale", 0.1f);                                     // _FoamTiling
        m.SetFloat("_FoamSpeed", 0.06f);                                    // _FoamSpeed
        m.SetFloat("_Opacity", 0.95f);
        m.SetFloat("_EdgeFade", 18.7f);
        float dbg = 0f;
        float.TryParse(Environment.GetEnvironmentVariable("SI_WATER_DBG"), out dbg);
        m.SetFloat("_DebugDepth", dbg);

        EditorUtility.SetDirty(m);
        Debug.Log("[" + TAG + "] MAT-CHECK shader=" + m.shader.name
            + " shallow=" + m.GetColor("_SiShallowCol") + " base=" + m.GetColor("_SiBaseCol")
            + " depthV=" + m.GetFloat("_DepthVertical") + " reflStr=" + m.GetFloat("_ReflectionStrength")
            + " dbg=" + m.GetFloat("_DebugDepth"));
        return m;
    }

    // 边缘机位（W5 验收）：把相机拉到水面外侧，让网格边界进画面
    static bool ShotEdge(string scenePath, string png, Material mat)
    {
        EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        if (Environment.GetEnvironmentVariable("SI_WATER_BARE") == "1")
        {
            foreach (var v in UnityEngine.Object.FindObjectsOfType<Volume>(true)) v.enabled = false;
            RenderSettings.fog = false;
        }
        Renderer water = null;
        foreach (var r in UnityEngine.Object.FindObjectsOfType<Renderer>(true))
            if (r.sharedMaterial == mat) { water = r; break; }
        if (water == null) { Debug.LogError("[" + TAG + "] 找不到水面渲染器"); return false; }
        var b = water.bounds;
        var cam = Camera.main != null ? Camera.main : UnityEngine.Object.FindObjectsOfType<Camera>(true)[0];
        Vector3 pos = b.center + new Vector3(b.extents.x * 1.35f, b.extents.y + 14f, -b.extents.z * 1.35f);
        cam.transform.SetPositionAndRotation(pos, Quaternion.LookRotation((b.center - pos).normalized, Vector3.up));
        cam.fieldOfView = 55f;
        cam.clearFlags = CameraClearFlags.Skybox;
        const int W = 1280, H = 720;
        var rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
        cam.targetTexture = rt; cam.aspect = (float)W / H; cam.Render();
        RenderTexture.active = rt;
        var tex = new Texture2D(W, H, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
        RenderTexture.active = null; cam.targetTexture = null;
        File.WriteAllBytes(Path.Combine(Directory.GetCurrentDirectory(), png), tex.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(tex); UnityEngine.Object.DestroyImmediate(rt);
        Debug.Log("[" + TAG + "] edge shot bounds=" + b.size.x.ToString("F0") + "x" + b.size.z.ToString("F0") + " -> " + png);
        return true;
    }

    static bool Shot(string scenePath, string png, bool withReflection)
    {
        EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        // SI_WATER_BARE=1：关掉所有 Volume 与场景雾，得到未被调色的基线图。
        // 先比裸渲染色，再开 grade 复核——否则是在和后处理打架（见 WATER-AUDIT §七.6）。
        if (Environment.GetEnvironmentVariable("SI_WATER_BARE") == "1")
        {
            foreach (var v in UnityEngine.Object.FindObjectsOfType<Volume>(true)) v.enabled = false;
            RenderSettings.fog = false;
        }

        var cam = Camera.main;
        if (cam == null)
        {
            var cams = UnityEngine.Object.FindObjectsOfType<Camera>(true);
            if (cams.Length > 0) cam = cams[0];
        }
        if (cam == null) { Debug.LogError("[" + TAG + "] 场景无相机：" + scenePath); return false; }

        const int W = 1280, H = 720;
        var rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
        // 先把相机绑到 16:9 的 RT 上，再取 aspect 给镜面相机——否则镜面相机拿到的是 GameView 的
        // 4:3 aspect，倒影 RT 与主画面比例不一致，采样必然错位（2026-12-10 实测）。
        cam.targetTexture = rt;
        cam.aspect = (float)W / H;

        if (withReflection)
        {
            foreach (var refl in UnityEngine.Object.FindObjectsOfType<SiPlanarReflection>())
                refl.RenderForCapture(cam);
        }

        cam.Render();

        if (withReflection)
        {
            // 诊断：把平面反射 RT 单独存一张，判断"倒影为空"是相机剔除问题还是混合权重问题
            var reflTex = Shader.GetGlobalTexture("_SiReflectionTex") as RenderTexture;
            if (reflTex != null)
            {
                var prev = RenderTexture.active;
                RenderTexture.active = reflTex;
                var rtImg = new Texture2D(reflTex.width, reflTex.height, TextureFormat.RGB24, false);
                rtImg.ReadPixels(new Rect(0, 0, reflTex.width, reflTex.height), 0, 0);
                rtImg.Apply();
                RenderTexture.active = prev;
                File.WriteAllBytes(Path.Combine(Directory.GetCurrentDirectory(), OUT + "/compare_refl.png"), rtImg.EncodeToPNG());
                UnityEngine.Object.DestroyImmediate(rtImg);
                Debug.Log("[" + TAG + "] refl RT " + reflTex.width + "x" + reflTex.height + " 已导出");
            }
            else Debug.LogWarning("[" + TAG + "] 反射全局为空（keyword/相机剔除/RT 未创建）");
        }
        RenderTexture.active = rt;
        var tex = new Texture2D(W, H, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
        RenderTexture.active = null; cam.targetTexture = null;
        string path = Path.Combine(Directory.GetCurrentDirectory(), png);
        File.WriteAllBytes(path, tex.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(tex);
        UnityEngine.Object.DestroyImmediate(rt);
        Debug.Log("[" + TAG + "] wrote " + path);
        return true;
    }
}
#endif
