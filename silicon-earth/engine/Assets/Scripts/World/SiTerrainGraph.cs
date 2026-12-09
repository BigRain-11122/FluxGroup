// 硅基世界原创实现，2026-12-09。节点化地形求值器 v2（纯 C#，确定性，可并行）。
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
        Erosion, SelectHeight, SelectSlope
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
            for (int i = 0; i < nodes.Length; i++)
            {
                var n = nodes[i];
                if (n.a >= i || n.b >= i || n.c >= i || n.mask >= i) return false;
            }
            return true;
        }

        /// <summary>逐点求值（兼容接口；内部走 tile 求值结果缓存则在调用方负责）。</summary>
        public float HeightAt(float x, float z)
        {
            var f = Evaluate(Mathf.Max(64, Mathf.RoundToInt(1024f / 4f)), 1024f);
            return f[heightOut].Sample(x, z) * amplitude;
        }

        /// <summary>整图求值：返回每个节点的场（拓扑序），索引与 nodes 对应。</summary>
        public SiField[] Evaluate(int res, float meters)
        {
            var fields = new SiField[nodes.Length];
            for (int i = 0; i < nodes.Length; i++) fields[i] = EvalNode(i, res, meters, fields);
            return fields;
        }

        private SiField EvalNode(int i, int res, float meters, SiField[] f)
        {
            var n = nodes[i];
            var outF = new SiField(res, meters);
            for (int z = 0; z < res; z++)
            {
                float wz = z * outF.Cell;
                for (int x = 0; x < res; x++)
                {
                    float wx = x * outF.Cell;
                    float v = Op(n, wx, wz, i, f);
                    // mask 律：所有节点统一 lerp(in, op(in), mask)
                    if (n.mask >= 0)
                    {
                        float m = Mathf.Clamp01(f[n.mask].Sample(wx, wz));
                        float baseV = n.a >= 0 ? f[n.a].Sample(wx, wz) : v;
                        v = Mathf.Lerp(baseV, v, m);
                    }
                    outF.Data[z * res + x] = v;
                }
            }
            return outF;
        }

        private float Op(SiNode n, float x, float z, int idx, SiField[] f)
        {
            switch (n.op)
            {
                case SiNodeOp.Const: return n.p0;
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
                        var h = f[n.c >= 0 ? n.c : n.a];
                        float d = n.p0 <= 0f ? 2f : n.p0;
                        float h0 = h.Sample(x, z);
                        float hx = h.Sample(x + d, z), hz = h.Sample(x, z + d);
                        return Mathf.Clamp01((Mathf.Abs(hx - h0) + Mathf.Abs(hz - h0)) * 18f);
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
                        for (int rz = -rad; rz <= rad; rz++)
                        for (int rx = -rad; rx <= rad; rx++)
                        {
                            int ex = ix + rx, ez = iz + rz;
                            if (ex < 0 || ez < 0 || ex >= res || ez >= res) continue;
                            float w = 1f - Mathf.Clamp01(Mathf.Sqrt(rx * rx + rz * rz) / Mathf.Max(1f, rad));
                            if (w <= 0f) continue;
                            float take = amount * w / (rad * rad * 3f);
                            height.Data[ez * res + ex] -= take;
                            wear.Data[ez * res + ex] += take;
                        }
                        sediment += amount;
                    }
                    speed = Mathf.Sqrt(Mathf.Max(0.01f, speed * speed + dh * -9.8f));
                    water *= 0.99f;
                    float fl = Mathf.Clamp01(water);
                    int fx = Mathf.Clamp((int)hx, 0, res - 1), fz = Mathf.Clamp((int)hz, 0, res - 1);
                    if (flow.Data[fz * res + fx] < fl) flow.Data[fz * res + fx] = fl;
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
            int slope = N(SiNodeOp.Slope, c: warped, p0: 2f);

            int rockMask = N(SiNodeOp.SelectSlope, c: slope, p0: 0.18f, p1: 0.62f, p2: 0.06f);
            int patch = N(SiNodeOp.Fbm, p0: 0.02f, p1: 3);
            int soilMask = N(SiNodeOp.SelectHeight, c: patch, p0: 0.55f, p1: 0.80f, p2: 0.05f);
            int litterNoise = N(SiNodeOp.Fbm, p0: 0.012f, p1: 2);
            int litterMask = N(SiNodeOp.SelectHeight, c: litterNoise, p0: 0.62f, p1: 0.86f, p2: 0.04f);

            g.nodes = L.ToArray();
            g.heightOut = warped;
            g.soilOut = soilMask;
            g.rockOut = rockMask;
            g.litterOut = litterMask;
            g.grassOut = -1;
            return g;
        }
    }
}
