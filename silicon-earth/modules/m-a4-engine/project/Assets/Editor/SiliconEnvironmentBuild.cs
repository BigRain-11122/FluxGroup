// ============================================================================
// Silicon Earth - Tuanjie/Built-in RP environment showcase and evidence capture.
// Creates a real 3D blockout scene, attaches SiliconEnvironmentController,
// renders a deterministic day/season/weather matrix with Camera.Render(), and
// writes sidecar JSON. No URP package, no custom shader, no world-data writes.
// Run: Tuanjie.exe -batchmode -quit -projectPath PROJECT_PATH
//        -executeMethod SiliconEnvironmentBuild.CaptureMatrix -logFile LOG
//      (do NOT pass -nographics: it produces a Null GfxDevice blank frame.)
// ============================================================================

using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using Flux.Engine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Debug = UnityEngine.Debug;

public static class SiliconEnvironmentBuild
{
    private const string ScenePath = "Assets/Scenes/EnvironmentShowcase.unity";
    private const string MatrixDir = "Build/EnvironmentMatrix";
    private const string HeroDir = "Build/EnvironmentShowcase";

    private sealed class SceneRefs
    {
        public Camera Camera;
        public Light Sun;
        public ParticleSystem Rain;
        public ParticleSystem Snow;
        public SiliconEnvironmentController Controller;
        public string SavedScenePath;
    }

    [MenuItem("Silicon Earth/Build Environment Showcase Scene")]
    public static void BuildSceneOnly()
    {
        SceneRefs refs = EnsureScene();
        Debug.Log("[SiliconEnv] scene ready: " + refs.SavedScenePath);
    }

    [MenuItem("Silicon Earth/Capture Environment Hero")]
    public static void CaptureHero()
    {
        SceneRefs refs = EnsureScene();
        string projectRoot = ProjectRoot();
        string outDir = Path.Combine(projectRoot, HeroDir.Replace('/', Path.DirectorySeparatorChar));
        Directory.CreateDirectory(outDir);
        string outPath = Path.Combine(outDir, "environment-hero-12-clear-spring.png");

        refs.Controller.ApplyEnvironment(12f, SiliconSeason.Spring, SiliconWeather.Clear);
        SimulateWeather(refs.Rain, false, 0f);
        SimulateWeather(refs.Snow, false, 0f);

        int bytes = RenderToPng(refs.Camera, outPath, 1920, 1080);
        string sidecar = BuildFrameJson(refs, "environment-hero-12-clear-spring.png", 12,
            SiliconSeason.Spring, SiliconWeather.Clear, bytes);
        File.WriteAllText(Path.Combine(outDir, "environment-hero-sidecar.json"),
            sidecar, new UTF8Encoding(false));
        Debug.Log("[SiliconEnv] hero screenshot: " + outPath + " (" + bytes + " bytes)");
    }

    [MenuItem("Silicon Earth/Capture Environment Matrix")]
    public static void CaptureMatrix()
    {
        SceneRefs refs = EnsureScene();
        string projectRoot = ProjectRoot();
        string outDir = Path.Combine(projectRoot, MatrixDir.Replace('/', Path.DirectorySeparatorChar));
        Directory.CreateDirectory(outDir);

        int[] hours = { 0, 6, 12, 18 };
        SiliconSeason[] seasons =
        {
            SiliconSeason.Spring, SiliconSeason.Summer,
            SiliconSeason.Autumn, SiliconSeason.Winter
        };
        SiliconWeather[] weathers =
        {
            SiliconWeather.Clear, SiliconWeather.Rain,
            SiliconWeather.Fog, SiliconWeather.Snow
        };

        var frames = new StringBuilder();
        bool first = true;
        foreach (SiliconSeason season in seasons)
        {
            foreach (SiliconWeather weather in weathers)
            {
                foreach (int hour in hours)
                {
                    string file = "E-" + hour.ToString("00", CultureInfo.InvariantCulture) + "-" +
                                  weather.ToString().ToLowerInvariant() + "-" +
                                  season.ToString().ToLowerInvariant() + ".png";
                    refs.Controller.ApplyEnvironment(hour, season, weather);
                    SimulateWeather(refs.Rain, weather == SiliconWeather.Rain, 1.2f);
                    SimulateWeather(refs.Snow, weather == SiliconWeather.Snow, 5f);

                    int bytes = RenderToPng(refs.Camera, Path.Combine(outDir, file), 1280, 720);
                    if (!first) frames.Append(',');
                    first = false;
                    frames.Append(BuildFrameJson(refs, file, hour, season, weather, bytes));
                }
            }
        }

        var report = new StringBuilder();
        report.Append("{\n");
        report.Append("  \"capture\": \"SiliconEnvironmentBuild.CaptureMatrix\",\n");
        report.Append("  \"gate\": \"G-E0-capture-not-verdict\",\n");
        report.Append("  \"renderPipeline\": \"Built-in\",\n");
        report.Append("  \"engineVersion\": \"2022.3.62t15\",\n");
        report.Append("  \"cameraDigest\": ").Append(Quote(CameraContract.ExpectedCameraDigest)).Append(",\n");
        report.Append("  \"sceneDigest\": ").Append(Quote(FileDigest(Path.Combine(projectRoot, ScenePath)))).Append(",\n");
        report.Append("  \"frames\": [\n").Append(frames).Append("\n  ]\n}\n");
        File.WriteAllText(Path.Combine(outDir, "matrix-sidecar.json"),
            report.ToString(), new UTF8Encoding(false));
        Debug.Log("[SiliconEnv] matrix captured: 64 frames in " + outDir);
    }

    private static SceneRefs EnsureScene()
    {
        Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        var refs = new SceneRefs();

        Camera camera = new GameObject("Environment Camera").AddComponent<Camera>();
        camera.tag = "MainCamera";
        camera.orthographic = true;
        camera.orthographicSize = CameraContract.OrthographicSizeM;
        camera.nearClipPlane = 0.1f;
        camera.farClipPlane = 200f;
        camera.clearFlags = CameraClearFlags.SolidColor;
        camera.allowHDR = false;
        camera.allowMSAA = true;
        camera.transform.rotation = Quaternion.Euler(
            CameraContract.EulerPitchDeg, CameraContract.EulerYawDeg, CameraContract.EulerRollDeg);
        Vector3 followPoint = new Vector3(0f, 4f, 0f);
        camera.transform.position = followPoint - camera.transform.forward * CameraContract.DistanceM;
        refs.Camera = camera;

        var tinted = new List<Renderer>();

        Material groundMat = MakeMaterial("ENV_Ground", new Color(0.40f, 0.38f, 0.33f, 1f), Color.black);
        GameObject ground = GameObject.CreatePrimitive(PrimitiveType.Cube);
        ground.name = "Ground 48m";
        ground.transform.position = new Vector3(0f, -0.25f, 0f);
        ground.transform.localScale = new Vector3(48f, 0.5f, 48f);
        UnityEngine.Object.DestroyImmediate(ground.GetComponent<Collider>());
        ground.GetComponent<MeshRenderer>().sharedMaterial = groundMat;
        tinted.Add(ground.GetComponent<MeshRenderer>());

        Color[] palette =
        {
            new Color(0.55f, 0.58f, 0.54f, 1f),
            new Color(0.63f, 0.58f, 0.48f, 1f),
            new Color(0.48f, 0.53f, 0.57f, 1f),
            new Color(0.58f, 0.50f, 0.42f, 1f)
        };
        Vector3[] positions =
        {
            new Vector3(-14f, 0f, -12f), new Vector3(0f, 0f, -14f), new Vector3(14f, 0f, -10f),
            new Vector3(-15f, 0f, 2f), new Vector3(1f, 0f, 0f), new Vector3(15f, 0f, 4f),
            new Vector3(-12f, 0f, 14f), new Vector3(2f, 0f, 16f), new Vector3(16f, 0f, 14f)
        };
        float[] heights = { 5f, 8f, 6f, 7f, 10f, 5f, 6f, 9f, 7f };
        for (int i = 0; i < positions.Length; i++)
        {
            float height = heights[i];
            GameObject block = GameObject.CreatePrimitive(PrimitiveType.Cube);
            block.name = "Block " + (i + 1).ToString("00", CultureInfo.InvariantCulture);
            block.transform.position = positions[i] + new Vector3(0f, height / 2f, 0f);
            block.transform.localScale = new Vector3(6f, height, 6f);
            UnityEngine.Object.DestroyImmediate(block.GetComponent<Collider>());
            Material mat = MakeMaterial("ENV_Block_" + i, palette[i % palette.Length], Color.black);
            MeshRenderer renderer = block.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = mat;
            tinted.Add(renderer);

            GameObject beacon = GameObject.CreatePrimitive(PrimitiveType.Cube);
            beacon.name = "Beacon " + (i + 1).ToString("00", CultureInfo.InvariantCulture);
            beacon.transform.position = positions[i] + new Vector3(0f, height + 0.18f, 0f);
            beacon.transform.localScale = new Vector3(1.4f, 0.16f, 1.4f);
            UnityEngine.Object.DestroyImmediate(beacon.GetComponent<Collider>());
            beacon.GetComponent<MeshRenderer>().sharedMaterial = MakeMaterial(
                "ENV_Beacon_" + i, new Color(0.95f, 0.64f, 0.28f, 1f),
                new Color(1.4f, 0.75f, 0.28f, 1f));
        }

        GameObject sunObject = new GameObject("Sun Light");
        Light sun = sunObject.AddComponent<Light>();
        sun.type = LightType.Directional;
        sun.shadows = LightShadows.Soft;
        sun.intensity = 1f;
        refs.Sun = sun;

        ParticleSystem rain = CreateParticles("Rain Particles",
            new Color(0.68f, 0.80f, 0.92f, 0.55f), 0.035f, 1.6f, 2.4f, 3000, true);
        ParticleSystem snow = CreateParticles("Snow Particles",
            new Color(0.95f, 0.97f, 1f, 0.90f), 0.12f, 7f, 0.10f, 2500, false);
        refs.Rain = rain;
        refs.Snow = snow;

        GameObject envObject = new GameObject("Silicon Environment");
        SiliconEnvironmentController controller = envObject.AddComponent<SiliconEnvironmentController>();
        controller.ConfigureForEditor(sun, camera, rain, snow, tinted.ToArray());
        refs.Controller = controller;

        if (!EditorSceneManager.SaveScene(scene, ScenePath))
            throw new InvalidOperationException("Could not save " + ScenePath);
        AddSceneToBuildSettings();
        refs.SavedScenePath = ScenePath;
        return refs;
    }

    private static ParticleSystem CreateParticles(string name, Color color, float size,
        float lifetime, float gravity, int maxParticles, bool stretch)
    {
        GameObject go = new GameObject(name);
        go.transform.position = new Vector3(0f, 18f, 0f);
        ParticleSystem particles = go.AddComponent<ParticleSystem>();

        ParticleSystem.MainModule main = particles.main;
        main.loop = true;
        main.startLifetime = lifetime;
        main.startSpeed = 0f;
        main.startSize = size;
        main.startColor = color;
        main.gravityModifier = gravity;
        main.maxParticles = maxParticles;
        main.simulationSpace = ParticleSystemSimulationSpace.World;

        ParticleSystem.EmissionModule emission = particles.emission;
        emission.rateOverTime = 0f;

        ParticleSystem.ShapeModule shape = particles.shape;
        shape.shapeType = ParticleSystemShapeType.Box;
        shape.scale = new Vector3(56f, 0.2f, 56f);

        ParticleSystemRenderer renderer = particles.GetComponent<ParticleSystemRenderer>();
        Shader shader = Shader.Find("Particles/Standard Unlit");
        if (shader == null) shader = Shader.Find("Sprites/Default");
        if (shader != null) renderer.sharedMaterial = new Material(shader);
        renderer.renderMode = stretch
            ? ParticleSystemRenderMode.Stretch
            : ParticleSystemRenderMode.Billboard;
        if (stretch) renderer.lengthScale = 4f;
        renderer.sortingOrder = 50;
        return particles;
    }

    private static void SimulateWeather(ParticleSystem particles, bool active, float seconds)
    {
        if (particles == null) return;
        particles.Simulate(active ? seconds : 0f, true, true, false);
    }

    private static int RenderToPng(Camera camera, string path, int width, int height)
    {
        var target = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32);
        target.antiAliasing = 2;
        target.Create();
        camera.targetTexture = target;

        RenderTexture previous = RenderTexture.active;
        RenderTexture.active = target;
        camera.Render();
        var texture = new Texture2D(width, height, TextureFormat.RGB24, false);
        texture.ReadPixels(new Rect(0f, 0f, width, height), 0, 0);
        texture.Apply();
        RenderTexture.active = previous;

        byte[] bytes = texture.EncodeToPNG();
        File.WriteAllBytes(path, bytes);
        camera.targetTexture = null;
        UnityEngine.Object.DestroyImmediate(texture);
        UnityEngine.Object.DestroyImmediate(target);
        return bytes.Length;
    }

    private static Material MakeMaterial(string name, Color color, Color emission)
    {
        Shader shader = Shader.Find("Standard");
        if (shader == null) throw new InvalidOperationException("Built-in Standard shader is unavailable.");
        var material = new Material(shader);
        material.name = name;
        material.SetColor("_Color", color);
        material.SetFloat("_Smoothness", 0.18f);
        if (emission.maxColorComponent > 0f)
        {
            material.EnableKeyword("_EMISSION");
            material.SetColor("_EmissionColor", emission);
        }
        return material;
    }

    private static string BuildFrameJson(SceneRefs refs, string file, int hour,
        SiliconSeason season, SiliconWeather weather, int bytes)
    {
        SiliconEnvironmentController c = refs.Controller;
        Vector3 d = c.BodyDirection;
        var sb = new StringBuilder();
        sb.Append("    {\"file\":").Append(Quote(file));
        sb.Append(",\"hour\":").Append(hour.ToString(CultureInfo.InvariantCulture));
        sb.Append(",\"season\":").Append(Quote(season.ToString().ToLowerInvariant()));
        sb.Append(",\"weather\":").Append(Quote(weather.ToString().ToLowerInvariant()));
        sb.Append(",\"cameraDigest\":").Append(Quote(CameraContract.ExpectedCameraDigest));
        sb.Append(",\"sunVisible\":").Append(c.SunVisible ? "true" : "false");
        sb.Append(",\"bodyDirection\":[").Append(F(d.x)).Append(',').Append(F(d.y)).Append(',').Append(F(d.z)).Append(']');
        sb.Append(",\"lightColor\":").Append(Quote(Hex(c.BodyColor)));
        sb.Append(",\"lightIntensity\":").Append(F(refs.Sun.intensity));
        sb.Append(",\"ambient\":").Append(Quote(Hex(c.AppliedAmbient)));
        sb.Append(",\"sky\":").Append(Quote(Hex(c.AppliedSky)));
        sb.Append(",\"fogDensity\":").Append(F(c.AppliedFogDensity));
        sb.Append(",\"bytes\":").Append(bytes.ToString(CultureInfo.InvariantCulture));
        sb.Append('}');
        return sb.ToString();
    }

    private static string F(float value)
    {
        return value.ToString("0.######", CultureInfo.InvariantCulture);
    }

    private static string Hex(Color color)
    {
        Color32 c = color;
        return "#" + c.r.ToString("x2", CultureInfo.InvariantCulture) +
               c.g.ToString("x2", CultureInfo.InvariantCulture) +
               c.b.ToString("x2", CultureInfo.InvariantCulture);
    }

    private static string Quote(string value)
    {
        if (value == null) return "null";
        return "\"" + value.Replace("\\", "\\\\").Replace("\"", "\\\"") + "\"";
    }

    private static string FileDigest(string path)
    {
        using (FileStream stream = File.OpenRead(path))
        using (SHA256 sha = SHA256.Create())
        {
            byte[] hash = sha.ComputeHash(stream);
            var sb = new StringBuilder("sha256:");
            foreach (byte b in hash) sb.Append(b.ToString("x2", CultureInfo.InvariantCulture));
            return sb.ToString();
        }
    }

    private static string ProjectRoot()
    {
        return Path.GetFullPath(Path.Combine(Application.dataPath, ".."));
    }

    private static void AddSceneToBuildSettings()
    {
        var scenes = new List<EditorBuildSettingsScene>(EditorBuildSettings.scenes);
        for (int i = 0; i < scenes.Count; i++)
        {
            if (string.Equals(scenes[i].path, ScenePath, StringComparison.Ordinal))
            {
                scenes[i] = new EditorBuildSettingsScene(ScenePath, true);
                EditorBuildSettings.scenes = scenes.ToArray();
                return;
            }
        }
        scenes.Insert(0, new EditorBuildSettingsScene(ScenePath, true));
        EditorBuildSettings.scenes = scenes.ToArray();
    }
}
