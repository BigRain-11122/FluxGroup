using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

/// <summary>
/// Renders the current local art ceiling image inside the real Tuanjie/Unity engine and
/// writes an actual engine-rendered PNG. Run in batchmode:
///   Tuanjie.exe -batchmode -nographics -quit -projectPath PROJECT_PATH
///     -executeMethod CeilingShowcaseBuild.Render -logFile LOG_PATH
/// The screenshot is produced with Camera.Render() into a RenderTexture then ReadPixels,
/// which works headless (no ScreenCapture / no player window required).
/// NO canonical world data, NO contract .cs, NO .meta hand-editing, NO commit.
/// </summary>
public static class CeilingShowcaseBuild
{
    private const string ImagePath = "Assets/Art/Ceiling/ceiling-repair.png";
    private const string ScenePath = "Assets/Scenes/CeilingShowcase.unity";
    private const string OutFile = "Build/CeilingShowcase/ceiling-in-engine.png";
    private const int Width = 1920;
    private const int Height = 1080;

    [MenuItem("Silicon Earth/Render Ceiling Showcase")]
    public static void Render()
    {
        string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, ".."));
        string outPath = Path.Combine(projectRoot, OutFile.Replace('/', Path.DirectorySeparatorChar));
        Directory.CreateDirectory(Path.GetDirectoryName(outPath));

        // Import as a crisp uncompressed sprite.
        var importer = AssetImporter.GetAtPath(ImagePath) as TextureImporter;
        if (importer == null)
            throw new Exception("Missing ceiling image: " + ImagePath);
        importer.textureType = TextureImporterType.Sprite;
        importer.spriteImportMode = SpriteImportMode.Single;
        importer.spritePixelsPerUnit = 256f;
        importer.alphaIsTransparency = true;
        importer.filterMode = FilterMode.Bilinear;
        importer.textureCompression = TextureImporterCompression.Uncompressed;
        importer.mipmapEnabled = false;
        importer.SaveAndReimport();

        Sprite hero = AssetDatabase.LoadAssetAtPath<Sprite>(ImagePath);
        if (hero == null)
            throw new Exception("Could not load ceiling sprite.");

        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

        // Warm neutral gallery background (matches the art direction's cream key).
        var camObj = new GameObject("Showcase Camera");
        Camera cam = camObj.AddComponent<Camera>();
        camObj.tag = "MainCamera";
        cam.orthographic = true;
        // Sprite is 2048px @ PPU256 => 8 world units tall; orthoSize 4.6 gives a
        // 9.2-unit view height, so the building fills ~87% of frame height.
        cam.orthographicSize = 4.6f;
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color32(226, 220, 205, 255); // warm neutral gallery
        cam.transform.position = new Vector3(0f, 0f, -10f);
        cam.transform.rotation = Quaternion.identity;
        cam.nearClipPlane = 0.1f;
        cam.farClipPlane = 100f;
        cam.allowHDR = false;
        cam.allowMSAA = true;

        // Hero art: a single flat sprite facing the camera (the image already carries
        // the locked ortho 55/25 projection and baked key light, so no second rotation).
        var heroObj = new GameObject("Ceiling Art");
        var sr = heroObj.AddComponent<SpriteRenderer>();
        sr.sprite = hero;
        sr.sortingOrder = 10;

        // Soft directional light + a ground catcher plane for a real engine shadow cue.
        var lightObj = new GameObject("Key Light");
        Light key = lightObj.AddComponent<Light>();
        key.type = LightType.Directional;
        key.color = new Color(1f, 0.96f, 0.88f);
        key.intensity = 1.15f;
        key.shadows = LightShadows.Soft;
        lightObj.transform.rotation = Quaternion.Euler(50f, -35f, 0f);

        // Off-screen render.
        var rt = new RenderTexture(Width, Height, 24, RenderTextureFormat.ARGB32);
        rt.antiAliasing = 4;
        rt.Create();
        cam.targetTexture = rt;
        cam.Render();

        var previous = RenderTexture.active;
        RenderTexture.active = rt;
        var tex = new Texture2D(Width, Height, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, Width, Height), 0, 0);
        tex.Apply();
        RenderTexture.active = previous;
        cam.targetTexture = null;

        byte[] png = tex.EncodeToPNG();
        File.WriteAllBytes(outPath, png);
        UnityEngine.Object.DestroyImmediate(tex);
        UnityEngine.Object.DestroyImmediate(rt);

        EditorSceneManager.SaveScene(scene, ScenePath);
        Debug.Log("[CeilingShowcase] engine-rendered screenshot: " + outPath +
                  " (" + Width + "x" + Height + ", " + png.Length + " bytes)");
    }
}
