// 硅基宇宙原创实现，2026-12-09。64m 地形块【纯数据】计算层。
// 只做数学、不碰 Unity 资产 API（Mesh/Texture2D/AssetDatabase 全在提交层做），
// 因此：① 可以安全地在工作线程并行；② 运行时 chunk 流送与服务端可直接复用同一份结果。
// 与 UGC 契约对齐：tileMeters=64、gridMeters=2（32×32 格）。
using System;
using System.Runtime.InteropServices;
using UnityEngine;

namespace SiliconEarth.World
{
    [StructLayout(LayoutKind.Sequential)]
    public struct SiTerrainBlockData
    {
        public const int TileMeters = 64;
        public const int GridMeters = 2;
        public const int GridCells = TileMeters / GridMeters; // 32
        public const int VertexSide = GridCells + 1;          // 33
        public const int SplatRes = 128;

        // 控制图集：16x16 个 128px 单元 = 2048x2048，覆盖 16x16 个块（1024m x 1024m）。
        // 目的：所有地形块共用【一个材质】，静态合批后整片地形 = 1 个 draw call，
        // 且块数增长不增加材质/draw call（这是 MMO 规模的前提）。
        public const int AtlasTiles = 16;
        public const int AtlasSize = AtlasTiles * SplatRes;

        public int blockX;
        public int blockZ;
        public Vector3[] vertices;
        public Vector2[] uvs;
        public int[] triangles;
        public Color32[] splat;
        public Vector2[] uv2;      // 控制图集单元原点（归一化）
        public Color32[] colors;   // r=AO  g=height01  b=curvature  a=macro 噪声
        public Vector3[] normals;  // 解析法线（跨块一致，消除每 64m 一条明暗折线）
        public Vector2Int cell;    // 该块在图集里的单元坐标

        [StructLayout(LayoutKind.Explicit)]
        private struct FloatBits
        {
            [FieldOffset(0)] public float f;
            [FieldOffset(0)] public uint u;
        }

        // 节点图高度源（可选）：设置后优先于 SiHeightField。
        public static SiField HeightSource;
        // 节点图作为唯一地表源（第 1 条验收）：设置后 splat 权重全部由图输出，不再另算一套。
        public static SiTerrainGraph GraphSource;
        public static SiField[] GraphFields;
        public static float HeightAmplitude = 1.8f;

        // ---- 全局归一统计（整张图算一次，跨块共用 → 顶点色不产生接缝）----
        // 为什么需要：h01/AO/曲率 原来按"高程 [-2,6]m + 米制拉普拉斯硬系数"拍常量，
        // 1.8m 起伏的实际上只有约 ±0.9m → 通道被压成一条窄带，着色器等于拿不到信息。
        // 统计必须【全局】（不能按块各算各的），否则相邻块归一化基准不同 = 接缝。
        public static float HeightMin, HeightMax, LapScale;
        private static SiField _statsSource;
        private static float _statsAmp = float.NaN;
        private static readonly object _statsLock = new object();

        /// <summary>按当前 HeightSource + 幅度算全局量程；源或幅度变了自动重算。
        /// 必须在进入并行区之前调用（Compute 顶部已调）。HeightSource==null 时退回幅度对称量程。</summary>
        public static void EnsureStats()
        {
            var src = HeightSource;
            float amp = HeightAmplitude;
            if (ReferenceEquals(_statsSource, src) && Mathf.Approximately(_statsAmp, amp)) return;
            lock (_statsLock)
            {
                if (ReferenceEquals(_statsSource, src) && Mathf.Approximately(_statsAmp, amp)) return;
                if (src == null)
                {
                    HeightMin = -amp; HeightMax = amp; LapScale = 0.05f;
                }
                else
                {
                    float mn = float.MaxValue, mx = float.MinValue;
                    for (int i = 0; i < src.Data.Length; i++)
                    {
                        float v = src.Data[i] * amp;
                        if (v < mn) mn = v;
                        if (v > mx) mx = v;
                    }
                    HeightMin = mn; HeightMax = mx;
                    // p99|lap|：与顶点色同一套中心差分（dd=2m），量纲 1/m。
                    // 用 p99 而不是 max：max 会被单个高频尖峰拉爆，导致整片地形被压成一条带。
                    const float dd = 2.0f;
                    int res = src.Res;
                    var laps = new float[res * res];
                    for (int z = 0; z < res; z++)
                        for (int x = 0; x < res; x++)
                        {
                            float wx = x * src.Cell, wz = z * src.Cell;
                            float hl = src.Sample(wx - dd, wz) * amp, hr = src.Sample(wx + dd, wz) * amp;
                            float hd = src.Sample(wx, wz - dd) * amp, hu = src.Sample(wx, wz + dd) * amp;
                            float c = src.Sample(wx, wz) * amp;
                            laps[z * res + x] = Mathf.Abs((hl + hr + hd + hu - 4f * c) / (dd * dd));
                        }
                    Array.Sort(laps);
                    LapScale = Mathf.Max(1e-5f, laps[Mathf.Clamp((int)(laps.Length * 0.99f), 0, laps.Length - 1)]);
                }
                _statsSource = src; _statsAmp = amp;
            }
        }

        /// <summary>纯函数：同一 (bx,bz,field) 永远产出相同数据，与执行顺序/线程数无关。</summary>
        public static SiTerrainBlockData Compute(int bx, int bz, SiHeightField field)
        {
            EnsureStats();   // 必须在并行区之前（全局量程只算一次）
            var d = new SiTerrainBlockData { blockX = bx, blockZ = bz };
            d.cell = CellFor(bx, bz);
            float originX = bx * TileMeters;
            float originZ = bz * TileMeters;
            const int vside = VertexSide;

            // 统一高度源：几何、法线、AO、splat 坡度必须共用同一个 H，
            // 否则会出现"顶点是新地形、明暗还是旧地形"的脱钩（专家审计 P0）。
            float H(float x, float z) => HeightSource != null
                ? HeightSource.Sample(x, z) * HeightAmplitude
                : field.SampleHeight(x, z);

            var verts = new Vector3[vside * vside];
            var uvs = new Vector2[vside * vside];
            // 行并行：每个顶点只写自己的索引，结果与串行逐位相同。
            SiParallel.For2D(vside, vside, (x, z) =>
            {
                int idx = z * vside + x;
                float wx = originX + x * GridMeters;
                float wz = originZ + z * GridMeters;
                verts[idx] = new Vector3(wx, H(wx, wz), wz);
                uvs[idx] = new Vector2((float)x / GridCells, (float)z / GridCells);
            });

            var tris = new int[GridCells * GridCells * 6];
            int ti = 0;
            for (int z = 0; z < GridCells; z++)
                for (int x = 0; x < GridCells; x++)
                {
                    int a = z * vside + x, b = a + 1, c = a + vside, dd = c + 1;
                    tris[ti++] = a; tris[ti++] = c; tris[ti++] = b;
                    tris[ti++] = b; tris[ti++] = c; tris[ti++] = dd;
                }

            // 世界坐标噪声 -> 跨块无缝；行并行，像素互不干扰。
            var px = new Color32[SplatRes * SplatRes];
            uint vseed = SiWorldSeed.VegetationSeed(SiWorldSeed.DefaultSeed, bx, bz);
            SiParallel.For2D(SplatRes, SplatRes, (x, z) =>
            {
                float wx = originX + (float)x / SplatRes * TileMeters;
                float wz = originZ + (float)z / SplatRes * TileMeters;

                // 图驱动分支：四层权重全部来自节点图输出（第 4 层 = 1 - 其余）
                if (GraphSource != null && GraphFields != null)
                {
                    var gs = GraphSource;
                    float ws = gs.soilOut >= 0 ? Mathf.Clamp01(GraphFields[gs.soilOut].Sample(wx, wz)) : 0f;
                    float wr = gs.rockOut >= 0 ? Mathf.Clamp01(GraphFields[gs.rockOut].Sample(wx, wz)) : 0f;
                    float wl = gs.litterOut >= 0 ? Mathf.Clamp01(GraphFields[gs.litterOut].Sample(wx, wz)) : 0f;
                    float wg = Mathf.Max(0f, 1f - ws - wr - wl);
                    float tot = wg + ws + wr + wl;
                    if (tot < 1e-4f) { wg = 1f; tot = 1f; }
                    px[z * SplatRes + x] = new Color32(
                        (byte)(wg / tot * 255f), (byte)(ws / tot * 255f),
                        (byte)(wr / tot * 255f), (byte)(wl / tot * 255f));
                    return;
                }
                // 坡度也从同一个 H 求，避免"splat 按旧地形出岩、几何是新地形"
                const float se = 0.8f;
                float sh0 = H(wx, wz);
                float slope = Mathf.Clamp01((Mathf.Abs(H(wx + se, wz) - sh0)
                                           + Mathf.Abs(H(wx, wz + se) - sh0)) / se * 3.0f);
                float patch = SiWorldSeed.Fbm(wx * 0.02f + 31.3f, wz * 0.02f + 17.9f, vseed, 3);
                float rock = Mathf.Clamp01((slope - 0.15f) * 2.4f);
                float soil = Mathf.Clamp01((patch - 0.55f) * 2.6f) * (1f - rock);
                float grass = Mathf.Clamp01(1f - rock - soil);
                float litter = Mathf.Clamp01(
                    (SiWorldSeed.Fbm(wx * 0.01f + 71.1f, wz * 0.01f + 3.7f, vseed, 2) - 0.68f) * 3.0f) * grass;
                grass = Mathf.Max(0f, grass - litter);
                float sum = grass + soil + rock + litter;
                if (sum < 1e-4f) { grass = 1f; sum = 1f; }
                px[z * SplatRes + x] = new Color32(
                    (byte)(grass / sum * 255f), (byte)(soil / sum * 255f),
                    (byte)(rock / sum * 255f), (byte)(litter / sum * 255f));
            });

            // 顶点色：烘 AO / 高度 / 曲率 / 宏观噪声（美术层次关键，不用 SSAO）
            var cols = new Color32[verts.Length];
            var nrms = new Vector3[verts.Length];
            SiParallel.For2D(vside, vside, (x, z) =>
            {
                int idx = z * vside + x;
                Vector3 p = verts[idx];
                const float dd = 2.0f;
                float hl = H(p.x - dd, p.z);
                float hr = H(p.x + dd, p.z);
                float hd = H(p.x, p.z - dd);
                float hu = H(p.x, p.z + dd);
                float lap = (hl + hr + hd + hu - 4f * p.y) / (dd * dd);
                float ao, curv, h01;
                if (HeightSource != null)
                {
                    // 图驱动：按全局量程归一（EnsureStats 给的 HeightMin/HeightMax/LapScale）。
                    // l = 归一化拉普拉斯：|lap| 达到全场 p99 时 |l| = 1，只有约 1% 顶点被夹 → 通道不裁剪。
                    // 通道约定：curv = 0.5 + 0.5·l（1=最凹 0=最凸）；ao = 1 - curv（1=不受遮蔽 0=最凹）。
                    // 语义纠正：旧常量 ao = 1 + lap*9 是反 AO（峰顶变暗、凹处不变），这里一并改成正 AO；
                    // 着色器侧按 ao*2 还原"平地=1、只压凹处"，见 SiliconToon_Terrain.shader。
                    float l = Mathf.Clamp(lap / LapScale, -1f, 1f);
                    curv = 0.5f + 0.5f * l;
                    ao = 1f - curv;
                    h01 = Mathf.Clamp01((p.y - HeightMin) / Mathf.Max(1e-4f, HeightMax - HeightMin));
                }
                else
                {
                    // 旧解析场路径（无图源）：没有全局统计可归一，保留旧常量（量程由 SiHeightField 决定）。
                    ao = Mathf.Clamp01(1f + lap * 9f);
                    curv = Mathf.Clamp01(0.5f + lap * 4f);
                    h01 = Mathf.Clamp01((p.y + 2f) / 8f);
                }
                float macro = SiWorldSeed.Fbm(p.x * 0.0045f + 11.7f, p.z * 0.0045f + 5.3f,
                                              SiWorldSeed.DefaultSeed, 3);
                cols[idx] = new Color32((byte)(ao * 255f), (byte)(h01 * 255f),
                                        (byte)(curv * 255f), (byte)(Mathf.Clamp01(macro) * 255f));

                // 解析法线：用高度场中心差分，跨块两侧取值相同 → 接缝处不会出现折线
                float dx = (H(p.x + dd, p.z) - H(p.x - dd, p.z)) / (2f * dd);
                float dz = (H(p.x, p.z + dd) - H(p.x, p.z - dd)) / (2f * dd);
                nrms[idx] = new Vector3(-dx, 1f, -dz).normalized;
            });

            // uv2 = 本块在图集中的单元原点；着色器用它 + 单元内 uv 采样。
            var uv2 = new Vector2[verts.Length];
            float cellSize = 1f / AtlasTiles;
            var origin = new Vector2(d.cell.x * cellSize, d.cell.y * cellSize);
            for (int i = 0; i < uv2.Length; i++) uv2[i] = origin;

            d.vertices = verts;
            d.uvs = uvs;
            d.uv2 = uv2;
            d.colors = cols;
            d.normals = nrms;
            d.triangles = tris;
            d.splat = px;
            return d;
        }

        public static Vector2Int CellFor(int bx, int bz)
        {
            // 与 16 取模：一个图集覆盖 16x16 块（1024m）。超出范围时按 1km 分带再开新图集。
            return new Vector2Int(bx & (AtlasTiles - 1), bz & (AtlasTiles - 1));
        }

        /// <summary>把本块 128x128 权重写进公共图集的对应单元。纯数据，可并行外调用。</summary>
        public static void BlitIntoAtlas(Color32[] atlas, SiTerrainBlockData d)
        {
            int ox = d.cell.x * SplatRes, oy = d.cell.y * SplatRes;
            for (int y = 0; y < SplatRes; y++)
            {
                int src = y * SplatRes, dst = (oy + y) * AtlasSize + ox;
                Array.Copy(d.splat, src, atlas, dst, SplatRes);
            }
        }

        /// <summary>内容哈希（FNV-1a 64 位）。用于证明"并行输出 == 串行输出"。</summary>
        public ulong ContentHash()
        {
            ulong h = 14695981039346656037UL;
            h ^= (uint)cell.x; h *= 1099511628211UL;
            h ^= (uint)cell.y; h *= 1099511628211UL;
            for (int i = 0; i < vertices.Length; i++)
            {
                h = MixF(h, vertices[i].x); h = MixF(h, vertices[i].y); h = MixF(h, vertices[i].z);
                h = MixF(h, uvs[i].x); h = MixF(h, uvs[i].y);
            }
            for (int i = 0; i < triangles.Length; i++) { h ^= (uint)triangles[i]; h *= 1099511628211UL; }
            for (int i = 0; colors != null && i < colors.Length; i++)
            {
                h ^= colors[i].r; h *= 1099511628211UL;
                h ^= colors[i].g; h *= 1099511628211UL;
                h ^= colors[i].b; h *= 1099511628211UL;
                h ^= colors[i].a; h *= 1099511628211UL;
            }
            for (int i = 0; i < splat.Length; i++)
            {
                h ^= splat[i].r; h *= 1099511628211UL;
                h ^= splat[i].g; h *= 1099511628211UL;
                h ^= splat[i].b; h *= 1099511628211UL;
                h ^= splat[i].a; h *= 1099511628211UL;
            }
            return h;
        }

        private static ulong MixF(ulong h, float f)
        {
            var fb = new FloatBits { f = f };
            h ^= fb.u; h *= 1099511628211UL;
            return h;
        }
    }
}
