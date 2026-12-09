#if UNITY_EDITOR
using System;
using UnityEditor;
using UnityEngine;

// 无头编译探针：只验证 VoxelForge 模块能否被导入/编译，打印结论后退出。
public static class VoxelForgeCompileProbe
{
    public static void Run()
    {
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        bool parser = false;
        foreach (var asm in System.AppDomain.CurrentDomain.GetAssemblies())
            if (asm.GetType("VoxelForge.VoxParser") != null) { parser = true; break; }
        var compute = AssetDatabase.LoadAssetAtPath<ComputeShader>(
            "Assets/VoxelForge/VoxelPathTrace.compute");
        Debug.Log("[VoxelForgeProbe] VoxParser=" + (parser ? "OK" : "MISSING")
                  + " compute=" + (compute != null ? "OK" : "MISSING"));

        if (Environment.GetEnvironmentVariable("VOXELFORGE_URP_ALL") == "1")
        {
            VoxelForge.Editor.VoxelForgeURPSetup.Run();
            VoxelForge.Editor.VoxelForgeLookDev.Run();
        }

        var bakePath = Environment.GetEnvironmentVariable("VOXELFORGE_BAKE_VOX");
        if (!string.IsNullOrEmpty(bakePath))
        {
            Debug.Log("[VoxelForgeProbe] bake=" + bakePath);
            VoxelForgeBaker.Bake(bakePath);
            VoxelForge.Editor.VoxelForgePrefabBuilder.Build(bakePath);
        }

        if (Environment.GetEnvironmentVariable("VOXELFORGE_PREVIEW") == "1")
        {
            VoxelForge.Editor.VoxelForgePreviewRenderer.Render(
                VoxelForge.Editor.VoxelForgePreviewRenderer.DefaultPrefab,
                VoxelForge.Editor.VoxelForgePreviewRenderer.DefaultOutput);
        }

        if (Environment.GetEnvironmentVariable("VOXELFORGE_WORKSHOP") == "1")
        {
            VoxelForge.Editor.VoxelForgeWorkshopBuilder.Build();
            VoxelForge.Editor.VoxelForgeWorkshopBuilder.RenderPreview();
        }

        if (Environment.GetEnvironmentVariable("VOXELFORGE_STATION") == "1")
        {
            VoxelForge.Editor.VoxelForgeNeonStation.Build();
            VoxelForge.Editor.VoxelForgeNeonStation.RenderPreview();
        }

        if (Environment.GetEnvironmentVariable("VOXELFORGE_PIPELINE") == "1")
        {
            bool ok = VoxelForge.Editor.VoxelForgePipeline.Run();
            Debug.Log("[VoxelForgeProbe] PIPELINE=" + (ok ? "PASS" : "FAIL"));
            if (!ok) throw new Exception("VoxelForgePipeline FAILED — 见 workshop_manifest.json");
        }
    }
}
#endif
