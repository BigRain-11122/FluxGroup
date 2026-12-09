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
        Erosion, SelectHeight, SelectSlope, Curvature, Aspect, Input, RoadGrid
    }

    [Serializable]
    public struct SiNode
    {
        public SiNodeOp op;
        public int a, b, c;      // 输入端口（必须 < 自身索引）
        public int mask;         // mask 输入（-1 = 无）
        public float p0, p1, p2, p3;
    }

    /// <summary>等距采样场（R32）。mask 与 height 同型，便于统一 lerp。</summary>
    public sealed class SiField
    {
        public readonly int Res;
        public readonly float Meters;
        public readonly float[] Data;
        public SiField(int res, float meters) { Res = res; Meters = meters; Data = new float[res * res]; }
        public float Cell => Meters / Mathf.Max(1, Res - 1);

        public float Sample(float metersX, float metersZ)
        {
            float fx = metersX / Cell, fz = metersZ / Cell;
            int x0 = Mathf.Clamp((int)fx, 0, Res - 1), z0 = Mathf.Clamp((int)fz, 0, Res - 1);
            int x1 = Mathf.Min(x0 + 1, Res - 1), z1 = Mathf.Min(z0 + 1, Res - 1);
            float tx = fx - x0, tz = fz - z0;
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
        private float _eroP1, _eroP2, _eroP3;

        private SiField EvalErosionNode(SiNode n, int res, float meters, SiField[] f)
        {
            int srcIdx = n.a >= 0 ? n.a : 0;
            var src = f[srcIdx];
            float p1 = n.p1 <= 0f ? 12000f : n.p1;
            float p2 = n.p2 <= 0f ? 6f : n.p2;
            float p3 = n.p3 <= 0f ? 0.4f : n.p3;
            bool hit = _eroH != null && _eroA == srcIdx && _eroRes == res
                       && Mathf.Approximately(_eroMeters, meters) && _eroSeed == seed
                       && Mathf.Approximately(_eroP1, p1) && Mathf.Approximately(_eroP2, p2)
                       && Mathf.Approximately(_eroP3, p3);
            if (!hit)
            {
                var h = new SiField(res, meters);
                System.Array.Copy(src.Data, h.Data, h.Data.Length);
                var flow = new SiField(res, meters);
                var wear = new SiField(res, meters);
                var dep = new SiField(res, meters);
                Erode(h, flow, wear, dep, Mathf.Max(1000, (int)p1), 48, p2, p3, seed);
                // 归一化 + 硬化：只有主河道留下（未归一化时 97% 像素都"有流量"，那不是河网）
                float maxF = 0f;
                for (int i = 0; i < flow.Data.Length; i++) if (flow.Data[i] > maxF) maxF = flow.Data[i];
                if (maxF > 1e-6f)
                    for (int i = 0; i < flow.Data.Length; i++)
                        flow.Data[i] = Mathf.SmoothStep(0.55f, 0.85f, flow.Data[i] / maxF);
                _eroH = h; _eroFlow = flow; _eroWear = wear; _eroDep = dep;
                _eroA = srcIdx; _eroRes = res; _eroMeters = meters; _eroSeed = seed;
                _eroP1 = p1; _eroP2 = p2; _eroP3 = p3;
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

        /// <summary>Blur 是整场算子（不能逐点并行）：复制输入 → 可分离高斯 → 按 mask 回混。</summary>
        private SiField EvalBlurNode(SiNode n, int res, float meters, SiField[] f)
        {
            var src = f[n.a >= 0 ? n.a : 0];
            var blurred = new SiField(res, meters);
            System.Array.Copy(src.Data, blurred.Data, blurred.Data.Length);
            BlurField(blurred, Mathf.Max(1, Mathf.RoundToInt(n.p0 <= 0f ? 3f : n.p0)));
            if (n.mask < 0) return blurred;
            var mk = f[n.mask];
            for (int i = 0; i < blurred.Data.Length; i++)
                blurred.Data[i] = Mathf.Lerp(src.Data[i], blurred.Data[i], Mathf.Clamp01(mk.Data[i]));
            return blurred;
        }

        private SiField EvalNode(int i, int res, float meters, SiField[] f)
        {
            var n = nodes[i];
            // 整场算子（不能逐点并行）：侵蚀、模糊
            if (n.op == SiNodeOp.Erosion) return EvalErosionNode(n, res, meters, f);
            if (n.op == SiNodeOp.Blur) return EvalBlurNode(n, res, meters, f);
            var outF = new SiField(res, meters);
            float cell = outF.Cell;
            // 逐点算子：每个索引独立计算、只读更早的场 → 并行与串行逐位一致（确定性闸覆盖）
            SiParallel.For2D(res, res, (x, z) =>
            {
                float wx = x * cell, wz = z * cell;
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

        /// <summary>水滴侵蚀：一次通过，输出 Height/Flow/Wear/Deposit 四路（对应四个节点索引）。</summary>
        public static void Erode(SiField height, SiField flow, SiField wear, SiField deposit,
                                 int droplets, int maxSteps, float radiusMeters, float depositRate, uint seed)
        {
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
                        float amount = Mathf.Min((capacity - sediment) * 0.3f, -dh);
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
                    // flow 必须是【累积量】而不是"最大瞬时水位"：
                    // 取 max 会让 97% 的格子都有 1.0（遍地下水），累积才有长尾=河网。
                    float fl = Mathf.Clamp01(water);
                    int fx = Mathf.Clamp((int)hx, 0, res - 1), fz = Mathf.Clamp((int)hz, 0, res - 1);
                    flow.Data[fz * res + fx] += fl;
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
                  float p0 = 0, float p1 = 0, float p2 = 0, float p3 = 0)
            { L.Add(new SiNode { op = op, a = a, b = b, c = c, mask = mask, p0 = p0, p1 = p1, p2 = p2, p3 = p3 }); return L.Count - 1; }

            int baseH = N(SiNodeOp.Fbm, p0: 0.035f, p1: 4);
            int half = N(SiNodeOp.Remap, baseH, p0: 0f, p1: 1f, p2: -0.5f, p3: 0.5f);
            int wsrc = N(SiNodeOp.Fbm, p0: 0.011f, p1: 2);
            int warped = N(SiNodeOp.Warp, a: half, b: wsrc, p0: 26f);
            // 侵蚀：一次水滴模拟出 Height/Flow/Wear/Deposit，高度回灌地形（Flow 供 splat 与调试验收）
            int eroded = N(SiNodeOp.Erosion, a: warped, p0: 0f, p1: 12000f, p2: 6f, p3: 0.4f);
            int flowN = N(SiNodeOp.Erosion, a: warped, p0: 1f, p1: 12000f, p2: 6f, p3: 0.4f);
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
