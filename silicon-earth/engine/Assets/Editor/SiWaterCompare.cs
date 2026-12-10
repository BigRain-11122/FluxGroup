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
            refl.waterLevel = root.transform.position.y;
            refl.textureSize = new Vector2Int(1024, 576);
            refl.reflectionStrength = 0.7f;
        }
        EditorSceneManager.SaveScene(UnityEngine.SceneManagement.SceneManager.GetActiveScene());
        AssetDatabase.SaveAssets();

        Directory.CreateDirectory(OUT);
        bool ok = Shot(DST_SW2, OUT + "/compare_sw2.png", false)
               && Shot(DST_SI, OUT + "/compare_si.png", true);
        Debug.Log("[" + TAG + "] SUMMARY " + (ok ? "PASS" : "FAIL"));
        return ok;
    }

    static Material BuildCompareMaterial()
    {
        var sh = Shader.Find("SiliconToon/WaterSurface");
        if (sh == null) throw new Exception("缺 SiliconToon/WaterSurface");
        var m = AssetDatabase.LoadAssetAtPath<Material>(MAT);
        if (m == null) { m = new Material(sh); AssetDatabase.CreateAsset(m, MAT); }
        m.shader = sh;
        // 对拍配色：参考图是「热带饱和海蓝」，所以这里按参考取色，而不是沿用湖景的灰绿。
        // 对齐 SW2 参考图的亮度：深水不是近黑，而是中亮蓝（原 0.03/0.16/0.38 在实拍里偏黑）
        m.SetColor("_SiSurfShallow", new Color(0.38f, 0.74f, 0.78f, 1f));
        m.SetColor("_SiSurfMid", new Color(0.16f, 0.46f, 0.62f, 1f));
        m.SetColor("_SiSurfDeep", new Color(0.10f, 0.32f, 0.52f, 1f));
        m.SetColor("_SiSurfHorizon", new Color(0.60f, 0.78f, 0.92f, 1f));
        m.SetColor("_SiSurfFoam", new Color(0.95f, 0.98f, 1f, 1f));
        // ==== 步骤②「先抄」：以下数值直接抄 SW2 StylizedWater2_Desktop.mat（见 WATER-PORT-MAP-v1.md）====
        m.SetFloat("_SiSurfDepthShallow", 0.6f);      // 对应 _DepthHorizontal=1 / _DepthVertical=8 的比值
        m.SetFloat("_SiSurfDepthDeep", 8.0f);         // _DepthVertical
        m.SetFloat("_SiSurfFoamWidth", 0.5f);         // 对应 _FoamBaseAmount=0.297 的岸线宽度
        m.SetFloat("_SiRefractionStrength", 0.105f);  // _RefractionStrength
        m.SetFloat("_SiRefractionScale", 0.45f);
        m.SetFloat("_SiSurfDetailStrength", 0.34f);   // SW2 靠法线贴图，这里用程序化法线顶替
        m.SetFloat("_SiSurfNoiseScale", 2.6f);
        m.SetFloat("_SiSurfSSSStrength", 1.0f);       // _TranslucencyStrength=1
        m.SetFloat("_SiWhitecapStrength", 0.15f);
        m.SetFloat("_SiSurfGlintPower", 520f);        // 对应 _SunReflectionSize（更窄）
        m.SetFloat("_SiSurfGlintStrength", 6.0f);     // _SunReflectionStrength=10，先取 6 防过曝
        m.SetColor("_SiSurfHorizon", new Color(0.68f, 1f, 0.99f, 1f));  // _HorizonColor
        m.SetFloat("_SiSurfHorizonDist", 8f);                           // _HorizonDistance
        m.SetFloat("_SiSurfHorizonAlpha", 0.42f);                       // 由 _HorizonColor.a=0.15 上调到可见
        m.SetFloat("_SiSurfOpacity", 0.95f);
        m.EnableKeyword("_SI_PLANAR_REFLECTION");
        EditorUtility.SetDirty(m);
        return m;
    }

    static bool Shot(string scenePath, string png, bool withReflection)
    {
        EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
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
