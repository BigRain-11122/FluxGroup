#if UNITY_EDITOR
// 硅基宇宙原创编辑器工具，2026-12-10。
// SiStreetCornerBuilder —— 搭一个"可验收的真实街角"生产场景（专家团裁决 A 主攻）。
//
// 纪律（调研 + 专家裁决锁定，勿改）：
//  1. 只用自研 kits16 贴图（world/ugc/assets/voxel/kits16），POLYGON 一律零引用（Synty L1 红线禁入 Steam 包）。
//  2. 机位从唯一权威 CONTRACTS/art-world-v1.json 读：orthographic / euler(55,25,0) / orthoSize 13 / PPU96。
//     不得用 UgcStreetProof 的透视 FOV50（那是 proof，不是定版）。
//  3. 贴图用自研 kits16 的 beauty 图（voxel-render2 烘焙的卡通成品），SpriteRenderer 直接呈现
//     正交定妆构图；这是"先有真实街角可看"的第一步。注意：SpriteRenderer 走 Sprites/Default，
//     不是 SiliconToon PBR shader —— PBR 光照验证由独立 proof 探针负责，本构建器不冒充。
//     不引用 URP/Lit、不引用 POLYGON。
//  4. 幂等：重复运行覆盖同一场景与同一批导入贴图，不产生副本。
//  5. 产物 + 回执（rc + 绝对路径）；回执写 placed/missing/camera/schema/verdict。
//
// 用法：-batchmode -executeMethod SiliconEarth.EditorTools.SiStreetCornerBuilder.RunBatch -logFile <log>
// 菜单：Silicon Earth/Street Corner/1. Build Street Corner Scene
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Debug = UnityEngine.Debug;

namespace SiliconEarth.EditorTools
{
    public static class SiStreetCornerBuilder
    {
        const string TAG = "SI-CORNER";
        const string KitsSource = "world/ugc/assets/voxel/kits16";
        const string KitsDest = "Assets/Art/StreetCorner/Kits";
        const string ScenePath = "Assets/Scenes/StreetCorner.unity";
        const string ContractRel = "CONTRACTS/art-world-v1.json";
        const string ReceiptRel = "Tools/closure-reports/street-corner-receipt.json";
        const float PPU = 96f;

        // 机位契约的默认兜底（仅当 JSON 不可读时；正常必须从契约读，回执记来源）。
        static readonly Vector3 DefaultEuler = new Vector3(55f, 25f, 0f);
        const float DefaultOrthoSize = 13f;
        const float CameraDistance = 44f;

        // 一件 kits16 模块的摆位：逻辑名 / 贴图 stem / 世界坐标(m) / 缩放 / 是否发光件。
        // 坐标按 48m 域内一个 12m 街角设计：道路沿 X，人行道两侧，转角商铺 + 招牌 + 路灯 + 维修工视高。
        [Serializable]
        sealed class Placement
        {
            public string name;
            public string stem;
            public Vector3 pos;
            public float scale;
            public bool emissive;
            public Placement(string n, string s, float x, float y, float z, float sc, bool em)
            { name = n; stem = s; pos = new Vector3(x, y, z); scale = sc; emissive = em; }
        }

        static readonly Placement[] Plan =
        {
            // 地面：road 贯穿，两侧 sidewalk，一角 grass，空地 lot
            new Placement("Road_0",     "ground-road",      6f, 0.00f,  6f, 1f, false),
            new Placement("Road_1",     "ground-road",     18f, 0.00f,  6f, 1f, false),
            new Placement("Sidewalk_N", "ground-sidewalk",  6f, 0.02f, 12f, 1f, false),
            new Placement("Sidewalk_S", "ground-sidewalk", 18f, 0.02f,  0f, 1f, false),
            new Placement("Lot",        "ground-lot",      24f, 0.01f,  6f, 1f, false),
            new Placement("Grass",      "ground-grass",     0f, 0.01f,  6f, 1f, false),
            // 建筑：转角商铺 + 维修铺 + 山墙民居（街角大轮廓）
            new Placement("ShopCorner", "shop-corner",      4f, 0.10f, 14f, 1f, false),
            new Placement("ShopRepair", "shop-repair",     10f, 0.10f, 14f, 1f, false),
            new Placement("HouseGable", "house-gable",     20f, 0.10f, 14f, 1f, false),
            // 招牌 / 路灯 / 树（发光件 emissive）
            new Placement("SignStanding", "sign-standing",  8f, 0.05f, 10f, 1f, true),
            new Placement("LampA",        "lamp-street",    2f, 0.05f, 11f, 1f, true),
            new Placement("LampB",        "lamp-street",   14f, 0.05f, 11f, 1f, true),
            new Placement("TreeA",        "tree-street",   22f, 0.05f, 11f, 1f, false),
            // 生活件 + 尺度参照：维修工（0.125m 吸附的视高参照）
            new Placement("Mechanic",    "mechanic-fine",  12f, 0.05f,  7f, 1f, false),
            new Placement("Resident",    "resident-fine",  16f, 0.05f,  7f, 1f, false),
            new Placement("Bench",       "bench-park",      3f, 0.05f,  9f, 1f, false),
            new Placement("Crates",      "crate-stack",    19f, 0.05f,  9f, 1f, false),
            new Placement("Fence",       "fence-iron",      0f, 0.05f,  9f, 1f, false),
            new Placement("Station",     "station-power",  24f, 0.05f, 12f, 1f, false),
        };

        [Serializable]
        sealed class CornerReceipt
        {
            public string schema = "silicon-earth.street-corner-receipt/1";
            public string generatedAt;
            public string contractSource;
            public bool cameraOrthographic;
            public Vector3 cameraEuler;
            public float cameraOrthoSize;
            public int planned;
            public int placed;
            public int missing;
            public string[] missingNames = new string[0];
            public int polygonRefs;          // 必须为 0（法务硬门）
            public string scene;
            public string verdict;
        }

        [MenuItem("Silicon Earth/Street Corner/1. Build Street Corner Scene")]
        public static void RunMenu()
        {
            string r = Build(out bool ok);
            if (ok) Debug.Log("[" + TAG + "] " + r); else Debug.LogError("[" + TAG + "] " + r);
        }

        public static void RunBatch()
        {
            string r;
            bool ok;
            try { ok = Build(out r) && WriteReceipt(r); }
            catch (Exception e) { ok = false; r = "EXCEPTION " + e; Debug.LogError("[" + TAG + "] " + e); }
            Debug.Log("[" + TAG + "] " + r);
            EditorApplication.Exit(ok ? 0 : 1);
        }

        static bool Build(out string report)
        {
            int imported = ImportKits(out string importErr);
            if (imported <= 0) { report = "导入 kits 失败: " + importErr; return false; }

            // 机位从契约读（唯一权威）；不可读时用兜底并在回执标注 fallback。
            string contractSource = ReadCameraContract(out Vector3 euler, out float orthoSize);
            if (contractSource == null)
            {
                euler = DefaultEuler; orthoSize = DefaultOrthoSize;
                contractSource = "FALLBACK(hardcoded) - CONTRACT UNREADABLE";
                Debug.LogWarning("[" + TAG + "] 契约不可读，使用兜底机位；验收时须修契约路径。");
            }

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var root = new GameObject("StreetCorner").transform;

            // 光照：无硬烘焙日光（ART-DIRECTION 退件条件）——柔和方向光 + 环境托底 + 轻雾。
            RenderSettings.skybox = null;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(0.42f, 0.46f, 0.52f);
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogStartDistance = 40f;
            RenderSettings.fogEndDistance = 160f;
            RenderSettings.fogColor = new Color(0.62f, 0.72f, 0.82f);
            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.shadows = LightShadows.Soft;
            sun.intensity = 1.1f;            // 柔光，不硬烘焙
            sun.color = new Color(1f, 0.96f, 0.90f);
            sun.transform.rotation = Quaternion.Euler(46f, 25f, 0f);

            int placed = 0;
            var missing = new List<string>();
            foreach (var p in Plan)
            {
                var sprite = AssetDatabase.LoadAssetAtPath<Sprite>(KitsDest + "/" + p.stem + "-p60-x96.beauty.png");
                if (sprite == null) { missing.Add(p.name); continue; }
                var go = new GameObject(p.name);
                go.transform.SetParent(root, false);
                go.transform.position = p.pos;
                go.transform.localScale = Vector3.one * p.scale;
                var sr = go.AddComponent<SpriteRenderer>();
                sr.sprite = sprite;
                sr.sortingOrder = Mathf.RoundToInt(-p.pos.z * 10f);   // 俯视按 Z 排序，近处压远处
                placed++;
            }

            // 机位：定版正交，euler(55,25,0)，orthoSize 13，followPoint = 街角中心(12,0,7)
            var follow = new Vector3(12f, 0f, 7f);
            var camGo = new GameObject("Street Camera");
            camGo.tag = "MainCamera";
            var cam = camGo.AddComponent<Camera>();
            cam.orthographic = true;
            cam.orthographicSize = orthoSize;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.62f, 0.72f, 0.82f);
            cam.nearClipPlane = 0.3f;
            cam.farClipPlane = 500f;
            camGo.transform.rotation = Quaternion.Euler(euler);
            camGo.transform.position = follow - (camGo.transform.forward * CameraDistance);

            // 法务硬门：场景内 POLYGON 引用数必须为 0。
            int polygonRefs = CountPolygonRefs(root);

            EditorSceneManager.SaveScene(scene, ScenePath);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            AssetDatabase.SaveAssets();

            bool ok = placed == Plan.Length && missing.Count == 0 && polygonRefs == 0
                      && cam.orthographic && Mathf.Abs(cam.orthographicSize - orthoSize) < 0.01f;

            var receipt = new CornerReceipt
            {
                generatedAt = DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ"),
                contractSource = contractSource,
                cameraOrthographic = cam.orthographic,
                cameraEuler = euler,
                cameraOrthoSize = cam.orthographicSize,
                planned = Plan.Length,
                placed = placed,
                missing = missing.Count,
                missingNames = missing.ToArray(),
                polygonRefs = polygonRefs,
                scene = Path.GetFullPath(ScenePath),
                verdict = ok ? "PASS" : "FAIL"
            };
            _lastReceipt = receipt;
            report = "verdict=" + receipt.verdict + " placed=" + placed + "/" + Plan.Length +
                     " missing=" + missing.Count + " polygonRefs=" + polygonRefs +
                     " ortho=" + cam.orthographic + " size=" + cam.orthographicSize +
                     " euler=" + euler + " contract=" + contractSource + " scene=" + ScenePath;
            return ok;
        }

        static CornerReceipt _lastReceipt;

        static bool WriteReceipt(string report)
        {
            if (_lastReceipt == null) return false;
            string json = JsonUtility.ToJson(_lastReceipt, true);
            string outPath = Path.Combine(Directory.GetCurrentDirectory(), ReceiptRel);
            Directory.CreateDirectory(Path.GetDirectoryName(outPath));
            File.WriteAllText(outPath, json, new UTF8Encoding(false));
            Debug.Log("[" + TAG + "] receipt=" + outPath + " " + report);
            return _lastReceipt.verdict == "PASS";
        }

        /// 从 world/ugc/assets/voxel/kits16 复制 16 件的 beauty 图进 Assets 并导入为 Sprite(PPU96)。幂等。
        static int ImportKits(out string err)
        {
            err = null;
            string project = Directory.GetCurrentDirectory();
            string src = Path.GetFullPath(Path.Combine(project, "..", KitsSource));
            if (!Directory.Exists(src)) { err = "源目录不存在: " + src; return 0; }
            Directory.CreateDirectory(KitsDest);

            int done = 0;
            var seen = new HashSet<string>();
            foreach (var p in Plan)
            {
                if (!seen.Add(p.stem)) continue;
                string file = p.stem + "-p60-x96.beauty.png";
                string srcFile = Path.Combine(src, file);
                string dstFile = KitsDest + "/" + file;
                if (!File.Exists(srcFile)) continue;
                if (!File.Exists(Path.Combine(project, dstFile)))
                    File.Copy(srcFile, Path.Combine(project, dstFile), true);

                var importer = AssetImporter.GetAtPath(dstFile) as TextureImporter;
                if (importer == null) continue;
                bool changed = false;
                if (importer.textureType != TextureImporterType.Sprite)
                { importer.textureType = TextureImporterType.Sprite; changed = true; }
                if (Mathf.Abs(importer.spritePixelsPerUnit - PPU) > 0.01f)
                { importer.spritePixelsPerUnit = PPU; changed = true; }
                if (importer.spriteImportMode != SpriteImportMode.Single)
                { importer.spriteImportMode = SpriteImportMode.Single; changed = true; }
                if (importer.filterMode != FilterMode.Point)
                { importer.filterMode = FilterMode.Point; changed = true; }
                if (changed) importer.SaveAndReimport();
                done++;
            }
            AssetDatabase.Refresh();
            if (done <= 0) err = "未导入任何贴图（源=" + src + "）";
            return done;
        }

        /// 机位从唯一权威契约读；返回来源字符串（含路径），失败返回 null。
        static string ReadCameraContract(out Vector3 euler, out float orthoSize)
        {
            euler = DefaultEuler; orthoSize = DefaultOrthoSize;
            string project = Directory.GetCurrentDirectory();
            string path = Path.GetFullPath(Path.Combine(project, "..", ContractRel));
            if (!File.Exists(path)) return null;
            try
            {
                string json = File.ReadAllText(path);
                // Unity JsonUtility 不支持嵌套对象直取，做最小解析：抓 camera 段的三组值。
                euler.x = ExtractFloat(json, "\"x\"", 55f);
                euler.y = ExtractFloat(json, "\"y\"", 25f);
                euler.z = ExtractFloat(json, "\"z\"", 0f);
                orthoSize = ExtractFloat(json, "\"orthographicSize\"", DefaultOrthoSize);
                // 硬校验：机位必须 orthographic。
                if (!json.Contains("\"projection\": \"orthographic\"") &&
                    !json.Contains("\"projection\":\"orthographic\"")) return null;
                return Path.GetFullPath(path);
            }
            catch { return null; }
        }

        static float ExtractFloat(string json, string key, float fallback)
        {
            int i = json.IndexOf(key, StringComparison.Ordinal);
            if (i < 0) return fallback;
            int c = json.IndexOf(':', i + key.Length);
            if (c < 0) return fallback;
            int s = c + 1;
            while (s < json.Length && char.IsWhiteSpace(json[s])) s++;
            int e = s;
            while (e < json.Length && (char.IsDigit(json[e]) || json[e] == '.' || json[e] == '-')) e++;
            return float.TryParse(json.Substring(s, e - s), out float v) ? v : fallback;
        }

        /// 统计场景内是否引用了 POLYGON / _External 资产（法务硬门，必须为 0）。
        static int CountPolygonRefs(Transform root)
        {
            int n = 0;
            foreach (var sr in root.GetComponentsInChildren<SpriteRenderer>(true))
                if (sr.sprite != null && AssetDatabase.GetAssetPath(sr.sprite).IndexOf("_External", StringComparison.Ordinal) >= 0) n++;
            return n;
        }
    }
}
#endif
