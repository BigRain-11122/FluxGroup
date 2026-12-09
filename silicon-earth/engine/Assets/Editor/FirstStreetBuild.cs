using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using Debug = UnityEngine.Debug;

public static class FirstStreetBuild
{
    private const string TilePath = "Assets/Art/Tiles/tile-12m-001.png";
    private const string ScenePath = "Assets/Scenes/FirstStreet.unity";
    private const string OutputPath = "Build/Windows/SiliconEarth.exe";
    private const string ExporterRelative = "../modules/m-f2-service/src/region_view.py";
    private const string RegionViewFile = "region-view.json";
    private const float TileSize = 12f;

    [MenuItem("Silicon Earth/Build First Street for Windows")]
    public static void BuildWindows()
    {
        string regionJson = ExportRegionView();
        CreateScene();

        Directory.CreateDirectory(Path.GetDirectoryName(OutputPath));
        BuildReport report = BuildPipeline.BuildPlayer(
            new[] { ScenePath }, OutputPath, BuildTarget.StandaloneWindows64, BuildOptions.StrictMode);
        if (report.summary.result != BuildResult.Succeeded)
            throw new BuildFailedException($"First Street build failed: {report.summary.result}");

        string copy = Path.Combine(Path.GetDirectoryName(OutputPath), RegionViewFile);
        File.WriteAllText(copy, regionJson, new UTF8Encoding(false));
        Debug.Log($"First Street Windows build: {OutputPath} (region view: {copy})");
    }

    /// Runs the world exporter and rejects the build when the snapshot does not match the client contract.
    private static string ExportRegionView()
    {
        string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, ".."));
        string exporter = Path.GetFullPath(Path.Combine(projectRoot, ExporterRelative));
        if (!File.Exists(exporter))
            throw new BuildFailedException($"Missing region exporter: {exporter}");

        string json = RunExporter("python", exporter);
        if (json == null) json = RunExporter("py", exporter);
        if (json == null)
            throw new BuildFailedException("Region export failed: python is not available on PATH.");

        RegionViewData view = JsonUtility.FromJson<RegionViewData>(json);
        if (view == null || view.schema_version != RegionView.ExpectedSchema)
            throw new BuildFailedException("Region snapshot schema mismatch; the client expects schema 1.");
        if (view.regions == null || view.regions.Length != RegionView.ExpectedRegions)
            throw new BuildFailedException($"Region snapshot must contain {RegionView.ExpectedRegions} regions.");
        if (view.day <= 0)
            throw new BuildFailedException($"Region snapshot day is invalid: {view.day}.");

        return json;
    }

    private static string RunExporter(string python, string exporter)
    {
        var start = new ProcessStartInfo
        {
            FileName = python,
            Arguments = "\"" + exporter + "\"",
            UseShellExecute = false,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            CreateNoWindow = true,
            StandardOutputEncoding = Encoding.UTF8,
        };
        try
        {
            using (Process process = Process.Start(start))
            {
                string output = process.StandardOutput.ReadToEnd();
                string errors = process.StandardError.ReadToEnd();
                process.WaitForExit();
                if (process.ExitCode != 0)
                    throw new BuildFailedException("Region export failed: " + errors.Trim());
                return output.Trim();
            }
        }
        catch (BuildFailedException)
        {
            throw;
        }
        catch (Exception)
        {
            return null;
        }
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

        new GameObject("Region View").AddComponent<RegionView>();

        if (!EditorSceneManager.SaveScene(scene, ScenePath))
            throw new BuildFailedException($"Could not save {ScenePath}");
        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
    }
}
