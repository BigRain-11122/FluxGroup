// 硅基世界原创实现，2026-12-09。单图布局常量。
// CEO 令：单地图不要太大，不做无缝加载，换图就是换 scene。
// 一张图 = 16x16 个 64m 块 = 1024m x 1024m，正好铺满一张 2048 图集。
using UnityEngine;

namespace SiliconEarth.World
{
    public static class SiMapLayout
    {
        public const int BlocksPerSide = 16;
        public const int BlockMeters = 64;
        public const int MapMeters = BlocksPerSide * BlockMeters;

        public static Vector3 MapCenter => new Vector3(MapMeters * 0.5f, 0f, MapMeters * 0.5f);

        public static Vector3 BlockOrigin(int bx, int bz) => new Vector3(bx * BlockMeters, 0f, bz * BlockMeters);

        public static bool InMap(int bx, int bz) =>
            bx >= 0 && bx < BlocksPerSide && bz >= 0 && bz < BlocksPerSide;

        public static bool WorldToBlock(Vector3 world, out int bx, out int bz)
        {
            bx = Mathf.FloorToInt(world.x / BlockMeters);
            bz = Mathf.FloorToInt(world.z / BlockMeters);
            return InMap(bx, bz);
        }

        public const string MapMeshPath = "Assets/Art/StylizedTerrain/Generated/Blocks/Map_Mesh.asset";
        public const string SharedMaterialPath = "Assets/Art/StylizedTerrain/Generated/Blocks/SiTerrainAtlas_Mat.mat";
    }
}
