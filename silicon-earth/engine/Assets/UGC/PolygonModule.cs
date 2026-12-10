using System;
using UnityEngine;

namespace SiliconEarth.Ugc
{
    /// <summary>POLYGON 资产里一个可放置模块的静态描述（由 PolygonCatalogueBuilder 扫描 prefab 生成）。
    /// 旧的体素/贴片路线用 block.json 手工登记；这里改为从 prefab 实测包围盒，避免手填尺寸与实物不一致。
    /// 只读数据，不含任何资产引用（prefab 由路径/GUID 在需要时加载）。</summary>
    [Serializable]
    public sealed class PolygonModule
    {
        public string id;            // 稳定 id：{包号}/{prefab 短名}，全小写、下划线转连字符
        public string guid;          // prefab 的 AssetDatabase GUID，路径改名后仍可定位
        public string pack;          // "AD-022"
        public string packName;      // "PolygonCity"
        public string category;      // building / prop / vehicle / environment / character / other
        public string subcategory;   // 路径里的子目录，如 "Buildings/Apartment"
        public string prefabPath;    // "Assets/_External/Reference/_Reference/POLYGON/AD-022/..."
        public Vector3 size;         // 世界尺寸（米）
        public Vector3 center;       // 包围盒中心（相对 prefab 原点）
        public int cellsX;           // 2m 格占位（向上取整）
        public int cellsZ;
        public int tier;             // 0=街道主件（建造面板首屏），1=城市补充件
        public int vertexHint;       // 粗略顶点数，用于预算提示（不是精确值）
        public string[] tags;        // 推断标签：apartment / door / roof / street-lamp ...

        public Vector3 Min => center - size * 0.5f;
        public Vector3 Max => center + size * 0.5f;

        /// <summary>占地宽（格）。yaw 90/270 时与深度互换。</summary>
        public int CellsX(int yaw)
        {
            return (yaw / 90) % 2 == 0 ? cellsX : cellsZ;
        }

        /// <summary>占地深（格）。</summary>
        public int CellsZ(int yaw)
        {
            return (yaw / 90) % 2 == 0 ? cellsZ : cellsX;
        }

        /// <summary>包围盒中心按 yaw 旋到世界 XZ（y 不变）。
        /// 布局（position 是 pivot）与判据（footprint 按中心展开）必须共用这一份——
        /// 一边按格宽推进、一边按中心展开，相邻楼就会互相压（实测踩过）。</summary>
        public Vector3 RotatedCenter(int yaw)
        {
            var c = center;
            switch (((yaw % 360) + 360) % 360)
            {
                case 90: return new Vector3(c.z, c.y, -c.x);
                case 180: return new Vector3(-c.x, c.y, -c.z);
                case 270: return new Vector3(-c.z, c.y, c.x);
                default: return c;
            }
        }
    }

    /// <summary>目录索引里的一个包：tier 0=城市主线（默认开放），1=储备（不默认显示）。</summary>
    [Serializable]
    public sealed class CatalogPack
    {
        public string pack;
        public string packName;
        public int tier;      // 0 城市主线 / 1 储备
        public int scanned;   // 该包 prefab 总数（含未收录）
        public int count;     // 实际收录进目录的数量
    }
}
