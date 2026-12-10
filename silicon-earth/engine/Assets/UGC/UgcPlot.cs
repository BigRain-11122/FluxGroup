using System;
using System.Collections.Generic;
using UnityEngine;

namespace SiliconEarth.Ugc
{
    /// <summary>地块 v2：沿用旧 plot 的 64m 地块与四边接口（已验证能拼），
    /// 但从「32×32 的 2D 格 + 贴片块」换成「2m 放置网格 + POLYGON 模块实例」。</summary>
    [Serializable]
    public sealed class UgcPlot
    {
        public const string SchemaConst = "silicon-earth.ugc.plot/2";

        public string schema = SchemaConst;
        public string id;                 // 域/地块号，如 "city-01/p-0031"
        public int tileMeters = 64;
        public int gridMeters = 2;
        public UgcEdgeSet edges = new UgcEdgeSet();
        public UgcPlacement[] placements = new UgcPlacement[0];

        public int GridCells => gridMeters <= 0 ? 0 : tileMeters / gridMeters;
    }

    /// <summary>四条边的接口声明。相邻地块的同一条边必须相同，这是众包能拼上的前提（承旧 plot.schema 口径）。</summary>
    [Serializable]
    public sealed class UgcEdgeSet
    {
        public string n;
        public string e;
        public string s;
        public string w;

        public static readonly string[] Allowed = { "road", "sidewalk", "wall", "open", "none" };

        public bool IsValid()
        {
            return IsAllowed(n) && IsAllowed(e) && IsAllowed(s) && IsAllowed(w);
        }

        public static bool IsAllowed(string v)
        {
            return !string.IsNullOrEmpty(v) && Array.IndexOf(Allowed, v) >= 0;
        }
    }

    /// <summary>一次放置：模块 id + 地块局部坐标（米）+ 90° 步进旋转 + 缩放档。</summary>
    [Serializable]
    public sealed class UgcPlacement
    {
        public string moduleId;
        public Vector3 position;   // 相对地块原点（地块左下角）的局部坐标；层高看 baseY
        public float baseY;        // 楼层偏移（米）：0=地面；单层模块叠楼时每层 += 模块高
        public int yaw;            // 0 / 90 / 180 / 270
        public int scaleStep;      // 0=原始尺寸；预留 1=1.5x，2=2x
    }
}
