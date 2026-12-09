// 硅基宇宙原创实现，2026-12-09。地形笔刷内核（纯函数、确定性、可在闸门里断言）。
// 参考暴雪 WC3 World Editor 的笔刷手感：圆形衰减 w=(1-d²)²、抬升/压低/平滑/整平/噪声，
// 抬升量按格距缩放（不同分辨率下手感一致）。
using UnityEngine;

namespace SiliconEarth.World
{
    public enum SiBrushType { Raise = 0, Lower = 1, Smooth = 2, Flatten = 3, Noise = 4, Level = 5 }

    public static class SiSculptBrush
    {
        public static readonly string[] Names = { "抬升", "压低", "平滑", "整平", "噪声", "归零" };

        public static float Cell(int res, float meters) => meters / Mathf.Max(1, res - 1);

        /// <summary>对高度偏移场施加一次笔刷。delta 单位=米；scratch 至少 res*res（Smooth 需要快照）。
        /// 返回被影响的格数。确定性：固定遍历顺序 + Smooth 读快照 → 与调用次数累加顺序无关。</summary>
        public static int Apply(float[] delta, int res, float meters, SiBrushType type,
                                float cx, float cz, float radiusM, float strength, float[] scratch)
        {
            if (delta == null || delta.Length < res * res || radiusM <= 0f || strength <= 0f) return 0;
            float cell = Cell(res, meters);
            int x0 = Mathf.Clamp(Mathf.FloorToInt((cx - radiusM) / cell), 0, res - 1);
            int x1 = Mathf.Clamp(Mathf.CeilToInt((cx + radiusM) / cell), 0, res - 1);
            int z0 = Mathf.Clamp(Mathf.FloorToInt((cz - radiusM) / cell), 0, res - 1);
            int z1 = Mathf.Clamp(Mathf.CeilToInt((cz + radiusM) / cell), 0, res - 1);
            int n = res * res;

            float[] src = delta;
            if (type == SiBrushType.Smooth)
            {
                if (scratch == null || scratch.Length < n) return 0;
                System.Array.Copy(delta, scratch, n);
                src = scratch;
            }

            int cxi = Mathf.Clamp(Mathf.RoundToInt(cx / cell), 0, res - 1);
            int czi = Mathf.Clamp(Mathf.RoundToInt(cz / cell), 0, res - 1);
            float centerTarget = delta[czi * res + cxi];

            int touched = 0;
            for (int z = z0; z <= z1; z++)
                for (int x = x0; x <= x1; x++)
                {
                    float dx = x * cell - cx, dz = z * cell - cz;
                    float d = Mathf.Sqrt(dx * dx + dz * dz) / radiusM;
                    if (d >= 1f) continue;
                    float w = 1f - d * d; w *= w;
                    int i = z * res + x;
                    switch (type)
                    {
                        case SiBrushType.Raise: delta[i] += strength * w * cell; break;
                        case SiBrushType.Lower: delta[i] -= strength * w * cell; break;
                        case SiBrushType.Flatten:
                            delta[i] = Mathf.Lerp(delta[i], centerTarget, w * strength); break;
                        case SiBrushType.Level:
                            delta[i] = Mathf.Lerp(delta[i], 0f, w * strength); break;
                        case SiBrushType.Noise:
                            delta[i] += (SiWorldSeed.Hash01(x, z, 20261209u) - 0.5f) * 2f * strength * w * cell;
                            break;
                        case SiBrushType.Smooth:
                            {
                                float s = 0f; int c = 0;
                                if (x > 0) { s += src[i - 1]; c++; }
                                if (x < res - 1) { s += src[i + 1]; c++; }
                                if (z > 0) { s += src[i - res]; c++; }
                                if (z < res - 1) { s += src[i + res]; c++; }
                                if (c == 0) break;
                                delta[i] = Mathf.Lerp(src[i], s / c, w * strength);
                                break;
                            }
                    }
                    touched++;
                }
            return touched;
        }
    }
}
