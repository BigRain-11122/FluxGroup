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
    /// <summary>POLYGON UGC 建造窗口。
    /// 交互：选模块 → 放置（2m 吸附）→ Shift+R 旋转 / Del 删除 / Ctrl+D 复制 → 实时校验红框 → 保存/打开地块。
    /// 材质守卫在放置与打开地块时都跑（POLYGON 个别 prefab 在 URP 下会洋红）。</summary>
    public sealed class UgcBuildWindow : EditorWindow
    {
        const string CatalogPath = "Assets/UGC/Catalog/polygon-catalog.json";
        const int MaxRows = 300;

        PolygonModuleCatalog _catalog;
        string _catalogError = "";
        string _search = "";
        string _category = "";
        string _pack = "";
        int _tierIndex;
        Vector2 _scroll;
        int _gridMeters = 2;
        float _tileMeters = 64f;
        Vector3 _origin = Vector3.zero;
        int _yaw;
        int _scaleStep;
        int _materialFixups;

        UgcPlotValidator.Issue[] _issues = new UgcPlotValidator.Issue[0];

        [MenuItem("Silicon Earth/UGC/3. UGC Build Window")]
        public static void Open()
        {
            var w = GetWindow<UgcBuildWindow>("UGC 建造");
            w.minSize = new Vector2(520f, 400f);
            w.Reload();
        }

        void OnEnable() { Reload(); SceneView.duringSceneGui += OnSceneGui; }
        void OnDisable() { SceneView.duringSceneGui -= OnSceneGui; }

        void Reload()
        {
            _catalog = null; _catalogError = "";
            var text = AssetDatabase.LoadAssetAtPath<TextAsset>(CatalogPath);
            if (text == null)
            {
                _catalogError = "没有目录：" + CatalogPath + "，先执行菜单 1. Rebuild POLYGON Catalog";
                return;
            }
            if (!PolygonModuleCatalog.TryParse(text.text, out _catalog, out _catalogError)) _catalog = null;
            else RefreshIssues();
        }

        int TierValue() => _tierIndex == 0 ? 0 : (_tierIndex == 1 ? 1 : -1);

        void OnGUI()
        {
            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button("重载目录", GUILayout.Width(80))) Reload();
                if (GUILayout.Button("重建目录", GUILayout.Width(80))) { PolygonCatalogueBuilder.RebuildMenu(); Reload(); }
                if (GUILayout.Button("保存地块", GUILayout.Width(80))) SavePlot();
                if (GUILayout.Button("打开地块", GUILayout.Width(80))) OpenPlot();
                GUILayout.FlexibleSpace();
                GUILayout.Label(_catalog == null ? "目录未载入" : ("模块 " + _catalog.Count + " / 全量 " + _catalog.fullScanned),
                                EditorStyles.miniLabel);
            }

            if (_catalog == null)
            {
                EditorGUILayout.HelpBox(string.IsNullOrEmpty(_catalogError) ? "目录未载入" : _catalogError, MessageType.Warning);
                return;
            }

            using (new EditorGUILayout.HorizontalScope())
            {
                _search = EditorGUILayout.TextField(_search, EditorStyles.toolbarSearchField, GUILayout.ExpandWidth(true));
                string[] cats = _catalog.Categories();
                var labels = new List<string> { "全部类别" };
                labels.AddRange(cats);
                int idx = Mathf.Max(0, labels.IndexOf(string.IsNullOrEmpty(_category) ? "全部类别" : _category));
                idx = EditorGUILayout.Popup(idx, labels.ToArray(), GUILayout.Width(110));
                _category = idx <= 0 ? "" : labels[idx];
            }

            using (new EditorGUILayout.HorizontalScope())
            {
                _tierIndex = EditorGUILayout.Popup("层级", _tierIndex, new[] { "街道主件", "城市补充", "全部" }, GUILayout.Width(170));

                var packLabels = new List<string> { "全部城市包" };
                if (_catalog.packs != null)
                    for (int i = 0; i < _catalog.packs.Length; i++)
                    {
                        var pk = _catalog.packs[i];
                        if (pk != null && pk.tier == 0) packLabels.Add(pk.pack + " " + pk.packName);
                    }
                int pIdx = 0;
                if (!string.IsNullOrEmpty(_pack))
                    for (int i = 1; i < packLabels.Count; i++)
                        if (packLabels[i].StartsWith(_pack + " ", StringComparison.Ordinal)) { pIdx = i; break; }
                pIdx = EditorGUILayout.Popup(pIdx, packLabels.ToArray(), GUILayout.Width(170));
                _pack = pIdx <= 0 ? "" : packLabels[pIdx].Substring(0, packLabels[pIdx].IndexOf(' '));
            }

            using (new EditorGUILayout.HorizontalScope())
            {
                _yaw = EditorGUILayout.IntPopup("旋转", _yaw, new[] { "0", "90", "180", "270" }, new[] { 0, 90, 180, 270 });
                _scaleStep = EditorGUILayout.IntPopup("缩放", _scaleStep, new[] { "1x", "1.5x", "2x" }, new[] { 0, 1, 2 });
                _gridMeters = Mathf.Max(1, EditorGUILayout.IntField("网格(m)", _gridMeters, GUILayout.Width(110)));
            }

            // 结果面板：放在列表上方，滚到底才看见等于没做
            if (_issues.Length > 0)
            {
                EditorGUILayout.HelpBox("校验：" + _issues.Length + " 条问题（场景里已标红框）\n" + _issues[0],
                                        MessageType.Error);
                if (GUILayout.Button("选中第一个问题对象")) SelectIssueObject(0);
            }
            else
            {
                EditorGUILayout.HelpBox("校验：0 条问题" + (_materialFixups > 0 ? "（已修 " + _materialFixups + " 处洋红材质）" : ""),
                                        MessageType.Info);
            }

            var modules = _catalog.Query(_category, TierValue(), _pack, _search);
            EditorGUILayout.LabelField("匹配 " + modules.Length + " 件" + (modules.Length > MaxRows ? "（只显示前 " + MaxRows + "）" : ""),
                                       EditorStyles.miniBoldLabel);
            _scroll = EditorGUILayout.BeginScrollView(_scroll);
            int shown = 0;
            for (int i = 0; i < modules.Length && shown < MaxRows; i++)
            {
                var m = modules[i];
                if (m == null) continue;
                shown++;
                using (new EditorGUILayout.HorizontalScope(EditorStyles.helpBox))
                {
                    GUILayout.Label(m.tier == 0 ? "★" : "·", GUILayout.Width(14));
                    GUILayout.Label(m.pack + " · " + m.category, EditorStyles.miniLabel, GUILayout.Width(100));
                    GUILayout.Label(m.id, GUILayout.ExpandWidth(true));
                    GUILayout.Label(m.size.x.ToString("F1") + "×" + m.size.y.ToString("F1") + "×" + m.size.z.ToString("F1") + "m",
                                    EditorStyles.miniLabel, GUILayout.Width(110));
                    if (GUILayout.Button("放置", GUILayout.Width(50))) Place(m);
                }
            }
            if (modules.Length == 0) EditorGUILayout.HelpBox("没有匹配模块", MessageType.Info);
            EditorGUILayout.EndScrollView();

            EditorGUILayout.Space(3);
            EditorGUILayout.LabelField("地块", EditorStyles.boldLabel);
            _tileMeters = EditorGUILayout.FloatField("尺寸(m)", _tileMeters);
            _origin = EditorGUILayout.Vector3Field("原点", _origin);

            EditorGUILayout.HelpBox(
                "放置：落在场景视野中心，2m 吸附；Shift+R 旋转 / Del 删除 / Ctrl+D 复制；Esc 取消选择。\n" +
                "蓝框 = 地块边界，红框 = 校验问题。",
                MessageType.None);
        }

        // ── 放置 ────────────────────────────────────────────────────
        void Place(PolygonModule module)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(module.prefabPath);
            if (prefab == null) { Debug.LogError("[UGC] prefab 载入失败：" + module.prefabPath); return; }
            var scene = EditorSceneManager.GetActiveScene();
            if (!scene.IsValid()) { Debug.LogError("[UGC] 没有打开的场景"); return; }

            Vector3 hit = SceneCenterOnGround();
            Vector3 pos = new Vector3(Snap(hit.x, _gridMeters), 0f, Snap(hit.z, _gridMeters));

            var go = PrefabUtility.InstantiatePrefab(prefab, scene) as GameObject;
            if (go == null) { Debug.LogError("[UGC] 实例化失败：" + module.prefabPath); return; }
            go.transform.position = new Vector3(pos.x, module.size.y * 0.5f - module.center.y, pos.z);
            go.transform.rotation = Quaternion.Euler(0f, _yaw, 0f);
            float scale = _scaleStep == 0 ? 1f : (_scaleStep == 1 ? 1.5f : 2f);
            go.transform.localScale = Vector3.one * scale;

            var tag = go.GetComponent<UgcModuleInstance>();
            if (tag == null) tag = Undo.AddComponent<UgcModuleInstance>(go);
            tag.moduleId = module.id;
            tag.baseY = 0f;
            tag.yaw = _yaw;
            tag.scaleStep = _scaleStep;

            _materialFixups += UgcMaterialGuard.Fix(go);
            Undo.RegisterCreatedObjectUndo(go, "放置 UGC 模块");
            Selection.activeGameObject = go;
            SceneView.RepaintAll();
            RefreshIssues();
            Debug.Log("[UGC] 放置 " + module.id + " @ " + pos);
        }

        static float Snap(float v, int grid) => grid <= 0 ? v : Mathf.Round(v / grid) * grid;

        static Vector3 SceneCenterOnGround()
        {
            var sv = SceneView.lastActiveSceneView;
            if (sv == null) return Vector3.zero;
            Ray ray = sv.camera.ViewportPointToRay(new Vector3(0.5f, 0.5f, 0f));
            var plane = new Plane(Vector3.up, Vector3.zero);
            return plane.Raycast(ray, out float enter) ? ray.GetPoint(enter) : sv.pivot;
        }

        // ── 场景绘制与快捷键 ────────────────────────────────────────
        void OnSceneGui(SceneView view)
        {
            DrawPlotBounds();
            DrawIssueBoxes();
            HandleHotkeys();
        }

        void DrawPlotBounds()
        {
            float t = _tileMeters;
            Vector3 o = _origin;
            Handles.color = new Color(0.35f, 0.80f, 1f, 0.95f);
            var c = new[]
            {
                new Vector3(o.x, 0f, o.z), new Vector3(o.x + t, 0f, o.z),
                new Vector3(o.x + t, 0f, o.z + t), new Vector3(o.x, 0f, o.z + t),
                new Vector3(o.x, 0f, o.z)
            };
            Handles.DrawAAPolyLine(4f, c);

            Handles.color = new Color(1f, 1f, 1f, 0.06f);
            for (float x = 0f; x <= t + 0.01f; x += _gridMeters)
                Handles.DrawLine(new Vector3(o.x + x, 0f, o.z), new Vector3(o.x + x, 0f, o.z + t));
            for (float z = 0f; z <= t + 0.01f; z += _gridMeters)
                Handles.DrawLine(new Vector3(o.x, 0f, o.z + z), new Vector3(o.x + t, 0f, o.z + z));
        }

        /// <summary>把校验问题画回场景：按 UgcModuleInstance 的 index 对应 placementIndex。</summary>
        void DrawIssueBoxes()
        {
            if (_issues.Length == 0) return;
            var found = UnityEngine.Object.FindObjectsOfType<UgcModuleInstance>();
            for (int i = 0; i < found.Length; i++)
            {
                bool bad = false;
                for (int k = 0; k < _issues.Length; k++)
                    if (_issues[k].placementIndex == i) { bad = true; break; }
                if (!bad) continue;
                var r = found[i].GetComponent<Renderer>();
                Bounds b = r != null ? r.bounds : new Bounds(found[i].transform.position, Vector3.one);
                Handles.color = new Color(1f, 0.25f, 0.2f, 0.9f);
                Handles.DrawWireCube(b.center, b.size);
            }
        }

        void HandleHotkeys()
        {
            var e = Event.current;
            if (e == null || e.type != EventType.KeyDown) return;

            // Shift+R：避开 Unity 原生 R（缩放工具）
            if (e.keyCode == KeyCode.R && e.shift) { RotateSelection(); e.Use(); return; }
            if (e.keyCode == KeyCode.Delete) { DeleteSelection(); e.Use(); return; }
            if (e.keyCode == KeyCode.D && (e.control || e.command)) { DuplicateSelection(); e.Use(); }
        }

        void RotateSelection()
        {
            var sel = Selection.gameObjects;
            bool changed = false;
            for (int i = 0; i < sel.Length; i++)
            {
                var tag = sel[i].GetComponent<UgcModuleInstance>();
                if (tag == null) continue;
                Undo.RecordObject(tag, "旋转 UGC 模块");
                Undo.RecordObject(sel[i].transform, "旋转 UGC 模块");
                tag.yaw = (tag.yaw + 90) % 360;
                sel[i].transform.rotation = Quaternion.Euler(0f, tag.yaw, 0f);
                changed = true;
            }
            if (changed) { EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene()); RefreshIssues(); SceneView.RepaintAll(); }
        }

        void DeleteSelection()
        {
            var sel = Selection.gameObjects;
            bool changed = false;
            for (int i = 0; i < sel.Length; i++)
            {
                if (sel[i].GetComponent<UgcModuleInstance>() == null) continue;
                Undo.DestroyObjectImmediate(sel[i]);
                changed = true;
            }
            if (changed) { EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene()); RefreshIssues(); SceneView.RepaintAll(); }
        }

        void DuplicateSelection()
        {
            var sel = Selection.gameObjects;
            var made = new List<GameObject>();
            for (int i = 0; i < sel.Length; i++)
            {
                if (sel[i].GetComponent<UgcModuleInstance>() == null) continue;
                var copy = Instantiate(sel[i], sel[i].transform.parent);
                copy.transform.position += new Vector3(_gridMeters, 0f, 0f);
                Undo.RegisterCreatedObjectUndo(copy, "复制 UGC 模块");
                made.Add(copy);
            }
            if (made.Count > 0)
            {
                Selection.objects = made.ToArray();
                EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());
                RefreshIssues();
                SceneView.RepaintAll();
            }
        }

        // ── 校验 ────────────────────────────────────────────────────
        void RefreshIssues()
        {
            if (_catalog == null) { _issues = new UgcPlotValidator.Issue[0]; return; }
            var plot = UgcPlotChecks.BuildPlotFromScene(_tileMeters, _gridMeters, _origin, "preview");
            _issues = UgcPlotValidator.Validate(plot, _catalog);
        }

        void SelectIssueObject(int issueIndex)
        {
            if (issueIndex < 0 || issueIndex >= _issues.Length) return;
            var found = UnityEngine.Object.FindObjectsOfType<UgcModuleInstance>();
            int want = _issues[issueIndex].placementIndex;
            if (want >= 0 && want < found.Length)
            {
                Selection.activeGameObject = found[want].gameObject;
                SceneView.FrameLastActiveSceneView();
            }
        }

        // ── 保存 / 打开 ───────────────────────────────────────────
        void SavePlot()
        {
            if (_catalog == null) return;
            var plot = UgcPlotChecks.BuildPlotFromScene(_tileMeters, _gridMeters, _origin, "plot/" + EditorSceneManager.GetActiveScene().name);
            string path = EditorUtility.SaveFilePanelInProject("保存 UGC 地块", "plot.json", "json", "保存地块 JSON");
            if (string.IsNullOrEmpty(path)) return;
            File.WriteAllText(path, JsonUtility.ToJson(plot, true), new UTF8Encoding(false));
            AssetDatabase.Refresh();
            Debug.Log("[UGC] 保存地块 " + path + " · placements=" + plot.placements.Length);
        }

        void OpenPlot()
        {
            if (_catalog == null) return;
            string path = EditorUtility.OpenFilePanel("打开 UGC 地块", "", "json");
            if (string.IsNullOrEmpty(path)) return;

            UgcPlot plot;
            try { plot = JsonUtility.FromJson<UgcPlot>(File.ReadAllText(path)); }
            catch (Exception e) { EditorUtility.DisplayDialog("打开失败", e.Message, "好"); return; }
            if (plot == null) { EditorUtility.DisplayDialog("打开失败", "不是合法地块 JSON", "好"); return; }

            var issues = UgcPlotValidator.Validate(plot, _catalog);
            if (issues.Length > 0)
            {
                var sb = new StringBuilder();
                for (int i = 0; i < issues.Length && i < 10; i++) sb.AppendLine(issues[i].ToString());
                if (!EditorUtility.DisplayDialog("地块有问题", sb.ToString() + "\n仍要导入？", "导入", "取消")) return;
            }

            var root = new GameObject("UGC Plot " + (string.IsNullOrEmpty(plot.id) ? "imported" : plot.id));
            Undo.RegisterCreatedObjectUndo(root, "打开 UGC 地块");
            var inst = UgcPlotInstaller.Install(plot, _catalog, p => AssetDatabase.LoadAssetAtPath<GameObject>(p), root.transform, _origin);
            for (int i = 0; i < inst.objects.Length; i++) _materialFixups += UgcMaterialGuard.Fix(inst.objects[i]);
            EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());
            RefreshIssues();
            SceneView.RepaintAll();
            Debug.Log("[UGC] 导入地块 " + path + " · placed=" + inst.placed + " missing=" + inst.missing);
        }
    }
}
#endif
