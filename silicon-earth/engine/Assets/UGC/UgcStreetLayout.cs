using System;
using System.Collections.Generic;
using UnityEngine;

namespace SiliconEarth.Ugc
{
    /// <summary>街墙布局器（纯算法，无 Editor 依赖，可单测）。
    /// 结构参考 ProceduralToolkit（MIT, Daniil Basmanov）的 HorizontalLayout：
    /// 沿街方向累加宽度，每个元素的 origin = 已占长度；这里把"立面元素"换成整栋建筑模块。
    /// 输出直接是一份 UgcPlot，交给 UgcPlotValidator 校验、UgcPlotInstaller 落地——
    /// 目录、布局、地块契约、校验、放置走同一条链。</summary>
    public static class UgcStreetLayout
    {
        public sealed class StreetPlan
        {
            public UgcPlot plot;
            public int leftCount;
            public int rightCount;
            public float leftFill;    // 左排街墙填充率（0..1）
            public float rightFill;
            public string[] leftIds;
            public string[] rightIds;
        }

        static readonly string[] ExcludeWords =
        {
            "door", "window", "roof", "stairs", "awning", "sign", "poster", "decal", "fence",
            "cover", "stack", "base", "floor", "fireescape", "planter", "ladder", "railing",
            "aircon", "pipe", "vent", "balcony", "trim", "escalator",
            "ground", "road", "sidewalk", "tile", "plane", "background", "parking", "grass",
            "glass", "curtain", "sky", "backdrop", "billboard", "decal",   // 玻璃幕墙/天空卡片不是独立楼
            "-wall", "-truss", "-floor", "-base", "-roof", "portable",        // 结构零件不是楼
            "canopy", "smokestack"   // 顶棚/烟囱不是街区楼房（塔类保留，可当街角地标）
        };

        /// <summary>规划两侧街墙。tileMeters=地块边长；roadHalfWidth=道路半宽；packOrder=包优先级（空=全部）。</summary>
        public static StreetPlan Build(PolygonModuleCatalog catalog, int tileMeters, int gridMeters,
                                float roadHalfWidth, string[] packOrder, int seed)
        {
            var plan = new StreetPlan();
            if (catalog == null) return plan;

            var pool = BuildPool(catalog, packOrder, seed);
            if (pool.Count == 0) return plan;

            float streetLength = tileMeters;
            var placements = new List<UgcPlacement>(48);
            var leftIds = new List<string>();
            var rightIds = new List<string>();

            // 两侧各自从 z=2 起铺到 tile-2，贴同一条街墙线（x 固定），所以不会参差
            float leftFill = FillSide(pool, placements, leftIds, true, streetLength, gridMeters, roadHalfWidth, tileMeters, seed + 1);
            float rightFill = FillSide(pool, placements, rightIds, false, streetLength, gridMeters, roadHalfWidth, tileMeters, seed + 2);

            plan.plot = new UgcPlot
            {
                id = "street/p-0001",
                tileMeters = tileMeters,
                gridMeters = gridMeters,
                edges = new UgcEdgeSet { n = "road", e = "open", s = "road", w = "open" },
                placements = placements.ToArray()
            };
            plan.leftCount = leftIds.Count;
            plan.rightCount = rightIds.Count;
            plan.leftFill = leftFill;
            plan.rightFill = rightFill;
            plan.leftIds = leftIds.ToArray();
            plan.rightIds = rightIds.ToArray();
            return plan;
        }

        static float FillSide(List<PolygonModule> pool, List<UgcPlacement> placements, List<string> ids,
                              bool left, float streetLength, int gridMeters, float roadHalfWidth,
                              int tileMeters, int seed)
        {
            float gap = 0.2f;
            float cursor = 2f;
            float limit = streetLength - 2f;
            float centerX = streetLength * 0.5f;
            int picked = 0, guard = 0;

            while (cursor < limit - 1f && guard++ < 64)
            {
                PolygonModule chosen = null;
                float chosenWidth = 0f;
                // 从游标处挑一件：能放下、且尽量填满（首选宽度接近剩余空间）
                for (int i = 0; i < pool.Count; i++)
                {
                    var m = pool[(picked + i) % pool.Count];
                    int yaw = left ? 90 : 270;
                    float w = m.CellsZ(yaw) * gridMeters;     // 沿街方向
                    float d = m.CellsX(yaw) * gridMeters;     // 进深方向
                    if (w <= 1f || d <= 0.5f) continue;
                    if (cursor + w > limit) continue;
                    if (d > 30f) continue;
                    chosen = m;
                    chosenWidth = w;
                    picked = (picked + i + 1) % pool.Count;
                    break;
                }
                if (chosen == null) break;

                int yaw2 = left ? 90 : 270;
                float depth = chosen.CellsX(yaw2) * gridMeters;
                // 抵消包围盒中心偏移：position 是 pivot，footprint 按中心展开，
                // 不减这一项相邻楼就会互相压、或整栋被推出地块（实测 9 条假重叠）
                var rc = chosen.RotatedCenter(yaw2);
                float x = (left ? centerX - roadHalfWidth : centerX + roadHalfWidth) - depth * 0.5f - rc.x;

                // POLYGON City 的正确用法：单层乐高单元（<=3.6m）按 3 层叠成楼；多层整楼单放。
                int floors = chosen.size.y <= 3.6f ? 3 : 1;
                for (int f = 0; f < floors; f++)
                {
                    placements.Add(new UgcPlacement
                    {
                        moduleId = chosen.id,
                        position = new Vector3(x, 0f, cursor + chosenWidth * 0.5f - rc.z),
                        baseY = f * chosen.size.y,
                        yaw = yaw2,
                        scaleStep = 0
                    });
                }
                ids.Add(chosen.id);
                cursor += chosenWidth + gap;
            }
            return limit <= 2f ? 0f : Mathf.Clamp01((cursor - 2f) / (limit - 2f));
        }

        /// <summary>候选池：整栋楼、够高、不是页面零件；按 seed 做确定性打乱，再按包优先级排序。</summary>
        static List<PolygonModule> BuildPool(PolygonModuleCatalog catalog, string[] packOrder, int seed)
        {
            var packRank = new Dictionary<string, int>();
            if (packOrder != null)
                for (int i = 0; i < packOrder.Length; i++) packRank[packOrder[i]] = i;

            var modules = catalog.modules ?? new PolygonModule[0];
            var pool = new List<PolygonModule>();
            for (int i = 0; i < modules.Length; i++)
            {
                var m = modules[i];
                if (m == null || m.category != "building") continue;
                if (packOrder != null && packOrder.Length > 0 && Array.IndexOf(packOrder, m.pack) < 0) continue;   // 只收指定包，混包会造成风格色带
                if (m.size.y < 3f || m.size.y > 14f) continue;   // 3m 单层单元靠叠楼成高；>14m 高塔顶面在俯视下抢镜
                float mx = Mathf.Max(m.size.x, m.size.z);
                if (mx < 3f || mx > 11f) continue;   // 街区尺度：5-11m 进深，太大会一屏只放两栋
                if (LooksLikePart(m.id)) continue;
                pool.Add(m);
            }

            var rng = new System.Random(seed);
            for (int i = pool.Count - 1; i > 0; i--)
            {
                int j = rng.Next(i + 1);
                var t = pool[i]; pool[i] = pool[j]; pool[j] = t;
            }
            pool.Sort((a, b) =>
            {
                int ra = packRank.ContainsKey(a.pack) ? packRank[a.pack] : 99;
                int rb = packRank.ContainsKey(b.pack) ? packRank[b.pack] : 99;
                return ra != rb ? ra.CompareTo(rb) : string.CompareOrdinal(a.id, b.id);
            });
            return pool;
        }

        static bool LooksLikePart(string id)
        {
            for (int i = 0; i < ExcludeWords.Length; i++)
                if (id.IndexOf(ExcludeWords[i], StringComparison.Ordinal) >= 0) return true;
            return false;
        }
    }
}
