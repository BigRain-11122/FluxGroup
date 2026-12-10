using System;
using System.Collections.Generic;
using UnityEngine;

namespace SiliconEarth.Ugc
{
    /// <summary>地块校验的**唯一判据**：编辑器（保存前）与运行时（载入后）都调这一份。
    /// 对应旧路线的 validate-plot.mjs，但口径改为 3D 模块：占地格、AABB、yaw、未知 id、非法边。</summary>
    public static class UgcPlotValidator
    {
        public struct Issue
        {
            public string code;
            public string message;
            public int placementIndex;   // -1 = 地块级问题

            public override string ToString()
            {
                return "[" + code + "] " + (placementIndex >= 0 ? "placements[" + placementIndex + "]：" : "") + message;
            }
        }

        public static Issue[] Validate(UgcPlot plot, PolygonModuleCatalog catalog)
        {
            var issues = new List<Issue>();
            if (plot == null)
            {
                Add(issues, "PLOT_NULL", "地块为空", -1);
                return issues.ToArray();
            }
            if (plot.schema != UgcPlot.SchemaConst)
                Add(issues, "PLOT_SCHEMA", "schema 必须为 " + UgcPlot.SchemaConst + "，实际 " + plot.schema, -1);
            if (plot.tileMeters <= 0)
                Add(issues, "PLOT_TILE", "tileMeters 必须 > 0", -1);
            if (plot.gridMeters <= 0)
                Add(issues, "PLOT_GRID", "gridMeters 必须 > 0", -1);
            if (plot.tileMeters > 0 && plot.gridMeters > 0 && plot.tileMeters % plot.gridMeters != 0)
                Add(issues, "PLOT_GRID", "tileMeters 必须是 gridMeters 的整数倍", -1);
            if (plot.edges == null)
                Add(issues, "PLOT_EDGES", "缺 edges", -1);
            else if (!plot.edges.IsValid())
                Add(issues, "PLOT_EDGE_VALUE", "edges 只能是 " + string.Join("/", UgcEdgeSet.Allowed), -1);

            if (catalog == null)
                Add(issues, "CATALOG_NULL", "没有模块目录，无法校验模块 id", -1);

            var placed = new List<Rect>();
            var placedY = new List<Vector2>();   // 每个占地的 Y 区间，用于区分叠楼
            var placedIndex = new List<int>();   // 原始 placements 下标（回执要能指回原条目）
            var placements = plot.placements ?? new UgcPlacement[0];
            for (int i = 0; i < placements.Length; i++)
            {
                var p = placements[i];
                if (p == null) { Add(issues, "PLACEMENT_NULL", "空条目", i); continue; }
                if (string.IsNullOrEmpty(p.moduleId)) { Add(issues, "MODULE_ID_EMPTY", "moduleId 为空", i); continue; }
                if (p.yaw % 90 != 0) { Add(issues, "YAW_NOT_QUARTER", "yaw 必须是 90 的倍数，实际 " + p.yaw, i); continue; }

                var module = catalog == null ? null : catalog.Find(p.moduleId);
                if (module == null) { Add(issues, "MODULE_UNKNOWN", "目录里没有 " + p.moduleId, i); continue; }

                float scale = p.scaleStep == 0 ? 1f : (p.scaleStep == 1 ? 1.5f : 2f);
                Rect rect = Footprint(module, p, plot.gridMeters, scale);
                if (!Inside(rect, plot.tileMeters))
                {
                    Add(issues, "OUT_OF_BOUNDS",
                        "占地 " + rect + " 超出 0.." + plot.tileMeters + " 的地块", i);
                    continue;
                }
                float y0 = p.baseY;
                float y1 = p.baseY + module.size.y * scale;
                for (int j = 0; j < placed.Count; j++)
                {
                    if (!placed[j].Overlaps(rect)) continue;
                    var oy = placedY[j];
                    if (y1 <= oy.x + 0.001f || y0 >= oy.y - 0.001f) continue;   // 同 XZ、不同层：叠楼合法
                    // j 是「已放置」列表下标，不是 placements 下标——回执必须指回原条目（实测误定位）
                    Add(issues, "OVERLAP", "与 placements[" + placedIndex[j] + "] 占地重叠", i);
                    break;
                }
                placed.Add(rect);
                placedY.Add(new Vector2(y0, y1));
                placedIndex.Add(i);
            }
            return issues.ToArray();
        }

        /// <summary>把一次放置折算成 XZ 平面矩形（米）。旋转 90/270 时宽深互换。</summary>
        public static Rect Footprint(PolygonModule module, UgcPlacement placement, int gridMeters, float scale)
        {
            int cellsX = module.CellsX(placement.yaw);
            int cellsZ = module.CellsZ(placement.yaw);
            float w = cellsX * gridMeters * scale;
            float d = cellsZ * gridMeters * scale;
            // position 是 prefab **pivot**（窗口吸附的点），不是占地中心。
            // 实测 34.6%（1,440/4,157）模块的包围盒中心在 XZ 偏离 pivot > 0.5m，最大 15m；
            // 不把 center 旋到世界再加回去，越界/重叠判的就是错位的矩形。
            Vector3 c = module.RotatedCenter(placement.yaw) * scale;
            float cx = placement.position.x + c.x;
            float cz = placement.position.z + c.z;
            return new Rect(cx - w * 0.5f, cz - d * 0.5f, w, d);
        }

        /// <summary>把预制体局部偏移按 yaw 旋到世界 XZ（y 不变）。</summary>
        static Vector3 RotateXZ(Vector3 v, int yaw)
        {
            switch (((yaw % 360) + 360) % 360)
            {
                case 90: return new Vector3(v.z, v.y, -v.x);
                case 180: return new Vector3(-v.x, v.y, -v.z);
                case 270: return new Vector3(-v.z, v.y, v.x);
                default: return v;
            }
        }

        static bool Inside(Rect r, float tile)
        {
            return r.xMin >= -0.001f && r.yMin >= -0.001f && r.xMax <= tile + 0.001f && r.yMax <= tile + 0.001f;
        }

        static void Add(List<Issue> list, string code, string message, int index)
        {
            list.Add(new Issue { code = code, message = message, placementIndex = index });
        }
    }
}
