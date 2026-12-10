// 硅基宇宙原创实现，2026-12-09。地形生成器（Editor·提交层）。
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
        // 通道序固定为 (R,G,B,A) = (剩余/植被, 土, 路面, 路缘)。语义分工，不是"四种草"。
        //   R = 1-其余 → 植被；G = 土/裸地；B = 路面铺装；A = 路缘包边
        private static readonly string[] LAYERS = {
            "01_grass_flower", "03_cracked_earth", "04_cobblestone", "12_beige_sandstone"
        };

        public static void RunMap1km() => Exec(() => Build(0, 0, SiMapLayout.BlocksPerSide, SiMapLayout.BlocksPerSide));
        public static void Run() => Exec(() => Build(-1, -1, 3, 3));

        [MenuItem("subsidiaries/cph4/tools/Silicon Earth/Generate Map Terrain (16x16 = 1km)")]
        public static void RunMapFromMenu() => RunMap1km();

        /// <summary>把默认图重写到盘上（JSON 可复跑重生）。
        /// 用法：-executeMethod SiliconEarth.EditorTools.SiTerrainBlockGenerator.WriteDefaultGraph
        /// 存在意义：盘上 JSON 是"当前真身"，CreateDefault 改了以后必须能一条命令把它对齐，
        /// 否则闸门会一直判旧图（本次就是 litterOut=21 的旧图）。写完立即回读校验。</summary>
        public static void WriteDefaultGraph()
        {
            int exit = 1;
            try
            {
                const string graphPath = "Assets/Art/StylizedTerrain/Graphs/map01.graph.json";
                var g = SiTerrainGraph.CreateDefault();
                if (!g.IsValid()) { Debug.LogError("[SIBLOCK] default graph invalid"); }
                else
                {
                    System.IO.Directory.CreateDirectory("Assets/Art/StylizedTerrain/Graphs");
                    string text = SiTerrainGraphJson.Save(g);
                    System.IO.File.WriteAllText(graphPath, text);
                    AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                    bool ok = SiTerrainGraphJson.TryLoad(text, out SiTerrainGraph back, out string err)
                              && back.nodes.Length == g.nodes.Length
                              && back.heightOut == g.heightOut && back.soilOut == g.soilOut
                              && back.rockOut == g.rockOut && back.litterOut == g.litterOut;
                    Debug.Log("[SIBLOCK] GRAPH written nodes=" + g.nodes.Length
                              + " heightOut=" + g.heightOut + " soilOut=" + g.soilOut
                              + " rockOut=" + g.rockOut + " litterOut=" + g.litterOut
                              + " reload=" + ok + (ok ? "" : " err=" + err)
                              + " => " + (ok ? "PASS" : "FAIL"));
                    exit = ok ? 0 : 1;
                }
            }
            catch (Exception e) { Debug.LogError("[SIBLOCK] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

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

            // 24 套 PBR 每套 7 张（BaseColor/Normal/Height/AO/Roughness/MetallicRoughness/AO_rough）。
            // 2026-12-09 起 5 个通道全接：此前只接 BaseColor+Normal，Roughness/AO/Height 一直闲置——
            // 那是"地面平、边界像贴纸"的主因（现成素材没用满，不是缺素材）。
            var layerTex = new Texture2D[4];
            var layerNrm = new Texture2D[4];
            var layerRgh = new Texture2D[4];
            var layerAo = new Texture2D[4];
            var layerHgt = new Texture2D[4];
            var layerMsk = new Texture2D[4];
            for (int i = 0; i < 4; i++)
            {
                string dir = PBR + "/" + LAYERS[i];
                string b = dir + "/" + LAYERS[i];
                layerTex[i] = FindBaseColor(dir);
                layerNrm[i] = AssetDatabase.LoadAssetAtPath<Texture2D>(b + "_Normal.png");
                layerRgh[i] = AssetDatabase.LoadAssetAtPath<Texture2D>(b + "_Roughness.png");
                layerAo[i] = AssetDatabase.LoadAssetAtPath<Texture2D>(b + "_AO.png");
                layerHgt[i] = AssetDatabase.LoadAssetAtPath<Texture2D>(b + "_Height.png");
                // 打包遮罩 R=AO G=Roughness B=Height（Tools 侧生成；shader 只采它 = 1 次代替 3 次）
                layerMsk[i] = AssetDatabase.LoadAssetAtPath<Texture2D>(b + "_SiMask.png");
            }
            int pbrChannels = 0;
            for (int i = 0; i < 4; i++)
            {
                if (layerTex[i] != null) pbrChannels++;
                if (layerNrm[i] != null) pbrChannels++;
                if (layerRgh[i] != null) pbrChannels++;
                if (layerAo[i] != null) pbrChannels++;
                if (layerHgt[i] != null) pbrChannels++;
                if (layerMsk[i] != null) pbrChannels++;
            }
            Debug.Log("[SIBLOCK] pbr channels loaded=" + pbrChannels + "/24"
                      + " (4 layers x basecolor/normal/roughness/ao/height/packed-mask)");

            var field = SiHeightField.Create(SiWorldSeed.DefaultSeed, 1.8f, 0.035f);

            // 节点化地形：整场按拓扑序求值一次（257² 覆盖 1km），再按点双线性取样。
            // 图优先从 JSON 读（AI/人/CI 都能改），没有则用默认图并落盘一份
            const string graphPath = "Assets/Art/StylizedTerrain/Graphs/map01.graph.json";
            SiTerrainGraph graph;
            if (System.IO.File.Exists(graphPath))
            {
                // 用 TryLoad 而不是 Load：schemaVersion 不匹配 / 拓扑非法必须在进生成器之前拒收，
                // 不能"读到半张图还照样生成"。
                if (!SiTerrainGraphJson.TryLoad(System.IO.File.ReadAllText(graphPath), out graph, out string gerr))
                { Debug.LogError("[SIBLOCK] graph JSON 拒收：" + gerr); return false; }
                Debug.Log("[SIBLOCK] graph loaded from JSON nodes=" + graph.nodes.Length);
            }
            else
            {
                graph = SiTerrainGraph.CreateDefault();
                System.IO.Directory.CreateDirectory("Assets/Art/StylizedTerrain/Graphs");
                System.IO.File.WriteAllText(graphPath, SiTerrainGraphJson.Save(graph));
                Debug.Log("[SIBLOCK] graph DEFAULT -> saved " + graphPath);
            }
            if (!graph.IsValid()) { Debug.LogError("[SIBLOCK] graph invalid (node refs)"); return false; }

            // 验收闸：与 SiTerrainAcceptance.Run 完全同一套判据，不过闸不生成。
            // 旧版 ROCK/FLOW 只打印不拦、SubmitCombined 恒 true → 退出码永远 0 = 假绿。
            if (!SiTerrainAcceptance.CheckAll(graph, out string acceptance, false))
            {
                Debug.LogError("[SIBLOCK] 地形验收闸 FAIL，终止生成\n" + acceptance);
                return false;
            }

            var fields = graph.Evaluate(257, SiMapLayout.MapMeters);

            // ---- UGC 雕刻层（基底 + 覆盖，非破坏）----
            // 用户在地形工作室里刷出来的高度偏移存在 JSON 里，这里叠加到高度场：
            // 几何、splat 坡度、法线、碰撞全部自动跟随，不需要各自改一遍。
            const string sculptPath = "Assets/Art/StylizedTerrain/Generated/Sculpt/map01_sculpt.json";
            if (System.IO.File.Exists(sculptPath))
            {
                SiTerrainSculpt.ParseJson(System.IO.File.ReadAllText(sculptPath),
                                          out int sres, out float smeters, out float[] sdelta);
                var hf = fields[graph.heightOut];
                float cell = SiSculptBrush.Cell(sres, smeters);
                float maxAbs = 0f;
                for (int z = 0; z < hf.Res; z++)
                    for (int x = 0; x < hf.Res; x++)
                    {
                        float wx = x * hf.Cell, wz = z * hf.Cell;
                        float fx = Mathf.Clamp(wx / cell, 0f, sres - 1.001f);
                        float fz = Mathf.Clamp(wz / cell, 0f, sres - 1.001f);
                        int gx0 = (int)fx, gz0 = (int)fz;
                        int gx1 = Mathf.Min(gx0 + 1, sres - 1), gz1 = Mathf.Min(gz0 + 1, sres - 1);
                        float tx = fx - gx0, tz = fz - gz0;
                        float a = sdelta[gz0 * sres + gx0], b = sdelta[gz0 * sres + gx1];
                        float cc = sdelta[gz1 * sres + gx0], dd = sdelta[gz1 * sres + gx1];
                        float v = Mathf.Lerp(Mathf.Lerp(a, b, tx), Mathf.Lerp(cc, dd, tx), tz);
                        hf.Data[z * hf.Res + x] += v;
                        float av = Mathf.Abs(v); if (av > maxAbs) maxAbs = av;
                    }
                Debug.Log("[SIBLOCK] sculpt applied res=" + sres + " maxAbs=" + maxAbs.ToString("0.###") + "m");
            }
            // splat 三通道走 2048² 分块 + halo（0.5m/px = 图集分辨率）。
            // 为什么：257²（4m/样本）双线性放大到 2048² 图集，路面/路缘边界是 4m 宽的糊边，
            // 图集分辨率形同虚设。几何仍用 257²（顶点 2m 一格，高分辨率对几何无意义）。
            // 整场算子（侵蚀/河网）不在 splat 上游，分块不需要 coarse —— 直接复用上面这份 257² 结果。
            int[] splatNodes = { graph.soilOut, graph.rockOut, graph.litterOut };
            int halo = graph.RequiredHaloCells(AtlasSize, SiMapLayout.MapMeters, splatNodes);
            var swHi = Stopwatch.StartNew();
            var hi = graph.EvaluateTiled(AtlasSize, SiMapLayout.MapMeters, 4, halo, fields, splatNodes);
            long hiMs = swHi.ElapsedMilliseconds;
            int hiCount = 0;
            for (int i = 0; i < hi.Length; i++) if (hi[i] != null) { fields[i] = hi[i]; hiCount++; }
            Debug.Log("[SIBLOCK] splat hi-res res=" + AtlasSize + " tiles=4x4 halo=" + halo
                      + " nodes=" + hiCount + " ms=" + hiMs);
            SiTerrainBlockData.HeightSource = fields[graph.heightOut];
            SiTerrainBlockData.GraphSource = graph;
            SiTerrainBlockData.GraphFields = fields;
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
                if (layerRgh[i] != null) mat.SetTexture("_Layer" + i + "Roughness", layerRgh[i]);
                else Debug.LogError("[SIBLOCK] missing roughness map for " + LAYERS[i]);
                if (layerAo[i] != null) mat.SetTexture("_Layer" + i + "AO", layerAo[i]);
                else Debug.LogError("[SIBLOCK] missing AO map for " + LAYERS[i]);
                if (layerHgt[i] != null) mat.SetTexture("_Layer" + i + "Height", layerHgt[i]);
                else Debug.LogError("[SIBLOCK] missing height map for " + LAYERS[i]);
                if (layerMsk[i] != null) mat.SetTexture("_Layer" + i + "Mask", layerMsk[i]);
                else Debug.LogError("[SIBLOCK] missing packed mask for " + LAYERS[i]);
            }
            mat.SetFloat("_SiNormalStrength", 1.6f);
            mat.SetFloat("_SiHeightBlend", 0.55f);   // 层边界按 Height 图咬合，去掉"贴纸边"
            mat.SetFloat("_SiAOStrength", 0.45f);    // 贴图 AO 只压间接光暗部
            mat.SetFloat("_SiSteepUV", 0.75f);       // 陡坡侧投影强度（竖壁不拉丝）
            // tiling = 64m / 单块尺寸。art 席实测：石板原来 5.3m/块 → 一块铺满视野像纯色。
            // 现在 草 0.8m、石板 0.35m、裂土 0.55m、砂岩 0.7m。
            mat.SetFloat("_Layer0Tiling", 80f); mat.SetFloat("_Layer1Tiling", 183f);
            mat.SetFloat("_Layer2Tiling", 116f); mat.SetFloat("_Layer3Tiling", 91f);
            mat.SetFloat("_SiTileMeters", SiMapLayout.BlockMeters);
            // 目标基调：草 #4E6B33 / 铺装中性 #9A968C / 土 #8A6B4A / 岩 #B8B3A7（tint 到该色相）
            var tints = new[]
            {
                new Color(0.95f, 1.02f, 0.72f, 1f),   // 草：压蓝、微提亮
                new Color(0.98f, 0.97f, 0.94f, 1f),   // 石板：中性
                new Color(1.02f, 0.88f, 0.70f, 1f),   // 裂土：暖
                new Color(1.02f, 1.00f, 0.96f, 1f)    // 砂岩：近原色
            };
            for (int i = 0; i < 4; i++) mat.SetColor("_Layer" + i + "Color", tints[i]);
            // 卡通地表靠块面分区，不靠长渐变：sharpness 3 → 6
            mat.SetFloat("_SiControlSharpness", 3.0f);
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

        /// <summary>G1 数学验收：45° 斜面读 45.0±0.3°，平面曲率 0.5。</summary>
        public static void GraphMathCheck()
        {
            int exit = 1;
            try
            {
                string r = SiTerrainGraph.SelfTest();
                Debug.Log("[SIGRAPH] " + r);
                bool mathOk = r.EndsWith("PASS");

                // JSON round-trip：存→读→再存，两次文本必须逐字节相同
                var g0 = SiTerrainGraph.CreateDefault();
                string a1 = SiTerrainGraphJson.Save(g0);
                var g1 = SiTerrainGraphJson.Load(a1);
                string a2 = SiTerrainGraphJson.Save(g1);
                // 判据用【语义相等】而不是字节相等：浮点格式化在不同 Culture/版本下可能差一位，
                // 但 AI 编辑真正要求的是"读回来还是同一张图"。
                bool jsonOk = g1.seed == g0.seed
                           && Mathf.Abs(g1.amplitude - g0.amplitude) < 1e-5f
                           && g1.heightOut == g0.heightOut && g1.grassOut == g0.grassOut
                           && g1.soilOut == g0.soilOut && g1.rockOut == g0.rockOut
                           && g1.litterOut == g0.litterOut
                           && g1.nodes.Length == g0.nodes.Length;
                if (jsonOk)
                    for (int k = 0; k < g0.nodes.Length; k++)
                    {
                        var x = g0.nodes[k]; var y = g1.nodes[k];
                        if (x.op != y.op || x.a != y.a || x.b != y.b || x.c != y.c || x.mask != y.mask
                            || Mathf.Abs(x.p0 - y.p0) > 1e-5f || Mathf.Abs(x.p1 - y.p1) > 1e-5f
                            || Mathf.Abs(x.p2 - y.p2) > 1e-5f || Mathf.Abs(x.p3 - y.p3) > 1e-5f)
                        { jsonOk = false; Debug.Log("[SIGRAPH] node diff at " + k); break; }
                    }
                int diffAt = -1; int lim = Mathf.Min(a1.Length, a2.Length);
                for (int k = 0; k < lim; k++) if (a1[k] != a2[k]) { diffAt = k; break; }
                string ctx1 = diffAt >= 0 ? a1.Substring(Mathf.Max(0, diffAt - 40), Mathf.Min(90, a1.Length - Mathf.Max(0, diffAt - 40))) : "";
                string ctx2 = diffAt >= 0 ? a2.Substring(Mathf.Max(0, diffAt - 40), Mathf.Min(90, a2.Length - Mathf.Max(0, diffAt - 40))) : "";
                Debug.Log("[SIGRAPH] JSON roundtrip nodes=" + g1.nodes.Length + "/" + g0.nodes.Length
                          + " len=" + a1.Length + "/" + a2.Length + " diffAt=" + diffAt
                          + " => " + (jsonOk ? "PASS" : "FAIL"));
                if (diffAt >= 0) { Debug.Log("[SIGRAPH] A: " + ctx1); Debug.Log("[SIGRAPH] B: " + ctx2); }
                Debug.Log("[SIGRAPH] hdr g0 seed=" + g0.seed + " amp=" + g0.amplitude + " h=" + g0.heightOut
                          + " gr=" + g0.grassOut + " so=" + g0.soilOut + " rk=" + g0.rockOut + " li=" + g0.litterOut);
                Debug.Log("[SIGRAPH] hdr g1 seed=" + g1.seed + " amp=" + g1.amplitude + " h=" + g1.heightOut
                          + " gr=" + g1.grassOut + " so=" + g1.soilOut + " rk=" + g1.rockOut + " li=" + g1.litterOut);

                exit = (mathOk && jsonOk) ? 0 : 1;
            }
            catch (Exception e) { Debug.LogError("[SIGRAPH] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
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
