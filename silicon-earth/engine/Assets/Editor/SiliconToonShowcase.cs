#if UNITY_EDITOR
// 硅基世界原创实现，2026-12-08。SiliconToonShowcase — 卡通 PBR 体系验收探针。
// 搭一块 POLYGON 街景，装配 SiliconToon 各档 shader + 天气系统，
// 在同一正交机位渲染 4 个昼夜时刻 PNG，并打印全局 shader 变量数值。
// 用法：-batchmode -executeMethod SiliconToonShowcase.Run -logFile <log>
using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using SiliconEarth.Weather;

public static class SiliconToonShowcase
{
    const string OUT = "Assets/SiliconToon/Showcase";
    static readonly float[] HOURS = { 0f, 6f, 12f, 18f }; // 午夜/日出/正午/日落
    static readonly string[] LABELS = { "night", "sunrise", "noon", "sunset" };

    public static void Run()
    {
        int exit = 1;
        try { exit = DoRun() ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[SITOON-SHOW] EXCEPTION " + e); }
        finally { EditorApplication.Exit(exit); }
    }

    static bool DoRun()
    {
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        RenderSettings.skybox = null;
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
        RenderSettings.fog = false;

        Shader shGround = Shader.Find("SiliconToon/Ground");
        Shader shBuilding = Shader.Find("SiliconToon/Building");
        Shader shSimple = Shader.Find("SiliconToon/Simple");
        Shader shSky = Shader.Find("SiliconToon/Sky");
        Debug.Log("[SITOON-SHOW] shaders ground=" + (shGround != null) +
                  " building=" + (shBuilding != null) + " simple=" + (shSimple != null) +
                  " sky=" + (shSky != null));
        if (shGround == null || shBuilding == null || shSimple == null || shSky == null)
            return false;

        // 地表：12m 块（卡通 PBR Ground）
        var ground = GameObject.CreatePrimitive(PrimitiveType.Cube);
        ground.name="Ground_PBR"; ground.transform.localScale=new Vector3(12f,0.3f,12f);
        ground.transform.position=new Vector3(0f,-0.15f,0f);
        var gm = new Material(shGround);
        gm.SetColor("_BaseColor", new Color(0.55f,0.58f,0.52f));
        gm.SetFloat("_Metallic",0f); gm.SetFloat("_Smoothness",0.28f);
        ground.GetComponent<Renderer>().sharedMaterial = gm;

        // 建筑：三个 box（PBR Building），带窗发光
        for (int k=0;k<3;k++)
        {
            var b=GameObject.CreatePrimitive(PrimitiveType.Cube);
            b.name="Building_PBR_"+k; b.transform.localScale=new Vector3(2.2f,4f+2*k,2.2f);
            b.transform.position=new Vector3(-3.5f+k*3.5f,(4f+2*k)*0.5f,-2f);
            var bm=new Material(shBuilding);
            bm.SetColor("_BaseColor", new Color(0.72f,0.70f,0.66f));
            bm.SetFloat("_Metallic",0.05f); bm.SetFloat("_Smoothness",0.3f);
            bm.SetColor("_EmissionColor", new Color(1.0f,0.7f,0.3f));
            bm.EnableKeyword("_EMISSION");
            b.GetComponent<Renderer>().sharedMaterial=bm;
        }

        // 小物件：两个 Simple（与 PBR 同色板，验证视觉一致）
        for (int k=0;k<2;k++)
        {
            var p=GameObject.CreatePrimitive(PrimitiveType.Cube);
            p.name="Prop_Simple_"+k; p.transform.localScale=new Vector3(1f,1f,1f);
            p.transform.position=new Vector3(-2f+k*4f,0.5f,3f);
            var pm=new Material(shSimple);
            pm.SetColor("_BaseColor", new Color(0.42f,0.55f,0.62f));
            p.GetComponent<Renderer>().sharedMaterial=pm;
        }

        // 天空穹顶（反面球）
        var dome=GameObject.CreatePrimitive(PrimitiveType.Sphere);
        dome.name="SkyDome"; dome.transform.localScale=Vector3.one*80f;
        var dm=new Material(shSky);
        dome.GetComponent<Renderer>().sharedMaterial=dm;

        // 天气系统宿主（代码里直接建，不依赖 prefab）
        var host=new GameObject("WeatherSystem");
        var sys=host.AddComponent<SiliconWeatherSystem>();
        sys.cycleSeconds=240f; sys.autoAdvance=false;

        // 主光（供阴影）
        var sun=new GameObject("Sun").AddComponent<Light>();
        sun.type=LightType.Directional; sun.intensity=1.2f; sun.shadows=LightShadows.Soft;
        sys.targetSunLight=sun;

        // 正交俯视相机
        var camGo=new GameObject("cam"); var cam=camGo.AddComponent<Camera>();
        cam.orthographic=true; cam.orthographicSize=9f; cam.nearClipPlane=0.1f; cam.farClipPlane=200f;
        cam.transform.position=new Vector3(0f,16f,-10f);
        cam.transform.rotation=Quaternion.Euler(52f,0f,0f);
        cam.clearFlags=CameraClearFlags.SolidColor; cam.backgroundColor=new Color(0.1f,0.1f,0.12f);
        QualitySettings.shadowDistance=60f;

        Directory.CreateDirectory(Path.Combine(Directory.GetCurrentDirectory(), OUT));

        // 四个时刻：设定时间→触发全局写入→读回数值→截图
        for (int i=0;i<HOURS.Length;i++)
        {
            sys.SetHour(HOURS[i]);
            // SetHour 内部已 ApplyAll（写 _SW_* 全局）
            Debug.Log("[SITOON-SHOW] t="+LABELS[i]+" hour="+HOURS[i]+
                      " _SW_SunDir.w="+Shader.GetGlobalVector("_SW_SunDir").w.ToString("F2")+
                      " _SW_AmbientMin="+Shader.GetGlobalFloat("_SW_AmbientMin").ToString("F3")+
                      " _SW_LightColor="+Shader.GetGlobalColor("_SW_LightColor").ToString()+
                      " _SiSkyTop="+Shader.GetGlobalColor("_SiSkyTop").ToString());
            Render(cam, OUT+"/silicontoon_"+LABELS[i]+".png");
        }

        Debug.Log("[SITOON-SHOW] DONE shaders=4 materials=7 shots=4");
        return true;
    }

    static void Render(Camera cam, string rel)
    {
        int w=960,h=540;
        var rt=new RenderTexture(w,h,24,RenderTextureFormat.ARGB32){antiAliasing=4};
        cam.targetTexture=rt; cam.Render();
        RenderTexture.active=rt;
        var tex=new Texture2D(w,h,TextureFormat.RGB24,false);
        tex.ReadPixels(new Rect(0,0,w,h),0,0); tex.Apply();
        RenderTexture.active=null; cam.targetTexture=null;
        var path=Path.Combine(Directory.GetCurrentDirectory(),rel);
        File.WriteAllBytes(path,tex.EncodeToPNG());
        Debug.Log("[SITOON-SHOW] wrote "+path);
        UnityEngine.Object.DestroyImmediate(rt);
        UnityEngine.Object.DestroyImmediate(tex);
    }
}
#endif
