#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace SiliconEarth.Ugc.Editor
{
    /// <summary>夜班 B2：用真实目录模块自动拼一条 64m 街并出图（不依赖人手、不进 Play）。
    /// 首轮实测暴露两个问题，这里都修掉：
    ///   1) 有模块在 URP 下是洋红（材质不是 URP shader）→ 放置时做材质守卫并计数；
    ///   2) 按全库轮转取样导致风格混乱、街不成形 → 只用同一批城市包，两排贴路连续排布。
    /// 判据：placed >= 12、materialFixups 有记录、截图像一条街。
    /// 无头入口：UgcStreetProof.RunBatch。</summary>
    public static class UgcStreetProof
    {
        const string CatalogPath = "Assets/UGC/Catalog/polygon-catalog.json";
        const string ShotRel = "Logs/ugc-street-proof.png";
        const float Tile = 64f;
        const float Grid = 2f;
        const float RoadHalf = 4f;

        static readonly string[] StreetPacks = { "AD-022", "AD-021", "AD-035", "AD-027", "AD-008", "AD-002" };

        [MenuItem("Silicon Earth/UGC/4. Build Street Proof (auto)")]
        public static void RunMenu() { if (!Run(out string r)) Debug.LogError("[UGC-PROOF] " + r); else Debug.Log("[UGC-PROOF] " + r); }

        public static void RunBatch()
        {
            bool ok;
            string report;
            try { ok = Run(out report); }
            catch (Exception e) { ok = false; report = "EXCEPTION " + e; }
            Debug.Log("[UGC-PROOF] " + report);
            EditorApplication.Exit(ok ? 0 : 1);
        }

        static bool Run(out string report)
        {
            var text = AssetDatabase.LoadAssetAtPath<TextAsset>(CatalogPath);
            if (text == null) { report = "缺目录 " + CatalogPath; return false; }
            if (!PolygonModuleCatalog.TryParse(text.text, out PolygonModuleCatalog catalog, out string err))
            { report = "目录解析失败：" + err; return false; }

            var buildings = PickStreetBuildings(catalog);
            var props = PickProps(catalog);
            if (buildings.Count < 12) { report = "街景候选不足：" + buildings.Count; return false; }

            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var root = new GameObject("UGC Street Proof").transform;

            // 地面：URP Lit；shader 找不到就退回 Standard，绝不留下 null 材质
            // 地面/路面用 Unlit 固色：Lit 在无后处理、强方向光下会过曝成白，Unlit 不吃光照、颜色稳定。
            var groundShader = Shader.Find("Universal Render Pipeline/Unlit") ?? Shader.Find("Unlit/Color") ?? Shader.Find("Standard");
            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
            ground.name = "Ground";
            ground.transform.SetParent(root, false);
            ground.transform.position = new Vector3(Tile / 2f, 0f, Tile / 2f);
            ground.transform.localScale = new Vector3(Tile / 10f, 1f, Tile / 10f);
            var groundMat = new Material(groundShader) { name = "ProofGround" };
            SetColor(groundMat, new Color(0.26f, 0.27f, 0.29f));
            ground.GetComponent<Renderer>().sharedMaterial = groundMat;

            // 路面：一条深色长条，给街道一个中心
            var road = GameObject.CreatePrimitive(PrimitiveType.Cube);
            road.name = "Road";
            road.transform.SetParent(root, false);
            road.transform.position = new Vector3(Tile / 2f, 0.02f, Tile / 2f);
            road.transform.localScale = new Vector3(RoadHalf * 2f, 0.04f, Tile);
            var roadMat = new Material(groundShader) { name = "ProofRoad" };
            SetColor(roadMat, new Color(0.11f, 0.12f, 0.14f));
            road.GetComponent<Renderer>().sharedMaterial = roadMat;

            // 两排贴路连续排布
            int placed = 0, fixups = 0, bi = 0;
            float z = 3f;
            while (z < Tile - 6f && bi + 1 < buildings.Count && placed < 14)
            {
                var left = buildings[bi++];
                var right = buildings[bi++];
                float wL = left.CellsX(90) * Grid, dL = left.CellsZ(90) * Grid;
                float wR = right.CellsX(270) * Grid, dR = right.CellsZ(270) * Grid;
                float depth = Mathf.Max(dL, dR);
                if (z + depth > Tile - 3f) break;

                fixups += Place(left, new Vector3(Tile / 2f - RoadHalf - wL / 2f - 0.6f, 0f, z + depth / 2f), 90, root);
                placed++;
                fixups += Place(right, new Vector3(Tile / 2f + RoadHalf + wR / 2f + 0.6f, 0f, z + depth / 2f), 270, root);
                placed++;
                z += Mathf.Max(4f, depth * 0.85f);
            }

            // 沿街小件：路灯/长椅/垃圾桶
            int propPlaced = 0;
            for (int i = 0; i < props.Count && propPlaced < 12; i++)
            {
                float pz = 6f + propPlaced * 4.5f;
                if (pz > Tile - 5f) break;
                float px = Tile / 2f + (propPlaced % 2 == 0 ? -(RoadHalf + 1.2f) : (RoadHalf + 1.2f));
                fixups += Place(props[i], new Vector3(px, 0f, pz), 0, root);
                propPlaced++;
            }

            // 光与相机
            RenderSettings.skybox = null;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(0.48f, 0.5f, 0.53f);
            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.shadows = LightShadows.Soft;
            sun.intensity = 1.4f;
            sun.color = new Color(1f, 0.95f, 0.88f);
            sun.transform.rotation = Quaternion.Euler(50f, 208f, 0f);

            var camGo = new GameObject("Proof Camera");
            var cam = camGo.AddComponent<Camera>();
            cam.orthographic = true;
            cam.orthographicSize = 23f;          // 视野收进街段，别让 64m 地块全是空
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.58f, 0.68f, 0.78f);
            cam.nearClipPlane = 0.3f;
            cam.farClipPlane = 500f;
            float pitch = 60f * Mathf.Deg2Rad;    // 与旧资产机位一致
            var focus = new Vector3(Tile / 2f, 3f, 32f);
            var dir = new Vector3(0f, Mathf.Sin(pitch), -Mathf.Cos(pitch));
            camGo.transform.position = focus + dir * 80f;
            camGo.transform.LookAt(focus);

            Directory.CreateDirectory("Logs");
            string shot = Path.Combine(Directory.GetCurrentDirectory(), ShotRel);
            RenderTo(cam, shot);

            report = "placed=" + placed + " props=" + propPlaced + " fixes=" + fixups +
                     " shot=" + shot + " (pool=" + buildings.Count + ")";
            return placed >= 12;
        }

        /// <summary>放置并做材质守卫：非 URP shader 的材质替换为 URP Lit 克隆（保留贴图/颜色），返回修了几处。
        /// 替换只发生在内存里，不写回 prefab；这份场景只用于出图，不入库。</summary>
        static int Place(PolygonModule m, Vector3 xz, int yaw, Transform parent)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(m.prefabPath);
            if (prefab == null) return 0;
            var go = PrefabUtility.InstantiatePrefab(prefab, parent) as GameObject;
            if (go == null) return 0;
            go.transform.position = new Vector3(xz.x, m.size.y * 0.5f - m.center.y, xz.z);
            go.transform.rotation = Quaternion.Euler(0f, yaw, 0f);
            return FixMaterials(go);
        }

        /// <summary>URP Lit / Unlit 用 _BaseColor，Standard 用 _Color，两边都设，避免"设了不生效"。</summary>
        static void SetColor(Material m, Color c)
        {
            if (m.HasProperty("_BaseColor")) m.SetColor("_BaseColor", c);
            if (m.HasProperty("_Color")) m.SetColor("_Color", c);
            m.color = c;
        }

        static int FixMaterials(GameObject go)
        {
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            if (lit == null) return 0;
            int fixedCount = 0;
            var renderers = go.GetComponentsInChildren<Renderer>(true);
            for (int r = 0; r < renderers.Length; r++)
            {
                var mats = renderers[r].sharedMaterials;
                if (mats == null || mats.Length == 0) continue;
                bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    var src = mats[i];
                    if (src == null) continue;
                    if (src.shader != null && src.shader.name.StartsWith("Universal Render Pipeline/", StringComparison.Ordinal)) continue;

                    var clone = new Material(lit) { name = src.name + "_URPProof" };
                    if (src.HasProperty("_MainTex")) clone.SetTexture("_BaseMap", src.GetTexture("_MainTex"));
                    if (src.HasProperty("_BaseMap")) clone.SetTexture("_BaseMap", src.GetTexture("_BaseMap"));
                    if (src.HasProperty("_Color")) clone.SetColor("_BaseColor", src.GetColor("_Color"));
                    if (src.HasProperty("_BaseColor")) clone.SetColor("_BaseColor", src.GetColor("_BaseColor"));
                    mats[i] = clone;
                    changed = true;
                    fixedCount++;
                }
                if (changed) renderers[r].sharedMaterials = mats;
            }
            return fixedCount;
        }

        /// <summary>只从城市包取"像楼"的模块：尺寸 6–22m、类别 building、按包顺序混合以保风格。</summary>
        static List<PolygonModule> PickStreetBuildings(PolygonModuleCatalog catalog)
        {
            var byPack = new Dictionary<string, List<PolygonModule>>();
            var modules = catalog.modules ?? new PolygonModule[0];
            for (int i = 0; i < modules.Length; i++)
            {
                var m = modules[i];
                if (m == null || m.category != "building") continue;
                if (Array.IndexOf(StreetPacks, m.pack) < 0) continue;
                float mx = Mathf.Max(m.size.x, m.size.z);
                if (mx < 5f || mx > 20f) continue;
                if (m.size.y < 3f) continue;                 // 扁平的贴图/地面块不是楼
                if (!LooksLikeWholeBuilding(m.id)) continue;
                List<PolygonModule> list;
                if (!byPack.TryGetValue(m.pack, out list)) { list = new List<PolygonModule>(); byPack[m.pack] = list; }
                list.Add(m);
            }
            var result = new List<PolygonModule>();
            for (int round = 0; round < 40 && result.Count < 40; round++)
            {
                for (int p = 0; p < StreetPacks.Length; p++)
                {
                    List<PolygonModule> list;
                    if (!byPack.TryGetValue(StreetPacks[p], out list)) continue;
                    if (round < list.Count) result.Add(list[round]);
                }
            }
            return result;
        }

        static bool LooksLikeWholeBuilding(string id)
        {
            string[] parts = { "door", "window", "roof", "stairs", "awning", "sign", "poster", "decal",
                               "fence", "cover", "stack", "base", "floor", "fireescape", "planter",
                               "ladder", "railing", "aircon", "pipe", "vent", "balcony", "trim", "escalator",
                               "ground", "road", "sidewalk", "tile", "plane", "background", "parking", "grass" };
            for (int i = 0; i < parts.Length; i++)
                if (id.IndexOf(parts[i], StringComparison.Ordinal) >= 0) return false;
            return true;
        }

        static List<PolygonModule> PickProps(PolygonModuleCatalog catalog)
        {
            var list = new List<PolygonModule>();
            var modules = catalog.modules ?? new PolygonModule[0];
            for (int i = 0; i < modules.Length; i++)
            {
                var m = modules[i];
                if (m == null || m.category != "prop") continue;
                if (Array.IndexOf(StreetPacks, m.pack) < 0) continue;
                float mx = Mathf.Max(m.size.x, m.size.z);
                if (mx < 0.6f || mx > 4f) continue;
                string id = m.id;
                if (id.IndexOf("lamp", StringComparison.Ordinal) >= 0
                    || id.IndexOf("bench", StringComparison.Ordinal) >= 0
                    || id.IndexOf("bin", StringComparison.Ordinal) >= 0
                    || id.IndexOf("hydrant", StringComparison.Ordinal) >= 0
                    || id.IndexOf("tree", StringComparison.Ordinal) >= 0
                    || id.IndexOf("bollard", StringComparison.Ordinal) >= 0)
                    list.Add(m);
            }
            return list;
        }

        static void RenderTo(Camera cam, string path)
        {
            const int w = 1920, h = 1080;
            var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            cam.targetTexture = rt;
            cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
            tex.Apply();
            RenderTexture.active = null;
            cam.targetTexture = null;
            File.WriteAllBytes(path, tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(rt);
            UnityEngine.Object.DestroyImmediate(tex);
        }
    }
}
#endif
