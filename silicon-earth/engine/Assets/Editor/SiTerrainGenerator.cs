// 硅基世界原创实现，2026-12-09。程序化地表生成器（Editor）。
// 生成：网格 + 噪声高度 + 4 层 splat 控制图（RGBA）+ 材质，全部落盘为可复用资产。
// 设计目标（俯视角 3D 城市）：地形起伏轻微（不干扰建筑摆放），4 层地表（草/土/岩/季节）
// 用卡通锐化权重混合，并与 SiliconToon 的季节/雪/湿契约联动。
// 用法：-executeMethod SiliconEarth.EditorTools.SiTerrainGenerator.Run
#if UNITY_EDITOR
using System;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace SiliconEarth.EditorTools
{
    public static class SiTerrainGenerator
    {
        private const string OUT_DIR = "Assets/Art/StylizedTerrain/Generated";
        private const string PBR = "Assets/Art/StylizedTerrain/PBR";

        // Layer picks from the existing 24-set PBR library (no new assets introduced).
        private static readonly string[] LAYERS = {
            "16_dense_green_grass",   // 0: grass (dominant)
            "12_beige_sandstone",     // 1: dry soil / path
            "05_moss_rock",           // 2: rock (steep slopes)
            "23_red_orange_leaf_litter", // 3: seasonal litter
        };

        public static void Run()
        {
            int exit = 1;
            try { exit = DoRun() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("[SITERRAIN] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        [MenuItem("subsidiaries/cph4/tools/Silicon Earth/Generate Procedural Terrain")]
        public static void RunFromMenu() { Run(); }

        private static bool DoRun()
        {
            // ---- config ----
            const int res = 128;            // mesh resolution (128x128 quads)
            const float size = 220f;        // world size (m) — covers the district
            const float amplitude = 1.6f;   // gentle relief; top-down camera, buildings sit on flat-ish ground
            const float freq = 3.2f;        // noise frequency
            const int splatRes = 256;       // control map resolution

            if (!AssetDatabase.IsValidFolder(OUT_DIR))
            {
                if (!AssetDatabase.IsValidFolder("Assets/Art/StylizedTerrain"))
                    AssetDatabase.CreateFolder("Assets", "Art");
                AssetDatabase.CreateFolder("Assets/Art/StylizedTerrain", "Generated");
            }

            // ---- 1) height field ----
            var heights = new float[res + 1, res + 1];
            for (int z = 0; z <= res; z++)
                for (int x = 0; x <= res; x++)
                {
                    float u = (float)x / res, v = (float)z / res;
                    // Two octaves of Perlin for a natural but mild relief.
                    float n = Mathf.PerlinNoise(u * freq, v * freq) * 0.7f
                            + Mathf.PerlinNoise(u * freq * 2.3f + 11.7f, v * freq * 2.3f + 5.1f) * 0.3f;
                    heights[x, z] = (n - 0.5f) * 2f * amplitude;
                }

            // ---- 2) mesh ----
            int vcount = (res + 1) * (res + 1);
            var verts = new Vector3[vcount];
            var uvs = new Vector2[vcount];
            for (int z = 0; z <= res; z++)
                for (int x = 0; x <= res; x++)
                {
                    int idx = z * (res + 1) + x;
                    float wx = ((float)x / res - 0.5f) * size;
                    float wz = ((float)z / res - 0.5f) * size;
                    verts[idx] = new Vector3(wx, heights[x, z], wz);
                    uvs[idx] = new Vector2((float)x / res, (float)z / res);
                }

            var tris = new int[res * res * 6];
            int ti = 0;
            for (int z = 0; z < res; z++)
                for (int x = 0; x < res; x++)
                {
                    int a = z * (res + 1) + x;
                    int b = a + 1;
                    int c = a + (res + 1);
                    int d = c + 1;
                    tris[ti++] = a; tris[ti++] = c; tris[ti++] = b;
                    tris[ti++] = b; tris[ti++] = c; tris[ti++] = d;
                }

            var mesh = new Mesh { name = "SiTerrain_Mesh" };
            if (vcount > 65000) mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
            mesh.vertices = verts;
            mesh.uv = uvs;
            mesh.triangles = tris;
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();

            string meshPath = OUT_DIR + "/SiTerrain_Mesh.asset";
            AssetDatabase.DeleteAsset(meshPath);
            AssetDatabase.CreateAsset(mesh, meshPath);

            // ---- 3) splat control map (RGBA = 4 layer weights) ----
            var splat = new Texture2D(splatRes, splatRes, TextureFormat.RGBA32, false, true);
            var px = new Color32[splatRes * splatRes];
            for (int z = 0; z < splatRes; z++)
                for (int x = 0; x < splatRes; x++)
                {
                    float u = (float)x / splatRes, v = (float)z / splatRes;

                    // Sample slope from the height field (finite difference).
                    int hx = Mathf.Clamp(Mathf.RoundToInt(u * res), 1, res - 1);
                    int hz = Mathf.Clamp(Mathf.RoundToInt(v * res), 1, res - 1);
                    float dhx = heights[hx + 1, hz] - heights[hx - 1, hz];
                    float dhz = heights[hx, hz + 1] - heights[hx, hz - 1];
                    float slope = Mathf.Clamp01(Mathf.Sqrt(dhx * dhx + dhz * dhz) * 2.0f);

                    // Patch noise decides grass vs dry soil; slope drives rock.
                    float patch = Mathf.PerlinNoise(u * 9.1f + 31.3f, v * 9.1f + 17.9f);
                    float rock = Mathf.Clamp01((slope - 0.18f) * 2.6f);
                    float soil = Mathf.Clamp01((patch - 0.55f) * 2.4f) * (1f - rock);
                    float grass = Mathf.Clamp01(1f - rock - soil);
                    // Seasonal litter: sparse patches, blends in via SiliconSeasonTint anyway.
                    float litter = Mathf.Clamp01((Mathf.PerlinNoise(u * 4.3f + 71.1f, v * 4.3f + 3.7f) - 0.72f) * 3.0f) * grass;

                    grass = Mathf.Max(0f, grass - litter);
                    float sum = grass + soil + rock + litter;
                    if (sum < 1e-4f) { grass = 1f; sum = 1f; }

                    px[z * splatRes + x] = new Color32(
                        (byte)(grass / sum * 255f),
                        (byte)(soil / sum * 255f),
                        (byte)(rock / sum * 255f),
                        (byte)(litter / sum * 255f));
                }
            splat.SetPixels32(px);
            splat.Apply();

            string splatPath = OUT_DIR + "/SiTerrain_Splat.png";
            File.WriteAllBytes(splatPath, splat.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(splat);
            AssetDatabase.ImportAsset(splatPath, ImportAssetOptions.ForceSynchronousImport);

            // Control map is DATA, not colour: linear, clamp, no mips.
            var importer = AssetImporter.GetAtPath(splatPath) as TextureImporter;
            if (importer != null)
            {
                importer.sRGBTexture = false;
                importer.mipmapEnabled = false;
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.filterMode = FilterMode.Bilinear;
                importer.textureCompression = TextureImporterCompression.Uncompressed;
                importer.SaveAndReimport();
            }
            var controlTex = AssetDatabase.LoadAssetAtPath<Texture2D>(splatPath);

            // ---- 4) material ----
            var shader = Shader.Find("SiliconToon/Terrain");
            if (shader == null) { Debug.LogError("[SITERRAIN] SiliconToon/Terrain missing"); return false; }

            string matPath = OUT_DIR + "/SiTerrain_Mat.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(matPath);
            if (mat == null)
            {
                mat = new Material(shader);
                AssetDatabase.CreateAsset(mat, matPath);
            }
            else mat.shader = shader;

            mat.SetTexture("_ControlMap", controlTex);
            string[] slots = { "_Layer0", "_Layer1", "_Layer2", "_Layer3" };
            for (int i = 0; i < 4; i++)
            {
                string texPath = PBR + "/" + LAYERS[i] + "/" + LAYERS[i] + "_BaseColor.png";
                var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(texPath);
                if (tex == null)
                {
                    // Fall back to any BaseColor texture in the folder (file names vary slightly).
                    var guids = AssetDatabase.FindAssets("t:Texture2D", new[] { PBR + "/" + LAYERS[i] });
                    foreach (var g in guids)
                    {
                        string p = AssetDatabase.GUIDToAssetPath(g);
                        if (p.Contains("BaseColor"))
                        {
                            tex = AssetDatabase.LoadAssetAtPath<Texture2D>(p);
                            break;
                        }
                    }
                }
                if (tex != null) mat.SetTexture(slots[i] + "Map", tex);
                else Debug.LogWarning("[SITERRAIN] layer texture missing for " + LAYERS[i]);
            }
            mat.SetFloat("_Layer0Tiling", 18f);
            mat.SetFloat("_Layer1Tiling", 12f);
            mat.SetFloat("_Layer2Tiling", 9f);
            mat.SetFloat("_Layer3Tiling", 14f);
            mat.SetFloat("_SiControlSharpness", 3.0f);
            EditorUtility.SetDirty(mat);
            AssetDatabase.SaveAssets();

            Debug.Log("[SITERRAIN] DONE mesh=" + meshPath + " splat=" + splatPath + " mat=" + matPath +
                      " vcount=" + vcount + " tris=" + (tris.Length / 3));
            return true;
        }
    }
}
#endif
