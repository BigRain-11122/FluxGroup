// 硅基宇宙原创实现，2026-12-09。节点化地形求值器 v2（纯 C#，确定性，可并行）。
// 设计依据（自研，不抄代码）：
//   · World Machine：一次侵蚀出 Height/Flow/Wear/Deposit 四路；【每个节点都有 mask 输入】，统一 out = lerp(in, op(in), mask)。
//   · Gaea：Flow→河流/湿度、Wear→岩土混合、Deposit→冲积扇。
//   · Hesiod（GPL，仅读思路）：mask=heightmap 同型；tiling + halo 分块。
//   · Lague Hydraulic-Erosion（MIT 思路）：droplet 侵蚀核心。
// 确定性铁律：只用 SiWorldSeed 整数哈希；禁 Mathf.PerlinNoise / UnityEngine.Random / Time；节点按索引拓扑序求值。
using System;
using UnityEngine;

namespace SiliconEarth.World
{
    public enum SiNodeOp
    {
        Const, Fbm, Ridged, Voronoi, Warp, Slope, Terrace, Remap,
        Add, Mul, Lerp, Clamp01, Blur, HeightMask, RadialMask,
        Erosion, SelectHeight, SelectSlope, Curvature, Aspect, Input, RoadGrid,
        // 2026-12-09 新增：噪声地基（FastNoiseLite）+ 热力侵蚀 + 河网可引用节点
        Simplex, Cellular, NoiseWarp, Thermal, Flow, Carve
    }

    [Serializable]
    public struct SiNode
    {
        public SiNodeOp op;
        public int a, b, c;      // 输入端口（必须 < 自身索引）
        public int mask;         // mask 输入（-1 = 无）
        public float p0, p1, p2, p3;
        // Erosion 专用：p4 = 侵蚀率（0 = 取 DefaultErodeRate）、p5 = 河网起始汇水面积占比（0 = 取 DefaultChannelAreaFrac）
        public float p4, p5;
    }

    /// <summary>等距采样场（R32）。mask 与 height 同型，便于统一 lerp。
    /// 分块求值时同一张图被切成多个局部网格：OriginIndexX/Z = 该局部网格起点在全图中的采样索引，
    /// GlobalRes = 全图每边采样数。Sample 先按【全图】clamp（与整场走完全相同的浮点路径），
    /// 再做整数平移到局部索引 —— 因此分块结果与整场结果逐位一致，而不只是"近似相等"。</summary>
    public sealed class SiField
    {
        public readonly int Res;
        public readonly float Meters;
        public readonly float[] Data;
        public readonly int OriginIndexX, OriginIndexZ;
        public readonly int GlobalRes;
        public readonly float Cell;

        public SiField(int res, float meters)
            : this(res, meters, 0, 0, res, meters / Mathf.Max(1, res - 1)) { }

        public SiField(int res, float meters, int originIndexX, int originIndexZ, int globalRes, float cell)
        {
            Res = res; Meters = meters;
            OriginIndexX = originIndexX; OriginIndexZ = originIndexZ;
            GlobalRes = Mathf.Max(res, globalRes);
            Cell = cell;
            Data = new float[res * res];
        }

        public float Sample(float metersX, float metersZ)
        {
            float fx = metersX / Cell, fz = metersZ / Cell;
            int gx0 = Mathf.Clamp((int)fx, 0, GlobalRes - 1), gz0 = Mathf.Clamp((int)fz, 0, GlobalRes - 1);
            int gx1 = Mathf.Min(gx0 + 1, GlobalRes - 1), gz1 = Mathf.Min(gz0 + 1, GlobalRes - 1);
            float tx = fx - gx0, tz = fz - gz0;
            // 整数平移到局部索引；局部越界再夹一次（halo 足够时不会触发）
            int x0 = Mathf.Clamp(gx0 - OriginIndexX, 0, Res - 1), x1 = Mathf.Clamp(gx1 - OriginIndexX, 0, Res - 1);
            int z0 = Mathf.Clamp(gz0 - OriginIndexZ, 0, Res - 1), z1 = Mathf.Clamp(gz1 - OriginIndexZ, 0, Res - 1);
            float a = Data[z0 * Res + x0], b = Data[z0 * Res + x1];
            float c = Data[z1 * Res + x0], d = Data[z1 * Res + x1];
            return Mathf.Lerp(Mathf.Lerp(a, b, tx), Mathf.Lerp(c, d, tx), tz);
        }
    }

    public sealed class SiTerrainGraph
    {
        public SiNode[] nodes = Array.Empty<SiNode>();
        public uint seed = SiWorldSeed.DefaultSeed;
        public float amplitude = 1.8f;
        public int heightOut = -1;
        public int grassOut = -1, soilOut = -1, rockOut = -1, litterOut = -1;

        // ---- 侵蚀/河网默认参数：节点 p 写 0 = 取这里。闸门与生产共用同一组常量，杜绝口径错位 ----
        public const int DefaultDroplets = 2000;            // 水滴数：只驱动磨损/沉积装饰（flow 已改 D8）；4000 时 std 比 0.881 不达标
        public const int DefaultErodeSteps = 48;            // 每滴最大步数
        public const float DefaultErodeRadius = 6f;         // 侵蚀半径（米）
        public const float DefaultDepositRate = 0.4f;       // 沉积率
        public const float DefaultErodeRate = 0.15f;        // 侵蚀率：旧硬编码 0.3 把 1.8m 缓地形磨平 14%
        public const float DefaultChannelAreaFrac = 0.01f;  // 河网起始汇水面积 = 全图 1%

        // 侵蚀参数（Erosion 节点 p0=水滴数(千) p1=最大步数 p2=侵蚀半径 p3=沉积率）
        public bool IsValid()
        {
            if (nodes == null || nodes.Length == 0 || heightOut < 0 || heightOut >= nodes.Length) return false;
            // 输出端口必须落在节点范围内（-1 = 未接，允许）
            if (grassOut >= nodes.Length || soilOut >= nodes.Length
                || rockOut >= nodes.Length || litterOut >= nodes.Length) return false;
            for (int i = 0; i < nodes.Length; i++)
            {
                var n = nodes[i];
                if (n.a >= i || n.b >= i || n.c >= i || n.mask >= i) return false;
                // 未知算子必须拒收：JSON 里写错算子名不能静默变成 Const
                if (!System.Enum.IsDefined(typeof(SiNodeOp), n.op)) return false;
            }
            return true;
        }

        // HeightAt 的整图缓存：旧实现每次调用都整图求值（257² × 全部节点），
        // 贴地/碰撞这类逐点查询用它等于每点一次全图重算。改图后必须调 Invalidate()。
        private SiField[] _heightCache;
        private int _heightCacheRes = -1;
        private float _heightCacheMeters = -1f;

        /// <summary>清掉所有缓存（改 nodes/seed/amplitude/输出端口之后必须调用）。</summary>
        public void Invalidate()
        {
            _heightCache = null; _heightCacheRes = -1; _heightCacheMeters = -1f;
            _eroH = _eroFlow = _eroWear = _eroDep = null; _eroA = int.MinValue;
        }

        /// <summary>逐点高度（米）。整图只求值一次并缓存；改图后调用 Invalidate()。</summary>
        public float HeightAt(float x, float z)
        {
            const int res = 256; const float meters = 1024f;
            if (_heightCache == null || _heightCacheRes != res || !Mathf.Approximately(_heightCacheMeters, meters))
            {
                _heightCache = Evaluate(res, meters);
                _heightCacheRes = res; _heightCacheMeters = meters;
            }
            return _heightCache[heightOut].Sample(x, z) * amplitude;
        }

        /// <summary>整图求值：返回每个节点的场（拓扑序），索引与 nodes 对应。</summary>
        public SiField[] Evaluate(int res, float meters)
        {
            // 同参侵蚀只算一次：默认图里两个 Erosion 节点（同源同参）原本各跑一遍 12000 水滴。
            _eroH = _eroFlow = _eroWear = _eroDep = null; _eroA = int.MinValue;
            // 注意：先建数组再逐个求值，节点只能引用更早的索引（IsValid 已保证）
            var fields = new SiField[nodes.Length];
            for (int i = 0; i < nodes.Length; i++) fields[i] = EvalNode(i, res, meters, fields);
            LastFields = fields;
            return fields;
        }

        // ---------------------------------------------------------------- 分块 + halo
        // 为什么分块：2048² 整场求值 = 22 节点 × 4.2M 点，光是常驻场就 370MB；
        // 切成 4×4 + halo 后每块只有 (511+2·halo)² × 参与节点数，峰值内存降一个量级。
        // 为什么 halo：逐点算子会采样邻居（Warp 最多偏 31.7m、坡度/曲率偏 2m、插值模板再吃 1 格），
        // 边界那一圈不多算就会夹到块边 → 相邻块接缝。halo 足够时内部与整场【逐位】一致。

        /// <summary>分块求值结果：内部区（全图采样索引）+ 含 halo 的实际求值网格。</summary>
        public sealed class SiTileResult
        {
            public int X0, Z0, W, H;   // 内部区（全图采样索引，含两端）
            public int SX0, SZ0, S;    // 实际求值网格起点（全图索引）与边长（含 halo，已按图边界截断）
            public SiField[] Fields;   // 与 nodes 同索引；未参与求值的节点为 null
        }

        /// <summary>高分辨率求值需要的节点集合：wanted ∪ 其上游。
        /// 侵蚀节点例外 —— 它的输出在分块模式下取自 coarse 整场结果，输入不需要高分辨率。</summary>
        private bool[] CollectNeeded(int[] wanted)
        {
            int n = nodes.Length;
            var need = new bool[n];
            if (wanted == null) { for (int i = 0; i < n; i++) need[i] = true; return need; }
            foreach (int w in wanted) if (w >= 0 && w < n) need[w] = true;
            // 输入索引恒小于自身 → 倒序一遍即可把上游全部收齐
            for (int i = n - 1; i >= 0; i--)
            {
                if (!need[i]) continue;
                var nd = nodes[i];
                // 整场算子（侵蚀/热力/河网）：分块模式下输出取自 coarse 整场结果，
                // 上游不需要高分辨率——否则会把整条高度链按 2048² 拉满。
                if (nd.op == SiNodeOp.Erosion || nd.op == SiNodeOp.Thermal || nd.op == SiNodeOp.Flow) continue;
                if (nd.a >= 0) need[nd.a] = true;
                if (nd.b >= 0) need[nd.b] = true;
                if (nd.c >= 0) need[nd.c] = true;
                if (nd.mask >= 0) need[nd.mask] = true;
            }
            return need;
        }

        private bool[] OutMask(int[] wanted)
        {
            int n = nodes.Length;
            var m = new bool[n];
            if (wanted == null) { for (int i = 0; i < n; i++) m[i] = true; return m; }
            foreach (int w in wanted) if (w >= 0 && w < n) m[w] = true;
            return m;
        }

        /// <summary>这些节点在最坏情况下会偏离采样点多远（米）。halo 必须 ≥ 该值/cell + 2
        /// （+1 给双线性插值模板，+1 余量）。Warp 的固定偏移 31.7m 是历史写法，必须计入。</summary>
        public float MaxSampleOffsetMeters(int res, float meters, int[] wanted)
        {
            float cell = meters / Mathf.Max(1, res - 1);
            bool[] need = CollectNeeded(wanted);
            float off = 0f;
            for (int i = 0; i < nodes.Length; i++)
            {
                if (!need[i]) continue;
                var n = nodes[i];
                switch (n.op)
                {
                    case SiNodeOp.Warp: off = Mathf.Max(off, Mathf.Max(n.p0 <= 0f ? 24f : n.p0, 31.7f)); break;
                    case SiNodeOp.NoiseWarp: off = Mathf.Max(off, n.p1 <= 0f ? 24f : n.p1); break;
                    case SiNodeOp.Slope:
                    case SiNodeOp.Curvature:
                    case SiNodeOp.Aspect: off = Mathf.Max(off, n.p0 <= 0f ? 2f : n.p0); break;
                    case SiNodeOp.Blur:
                        off = Mathf.Max(off, Mathf.Max(1, Mathf.RoundToInt(n.p0 <= 0f ? 3f : n.p0)) * cell); break;
                }
            }
            return off;
        }

        /// <summary>所需 halo（采样格数）。0 = 这些节点不采样邻居（纯世界坐标函数）。</summary>
        public int RequiredHaloCells(int res, float meters, int[] wanted)
        {
            float cell = meters / Mathf.Max(1, res - 1);
            float off = MaxSampleOffsetMeters(res, meters, wanted);
            return Mathf.CeilToInt(off / Mathf.Max(1e-6f, cell)) + 2;
        }

        /// <summary>单块求值（含 halo）。coarse = 整场低分辨率结果（侵蚀节点用），null 且需要时现算。
        /// 注意：halo &lt; 0 = 自动取 RequiredHaloCells。</summary>
        public SiTileResult EvaluateTile(int res, float meters, int x0, int z0, int w, int h,
                                         int halo, SiField[] coarse, int[] wanted)
        {
            float cell = meters / Mathf.Max(1, res - 1);
            if (halo < 0) halo = RequiredHaloCells(res, meters, wanted);
            var need = CollectNeeded(wanted);
            bool ero = false;
            for (int i = 0; i < nodes.Length; i++) if (need[i] && nodes[i].op == SiNodeOp.Erosion) ero = true;
            if (ero && coarse == null) coarse = Evaluate(Mathf.Min(res, 257), meters);

            // 求值网格 = 内部区四周各扩 halo，并按图边界截断（截断后块边 = 图边，
            // clamp 行为与整场一致；否则边界块会算出"图外"的真值，与整场对不上）。
            // 网格是 s×s 双向共用，s 必须按 max(w,h) 算：只用 w 时，最后一行块（h > w）
            // 的 z 向内部区会超出网格，写回 Array.Copy 源越界（2048²/4×4/halo=2 实测崩）。
            int s = Mathf.Min(res, Mathf.Max(w, h) + 2 * halo);
            int sx0 = Mathf.Clamp(x0 - halo, 0, res - s);
            int sz0 = Mathf.Clamp(z0 - halo, 0, res - s);
            // 覆盖性不变式：内部区必须完全落在网格内，否则写回会越界或静默丢行。
            if (x0 < sx0 || x0 + w > sx0 + s || z0 < sz0 || z0 + h > sz0 + s)
                throw new System.InvalidOperationException(
                    "EvaluateTile 网格未覆盖内部区: x0=" + x0 + " w=" + w + " sx0=" + sx0
                    + " z0=" + z0 + " h=" + h + " sz0=" + sz0 + " s=" + s + " res=" + res + " halo=" + halo);
            var tf = new SiField[nodes.Length];
            float tileMeters = (s - 1) * cell;
            for (int i = 0; i < nodes.Length; i++)
                if (need[i]) tf[i] = EvalNodeRegion(i, s, tileMeters, tf, sx0, sz0, res, cell, coarse);
            return new SiTileResult { X0 = x0, Z0 = z0, W = w, H = h, SX0 = sx0, SZ0 = sz0, S = s, Fields = tf };
        }

        /// <summary>分块求值：把 res×res 切成 tiles×tiles，每块带 halo 求值后只把内部区写回整图。
        /// 返回值与 Evaluate 同构（索引 = 节点），但只有 wanted 节点非 null（高分辨率常驻场按需分配）。
        /// 侵蚀/河网是全局量，不分块：需要时按 coarse（整场低分辨率）取样。</summary>
        public SiField[] EvaluateTiled(int res, float meters, int tiles, int halo, SiField[] coarse, int[] wanted)
        {
            if (halo < 0) halo = RequiredHaloCells(res, meters, wanted);
            var need = CollectNeeded(wanted);
            bool ero = false;
            for (int i = 0; i < nodes.Length; i++) if (need[i] && nodes[i].op == SiNodeOp.Erosion) ero = true;
            if (ero && coarse == null) coarse = Evaluate(Mathf.Min(res, 257), meters);

            var outMask = OutMask(wanted);
            var full = new SiField[nodes.Length];
            for (int i = 0; i < nodes.Length; i++) if (outMask[i]) full[i] = new SiField(res, meters);

            tiles = Mathf.Max(1, tiles);
            int w = Mathf.Max(1, (res - 1) / tiles);
            for (int tz = 0; tz < tiles; tz++)
                for (int tx = 0; tx < tiles; tx++)
                {
                    int x0 = tx * w, z0 = tz * w;
                    if (x0 >= res || z0 >= res) continue;
                    // 最后一块必须吃到 res-1：写 min(w, res-x0) 会把全图最后一行/列漏掉（留着 0），
                    // 那是接缝判据抓不到的漏写（重叠带里没有它），只有"分块 == 整场"能抓。
                    int ww = tx == tiles - 1 ? res - x0 : w;
                    int hh = tz == tiles - 1 ? res - z0 : w;
                    var t = EvaluateTile(res, meters, x0, z0, ww, hh, halo, coarse, wanted);
                    for (int i = 0; i < nodes.Length; i++)
                    {
                        if (!outMask[i] || t.Fields[i] == null) continue;
                        var dst = full[i].Data; var src = t.Fields[i].Data;
                        for (int z = 0; z < hh; z++)
                            Array.Copy(src, (z0 + z - t.SZ0) * t.S + (x0 - t.SX0), dst, (z0 + z) * res + x0, ww);
                    }
                }
            LastFields = full;
            return full;
        }

        // 侵蚀是整场算子（不是逐点），四通道结果留档供 splat/调试读取
        public SiField LastFlow, LastWear, LastDeposit, LastErodedHeight;

        /// <summary>Input 节点的外部场（自测与外部烘焙接入用）。</summary>
        public SiField[] Externs;

        /// <summary>G1 数学自测：45° 斜面必须读出 45.0±0.3°，平面曲率必须是 0.5。</summary>
        public static string SelfTest()
        {
            const int res = 257; const float meters = 1024f;
            var ramp = new SiField(res, meters);
            var flat = new SiField(res, meters);
            for (int z = 0; z < res; z++)
                for (int x = 0; x < res; x++)
                {
                    float wx = x * ramp.Cell;
                    ramp.Data[z * res + x] = wx * 1.0f;   // 斜率 1:1 = 45°
                    flat.Data[z * res + x] = 3f;
                }

            var g = new SiTerrainGraph { Externs = new[] { ramp, flat } };
            g.nodes = new[]
            {
                new SiNode { op = SiNodeOp.Input, p0 = 0f, a = -1, b = -1, c = -1, mask = -1 },
                new SiNode { op = SiNodeOp.Slope, a = -1, b = -1, c = 0, mask = -1, p0 = 2f },
                new SiNode { op = SiNodeOp.Input, p0 = 1f, a = -1, b = -1, c = -1, mask = -1 },
                new SiNode { op = SiNodeOp.Curvature, a = -1, b = -1, c = 2, mask = -1, p0 = 2f, p1 = 60f },
            };
            var f = g.Evaluate(res, meters);
            float slopeDeg = f[1].Sample(meters * 0.5f, meters * 0.5f) * 90f;
            float curv = f[3].Sample(meters * 0.5f, meters * 0.5f);
            bool slopeOk = Mathf.Abs(slopeDeg - 45f) <= 0.3f;
            bool curvOk = Mathf.Abs(curv - 0.5f) <= 0.002f;
            return "G1 slopeDeg=" + slopeDeg.ToString("0.00") + (slopeOk ? " OK" : " BAD")
                 + " curvature=" + curv.ToString("0.0000") + (curvOk ? " OK" : " BAD")
                 + " => " + ((slopeOk && curvOk) ? "PASS" : "FAIL");
        }

        /// <summary>河道覆盖率（flow&gt;0.6 的像素占比）。判据：1%–15%，太少=没河，太多=遍地水。</summary>
        public float FlowCoverage => LastFlow == null ? 0f
            : (float)System.Array.FindAll(LastFlow.Data, v => v > 0.6f).Length / LastFlow.Data.Length;

        /// <summary>长尾性：流量最大的 5% 像素持有的总流量占比。判据 ≥0.5。</summary>
        /// <summary>任意输出通道的占图比例（场均值）。通道语义由调用方给定：
        /// 城市地表四通道 = 植被(1-其余) / 土(soilOut) / 路面(rockOut) / 路缘(litterOut)。</summary>
        public float ChannelShare(int outIdx)
        {
            if (LastFields == null || outIdx < 0 || outIdx >= LastFields.Length) return 0f;
            var f = LastFields[outIdx];
            double s = 0;
            for (int i = 0; i < f.Data.Length; i++) s += f.Data[i];
            return (float)(s / f.Data.Length);
        }

        /// <summary>兼容旧名。注意：现在量的是 rockOut 通道（城市图里 = 路面），不再是"岩层"，
        /// 旧的「岩层 2%–8%」判据已随四通道语义作废。</summary>
        public float RockShare => ChannelShare(rockOut);

        public SiField[] LastFields;

        public float FlowTopShare
        {
            get
            {
                if (LastFlow == null || LastFlow.Data.Length == 0) return 0f;
                var d = (float[])LastFlow.Data.Clone();
                System.Array.Sort(d);
                int n = d.Length, top = Mathf.Max(1, n / 20);
                double sum = 0, topSum = 0;
                for (int i = 0; i < n; i++)
                {
                    sum += d[i];
                    if (i >= n - top) topSum += d[i];
                }
                return sum <= 1e-9 ? 0f : (float)(topSum / sum);
            }
        }

        // 侵蚀结果缓存（只在一次 Evaluate 内有效）：同源同参的第二个 Erosion 节点直接复用，
        // 不再重跑一遍水滴模拟。默认图里正好有两个这样的节点。
        private SiField _eroH, _eroFlow, _eroWear, _eroDep;
        private int _eroA = int.MinValue;
        private int _eroRes; private float _eroMeters; private uint _eroSeed;
        private float _eroP1, _eroP2, _eroP3, _eroP4, _eroP5;

        private SiField EvalErosionNode(SiNode n, int res, float meters, SiField[] f)
        {
            int srcIdx = n.a >= 0 ? n.a : 0;
            var src = f[srcIdx];
            float p1 = n.p1 <= 0f ? DefaultDroplets : n.p1;
            float p2 = n.p2 <= 0f ? DefaultErodeRadius : n.p2;
            float p3 = n.p3 <= 0f ? DefaultDepositRate : n.p3;
            float p4 = n.p4 <= 0f ? DefaultErodeRate : n.p4;
            float p5 = n.p5 <= 0f ? DefaultChannelAreaFrac : n.p5;
            bool hit = _eroH != null && _eroA == srcIdx && _eroRes == res
                       && Mathf.Approximately(_eroMeters, meters) && _eroSeed == seed
                       && Mathf.Approximately(_eroP1, p1) && Mathf.Approximately(_eroP2, p2)
                       && Mathf.Approximately(_eroP3, p3) && Mathf.Approximately(_eroP4, p4)
                       && Mathf.Approximately(_eroP5, p5);
            if (!hit)
            {
                var h = new SiField(res, meters);
                System.Array.Copy(src.Data, h.Data, h.Data.Length);
                var flow = new SiField(res, meters);
                var wear = new SiField(res, meters);
                var dep = new SiField(res, meters);
                Erode(h, flow, wear, dep, Mathf.Max(1000, (int)p1), DefaultErodeSteps, p2, p3, p4, p5, seed);
                // 不再做 maxF/SmoothStep 二次归一：flow 现在是 D8 汇流累积，本身已是河网掩膜。
                _eroH = h; _eroFlow = flow; _eroWear = wear; _eroDep = dep;
                _eroA = srcIdx; _eroRes = res; _eroMeters = meters; _eroSeed = seed;
                _eroP1 = p1; _eroP2 = p2; _eroP3 = p3; _eroP4 = p4; _eroP5 = p5;
            }
            LastFlow = _eroFlow; LastWear = _eroWear; LastDeposit = _eroDep; LastErodedHeight = _eroH;
            // p0 选通道：0=高度 1=流量 2=磨损 3=沉积
            int ch = (int)n.p0;
            var picked = ch == 1 ? _eroFlow : ch == 2 ? _eroWear : ch == 3 ? _eroDep : _eroH;
            if (n.mask < 0) return picked;
            // mask 律：out = lerp(in, op(in), mask)。高度通道的 in = 侵蚀前高度；
            // 流量/磨损/沉积是"从 0 累积"的量，in = 0 → 等价于乘 mask。
            var masked = new SiField(res, meters);
            var mk = f[n.mask];
            for (int i = 0; i < masked.Data.Length; i++)
            {
                float baseV = ch == 0 ? src.Data[i] : 0f;
                masked.Data[i] = Mathf.Lerp(baseV, picked.Data[i], Mathf.Clamp01(mk.Data[i]));
            }
            return masked;
        }

        /// <summary>Blur 是【半径有界】算子：整场不能逐点并行，但可以分块 —— halo ≥ 半径时内部与整场逐位一致。
        /// 复制输入 → 可分离高斯 → 按 mask 回混。</summary>
        private SiField EvalBlurNode(SiNode n, int res, float meters, SiField[] f,
                                     int gx0, int gz0, int globalRes, float cell)
        {
            var src = f[n.a >= 0 ? n.a : 0];
            var blurred = new SiField(res, meters, gx0, gz0, globalRes, cell);
            System.Array.Copy(src.Data, blurred.Data, blurred.Data.Length);
            BlurField(blurred, Mathf.Max(1, Mathf.RoundToInt(n.p0 <= 0f ? 3f : n.p0)));
            if (n.mask < 0) return blurred;
            var mk = f[n.mask];
            for (int i = 0; i < blurred.Data.Length; i++)
                blurred.Data[i] = Mathf.Lerp(src.Data[i], blurred.Data[i], Mathf.Clamp01(mk.Data[i]));
            return blurred;
        }

        private SiField EvalNode(int i, int res, float meters, SiField[] f)
            => EvalNodeRegion(i, res, meters, f, 0, 0, res, meters / Mathf.Max(1, res - 1), null);

        /// <summary>区域求值：gx0/gz0 = 本区域起点在全图中的采样索引（整场 = 0），globalRes = 全图每边采样数。
        /// 采样世界坐标一律按 (gx0 + x) * cell 计算 —— 与整场的 x * cell 走同一条浮点路径，
        /// 分块结果才能与整场【逐位】相同（只做到"近似相等"的话，tile/整场哈希闸就过不了）。
        /// coarse != null 时侵蚀节点改用 coarse 整场结果取样（汇流累积是全局量，不能分块）。</summary>
        private SiField EvalNodeRegion(int i, int res, float meters, SiField[] f,
                                       int gx0, int gz0, int globalRes, float cell, SiField[] coarse)
        {
            var n = nodes[i];
            // 整场算子（不能分块）：侵蚀。分块模式下按 coarse 整场结果双线性取样。
            if (n.op == SiNodeOp.Erosion || n.op == SiNodeOp.Thermal || n.op == SiNodeOp.Flow)
            {
                if (coarse != null) return ResampleFrom(coarse[i], res, meters, gx0, gz0, globalRes, cell);
                if (n.op == SiNodeOp.Erosion) return EvalErosionNode(n, res, meters, f);
                if (n.op == SiNodeOp.Thermal) return EvalThermalNode(n, res, meters, f);
                return EvalFlowNode(n, res, meters, f);
            }
            if (n.op == SiNodeOp.Blur) return EvalBlurNode(n, res, meters, f, gx0, gz0, globalRes, cell);
            var outF = new SiField(res, meters, gx0, gz0, globalRes, cell);
            // 逐点算子：每个索引独立计算、只读更早的场 → 并行与串行逐位一致（确定性闸覆盖）
            SiParallel.For2D(res, res, (x, z) =>
            {
                float wx = (gx0 + x) * cell, wz = (gz0 + z) * cell;
                float v = Op(n, wx, wz, i, f);
                // mask 律：所有节点统一 lerp(in, op(in), mask)
                if (n.mask >= 0)
                {
                    float m = Mathf.Clamp01(f[n.mask].Sample(wx, wz));
                    float baseV = n.a >= 0 ? f[n.a].Sample(wx, wz) : v;
                    v = Mathf.Lerp(baseV, v, m);
                }
                outF.Data[z * res + x] = v;
            });
            return outF;
        }

        /// <summary>把整场场按世界坐标双线性取样到区域网格（分块模式下侵蚀节点的唯一来源）。</summary>
        private static SiField ResampleFrom(SiField src, int res, float meters,
                                            int gx0, int gz0, int globalRes, float cell)
        {
            var o = new SiField(res, meters, gx0, gz0, globalRes, cell);
            SiParallel.For2D(res, res, (x, z) =>
                o.Data[z * res + x] = src.Sample((gx0 + x) * cell, (gz0 + z) * cell));
            return o;
        }

        // ---------------------------------------------------------------- 热力侵蚀（2026-12-09）
        /// <summary>热力侵蚀（崖壁崩塌）：坡度超过休止角的那部分物质搬到最低邻格。
        /// 为什么必须有：水力侵蚀只搬"被水带走的"，陡崖本身会一直立着；热力侵蚀才生成崖底碎石坡。
        /// 确定性：双缓冲（只读 cur、只写 delta）→ 与遍历顺序/线程数无关。
        /// p0 = 休止角（米/格，0 = 取 0.5×格距）、p1 = 迭代次数（默认 12）、p2 = 搬运率（默认 0.5）。</summary>
        private SiField EvalThermalNode(SiNode n, int res, float meters, SiField[] f)
        {
            var src = f[n.a >= 0 ? n.a : 0];
            var outF = new SiField(res, meters);
            System.Array.Copy(src.Data, outF.Data, outF.Data.Length);
            float cell = meters / Mathf.Max(1, res - 1);
            float talus = n.p0 <= 0f ? 0.5f * cell : n.p0;
            int iters = Mathf.Clamp(n.p1 <= 0f ? 12 : (int)n.p1, 1, 200);
            float rate = Mathf.Clamp01(n.p2 <= 0f ? 0.5f : n.p2);
            ThermalErode(outF, talus, iters, rate);
            return outF;
        }

        /// <summary>热力侵蚀核心。talusMeters = 相邻格允许的最大高差（米）。只搬运不增减 → 质量守恒。</summary>
        public static void ThermalErode(SiField h, float talusMeters, int iterations, float rate)
        {
            int res = h.Res, n = res * res;
            var cur = h.Data;
            var delta = new float[n];
            float cap = Mathf.Clamp(rate, 0f, 0.5f);
            for (int it = 0; it < iterations; it++)
            {
                System.Array.Clear(delta, 0, n);
                for (int z = 0; z < res; z++)
                    for (int x = 0; x < res; x++)
                    {
                        int i = z * res + x;
                        float hi = cur[i];
                        float worst = 0f; int wi = -1;
                        for (int dz = -1; dz <= 1; dz++)
                            for (int dx = -1; dx <= 1; dx++)
                            {
                                if (dx == 0 && dz == 0) continue;
                                int nx = x + dx, nz = z + dz;
                                if (nx < 0 || nz < 0 || nx >= res || nz >= res) continue;
                                int ni = nz * res + nx;
                                // 对角方向允许落差按 √2 放大（等坡度，不是等高差）
                                float allow = talusMeters * ((dx != 0 && dz != 0) ? 1.41421356f : 1f);
                                float drop = hi - cur[ni] - allow;
                                if (drop > worst) { worst = drop; wi = ni; }
                            }
                        if (wi < 0) continue;
                        float move = worst * cap;
                        delta[i] -= move; delta[wi] += move;
                    }
                for (int i = 0; i < n; i++) cur[i] += delta[i];
            }
        }

        // ---------------------------------------------------------------- 河网可引用节点（2026-12-09）
        /// <summary>河网节点：priority-flood 填洼 + D8 汇流 → 河网掩膜（0..1）。
        /// 与 Erosion 内部同一套 FlowAccumulate，但这里的结果可被下游（Carve / 材质 / splat）引用。
        /// p0 = 河网起始汇水面积占比（0 = DefaultChannelAreaFrac）。</summary>
        private SiField EvalFlowNode(SiNode n, int res, float meters, SiField[] f)
        {
            var src = f[n.a >= 0 ? n.a : 0];
            var flow = new SiField(res, meters);
            FlowAccumulate(src, flow, n.p0 > 0f ? n.p0 : DefaultChannelAreaFrac);
            LastFlow = flow;
            return flow;
        }

        private float Op(SiNode n, float x, float z, int idx, SiField[] f)
        {
            switch (n.op)
            {
                case SiNodeOp.Const: return n.p0;
                case SiNodeOp.RoadGrid:
                    {
                        // 程序化路网：街距 p0(m)、路宽 p1(m)、抖动 p2(m)。返回 1=路面。
                        float sp = Mathf.Max(8f, n.p0);
                        float w = Mathf.Max(1f, n.p1);
                        float off = (SiWorldSeed.Hash01(Mathf.FloorToInt(x / sp), Mathf.FloorToInt(z / sp), seed) - 0.5f) * n.p2;
                        float dx = Mathf.Abs(Mathf.Repeat(x + off + sp * 0.5f, sp) - sp * 0.5f);
                        float dz = Mathf.Abs(Mathf.Repeat(z + off + sp * 0.5f, sp) - sp * 0.5f);
                        float d = Mathf.Min(dx, dz);
                        return 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(w * 0.5f, w * 0.5f + 2.5f, d));
                    }
                case SiNodeOp.Input:
                    return Externs != null && n.p0 >= 0 && n.p0 < Externs.Length
                        ? Externs[(int)n.p0].Sample(x, z) : 0f;
                case SiNodeOp.Fbm: return SiWorldSeed.Fbm(x * n.p0, z * n.p0, seed ^ (uint)(idx * 2654435761u), Mathf.Max(1, (int)n.p1));
                case SiNodeOp.Ridged:
                    { float v = SiWorldSeed.Fbm(x * n.p0, z * n.p0, seed ^ (uint)(idx * 2654435761u), Mathf.Max(1, (int)n.p1)); return 1f - Mathf.Abs(2f * v - 1f); }
                case SiNodeOp.Voronoi:
                    return Voronoi(x * n.p0, z * n.p0, (uint)(idx + 1));
                case SiNodeOp.Warp:
                    {
                        float s = n.p0 <= 0f ? 24f : n.p0;
                        float dx = (f[n.b].Sample(x, z) - 0.5f) * s;
                        float dz = (f[n.b].Sample(x + 31.7f, z - 17.3f) - 0.5f) * s;
                        return f[n.a >= 0 ? n.a : idx].Sample(x + dx, z + dz);
                    }
                case SiNodeOp.Slope:
                    {
                        // 必须是物理坡度：中心差分除以 2d，再 atan 成角度并归一化到 0..1。
                        // 旧实现是"未除 d 的高度差 ×18"，改采样分辨率就失真（对标清单 G1）。
                        var h = f[n.c >= 0 ? n.c : n.a];
                        float d = n.p0 <= 0f ? 2f : n.p0;
                        float hx = (h.Sample(x + d, z) - h.Sample(x - d, z)) / (2f * d);
                        float hz = (h.Sample(x, z + d) - h.Sample(x, z - d)) / (2f * d);
                        float deg = Mathf.Atan(Mathf.Sqrt(hx * hx + hz * hz)) * Mathf.Rad2Deg;
                        return Mathf.Clamp01(deg / 90f);
                    }
                case SiNodeOp.Curvature:
                    {
                        // 拉普拉斯（负=凹/谷，正=凸/脊），归一到 0..1，0.5=平
                        var h = f[n.c >= 0 ? n.c : n.a];
                        float d = n.p0 <= 0f ? 2f : n.p0;
                        float lap = (h.Sample(x + d, z) + h.Sample(x - d, z)
                                   + h.Sample(x, z + d) + h.Sample(x, z - d)
                                   - 4f * h.Sample(x, z)) / (d * d);
                        return Mathf.Clamp01(0.5f + lap * n.p1);
                    }
                case SiNodeOp.Aspect:
                    {
                        // 朝向 0..1（0=西 0.25=南 0.5=东 0.75=北），用于向阳/背阴材质
                        var h = f[n.c >= 0 ? n.c : n.a];
                        float d = n.p0 <= 0f ? 2f : n.p0;
                        float hx = h.Sample(x + d, z) - h.Sample(x - d, z);
                        float hz = h.Sample(x, z + d) - h.Sample(x, z - d);
                        float a = Mathf.Atan2(-hz, hx) / (2f * Mathf.PI) + 0.5f;
                        return a - Mathf.Floor(a);
                    }
                case SiNodeOp.Terrace:
                    { float v = f[n.a].Sample(x, z); float steps = Mathf.Max(1f, n.p0); float t = Mathf.Floor(v * steps + 0.5f) / steps; return Mathf.Lerp(v, t, Mathf.Clamp01(n.p1 <= 0f ? 1f : n.p1)); }
                case SiNodeOp.Remap: return Mathf.Lerp(n.p2, n.p3, Mathf.InverseLerp(n.p0, n.p1, f[n.a].Sample(x, z)));
                case SiNodeOp.Add: return f[n.a].Sample(x, z) + f[n.b].Sample(x, z);
                case SiNodeOp.Mul: return f[n.a].Sample(x, z) * f[n.b].Sample(x, z);
                case SiNodeOp.Lerp: { float t = Mathf.Clamp01(f[n.c].Sample(x, z)); return Mathf.Lerp(f[n.a].Sample(x, z), f[n.b].Sample(x, z), t); }
                case SiNodeOp.Clamp01: return Mathf.Clamp01(f[n.a].Sample(x, z));
                case SiNodeOp.HeightMask:
                    { float h = f[n.a].Sample(x, z); float lo = n.p0, hi = n.p1, fall = Mathf.Max(0.001f, n.p2 <= 0f ? 0.05f : n.p2); return SmoothFall(h, lo, hi, fall); }
                case SiNodeOp.SelectHeight:
                    { float h = f[n.c >= 0 ? n.c : n.a].Sample(x, z); return SmoothFall(h, n.p0, n.p1, Mathf.Max(0.001f, n.p2 <= 0f ? 0.05f : n.p2)); }
                case SiNodeOp.SelectSlope:
                    { float s = f[n.c >= 0 ? n.c : n.a].Sample(x, z); return SmoothFall(s, n.p0, n.p1, Mathf.Max(0.001f, n.p2 <= 0f ? 0.02f : n.p2)); }
                case SiNodeOp.RadialMask:
                    { float cx = n.p0, cz = n.p1, r = Mathf.Max(0.001f, n.p2); float d = Mathf.Sqrt((x - cx) * (x - cx) + (z - cz) * (z - cz)); return 1f - Mathf.Clamp01(d / r); }
                // ---- 2026-12-09：噪声地基（FastNoiseLite，MIT）----
                case SiNodeOp.Simplex:
                    return SiNoise.Simplex(x, z, n.p0 <= 0f ? 0.02f : n.p0,
                                           (int)(seed ^ (uint)(idx * 2654435761u)),
                                           (int)n.p1, (int)n.p2);
                case SiNodeOp.Cellular:
                    return SiNoise.Cellular(x, z, n.p0 <= 0f ? 0.05f : n.p0,
                                            (int)(seed ^ (uint)(idx * 2654435761u)), (int)n.p1);
                case SiNodeOp.NoiseWarp:
                    {
                        float amp = n.p1 <= 0f ? 24f : n.p1;
                        SiNoise.WarpOffset(x, z, n.p0 <= 0f ? 0.02f : n.p0,
                                           (int)(seed ^ (uint)(idx * 2654435761u)), amp,
                                           out float wdx, out float wdz);
                        if (n.a < 0) return Mathf.Clamp01(wdx / (2f * amp) + 0.5f);
                        return f[n.a].Sample(x + wdx, z + wdz);
                    }
                case SiNodeOp.Carve:
                    {
                        // 河谷下切：h − depth · smoothstep(lo, hi, flow)
                        float fl = Mathf.Clamp01(f[n.b].Sample(x, z));
                        float lo = n.p1 <= 0f ? 0.35f : n.p1;
                        float hi = n.p2 <= 0f ? 0.85f : n.p2;
                        float w = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(lo, hi, fl));
                        return f[n.a].Sample(x, z) - (n.p0 <= 0f ? 1.2f : n.p0) * w;
                    }
                default: return 0f;
            }
        }

        private static float SmoothFall(float v, float lo, float hi, float falloff)
        {
            float a = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(lo - falloff, lo, v));
            float b = 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(hi, hi + falloff, v));
            return a * b;
        }

        /// <summary>F1 Voronoi：整数网格哈希撒点，返回最近点距离（0..1）。</summary>
        private float Voronoi(float x, float z, uint salt)
        {
            int cx = Mathf.FloorToInt(x), cz = Mathf.FloorToInt(z);
            float best = 9f;
            for (int dz = -1; dz <= 1; dz++)
            for (int dx = -1; dx <= 1; dx++)
            {
                int gx = cx + dx, gz = cz + dz;
                float px = gx + SiWorldSeed.Hash01(gx, gz, seed ^ salt);
                float pz = gz + SiWorldSeed.Hash01(gx + 7919, gz - 104729, seed ^ salt);
                float d = (x - px) * (x - px) + (z - pz) * (z - pz);
                if (d < best) best = d;
            }
            return Mathf.Clamp01(Mathf.Sqrt(best));
        }

        /// <summary>确定性最小堆：键 (float, int) 字典序，平局按索引 → 出堆顺序与入堆顺序无关。</summary>
        private sealed class SiMinHeap
        {
            private float[] _k; private int[] _v; public int Count;
            public SiMinHeap(int cap) { _k = new float[Mathf.Max(16, cap)]; _v = new int[Mathf.Max(16, cap)]; }
            public void Push(float k, int v)
            {
                int i = Count++;
                if (i >= _k.Length) { Array.Resize(ref _k, _k.Length * 2); Array.Resize(ref _v, _v.Length * 2); }
                while (i > 0)
                {
                    int p = (i - 1) >> 1;
                    if (!Less(k, v, _k[p], _v[p])) break;
                    _k[i] = _k[p]; _v[i] = _v[p]; i = p;
                }
                _k[i] = k; _v[i] = v;
            }
            public int Pop(out float k)
            {
                k = _k[0]; int top = _v[0];
                int last = --Count;
                if (last > 0)
                {
                    float lk = _k[last]; int lv = _v[last];
                    int i = 0;
                    while (true)
                    {
                        int l = 2 * i + 1, r = l + 1, m = i;
                        float mk = lk; int mv = lv;
                        if (l < Count && Less(_k[l], _v[l], mk, mv)) { m = l; mk = _k[l]; mv = _v[l]; }
                        if (r < Count && Less(_k[r], _v[r], mk, mv)) { m = r; }
                        if (m == i) break;
                        _k[i] = _k[m]; _v[i] = _v[m]; i = m;
                    }
                    _k[i] = lk; _v[i] = lv;
                }
                return top;
            }
            private static bool Less(float ak, int av, float bk, int bv) => ak < bk || (ak == bk && av < bv);
        }

        /// <summary>D8 汇流累积（河网）：priority-flood 填洼 → 最陡下降路由 → 上游面积累加。
        /// 为什么换掉水滴 flow：1.8m 缓地形上水滴近似均匀游走（实测 coverage 51.6% / topShare 0.06），
        /// 而噪声场本身有谷线，D8 才能把它收敛成树枝状河网，且不改高度。
        /// 确定性：堆键 (filled, index)、排序比较器带索引平局 → 结果与线程/遍历顺序无关（DET-GRAPH 覆盖）。
        /// flow 输出 = 河网掩膜：acc/areaRef 经手写 smoothstep01（0.5→1）映射；
        /// areaRef = areaFrac × 全图格数（河网起始汇水面积：汇水面积超过全图 areaFrac 的格点才成河）。</summary>
        public static void FlowAccumulate(SiField height, SiField flow, float areaFrac)
        {
            int res = height.Res, n = res * res;
            if (flow.Res != res) throw new ArgumentException("flow 与 height 分辨率必须一致");
            var filled = (float[])height.Data.Clone();
            var seen = new bool[n];
            var heap = new SiMinHeap(n);
            for (int z = 0; z < res; z++)
                for (int x = 0; x < res; x++)
                    if (x == 0 || z == 0 || x == res - 1 || z == res - 1)
                    {
                        int i = z * res + x;
                        if (seen[i]) continue;
                        seen[i] = true; heap.Push(filled[i], i);
                    }
            // 填洼：每格取 max(原高, 父格高 + eps) → 除边界外每格都有严格更低的邻格（无内流洼地）
            const float eps = 1e-5f;
            while (heap.Count > 0)
            {
                int c = heap.Pop(out float k);
                int cx = c % res, cz = c / res;
                for (int dz = -1; dz <= 1; dz++)
                    for (int dx = -1; dx <= 1; dx++)
                    {
                        if (dx == 0 && dz == 0) continue;
                        int nx = cx + dx, nz = cz + dz;
                        if (nx < 0 || nz < 0 || nx >= res || nz >= res) continue;
                        int ni = nz * res + nx;
                        if (seen[ni]) continue;
                        seen[ni] = true;
                        float fv = Mathf.Max(filled[ni], k + eps);
                        filled[ni] = fv;
                        heap.Push(fv, ni);
                    }
            }
            // D8：每格路由到坡降最大的邻格（对角按 √2 折算）；边界格 = 出流口（recv = -1）
            var recv = new int[n];
            for (int i = 0; i < n; i++) recv[i] = -1;
            for (int z = 1; z < res - 1; z++)
                for (int x = 1; x < res - 1; x++)
                {
                    int i = z * res + x;
                    float best = 0f; int bi = -1;
                    for (int dz = -1; dz <= 1; dz++)
                        for (int dx = -1; dx <= 1; dx++)
                        {
                            if (dx == 0 && dz == 0) continue;
                            int ni = (z + dz) * res + (x + dx);
                            float drop = filled[i] - filled[ni];
                            if (drop <= 0f) continue;
                            float s = drop / ((dx != 0 && dz != 0) ? 1.41421356f : 1f);
                            if (s > best) { best = s; bi = ni; }
                        }
                    recv[i] = bi;
                }
            // 累加：按 filled 降序处理（接收方必然更早收齐上游）；平局按索引 → 结果唯一
            var order = new int[n];
            for (int i = 0; i < n; i++) order[i] = i;
            Array.Sort(order, (p, q) =>
            {
                float d = filled[q] - filled[p];
                return d != 0f ? (d > 0f ? 1 : -1) : p.CompareTo(q);
            });
            var acc = new float[n];
            for (int i = 0; i < n; i++) acc[i] = 1f;
            for (int k = 0; k < n; k++)
            {
                int i = order[k], r = recv[i];
                if (r >= 0) acc[r] += acc[i];
            }
            // 注意：Unity 的 Mathf.SmoothStep(from,to,t) 是【插值器】（输出恒落在 [from,to]），
            // 不是阈值掩膜 —— 拿它做「低于阈值=0」会让全图都 ≥from（实测 topShare 只有 0.078）。
            // 这里手写 smoothstep01：acc < 0.5·areaRef → 0，acc ≥ areaRef → 1。
            float areaRef = Mathf.Max(1f, areaFrac * n);
            for (int i = 0; i < n; i++)
            {
                float t = Mathf.Clamp01((acc[i] / areaRef - 0.5f) / 0.5f);
                flow.Data[i] = t * t * (3f - 2f * t);
            }
        }

        /// <summary>侵蚀（默认参数版）：flow = D8 汇流累积，侵蚀率/河网阈值取默认常量。</summary>
        public static void Erode(SiField height, SiField flow, SiField wear, SiField deposit,
                                 int droplets, int maxSteps, float radiusMeters, float depositRate, uint seed)
            => Erode(height, flow, wear, deposit, droplets, maxSteps, radiusMeters, depositRate,
                     DefaultErodeRate, DefaultChannelAreaFrac, seed);

        /// <summary>侵蚀：flow = D8 汇流累积（取侵蚀前高度），Height/Wear/Deposit = 水滴侵蚀。
        /// erodeRate 取代旧硬编码 0.3（0.3 会把 1.8m 缓地形磨平 14%）。</summary>
        public static void Erode(SiField height, SiField flow, SiField wear, SiField deposit,
                                 int droplets, int maxSteps, float radiusMeters, float depositRate,
                                 float erodeRate, float channelAreaFrac, uint seed)
        {
            // 河网必须从【侵蚀前】高度算：水滴会改高度，用侵蚀后高度就成了"侵蚀改河网"的循环。
            FlowAccumulate(height, flow, channelAreaFrac);
            int res = height.Res; float cell = height.Cell;
            int rad = Mathf.Max(1, Mathf.RoundToInt(radiusMeters / Mathf.Max(0.01f, cell)));
            for (int d = 0; d < droplets; d++)
            {
                float hx = SiWorldSeed.Hash01(d, 17, seed) * (res - 3) + 1;
                float hz = SiWorldSeed.Hash01(d, 91, seed) * (res - 3) + 1;
                float dirX = 0f, dirZ = 0f, speed = 1f, water = 1f, sediment = 0f;
                for (int step = 0; step < maxSteps; step++)
                {
                    int ix = Mathf.Clamp((int)hx, 0, res - 2), iz = Mathf.Clamp((int)hz, 0, res - 2);
                    float tx = hx - ix, tz = hz - iz;
                    float h00 = height.Data[iz * res + ix], h10 = height.Data[iz * res + ix + 1];
                    float h01 = height.Data[(iz + 1) * res + ix], h11 = height.Data[(iz + 1) * res + ix + 1];
                    float gx = Mathf.Lerp(h10 - h00, h11 - h01, tz);
                    float gz = Mathf.Lerp(h01 - h00, h11 - h10, tx);
                    dirX = dirX * 0.4f - gx * 0.6f; dirZ = dirZ * 0.4f - gz * 0.6f;
                    float len = Mathf.Sqrt(dirX * dirX + dirZ * dirZ);
                    if (len < 1e-4f) break;
                    dirX /= len; dirZ /= len;
                    hx += dirX; hz += dirZ;
                    if (hx < 1 || hz < 1 || hx >= res - 2 || hz >= res - 2) break;

                    int nx = Mathf.Clamp((int)hx, 0, res - 2), nz = Mathf.Clamp((int)hz, 0, res - 2);
                    float oldH = height.Data[iz * res + ix];
                    float newH = height.Data[nz * res + nx];
                    float dh = newH - oldH;
                    float capacity = Mathf.Max(0.0001f, -dh) * speed * water * 4f;

                    if (sediment > capacity || dh > 0f)
                    {
                        float amount = dh > 0f ? Mathf.Min(dh, sediment) : (sediment - capacity) * depositRate;
                        sediment -= amount;
                        height.Data[iz * res + ix] += amount;
                        deposit.Data[iz * res + ix] += amount;
                    }
                    else
                    {
                        float amount = Mathf.Min((capacity - sediment) * erodeRate, -dh);
                        // 守恒：先求邻域权重和，再按归一权重分配；sediment 只加真实挖走的量。
                        // 旧实现按 rad*rad*3 除（Σw≈1.047rad²）→ 每步多算 65% 沉积，地形被抬高/抹平。
                        float sumW = 0f;
                        for (int rz = -rad; rz <= rad; rz++)
                        for (int rx = -rad; rx <= rad; rx++)
                        {
                            float w = 1f - Mathf.Clamp01(Mathf.Sqrt(rx * rx + rz * rz) / Mathf.Max(1f, rad));
                            if (w > 0f) sumW += w;
                        }
                        if (sumW <= 1e-6f) sumW = 1f;
                        float taken = 0f;
                        for (int rz = -rad; rz <= rad; rz++)
                        for (int rx = -rad; rx <= rad; rx++)
                        {
                            int ex = ix + rx, ez = iz + rz;
                            if (ex < 0 || ez < 0 || ex >= res || ez >= res) continue;
                            float w = 1f - Mathf.Clamp01(Mathf.Sqrt(rx * rx + rz * rz) / Mathf.Max(1f, rad));
                            if (w <= 0f) continue;
                            float take = amount * (w / sumW);
                            height.Data[ez * res + ex] -= take;
                            wear.Data[ez * res + ex] += take;
                            taken += take;
                        }
                        sediment += taken;
                    }
                    speed = Mathf.Sqrt(Mathf.Max(0.01f, speed * speed + dh * -9.8f));
                    water *= 0.99f;
                }
            }
        }

        /// <summary>可分离高斯模糊（mask 软化必备）。</summary>
        public static void BlurField(SiField f, int radius)
        {
            int res = f.Res; radius = Mathf.Max(1, radius);
            var tmp = new float[f.Data.Length];
            float sigma = radius / 2f, twoS = 2f * sigma * sigma;
            for (int z = 0; z < res; z++)
            for (int x = 0; x < res; x++)
            {
                float sum = 0f, wsum = 0f;
                for (int k = -radius; k <= radius; k++)
                {
                    int sx = Mathf.Clamp(x + k, 0, res - 1);
                    float w = Mathf.Exp(-(k * k) / twoS);
                    sum += f.Data[z * res + sx] * w; wsum += w;
                }
                tmp[z * res + x] = sum / wsum;
            }
            for (int z = 0; z < res; z++)
            for (int x = 0; x < res; x++)
            {
                float sum = 0f, wsum = 0f;
                for (int k = -radius; k <= radius; k++)
                {
                    int sz = Mathf.Clamp(z + k, 0, res - 1);
                    float w = Mathf.Exp(-(k * k) / twoS);
                    sum += tmp[sz * res + x] * w; wsum += w;
                }
                f.Data[z * res + x] = sum / wsum;
            }
        }

        /// <summary>默认图：城市地貌（草基底 / 铺装 / 土 / 岩），带 mask 驱动。</summary>
        public static SiTerrainGraph CreateDefault()
        {
            var g = new SiTerrainGraph();
            var L = new System.Collections.Generic.List<SiNode>();
            int N(SiNodeOp op, int a = -1, int b = -1, int c = -1, int mask = -1,
                  float p0 = 0, float p1 = 0, float p2 = 0, float p3 = 0, float p4 = 0, float p5 = 0)
            { L.Add(new SiNode { op = op, a = a, b = b, c = c, mask = mask, p0 = p0, p1 = p1, p2 = p2, p3 = p3, p4 = p4, p5 = p5 }); return L.Count - 1; }

            int baseH = N(SiNodeOp.Fbm, p0: 0.035f, p1: 4);
            int half = N(SiNodeOp.Remap, baseH, p0: 0f, p1: 1f, p2: -0.5f, p3: 0.5f);
            int wsrc = N(SiNodeOp.Fbm, p0: 0.011f, p1: 2);
            int warped = N(SiNodeOp.Warp, a: half, b: wsrc, p0: 26f);
            // 侵蚀：Flow = D8 汇流累积（河网），Height/Wear/Deposit = 水滴侵蚀；侵蚀高度不回灌 heightOut。
            // 参数写进 JSON（不靠「0=默认」），保证盘上图自解释、可复跑。
            int eroded = N(SiNodeOp.Erosion, a: warped, p0: 0f, p1: DefaultDroplets, p2: DefaultErodeRadius,
                           p3: DefaultDepositRate, p4: DefaultErodeRate, p5: DefaultChannelAreaFrac);
            int flowN = N(SiNodeOp.Erosion, a: warped, p0: 1f, p1: DefaultDroplets, p2: DefaultErodeRadius,
                          p3: DefaultDepositRate, p4: DefaultErodeRate, p5: DefaultChannelAreaFrac);
            // 对照实验：侵蚀链路暂时绕过（守恒未修前它会把地形磨平），
            // 先用原始高度验岩层占比是否落进 2%–8%。
            int slope = N(SiNodeOp.Slope, c: warped, p0: 2f);

            // 坡度已改为真实物理坡度（deg/90）；1.8m 起伏的地形斜率只有 2–6%，
            // 旧阈值 0.18/0.62 是按 ×18 的假尺度写的，保留会让岩层几乎不出现。
            // 1.8m 缓地形上坡度只有 ~2°，"坡度驱动岩层"物理上不可能触发（实测 share=0.000）。
            // 改为【凸脊曲率 + 高频噪声】双条件：岩只在脊线与碎石带出现，占比目标 2%–5%。
            int curvN = N(SiNodeOp.Curvature, c: warped, p0: 2f, p1: 0.5f);
            int convex = N(SiNodeOp.SelectHeight, c: curvN, p0: 0.56f, p1: 0.72f, p2: 0.04f);
            int rockN = N(SiNodeOp.Fbm, p0: 0.075f, p1: 3);
            // 实测：p0=0.64 时岩占比 21.5%（过多）。抬到 0.74/0.88 目标 2%–6%。
            int rockSeed = N(SiNodeOp.SelectHeight, c: rockN, p0: 0.74f, p1: 0.88f, p2: 0.03f);
            // 实测：1.8m 地形上曲率也恒为 0.5（平面），任何"曲率/坡度门控"都会归零。
            // 所以岩层只能用纯噪声撒点（碎片/露头），这是缓地形上唯一可行的做法。
            int rockMask = rockSeed;

            // ---- 城市地表分工（用户要求：路面/包边/土/植被 分开）----
            int roadN = N(SiNodeOp.RoadGrid, p0: 64f, p1: 7f, p2: 3f);            // 64m 街距、7m 路宽
            int roadWide = N(SiNodeOp.RoadGrid, p0: 64f, p1: 13f, p2: 3f);        // 外侧一圈
            int roadInv = N(SiNodeOp.Remap, roadWide, p0: 0f, p1: 1f, p2: 1f, p3: 0f);
            int curbMask = N(SiNodeOp.Mul, roadWide, roadInv);                     // 环带 = 路缘
            int soilNoise = N(SiNodeOp.Fbm, p0: 0.03f, p1: 3);
            int soilRaw = N(SiNodeOp.SelectHeight, c: soilNoise, p0: 0.55f, p1: 0.78f, p2: 0.05f);
            int soilCity = N(SiNodeOp.Mul, soilRaw, roadInv);                      // 土不能在路面
            int patch = N(SiNodeOp.Fbm, p0: 0.02f, p1: 3);
            int soilMask = N(SiNodeOp.SelectHeight, c: patch, p0: 0.55f, p1: 0.80f, p2: 0.05f);
            int litterNoise = N(SiNodeOp.Fbm, p0: 0.012f, p1: 2);
            int litterMask = N(SiNodeOp.SelectHeight, c: litterNoise, p0: 0.62f, p1: 0.86f, p2: 0.04f);

            g.nodes = L.ToArray();
            g.heightOut = warped;
            g.soilOut = soilCity;   // G = 土
            g.rockOut = roadN;      // B = 路面（原来这里是岩层，已由路面取代）
            // A = 路缘。必须是 RoadGrid 环带 curbMask（#14），不能是噪声撒点：
            // 闸门 CH-CURB 判「必须派生自 RoadGrid」+「与路面互斥」，旧写法被下面一行覆盖成
            // litterMask（噪声），实测路缘 15.53%、压路面 6.20% —— 那是覆盖写错，不是设计。
            g.litterOut = curbMask;
            // 植被 R = 1 − 土 − 路面 − 路缘，由图集侧归一化算出，不占输出端口。
            g.grassOut = -1;
            // 未接输出的实验节点（保留作结论 A 的证据：1.8m 缓地形上坡度/曲率恒不触发，
            // 任何「坡度/曲率门控」的材质层都会归零）：slope/curvN/convex/rockN/rockSeed、
            // patch/soilMask、litterNoise/litterMask、eroded（侵蚀高度不回灌 heightOut，
            // 见 job 38：实测侵蚀把起伏磨掉 14%，std 比 0.859 < 0.9）。
            return g;
        }
    }
}
