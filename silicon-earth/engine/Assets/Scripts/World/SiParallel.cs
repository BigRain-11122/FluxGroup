// 硅基世界原创实现，2026-12-09。CPU 并行调度底座。
// 目标：吃满多核，而不是"一核干活其余围观"（本机 32 逻辑核）。
// 设计原则（务必遵守）：
//   1) 只并行【纯数据计算】——数组写入不同索引、纯函数、无共享可变状态；
//   2) Unity API（Mesh / Texture2D / GameObject / Transform / Physics）只在主线程调用；
//   3) 并行算数据 → 主线程一次性提交（建 Mesh、SetPixels32、实例化）；
//   4) 输出必须与单线程完全一致（每个索引独立计算，禁止依赖执行顺序）；
//   5) 小任务不并行（阈值以下用串行，避免调度开销 > 收益）。
using System;
using System.Threading.Tasks;

namespace SiliconEarth.World
{
    public static class SiParallel
    {
        /// <summary>并行度：留 1 核给主线程/系统，封顶 16（32 核机器也不会把调度器打满）。</summary>
        public static readonly int MaxDegree =
            Math.Max(1, Math.Min(Environment.ProcessorCount - 1, 16));

        /// <summary>调试/对比开关：关掉即完全串行，用于验证"并行结果 == 串行结果"。</summary>
        public static bool Enabled = true;

        /// <summary>小于该工作量直接串行（避免调度开销）。</summary>
        public const int MinItemsToParallelize = 256;

        public static void For(int fromExclusive, int toExclusive, Action<int> body)
        {
            int count = toExclusive - fromExclusive;
            if (count <= 0) return;
            if (!Enabled || MaxDegree <= 1 || count < MinItemsToParallelize)
            {
                for (int i = fromExclusive; i < toExclusive; i++) body(i);
                return;
            }
            Parallel.For(fromExclusive, toExclusive,
                new ParallelOptions { MaxDegreeOfParallelism = MaxDegree }, body);
        }

        /// <summary>二维遍历（行并行，行内串行）：适合顶点/像素这类二维数组。</summary>
        public static void For2D(int width, int height, Action<int, int> body)
        {
            if (width <= 0 || height <= 0) return;
            if (!Enabled || MaxDegree <= 1 || width * height < MinItemsToParallelize)
            {
                for (int y = 0; y < height; y++)
                    for (int x = 0; x < width; x++) body(x, y);
                return;
            }
            Parallel.For(0, height,
                new ParallelOptions { MaxDegreeOfParallelism = MaxDegree },
                y =>
                {
                    for (int x = 0; x < width; x++) body(x, y);
                });
        }
    }
}
