// Silicon Earth original full-district scene builder, 2026-12-09 (clean-room).
// Data-driven assembly per city-3d-assembly doctrine: blockout -> dress -> lighting.
// Zones: mountains + lake + city blocks + farm + roads + vegetation + people + animals.
// All assets are existing POLYGON prefabs; shaders swapped to original SiliconToon cel family.
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace SiliconEarth.EditorTools
{
    // Shared data + placement helpers. Used by SiFullDistrictShot (the renderer).
    public static class SiFullDistrictBuilder
    {
        public const string P = "Assets/_External/Reference/_Reference/POLYGON/";

        // A placement record: prefab path, world pos, yaw, scale, shader family key.
        public struct Item
        {
            public string Path, Family;
            public Vector3 Pos;
            public float Yaw, Scale;
            public Item(string path, string family, float x, float y, float z, float yaw = 0f, float scale = 1f)
            { Path = path; Family = family; Pos = new Vector3(x, y, z); Yaw = yaw; Scale = scale; }
        }

        public static readonly string[] FAMILIES = { "ground", "building", "character", "foliage", "water" };
        // ALL assets use our own SiliconToon shaders (CEO directive: "都给我用我的shader").
        // POLYGON materials share the _BaseMap/_BumpMap attribute names with SiliconToon, so
        // clone+swap-shader preserves their textures. Flat roofs are a top-down-angle artifact;
        // the perspective 3D camera in SiFullDistrictShot reveals cel-lit facades properly.

        // ---- Zone 1: mountains backdrop + rocks ----
        static void AddMountains(List<Item> L)
        {
            string m1 = P+"AD-001/PolygonApocalypse/Prefabs/Generic/SM_Generic_Mountains_Grass_01.prefab";
            string m2 = P+"AD-001/PolygonApocalypse/Prefabs/Generic/SM_Generic_Mountains_Soft_01.prefab";
            string rock = P+"AD-001/PolygonApocalypse/Prefabs/Generic/SM_Generic_Small_Rocks_01.prefab";
            // Mountain ridge along the back (negative Z), varied scale.
            for (int i = 0; i < 11; i++)
                L.Add(new Item(i % 2 == 0 ? m1 : m2, "building", -60f + i*12f, -2f, -40f - (i%3)*3f, i*17f, 0.85f + (i%3)*0.18f));
            // Scattered rocks near the lake shore and field edges.
            float[] rx = { -34,-26,-18, 20, 28, 36, -12, 14 };
            float[] rz = { 16, 20, 12, 14, 18, 10, 26, 24 };
            for (int i = 0; i < rx.Length; i++)
                L.Add(new Item(rock, "building", rx[i], 0f, rz[i], i*33f, 0.8f + (i%3)*0.3f));
        }

        // ---- Zone 2: city blocks ----
        static void AddCity(List<Item> L)
        {
            string apt  = P+"AD-022/PolygonCity/Prefabs/Buildings/SM_Bld_Apartment_01.prefab";
            string apt2 = P+"AD-022/PolygonCity/Prefabs/Buildings/SM_Bld_Apartment_02.prefab";
            string corner = P+"AD-022/PolygonCity/Prefabs/Buildings/SM_Bld_Apartment_Corner_01.prefab";
            string shop = P+"AD-022/PolygonCity/Prefabs/Buildings/SM_Bld_Shop_05.prefab";
            string station = P+"AD-022/PolygonCity/Prefabs/Buildings/SM_Bld_Station_01.prefab";
            string church = P+"AD-021/PolygonTown/Prefabs/Buildings/SM_Bld_Church_01.prefab";
            string[] b = { apt, apt2, corner, shop, station, church };
            // Dense 3-row x 6-col downtown grid, small gaps => reads as a real city block.
            for (int row = 0; row < 3; row++)
                for (int col = 0; col < 6; col++)
                {
                    int i = row*6 + col;
                    float x = -25f + col*10f;
                    float z = -22f + row*11f;
                    L.Add(new Item(b[i % b.Length], "building", x, 0f, z, (i%4)*90f, 1f));
                }
        }

        // ---- Zone 3: farm ----
        static void AddFarm(List<Item> L)
        {
            string barn = P+"AD-023/PolygonFarm/Prefabs/Buildings/SM_Bld_Barn_01.prefab";
            string coop = P+"AD-023/PolygonFarm/Prefabs/Props/SM_Prop_Chicken_Coop_01.prefab";
            L.Add(new Item(barn, "building", -36f, 0f, 2f, 15f, 1.3f));
            L.Add(new Item(coop, "building", -30f, 0f, 10f, 0f, 1f));
        }

        // ---- Zone 4: roads ----
        static void AddRoads(List<Item> L)
        {
            string road = P+"AD-022/PolygonCity/Prefabs/Environments/SM_Env_Road_01.prefab";
            string cross = P+"AD-022/PolygonCity/Prefabs/Environments/SM_Env_Road_Crossing_01.prefab";
            // Main horizontal avenue + vertical cross; rest is ground/trees.
            for (int i = 0; i < 9; i++)
                L.Add(new Item(i == 4 ? cross : road, "ground", -32f + i*8f, 0.01f, 0f, 0f, 1f));
            for (int i = 0; i < 5; i++)
                L.Add(new Item(road, "ground", 8f, 0.01f, -16f + i*8f, 90f, 1f));
        }

        // ---- Zone 5: vegetation (trees + bushes), deterministic scatter ----
        static void AddVegetation(List<Item> L)
        {
            string[] trees = {
                P+"AD-015/PolygonNature/Prefabs/Trees/SM_Tree_01.prefab",
                P+"AD-015/PolygonNature/Prefabs/Trees/SM_Tree_02.prefab",
                P+"AD-015/PolygonNature/Prefabs/Trees/SM_Tree_Birch_01.prefab",
                P+"AD-015/PolygonNature/Prefabs/Trees/SM_Tree_03.prefab"
            };
            string bush = P+"AD-015/PolygonNature/Prefabs/Plants/SM_Plant_Bush_01.prefab";
            // Row of street trees along the avenue.
            float[] tx = { -36,-30,-24,-18,-12,-6, 6, 12, 18, 24, 30, 36 };
            for (int i = 0; i < tx.Length; i++)
                L.Add(new Item(trees[i % trees.Length], "foliage", tx[i], 0f, 7f + (i%2)*2f, i*29f, 1f));
            // Park cluster near the lake.
            float[] px = { 18,24,30,14,20,28,34,10 };
            float[] pz = { 18,20,16,24,26,22,18,20 };
            for (int i = 0; i < px.Length; i++)
                L.Add(new Item(trees[(i+1)%trees.Length], "foliage", px[i], 0f, pz[i], i*41f, 1f));
            for (int i = 0; i < 12; i++)
                L.Add(new Item(bush, "foliage", -38f + i*7f, 0f, 8f + (i%3)*2f, i*19f, 0.8f));
        }

        // ---- Zone 6: people ----
        static void AddPeople(List<Item> L)
        {
            string[] c = {
                "Character_Biker_01","Character_GamerGirl_01","Character_FireFighter_01",
                "Character_Grandma_01","Character_HipsterGirl_01","Character_FastFoodGuy_01",
                "Character_Gangster_01","Character_Grandpa_01"
            };
            float[] x = { -22,-16,-10,-4, 4, 10, 16, 22, -18, 18, -6, 6 };
            float[] z = { 3, 4, 2, 4, 3, 2, 4, 3, 6, 6, 7, 7 };
            for (int i = 0; i < x.Length; i++)
                L.Add(new Item(P+"AD-042/POLYGONCityCharacters/Prefabs/"+c[i%c.Length]+".prefab", "character", x[i], 0f, z[i], 180f, 1.4f));
        }

        // ---- Zone 7: animals (dog / fox / horse) ----
        static void AddAnimals(List<Item> L)
        {
            string dog  = P+"AD-003/PolygonDog/Prefabs/Dogs/Unity_SK_Animals_Dog_GoldenRetrieve_01.prefab";
            string fox  = P+"AD-003/PolygonDog/Prefabs/Dogs/Unity_SK_Animals_Dog_Fox_01.prefab";
            string wolf = P+"AD-003/PolygonDog/Prefabs/Dogs/Unity_SK_Animals_Dog_Wolf_01.prefab";
            string horse= P+"AD-043/POLYGONHorse/Prefab/PolygonHorse.prefab";
            // Enlarged so they read from the 55-degree top-down camera.
            L.Add(new Item(dog,  "character", -8f, 0f, 6f, 30f, 1.8f));
            L.Add(new Item(fox,  "character", 26f, 0f, 20f, 120f, 1.8f));
            L.Add(new Item(wolf, "character", 32f, 0f, 22f, 210f, 1.8f));
            L.Add(new Item(horse,"character", -32f, 0f, 8f, 70f, 1.6f));
        }

        public static List<Item> Compose()
        {
            var L = new List<Item>(256);
            AddMountains(L); AddCity(L); AddFarm(L); AddRoads(L);
            AddVegetation(L); AddPeople(L); AddAnimals(L);
            return L;
        }

        // Build the composed scene into the current (empty) scene. Returns counts.
        public static int Build(List<Item> items, Dictionary<string, Shader> shaders,
                                List<Material> tempMats, out int skipped)
        {
            int built = 0; skipped = 0;
            var root = new GameObject("FullDistrict");
            for (int i = 0; i < items.Count; i++)
            {
                var it = items[i];
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(it.Path);
                if (prefab == null) { Debug.LogWarning("[FULLDIST] missing " + it.Path); skipped++; continue; }
                var go = PrefabUtility.InstantiatePrefab(prefab) as GameObject;
                if (go == null) { skipped++; continue; }
                go.transform.SetParent(root.transform, true);
                go.transform.position = it.Pos;
                go.transform.rotation = Quaternion.Euler(0f, it.Yaw, 0f);
                go.transform.localScale = Vector3.one * it.Scale;

                Shader target = null;
                if (shaders.TryGetValue(it.Family, out target) && target != null)
                {
                    foreach (var r in go.GetComponentsInChildren<Renderer>(true))
                    {
                        var src = r.sharedMaterials;
                        var dst = new Material[src.Length];
                        for (int k = 0; k < src.Length; k++)
                        {
                            if (src[k] == null) { dst[k] = null; continue; }
                            var clone = new Material(src[k]);
                            clone.shader = target;
                            clone.name = "SI_Full_" + target.name;
                            if (r is SkinnedMeshRenderer) clone.EnableKeyword("ENABLE_VS_SKINNING");
                            tempMats.Add(clone);
                            dst[k] = clone;
                        }
                        r.sharedMaterials = dst;
                    }
                }
                built++;
            }
            return built;
        }
    }
}
#endif
