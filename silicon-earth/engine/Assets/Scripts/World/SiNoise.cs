// 硅基宇宙 · 噪声地基（2026-12-09）
// 为什么换轮子：自研 Fbm 是 value-noise 叠加，各向异性与网格伪影在高频段明显；
//   FastNoiseLite（MIT，Jordan Peck，GitHub 3592★）的 OpenSimplex2 / Cellular 是经过大规模
//   工程验证的实现，且单文件可拷、无依赖、确定性（同一 seed 同一坐标恒等）。
// 许可：FastNoiseLite-LICENSE.txt（MIT），本文件只做"确定性封装 + 值域归一"。
// 线程安全：FastNoiseLite 实例有可变状态，图求值是 SiParallel.For2D 多线程 →
//   每个线程一个实例（[ThreadStatic]），每次调用前重设 seed/freq，避免跨线程污染。
using System;
using UnityEngine;

namespace SiliconEarth.World
{
    public static class SiNoise
    {
        [ThreadStatic] private static FastNoiseLite _f;
        [ThreadStatic] private static int _seededWith = int.MinValue;

        private static FastNoiseLite Inst
        {
            get
            {
                if (_f == null)
                {
                    _f = new FastNoiseLite();
                    _f.SetNoiseType(FastNoiseLite.NoiseType.OpenSimplex2);
                    _f.SetFractalType(FastNoiseLite.FractalType.FBm);
                    _f.SetCellularDistanceFunction(FastNoiseLite.CellularDistanceFunction.Euclidean);
                    _f.SetCellularReturnType(FastNoiseLite.CellularReturnType.Distance);
                    _seededWith = int.MinValue;
                }
                return _f;
            }
        }

        private static void Seed(int seed)
        {
            if (_seededWith == seed) return;
            Inst.SetSeed(seed);
            _seededWith = seed;
        }

        /// <summary>OpenSimplex2 分形噪声 → 0..1。p1=octaves(1..8)，p2=0 FBm / 1 Ridged / 2 PingPong。</summary>
        public static float Simplex(float x, float z, float freq, int seed, int octaves, int type)
        {
            var f = Inst; Seed(seed);
            f.SetNoiseType(FastNoiseLite.NoiseType.OpenSimplex2);
            f.SetFrequency(Mathf.Max(1e-6f, freq));
            f.SetFractalType(type == 1 ? FastNoiseLite.FractalType.Ridged
                            : type == 2 ? FastNoiseLite.FractalType.PingPong
                                        : FastNoiseLite.FractalType.FBm);
            f.SetFractalOctaves(Mathf.Clamp(octaves <= 0 ? 4 : octaves, 1, 8));
            if (type == 2) f.SetFractalPingPongStrength(2.0f);
            return Mathf.Clamp01(f.GetNoise(x, z) * 0.5f + 0.5f);
        }

        /// <summary>Cellular(Worley) → 0..1，F1 距离 / 1.5 归一（碎石、斑块、干裂用）。
        /// p1: 0=Distance 1=CellValue 2=Distance2Sub。</summary>
        public static float Cellular(float x, float z, float freq, int seed, int returnType)
        {
            var f = Inst; Seed(seed);
            f.SetNoiseType(FastNoiseLite.NoiseType.Cellular);
            f.SetFrequency(Mathf.Max(1e-6f, freq));
            f.SetFractalType(FastNoiseLite.FractalType.None);
            f.SetCellularReturnType(returnType == 1 ? FastNoiseLite.CellularReturnType.CellValue
                                   : returnType == 2 ? FastNoiseLite.CellularReturnType.Distance2Sub
                                                     : FastNoiseLite.CellularReturnType.Distance);
            return Mathf.Clamp01(f.GetNoise(x, z) * 0.5f + 0.5f);
        }

        /// <summary>域扭曲偏移（米）：两个去相关的 simplex 场 × amp。用于 NoiseWarp 算子。</summary>
        public static void WarpOffset(float x, float z, float freq, int seed, float amp, out float dx, out float dz)
        {
            var f = Inst; Seed(seed);
            f.SetNoiseType(FastNoiseLite.NoiseType.OpenSimplex2);
            f.SetFrequency(Mathf.Max(1e-6f, freq));
            f.SetFractalType(FastNoiseLite.FractalType.FBm);
            f.SetFractalOctaves(3);
            dx = f.GetNoise(x, z) * amp;
            // 第二路用旋转坐标去相关（同一 seed 直接换点会与第一路强相关）
            dz = f.GetNoise(z + 137.13f, x - 71.71f) * amp;
        }
    }
}
