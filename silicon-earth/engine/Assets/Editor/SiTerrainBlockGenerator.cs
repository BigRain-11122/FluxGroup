// 硅基世界原创实现，2026-12-09。地形生成器（Editor·提交层）。
// 单图模型（CEO 令）：一张图 = 16x16 块 = 1024m x 1024m，正好铺满 2048 图集；换图 = 换 scene。
// 提交为【一张合并网格 + 一张图集 + 一个材质】——单图 1 个 renderer、1 个 draw call。
#if UNITY_EDITOR
using System;
using System.Diagnostics;
using System.IO;
using UnityEditor;
using UnityEngine;
using SiliconEarth.World;
using Debug = UnityEngine.Debug;

namespace SiliconEarth.EditorTools
{
    public static class SiTerrainBlockGenerator
    {
        public const int AtlasTiles = SiTerrainBlockData.AtlasTiles;
        public const int AtlasSize = SiTerrainBlockData.AtlasSize;

        private const string OUT = "Assets/Art/StylizedTerrain/Generated/Blocks";
        private const string PBR = "Assets/Art/StylizedTerrain/PBR";
        private const string AtlasPath = OUT + "/SiTerrainAtlas.png";
        private const string SharedMatPath = OUT + "/SiTerrainAtlas_Mat.mat";
        // 美术总监实测结论：原四层是"荒野配方"，且 16 号草是冷绿近纯色（色相≈130°）=塑料绿根源。
        // 城市地表 = 自然底(草) + 人工硬质(铺装) + 过渡(土) + 岩(仅坡度门控)。
        private static readonly string[] LAYERS = {
            "01_grass_flower", "04_cobblestone", "03_cracked_earth", "12_beige_sandstone"
        };

        public static void RunMap1km() => Exec(() => Build(0, 0, SiMapLayout.BlocksPerSide, SiMapLayout.BlocksPerSide));
        public static void Run() => Exec(() => Build(-1, -1, 3, 3));

        [MenuItem("Tools/Silicon Earth/Generate Map Terrain (16x16 = 1km)")]
        public static void RunMapFromMenu() => RunMap1km();

        private static void Exec(Func<bool> body)
        {
            int exit = 1;
            try { exit = body() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("[SIBLOCK] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        private static bool Build(int x0, int z0, int nx, int nz)
        {
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            EnsureFolder(OUT);

            var shader = Shader.Find("SiliconToon/Terrain");
            if (shader == null) { Debug.LogError("[SIBLOCK] Terrain shader missing"); return false; }

            var layerTex = new Texture2D[4];
            var layerNrm = new Texture2D[4];
            for (int i = 0; i < 4; i++)
            {
                layerTex[i] = FindBaseColor(PBR + "/" + LAYERS[i]);
                layerNrm[i] = AssetDatabase.LoadAssetAtPath<Texture2D>(
                    PBR + "/" + LAYERS[i] + "/" + LAYERS[i] + "_Normal.png");
            }

            var field = SiHeightField.Create(SiWorldSeed.DefaultSeed, 1.8f, 0.035f);

            // 节点化地形：整场按拓扑序求值一次（257² 覆盖 1km），再按点双线性取样。
            var graph = SiTerrainGraph.CreateDefault();
            var fields = graph.Evaluate(257, SiMapLayout.MapMeters);
            SiTerrainBlockData.HeightSource = fields[graph.heightOut];
            SiTerrainBlockData.HeightAmplitude = graph.amplitude;

            var sw = Stopwatch.StartNew();

            var atlas = new Color32[AtlasSize * AtlasSize];
            int expected = nx * nz;
            var blocks = new SiTerrainBlockData[expected];
            int k = 0;
            for (int bz = z0; bz < z0 + nz; bz++)
                for (int bx = x0; bx < x0 + nx; bx++)
                {
                    var data = SiTerrainBlockData.Compute(bx, bz, field);
                    SiTerrainBlockData.BlitIntoAtlas(atlas, data);
                    blocks[k++] = data;
                }
            long computeMs = sw.ElapsedMilliseconds;

            long t0 = sw.ElapsedMilliseconds;
            bool ok = SubmitCombined(blocks);
            long submitMs = sw.ElapsedMilliseconds - t0;

            var tex = new Texture2D(AtlasSize, AtlasSize, TextureFormat.RGBA32, false, true);
            tex.SetPixels32(atlas); tex.Apply();
            File.WriteAllBytes(AtlasPath, tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(tex);
            AssetDatabase.ImportAsset(AtlasPath, ImportAssetOptions.ForceSynchronousImport);
            var imp = AssetImporter.GetAtPath(AtlasPath) as TextureImporter;
            if (imp != null)
            {
                imp.sRGBTexture = false; imp.mipmapEnabled = false;
                imp.wrapMode = TextureWrapMode.Clamp;
                imp.textureCompression = TextureImporterCompression.Uncompressed;
                imp.SaveAndReimport();
            }
            var atlasTex = AssetDatabase.LoadAssetAtPath<Texture2D>(AtlasPath);

            var mat = AssetDatabase.LoadAssetAtPath<Material>(SharedMatPath);
            if (mat == null) { mat = new Material(shader); AssetDatabase.CreateAsset(mat, SharedMatPath); }
            else mat.shader = shader;
            mat.SetTexture("_ControlMap", atlasTex);
            for (int i = 0; i < 4; i++)
            {
                if (layerTex[i] != null) mat.SetTexture("_Layer" + i + "Map", layerTex[i]);
                if (layerNrm[i] == null) Debug.LogError("[SIBLOCK] missing normal map for " + LAYERS[i]);
                else mat.SetTexture("_Layer" + i + "Normal", layerNrm[i]);
            }
            mat.SetFloat("_SiNormalStrength", 1.6f);
            mat.SetFloat("_Layer0Tiling", 18f); mat.SetFloat("_Layer1Tiling", 12f);
            mat.SetFloat("_Layer2Tiling", 9f); mat.SetFloat("_Layer3Tiling", 14f);
            mat.SetFloat("_SiTileMeters", SiMapLayout.BlockMeters);
            // 目标基调：草 #4E6B33 / 铺装中性 #9A968C / 土 #8A6B4A / 岩 #B8B3A7（tint 到该色相）
            var tints = new[]
            {
                new Color(0.69f, 0.84f, 0.57f, 1f),
                new Color(0.80f, 0.79f, 0.73f, 1f),
                new Color(0.90f, 0.70f, 0.48f, 1f),
                new Color(0.92f, 0.90f, 0.86f, 1f)
            };
            for (int i = 0; i < 4; i++) mat.SetColor("_Layer" + i + "Color", tints[i]);
            // 卡通地表靠块面分区，不靠长渐变：sharpness 3 → 6
            mat.SetFloat("_SiControlSharpness", 6.0f);
            mat.SetFloat("_SiControlTiles", AtlasTiles);
            mat.enableInstancing = true;
            EditorUtility.SetDirty(mat);

            AssetDatabase.SaveAssets();
            sw.Stop();
            Debug.Log("[SIBLOCK] DONE blocks=" + blocks.Length + "/" + expected + " grid=" + nx + "x" + nz +
                      " atlas=" + AtlasSize + " materials=1(shared) computeMs=" + computeMs +
                      " submitMs=" + submitMs + " totalMs=" + sw.ElapsedMilliseconds +
                      " maxDeg=" + SiParallel.MaxDegree + " ok=" + ok);
            return ok;
        }

        /// <summary>整张图合成一张网格：单 renderer、单 draw call。</summary>
        private static bool SubmitCombined(SiTerrainBlockData[] blocks)
        {
            int vside = SiTerrainBlockData.VertexSide;
            int vpb = vside * vside;
            int tpb = SiTerrainBlockData.GridCells * SiTerrainBlockData.GridCells * 6;
            int totalV = blocks.Length * vpb, totalT = blocks.Length * tpb;

            var V = new Vector3[totalV];
            var UV = new Vector2[totalV];
            var UV2 = new Vector2[totalV];
            var C = new Color32[totalV];
            var N = new Vector3[totalV];
            var T = new int[totalT];

            for (int b = 0; b < blocks.Length; b++)
            {
                var d = blocks[b];
                int vo = b * vpb, to = b * tpb;
                Array.Copy(d.vertices, 0, V, vo, vpb);
                Array.Copy(d.uvs, 0, UV, vo, vpb);
                Array.Copy(d.uv2, 0, UV2, vo, vpb);
                if (d.colors != null) Array.Copy(d.colors, 0, C, vo, vpb);
                if (d.normals != null) Array.Copy(d.normals, 0, N, vo, vpb);
                for (int i = 0; i < tpb; i++) T[to + i] = d.triangles[i] + vo;
            }

            var mesh = new Mesh { name = "Map_Mesh" };
            mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
            mesh.vertices = V; mesh.uv = UV; mesh.uv2 = UV2; mesh.colors32 = C;
            mesh.triangles = T;
            mesh.normals = N;              // 解析法线：不再 RecalculateNormals（它按块重复顶点算，必有接缝）
            mesh.RecalculateBounds();

            string meshPath = OUT + "/Map_Mesh.asset";
            AssetDatabase.DeleteAsset(meshPath);
            AssetDatabase.CreateAsset(mesh, meshPath);
            Debug.Log("[SIBLOCK] combined verts=" + totalV + " tris=" + (totalT / 3));
            return true;
        }

        private static void EnsureFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            string parent = Path.GetDirectoryName(path).Replace("\\", "/");
            EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, Path.GetFileName(path));
        }

        private static Texture2D FindBaseColor(string dir)
        {
            var t = AssetDatabase.LoadAssetAtPath<Texture2D>(dir + "/" + Path.GetFileName(dir) + "_BaseColor.png");
            if (t != null) return t;
            foreach (var g in AssetDatabase.FindAssets("t:Texture2D", new[] { dir }))
            {
                string gp = AssetDatabase.GUIDToAssetPath(g);
                if (gp.Contains("BaseColor")) return AssetDatabase.LoadAssetAtPath<Texture2D>(gp);
            }
            return null;
        }

        /// <summary>确定性闸：并行输出必须与串行逐位相同，并打印提速。</summary>
        public static void DeterminismCheck()
        {
            int exit = 1;
            try
            {
                var field = SiHeightField.Create(SiWorldSeed.DefaultSeed, 1.8f, 0.035f);
                SiParallel.Enabled = true; ulong hPar = CombineHash(field, 1);
                SiParallel.Enabled = false; ulong hSer = CombineHash(field, 1);
                SiParallel.Enabled = true;
                bool same = hPar == hSer;

                var sw = Stopwatch.StartNew();
                SiParallel.Enabled = true; CombineHash(field, 2); sw.Stop(); long parMs = sw.ElapsedMilliseconds;
                sw.Restart();
                SiParallel.Enabled = false; CombineHash(field, 2); sw.Stop(); long serMs = sw.ElapsedMilliseconds;
                SiParallel.Enabled = true;

                Debug.Log("[SIPAR] DETERMINISM " + (same ? "PASS" : "FAIL") +
                          " par=" + hPar.ToString("X16") + " ser=" + hSer.ToString("X16") +
                          " cores=" + Environment.ProcessorCount + " maxDeg=" + SiParallel.MaxDegree +
                          " bench25 parMs=" + parMs + " serMs=" + serMs +
                          " speedup=" + (parMs > 0 ? ((double)serMs / parMs).ToString("0.00") : "0") + "x");
                exit = same ? 0 : 1;
            }
            catch (Exception e) { Debug.LogError("[SIPAR] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        private static ulong CombineHash(SiHeightField field, int radius)
        {
            ulong acc = 14695981039346656037UL;
            for (int bz = -radius; bz <= radius; bz++)
                for (int bx = -radius; bx <= radius; bx++)
                { acc ^= SiTerrainBlockData.Compute(bx, bz, field).ContentHash(); acc *= 1099511628211UL; }
            return acc;
        }
    }
}
#endif
