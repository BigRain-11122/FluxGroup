#if UNITY_EDITOR
// 硅基宇宙原创编辑器工具，2026-12-10。水体示例场景构建器（可复跑、幂等）。
// 产物：Scene Assets/Scenes/WaterShowcase.unity
//       Materials Assets/SiliconToon/Materials/Showcase/*.mat
// 设计：碗形湖盆 + 环形岸 + 岩/芦苇/木栈道/漂木，水面 SiliconToon/WaterSurface（Gerstner 4 波 +
// 深度色阶 + 岸线泡沫 + 冠泡 + 折射 + 平面反射 + SSS + 逆光高光）；反射由 SiPlanarReflection 供 RT。
// 用法：-batchmode -executeMethod SiWaterShowcaseBuilder.Run -logFile <log>
using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using SiliconEarth.Water;
using SiliconEarth.Weather;

public static class SiWaterShowcaseBuilder
{
    const string TAG = "SI-WATER-SHOWCASE";
    const string MAT_DIR = "Assets/SiliconToon/Materials/Showcase";
    const string SCENE_PATH = "Assets/Scenes/WaterShowcase.unity";
    const float Radius = 22f;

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
        var shWater = Shader.Find("SiliconToon/WaterSurface");
        var shGround = Shader.Find("SiliconToon/Ground");
        var shSky = Shader.Find("SiliconToon/Sky");
        if (shWater == null || shGround == null || shSky == null)
        {
            Debug.LogError("[" + TAG + "] 缺 shader：water=" + (shWater != null) + " ground=" + (shGround != null) + " sky=" + (shSky != null));
            return false;
        }
        Directory.CreateDirectory(MAT_DIR);
        AssetDatabase.Refresh();

        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        RenderSettings.skybox = null;
        RenderSettings.ambientMode = AmbientMode.Flat;
        RenderSettings.ambientLight = new Color(0.36f, 0.42f, 0.50f);
        RenderSettings.fog = true;
        RenderSettings.fogMode = FogMode.ExponentialSquared;
        RenderSettings.fogDensity = 0.006f;
        RenderSettings.fogColor = new Color(0.62f, 0.72f, 0.78f);

        // ---------- 材质 ----------
        var mWater = SaveMat("M_WaterShowcase", shWater, m =>
        {
            m.SetColor("_SiSurfShallow", new Color(0.44f, 0.80f, 0.78f, 1f));
            m.SetColor("_SiSurfMid", new Color(0.16f, 0.52f, 0.56f, 1f));
            m.SetColor("_SiSurfDeep", new Color(0.05f, 0.20f, 0.31f, 1f));
            m.SetColor("_SiSurfHorizon", new Color(0.66f, 0.77f, 0.80f, 1f));
            m.SetColor("_SiSurfFoam", new Color(0.94f, 0.98f, 1f, 1f));
            m.SetFloat("_SiSurfDepthShallow", 0.12f);
            m.SetFloat("_SiSurfDepthDeep", 0.55f);
            m.SetFloat("_SiSurfFoamWidth", 0.22f);
            m.SetFloat("_SiSurfFoamBands", 2f);
            m.SetFloat("_SiRefractionStrength", 0.28f);
            m.SetFloat("_SiRefractionScale", 0.40f);
            m.SetFloat("_SiSurfDetailStrength", 0.16f);
            m.SetFloat("_SiSurfSSSStrength", 0.45f);
            m.SetFloat("_SiWhitecapStrength", 0.20f);
            m.SetFloat("_SiSurfNoiseScale", 1.8f);
            m.SetFloat("_SiSurfFresnelPower", 5f);
            m.SetFloat("_SiSurfGlintPower", 460f);
            m.SetFloat("_SiSurfGlintStrength", 1.6f);
            m.SetFloat("_SiSurfRoughness", 0.14f);
            m.SetFloat("_SiSurfOpacity", 0.94f);
            m.SetFloat("_SiSurfRippleStrength", 1f);
            m.SetFloat("_SiUseVertexMask", 0f);
            m.SetFloat("_Cull", 2f);
            m.EnableKeyword("_SI_PLANAR_REFLECTION");
        });
        var mSand = SaveMat("M_LakeBed", shGround, m =>
        {
            m.SetColor("_BaseColor", new Color(0.52f, 0.47f, 0.36f));
            m.SetFloat("_Smoothness", 0.12f);
            m.SetFloat("_SiBands", 3f);
        });
        var mRock = SaveMat("M_Rock", shGround, m =>
        {
            m.SetColor("_BaseColor", new Color(0.34f, 0.35f, 0.36f));
            m.SetFloat("_Smoothness", 0.20f);
            m.SetFloat("_SiBands", 4f);
        });
        var mReed = SaveMat("M_Reed", shGround, m =>
        {
            m.SetColor("_BaseColor", new Color(0.35f, 0.50f, 0.28f));
            m.SetFloat("_Smoothness", 0.18f);
            m.SetFloat("_SiBands", 3f);
        });
        var mWood = SaveMat("M_Dock", shGround, m =>
        {
            m.SetColor("_BaseColor", new Color(0.42f, 0.30f, 0.20f));
            m.SetFloat("_Smoothness", 0.10f);
            m.SetFloat("_SiBands", 3f);
        });

        // ---------- 湖盆 ----------
        var bed = new GameObject("LakeBed");
        bed.AddComponent<MeshFilter>().sharedMesh = BuildBowlMesh(96, Radius * 1.35f);
        bed.AddComponent<MeshRenderer>().sharedMaterial = mSand;

        // ---------- 水面 ----------
        var water = new GameObject("Water");
        var wf = water.AddComponent<MeshFilter>();
        wf.sharedMesh = BuildGridMesh(128, Radius * 2f);
        var wr = water.AddComponent<MeshRenderer>();
        wr.sharedMaterial = mWater;
        wr.shadowCastingMode = ShadowCastingMode.Off;
        wr.receiveShadows = true;
        water.layer = 4; // Water 层（反射相机剔除）

        // ---------- 天空 ----------
        var dome = GameObject.CreatePrimitive(PrimitiveType.Sphere);
        dome.name = "SkyDome";
        dome.transform.localScale = Vector3.one * 300f;
        UnityEngine.Object.DestroyImmediate(dome.GetComponent<Collider>());
        dome.GetComponent<MeshRenderer>().sharedMaterial = new Material(shSky);

        // ---------- 光与天气 ----------
        var sunGo = new GameObject("Sun");
        var sun = sunGo.AddComponent<Light>();
        sun.type = LightType.Directional;
        sun.intensity = 1.15f;
        sun.shadows = LightShadows.Soft;
        sun.shadowStrength = 0.75f;
        sun.color = new Color(1f, 0.96f, 0.90f);
        sunGo.transform.rotation = Quaternion.Euler(42f, -38f, 0f);

        var host = new GameObject("WeatherSystem");
        var sys = host.AddComponent<SiliconWeatherSystem>();
        sys.cycleSeconds = 240f;
        sys.autoAdvance = false;
        sys.startHour = 12f;
        sys.targetSunLight = sun;

        // ---------- 波浪 ----------
        var fieldGo = new GameObject("WaveField");
        var field = fieldGo.AddComponent<SiliconWaveField>();
        field.state.waveHeight = 0.13f;
        field.state.waveSpan = 24f;
        field.state.waveSpeed = 1.0f;
        field.state.waveSteepness = 0.55f;
        field.state.waveDirections = new Vector4(1f, 0.45f, -0.65f, 0.15f);
        field.state.flowDirection = new Vector2(0.3f, 1f);
        field.state.flowSpeed = 0.35f;

        // ---------- 平面反射 ----------
        var refl = water.AddComponent<SiPlanarReflection>();
        refl.waterLevel = 0f;
        refl.textureSize = new Vector2Int(1024, 1024);
        refl.reflectionStrength = 0.55f;
        refl.enabledReflection = true;

        // ---------- 岸上景物 ----------
        var props = new GameObject("Props");
        var rnd = new System.Random(20261210);
        for (int i = 0; i < 14; i++)
        {
            float ang = (float)(rnd.NextDouble() * Mathf.PI * 2f);
            float r = Mathf.Lerp(Radius * 0.72f, Radius * 0.95f, (float)rnd.NextDouble());
            var rock = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            rock.name = "Rock_" + i;
            rock.transform.SetParent(props.transform);
            rock.transform.position = new Vector3(Mathf.Cos(ang) * r, -0.25f + (float)rnd.NextDouble() * 0.45f, Mathf.Sin(ang) * r);
            float s = Mathf.Lerp(0.6f, 2.1f, (float)rnd.NextDouble());
            rock.transform.localScale = new Vector3(s * 1.3f, s * 0.7f, s);
            rock.transform.rotation = Quaternion.Euler((float)rnd.NextDouble() * 25f, (float)rnd.NextDouble() * 360f, (float)rnd.NextDouble() * 25f);
            rock.GetComponent<MeshRenderer>().sharedMaterial = mRock;
        }
        for (int i = 0; i < 46; i++)
        {
            float ang = (float)(rnd.NextDouble() * Mathf.PI * 2f);
            float r = Mathf.Lerp(Radius * 0.83f, Radius * 1.02f, (float)rnd.NextDouble());
            var reed = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            reed.name = "Reed_" + i;
            reed.transform.SetParent(props.transform);
            reed.transform.position = new Vector3(Mathf.Cos(ang) * r, -0.1f, Mathf.Sin(ang) * r);
            float h = Mathf.Lerp(0.7f, 1.6f, (float)rnd.NextDouble());
            reed.transform.localScale = new Vector3(0.05f, h * 0.5f, 0.05f);
            reed.transform.rotation = Quaternion.Euler(0f, (float)rnd.NextDouble() * 360f, Mathf.Lerp(-8f, 8f, (float)rnd.NextDouble()));
            UnityEngine.Object.DestroyImmediate(reed.GetComponent<Collider>());
            reed.GetComponent<MeshRenderer>().sharedMaterial = mReed;
        }
        // 木栈道（给尺度感与倒影主体）
        var dock = new GameObject("Dock");
        for (int i = 0; i < 7; i++)
        {
            var plank = GameObject.CreatePrimitive(PrimitiveType.Cube);
            plank.name = "Plank_" + i;
            plank.transform.SetParent(dock.transform);
            plank.transform.position = new Vector3(0f, 0.16f, -Radius * 0.55f - i * 1.15f);
            plank.transform.localScale = new Vector3(2.6f, 0.12f, 1.0f);
            plank.GetComponent<MeshRenderer>().sharedMaterial = mWood;
        }
        for (int i = 0; i < 4; i++)
        {
            var post = GameObject.CreatePrimitive(PrimitiveType.Cube);
            post.name = "Post_" + i;
            post.transform.SetParent(dock.transform);
            post.transform.position = new Vector3(i % 2 == 0 ? -1.15f : 1.15f, -0.35f, -Radius * 0.55f - (i / 2) * 6.5f);
            post.transform.localScale = new Vector3(0.18f, 1.1f, 0.18f);
            post.GetComponent<MeshRenderer>().sharedMaterial = mWood;
        }
        // 漂浮木箱（演示 CPU 波高采样 + 随波起伏/倾斜）
        var crate = GameObject.CreatePrimitive(PrimitiveType.Cube);
        crate.name = "FloatingCrate";
        crate.transform.position = new Vector3(5.5f, 0.05f, -6f);
        crate.transform.localScale = new Vector3(0.9f, 0.9f, 0.9f);
        crate.GetComponent<MeshRenderer>().sharedMaterial = mWood;
        var bob = crate.AddComponent<SiliconWaterSample>();
        bob.waveField = field;
        bob.waterLevel = 0f;
        bob.followStrength = 1f;
        bob.tiltStrength = 0.6f;

        // ---------- 相机 ----------
        var camGo = new GameObject("Main Camera");
        camGo.tag = "MainCamera";
        var cam = camGo.AddComponent<Camera>();
        cam.fieldOfView = 42f;
        cam.nearClipPlane = 0.1f;
        cam.farClipPlane = 600f;
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color(0.55f, 0.66f, 0.74f);
        camGo.transform.position = new Vector3(0f, 3.2f, -19f);
        camGo.transform.rotation = Quaternion.Euler(11f, 0f, 0f);
        camGo.AddComponent<AudioListener>();

        // ---------- 后处理 Volume ----------
        var prof = AssetDatabase.LoadAssetAtPath<VolumeProfile>("Assets/Settings/Volumes/Si_Day.asset");
        if (prof != null)
        {
            var volGo = new GameObject("GlobalVolume");
            var vol = volGo.AddComponent<Volume>();
            vol.isGlobal = true;
            vol.sharedProfile = prof;
        }
        else Debug.LogWarning("[" + TAG + "] 未找到 Si_Day.asset，跳过 Volume");

        Directory.CreateDirectory(Path.GetDirectoryName(SCENE_PATH));
        EditorSceneManager.SaveScene(UnityEngine.SceneManagement.SceneManager.GetActiveScene(), SCENE_PATH);
        AssetDatabase.SaveAssets();
        Debug.Log("[" + TAG + "] SCENE=" + SCENE_PATH + " water_tris=" + wf.sharedMesh.triangles.Length / 3);
        return true;
    }

    static Material SaveMat(string name, Shader sh, Action<Material> cfg)
    {
        string path = MAT_DIR + "/" + name + ".mat";
        var m = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (m == null) { m = new Material(sh); AssetDatabase.CreateAsset(m, path); }
        else m.shader = sh;
        cfg(m);
        EditorUtility.SetDirty(m);
        return m;
    }

    // 湖盆：中心最深 -2.2m，外缘抬到 +0.35m；岸坡叠一点低频起伏
    static Mesh BuildBowlMesh(int seg, float extent)
    {
        var mesh = new Mesh { name = "LakeBed" };
        int n = seg + 1;
        var verts = new Vector3[n * n];
        var uvs = new Vector2[n * n];
        var tris = new int[seg * seg * 6];
        for (int z = 0; z < n; z++)
        for (int x = 0; x < n; x++)
        {
            float fx = (float)x / seg, fz = (float)z / seg;
            float wx = Mathf.Lerp(-extent, extent, fx);
            float wz = Mathf.Lerp(-extent, extent, fz);
            float r = Mathf.Sqrt(wx * wx + wz * wz) / Radius;
            float t = Mathf.SmoothStep(0.30f, 0.98f, Mathf.Clamp01(r));
            float y = Mathf.Lerp(-2.2f, 0.35f, t);
            y += 0.10f * Mathf.Sin(wx * 0.55f) * Mathf.Cos(wz * 0.48f) * Mathf.SmoothStep(0.45f, 1f, r);
            verts[z * n + x] = new Vector3(wx, y, wz);
            uvs[z * n + x] = new Vector2(fx * extent * 0.1f, fz * extent * 0.1f);
        }
        int ti = 0;
        for (int z = 0; z < seg; z++)
        for (int x = 0; x < seg; x++)
        {
            int i0 = z * n + x, i1 = i0 + 1, i2 = i0 + n, i3 = i2 + 1;
            tris[ti++] = i0; tris[ti++] = i2; tris[ti++] = i1;
            tris[ti++] = i1; tris[ti++] = i2; tris[ti++] = i3;
        }
        mesh.vertices = verts; mesh.uv = uvs; mesh.triangles = tris;
        mesh.RecalculateNormals(); mesh.RecalculateBounds();
        return mesh;
    }

    static Mesh BuildGridMesh(int seg, float size)
    {
        var mesh = new Mesh { name = "WaterPlane" };
        int n = seg + 1;
        var verts = new Vector3[n * n];
        var uvs = new Vector2[n * n];
        var tris = new int[seg * seg * 6];
        for (int z = 0; z < n; z++)
        for (int x = 0; x < n; x++)
        {
            float fx = (float)x / seg, fz = (float)z / seg;
            verts[z * n + x] = new Vector3(Mathf.Lerp(-size * 0.5f, size * 0.5f, fx), 0f, Mathf.Lerp(-size * 0.5f, size * 0.5f, fz));
            uvs[z * n + x] = new Vector2(fx, fz);
        }
        int ti = 0;
        for (int z = 0; z < seg; z++)
        for (int x = 0; x < seg; x++)
        {
            int i0 = z * n + x, i1 = i0 + 1, i2 = i0 + n, i3 = i2 + 1;
            tris[ti++] = i0; tris[ti++] = i2; tris[ti++] = i1;
            tris[ti++] = i1; tris[ti++] = i2; tris[ti++] = i3;
        }
        mesh.vertices = verts; mesh.uv = uvs; mesh.triangles = tris;
        mesh.RecalculateNormals(); mesh.RecalculateBounds();
        return mesh;
    }
}
#endif
