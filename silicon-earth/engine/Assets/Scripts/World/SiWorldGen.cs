// 硅基世界原创实现，2026-12-09。世界生成基础：种子契约 + 确定性噪声 + 高度场。
// 版权：硅基世界原创。算法为公开 value-noise/fBm 原理的独立实现，不复制第三方代码。
// 百万在线要求：地形/植被必须是"算法"而非"资产"——服务端只发种子，客户端各自生成，
// 因此这里的所有函数必须是【跨平台确定性】的：只用整数 hash + float32 四则运算，
// 绝不使用 Mathf.PerlinNoise（其实现可能随引擎版本/平台变化）。
using UnityEngine;

namespace SiliconEarth.World
{
    /// <summary>世界种子契约：所有派生数据都从 (worldSeed, 坐标) 复现。</summary>
    public static class SiWorldSeed
    {
        public const uint DefaultSeed = 0x5EED_1209u;

        /// <summary>确定性整数 hash（wyhash 风格 mix）。跨平台一致。</summary>
        public static uint Hash(uint x)
        {
            x ^= x >> 16; x *= 0x7feb352du;
            x ^= x >> 15; x *= 0x846ca68bu;
            x ^= x >> 16;
            return x;
        }

        public static uint Hash2(int x, int z, uint seed)
        {
            uint h = seed;
            h ^= Hash((uint)x + 0x9E3779B1u);
            h ^= Hash((uint)z + 0x85EBCA77u);
            return Hash(h);
        }

        /// <summary>把 hash 映射到 [0,1)。</summary>
        public static float Hash01(int x, int z, uint seed)
        {
            return (Hash2(x, z, seed) & 0x00FFFFFFu) / 16777216f;
        }

        /// <summary>地形种子（按块坐标派生，便于分块生成与流送）。</summary>
        public static uint TerrainSeed(uint worldSeed, int blockX, int blockZ)
        {
            return Hash2(blockX, blockZ, worldSeed ^ 0x7E44A1u);
        }

        /// <summary>植被种子（与地形种子分离，避免相关性）。</summary>
        public static uint VegetationSeed(uint worldSeed, int blockX, int blockZ)
        {
            return Hash2(blockX, blockZ, worldSeed ^ 0x1F07A3u);
        }

        // ---- deterministic value noise / fBm ----

        static float Smooth(float t) { return t * t * (3f - 2f * t); }

        /// <summary>2D value noise，返回 [0,1)。确定性。</summary>
        public static float ValueNoise(float x, float z, uint seed)
        {
            int xi = Mathf.FloorToInt(x);
            int zi = Mathf.FloorToInt(z);
            float xf = x - xi, zf = z - zi;
            float u = Smooth(xf), v = Smooth(zf);
            float a = Hash01(xi, zi, seed);
            float b = Hash01(xi + 1, zi, seed);
            float c = Hash01(xi, zi + 1, seed);
            float d = Hash01(xi + 1, zi + 1, seed);
            return Mathf.Lerp(Mathf.Lerp(a, b, u), Mathf.Lerp(c, d, u), v);
        }

        /// <summary>分形叠加（fBm）。octaves 建议 3–5。</summary>
        public static float Fbm(float x, float z, uint seed, int octaves, float lacunarity = 2f, float gain = 0.5f)
        {
            float sum = 0f, amp = 1f, norm = 0f;
            for (int i = 0; i < octaves; i++)
            {
                sum += ValueNoise(x, z, seed + (uint)i * 7919u) * amp;
                norm += amp;
                x *= lacunarity; z *= lacunarity; amp *= gain;
            }
            return norm > 0f ? sum / norm : 0f;
        }
    }

    /// <summary>
    /// 高度场：纯函数式地形高度查询。贴地、碰撞、可行走判定三处共用同一真值，
    /// 服务端与客户端用同一份实现即可保证位置一致。
    /// </summary>
    [System.Serializable]
    public struct SiHeightField
    {
        public uint worldSeed;
        [Tooltip("起伏幅度（米）。俯视角城市建议 1–3m")] public float amplitude;
        [Tooltip("基础频率（每米）")] public float frequency;
        [Tooltip("可行走坡度上限（正弦值，0.6≈37°）")] public float maxWalkableSlope;
        [Tooltip("水面高度（低于此高度不可走）")] public float waterLevel;

        public static SiHeightField Create(uint seed, float amplitude = 1.8f, float frequency = 0.035f)
        {
            return new SiHeightField
            {
                worldSeed = seed,
                amplitude = amplitude,
                frequency = frequency,
                maxWalkableSlope = 0.6f,
                waterLevel = -0.35f
            };
        }

        /// <summary>世界坐标高度（米）。纯函数，确定性。</summary>
        public float SampleHeight(float worldX, float worldZ)
        {
            // 4 octaves fBm，[-1,1] 映射后乘幅度。频率很低，保证俯视角下"轻微起伏"。
            float n = SiWorldSeed.Fbm(worldX * frequency, worldZ * frequency, worldSeed, 4);
            return (n - 0.5f) * 2f * amplitude;
        }

        /// <summary>坡度（高度梯度的模长，0=平地）。</summary>
        public float SlopeAt(float worldX, float worldZ, float eps = 0.5f)
        {
            float hx = SampleHeight(worldX + eps, worldZ) - SampleHeight(worldX - eps, worldZ);
            float hz = SampleHeight(worldX, worldZ + eps) - SampleHeight(worldX, worldZ - eps);
            float gx = hx / (2f * eps);
            float gz = hz / (2f * eps);
            return Mathf.Sqrt(gx * gx + gz * gz);
        }

        /// <summary>是否可行走：高于水面 且 坡度不超过上限。</summary>
        public bool IsWalkable(float worldX, float worldZ)
        {
            float h = SampleHeight(worldX, worldZ);
            if (h < waterLevel) return false;
            return SlopeAt(worldX, worldZ) <= maxWalkableSlope;
        }
    }
}
