using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class FirstStreetBuild
{
    private const string TilePath = "Assets/Art/Tiles/tile-12m-001.png";
    private const string ScenePath = "Assets/Scenes/FirstStreet.unity";
    private const float TileSize = 12f;

    [MenuItem("Silicon Earth/Build First Street for Windows")]
    public static void BuildWindows()
    {
        CreateScene();
        const string output = "Build/Windows/SiliconEarth.exe";
        Directory.CreateDirectory(Path.GetDirectoryName(output));
        BuildReport report = BuildPipeline.BuildPlayer(
            new[] { ScenePath }, output, BuildTarget.StandaloneWindows64, BuildOptions.StrictMode);
        if (report.summary.result != BuildResult.Succeeded)
            throw new BuildFailedException($"First Street build failed: {report.summary.result}");
        Debug.Log($"First Street Windows build: {output}");
    }

    private static void CreateScene()
    {
        var importer = AssetImporter.GetAtPath(TilePath) as TextureImporter;
        if (importer == null)
            throw new BuildFailedException($"Missing tile asset: {TilePath}");

        importer.textureType = TextureImporterType.Sprite;
        importer.spriteImportMode = SpriteImportMode.Single;
        importer.spritePixelsPerUnit = 32;
        var settings = new TextureImporterSettings();
        importer.ReadTextureSettings(settings);
        settings.spriteMeshType = SpriteMeshType.FullRect;
        settings.spriteAlignment = (int)SpriteAlignment.BottomLeft;
        importer.SetTextureSettings(settings);
        importer.filterMode = FilterMode.Point;
        importer.textureCompression = TextureImporterCompression.Uncompressed;
        importer.mipmapEnabled = false;
        importer.SaveAndReimport();

        Sprite sprite = AssetDatabase.LoadAssetAtPath<Sprite>(TilePath);
        if (sprite == null || sprite.rect.size != new Vector2(384, 384) ||
            sprite.bounds.size.x != TileSize || sprite.bounds.size.y != TileSize ||
            sprite.pivot != Vector2.zero)
            throw new BuildFailedException("Street tile must be 384 pixels, 12 meters square, and anchored at the bottom left.");

        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
        for (int index = 0; index < 2; index++)
        {
            var tile = new GameObject($"Street Tile {index + 1}");
            tile.transform.position = new Vector3(index * TileSize, 0, 0);
            tile.AddComponent<SpriteRenderer>().sprite = sprite;
        }

        var camera = new GameObject("Street Camera").AddComponent<Camera>();
        camera.tag = "MainCamera";
        camera.transform.position = new Vector3(TileSize, TileSize / 2, -10);
        camera.orthographic = true;
        camera.orthographicSize = TileSize / 2 + 2;
        camera.clearFlags = CameraClearFlags.SolidColor;
        camera.backgroundColor = new Color32(34, 40, 43, 255);

        if (!EditorSceneManager.SaveScene(scene, ScenePath))
            throw new BuildFailedException($"Could not save {ScenePath}");
        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
    }
}
