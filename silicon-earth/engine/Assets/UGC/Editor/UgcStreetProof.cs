#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace SiliconEarth.Ugc.Editor
{
    /// <summary>自动搭街出图（夜班 B2）。
    /// 两席评审的硬结论已落进来：①必须透视相机（正交会把街压成色带，且无近大远小）；
    /// ②地面要铺到看不见板缘（否则像漂浮沙盘）；③地面用 Lit 接阴影 + 雾做空气透视；
    /// ④回执与成片绑定（相机参数、fill、placed、missing 全部入回执），出图断言必须透视。
    /// 无头入口：UgcStreetProof.RunBatch。</summary>
    public static class UgcStreetProof
    {
        const string CatalogPath = "Assets/UGC/Catalog/polygon-catalog.json";
        const string ShotRel = "Logs/ugc-street-proof.png";
        const string ReceiptRel = "Logs/ugc-street-receipt.json";
        const int Tile = 64;
        const int Grid = 2;
        const float RoadHalf = 4f;
        const float Fov = 50f;

        // 只用一个包：POLYGON 每包独立风格，混包会出现棕/绿/米色带。
        static readonly string[] StreetPacks = { "AD-022" };

        [Serializable]
        sealed class StreetReceipt
        {
            public string schema = "silicon-earth.ugc.street-receipt/1";
            public string mode = "street";
            public string generatedAt;
            public int catalogModules;
            public int placed;
            public int missing;
            public int buildingsLeft;
            public int buildingsRight;
            public float leftFill;
            public float rightFill;
            public int issues;
            public int materialFixups;
            public bool perspective;
            public float fov;
            public Vector3 camPos;
            public Vector3 camLookAt;
            public float fogStart;
            public float fogEnd;
            public float ambient;
            public float sunIntensity;
            public string[] issueLines = new string[0];
            public string shot;
            public string verdict;
        }

        [MenuItem("Silicon Earth/UGC/4. 一键生成街区（模板）")]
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

            var plan = UgcStreetLayout.Build(catalog, Tile, Grid, RoadHalf, StreetPacks, 20261209);
            if (plan.plot == null || plan.plot.placements.Length == 0)
            { report = "布局为空"; return false; }
            var issues = UgcPlotValidator.Validate(plan.plot, catalog);

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var root = new GameObject("UGC Street").transform;

            // 地面铺到板缘看不见（400m），Lit 才能接阴影；道路深色
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            MakeQuad(root, "Ground", new Vector3(Tile / 2f, -0.02f, Tile / 2f),
                     new Vector3(600f, 600f), lit, new Color(0.30f, 0.31f, 0.33f), 0.06f);
            MakeQuad(root, "Road", new Vector3(Tile / 2f, 0.01f, Tile / 2f),
                     new Vector3(RoadHalf * 2f, 600f), lit, new Color(0.13f, 0.14f, 0.16f), 0.25f);

            var inst = UgcPlotInstaller.Install(plan.plot, catalog,
                p => AssetDatabase.LoadAssetAtPath<GameObject>(p), root, Vector3.zero);

            int fixups = 0;
            for (int i = 0; i < inst.objects.Length; i++) fixups += UgcMaterialGuard.Fix(inst.objects[i]);

            // 尺度参照：路灯（每 12m 一盏），让人眼读出这是街道
            int lamps = PlaceLamps(catalog, root);

            // 光照 / 雾 / 天空
            RenderSettings.skybox = null;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(0.18f, 0.19f, 0.21f);
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogStartDistance = 25f;
            RenderSettings.fogEndDistance = 150f;
            var sky = new Color(0.62f, 0.72f, 0.82f);
            RenderSettings.fogColor = sky;

            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.shadows = LightShadows.Soft;
            sun.intensity = 2.6f;
            sun.color = new Color(1f, 0.94f, 0.86f);
            // 顺光：相机在街道南端（-z），太阳也要从南侧照，否则整条街是逆光黑墙（实测踩过）
            sun.transform.rotation = Quaternion.Euler(46f, 25f, 0f);

            // 透视：正交没有近大远小，沿街排列的楼会叠成色带（实测踩过）
            var camGo = new GameObject("Proof Camera");
            var cam = camGo.AddComponent<Camera>();
            cam.orthographic = false;
            cam.fieldOfView = Fov;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = sky;
            cam.nearClipPlane = 0.2f;
            cam.farClipPlane = 800f;
            // 抬高到 7m、后退到 z=-14、略偏左：让街道纵深展开，右楼不再贴脸挡视
            var camPos = new Vector3(Tile / 2f, 9.0f, -26f);
            var lookAt = new Vector3(Tile / 2f, 5.5f, 40f);
            camGo.transform.position = camPos;
            camGo.transform.LookAt(lookAt);

            Directory.CreateDirectory("Logs");
            string shot = Path.Combine(Directory.GetCurrentDirectory(), ShotRel);
            RenderTo(cam, shot);

            bool perspective = !cam.orthographic;
            bool fovOk = Mathf.Abs(cam.fieldOfView - Fov) < 0.01f;
            bool ok = perspective && fovOk
                      && inst.placed == plan.plot.placements.Length
                      && inst.missing == 0
                      && issues.Length == 0
                      && plan.leftCount + plan.rightCount >= 8;

            var receipt = new StreetReceipt
            {
                generatedAt = DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ"),
                catalogModules = catalog.Count,
                placed = inst.placed,
                missing = inst.missing,
                buildingsLeft = plan.leftCount,
                buildingsRight = plan.rightCount,
                leftFill = plan.leftFill,
                rightFill = plan.rightFill,
                issues = issues.Length,
                materialFixups = fixups,
                perspective = perspective,
                fov = cam.fieldOfView,
                camPos = camPos,
                camLookAt = lookAt,
                fogStart = RenderSettings.fogStartDistance,
                fogEnd = RenderSettings.fogEndDistance,
                ambient = 0.18f,
                sunIntensity = sun.intensity,
                shot = shot,
                verdict = ok ? "PASS" : "FAIL"
            };
            var issueLines = new string[issues.Length];
            for (int i = 0; i < issues.Length; i++) issueLines[i] = issues[i].ToString();
            receipt.issueLines = issueLines;
            File.WriteAllText(Path.Combine(Directory.GetCurrentDirectory(), ReceiptRel),
                              JsonUtility.ToJson(receipt, true), new UTF8Encoding(false));

            report = "verdict=" + receipt.verdict + " placed=" + inst.placed + "/" + plan.plot.placements.Length +
                     " missing=" + inst.missing + " left=" + plan.leftCount + "(" + plan.leftFill.ToString("F2") + ")" +
                     " right=" + plan.rightCount + "(" + plan.rightFill.ToString("F2") + ")" +
                     " issues=" + issues.Length + " fixes=" + fixups + " lamps=" + lamps +
                     " perspective=" + perspective + " fov=" + cam.fieldOfView + " shot=" + shot;
            return ok;
        }

        static void MakeQuad(Transform parent, string name, Vector3 pos, Vector2 size, Shader shader, Color color, float smoothness)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            var col = go.GetComponent<Collider>();
            if (col != null) UnityEngine.Object.DestroyImmediate(col);   // 出图不需要碰撞体
            go.transform.SetParent(parent, false);
            go.transform.position = pos;
            go.transform.localScale = new Vector3(size.x, 0.02f, size.y);
            var mat = new Material(shader) { name = "Proof_" + name };
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", color);
            if (mat.HasProperty("_Color")) mat.SetColor("_Color", color);
            mat.color = color;
            if (mat.HasProperty("_Smoothness")) mat.SetFloat("_Smoothness", smoothness);
            go.GetComponent<Renderer>().sharedMaterial = mat;
        }

        /// <summary>沿街摆路灯：既做尺度参照，也证明 prop 通道可用。</summary>
        static int PlaceLamps(PolygonModuleCatalog catalog, Transform parent)
        {
            var modules = catalog.modules ?? new PolygonModule[0];
            PolygonModule lamp = null;
            for (int i = 0; i < modules.Length; i++)
            {
                var m = modules[i];
                if (m == null || m.category != "prop") continue;
                if (m.id.IndexOf("lamp", StringComparison.Ordinal) < 0) continue;
                if (Array.IndexOf(StreetPacks, m.pack) < 0) continue;
                lamp = m;
                break;
            }
            if (lamp == null) return 0;

            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(lamp.prefabPath);
            if (prefab == null) return 0;

            int placed = 0;
            for (float z = 8f; z < Tile - 4f; z += 12f)
            {
                for (int side = -1; side <= 1; side += 2)
                {
                    var go = PrefabUtility.InstantiatePrefab(prefab, parent) as GameObject;
                    if (go == null) continue;
                    go.transform.position = new Vector3(Tile / 2f + side * (RoadHalf + 0.8f), 0f, z);
                    go.transform.rotation = Quaternion.identity;
                    UgcMaterialGuard.Fix(go);
                    placed++;
                    if (placed >= 10) return placed;
                }
            }
            return placed;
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
