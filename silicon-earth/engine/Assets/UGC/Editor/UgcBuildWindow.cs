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
    /// <summary>POLYGON UGC 建造窗口：按类/包/层级浏览模块 → 点场景放置 → 2m 吸附 → R 转 90° → 导出/校验。
    /// 这是旧 Canvas2D 拖拽编辑器的 3D 替代；不复制 _Reference 原件，放置的是 prefab 实例。</summary>
    public sealed class UgcBuildWindow : EditorWindow
    {
        const string CatalogPath = "Assets/UGC/Catalog/polygon-catalog.json";
        const string ExportPath = "Logs/ugc-plot-export.json";

        PolygonModuleCatalog _catalog;
        string _catalogError = "";
        string _search = "";
        string _category = "";
        string _pack = "";
        int _tierIndex;              // 0=街道主件 1=城市补充 2=全部
        Vector2 _scroll;
        int _gridMeters = 2;
        float _tileMeters = 64f;
        Vector3 _origin = Vector3.zero;
        int _yaw;
        int _scaleStep;

        [MenuItem("Silicon Earth/UGC/3. UGC Build Window")]
        public static void Open()
        {
            var w = GetWindow<UgcBuildWindow>("UGC 建造");
            w.minSize = new Vector2(460f, 360f);
            w.Reload();
        }

        void OnEnable()
        {
            Reload();
            SceneView.duringSceneGui += OnSceneGui;
        }

        void OnDisable()
        {
            SceneView.duringSceneGui -= OnSceneGui;
        }

        void Reload()
        {
            _catalog = null;
            _catalogError = "";
            var text = AssetDatabase.LoadAssetAtPath<TextAsset>(CatalogPath);
            if (text == null)
            {
                _catalogError = "没有目录：" + CatalogPath + "，先执行菜单 1. Rebuild POLYGON Catalog";
                return;
            }
            if (!PolygonModuleCatalog.TryParse(text.text, out _catalog, out _catalogError))
                _catalog = null;
        }

        int TierValue()
        {
            return _tierIndex == 0 ? 0 : (_tierIndex == 1 ? 1 : -1);
        }

        void OnGUI()
        {
            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button("重载目录", GUILayout.Width(90))) Reload();
                if (GUILayout.Button("重建目录", GUILayout.Width(90))) { PolygonCatalogueBuilder.RebuildMenu(); Reload(); }
                GUILayout.FlexibleSpace();
                if (_catalog != null)
                    GUILayout.Label("模块 " + _catalog.Count + " / 全量 prefab " + _catalog.fullScanned, EditorStyles.miniLabel);
                else
                    GUILayout.Label("目录：未载入", EditorStyles.miniLabel);
            }

            if (_catalog == null)
            {
                EditorGUILayout.HelpBox(string.IsNullOrEmpty(_catalogError) ? "目录未载入" : _catalogError, MessageType.Warning);
                return;
            }

            using (new EditorGUILayout.HorizontalScope())
            {
                _search = EditorGUILayout.TextField(_search, EditorStyles.toolbarSearchField, GUILayout.MinWidth(100));
                string[] cats = _catalog.Categories();
                var labels = new List<string> { "全部类别" };
                labels.AddRange(cats);
                int idx = Mathf.Max(0, labels.IndexOf(string.IsNullOrEmpty(_category) ? "全部类别" : _category));
                idx = EditorGUILayout.Popup(idx, labels.ToArray(), GUILayout.Width(110));
                _category = idx <= 0 ? "" : labels[idx];
            }

            using (new EditorGUILayout.HorizontalScope())
            {
                _tierIndex = EditorGUILayout.Popup("层级", _tierIndex, new[] { "街道主件", "城市补充", "全部" }, GUILayout.Width(180));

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
                        if (packLabels[i].StartsWith(_pack + " ")) { pIdx = i; break; }
                pIdx = EditorGUILayout.Popup(pIdx, packLabels.ToArray(), GUILayout.Width(180));
                _pack = pIdx <= 0 ? "" : packLabels[pIdx].Substring(0, packLabels[pIdx].IndexOf(' '));
            }

            using (new EditorGUILayout.HorizontalScope())
            {
                _yaw = EditorGUILayout.IntPopup("旋转", _yaw, new[] { "0", "90", "180", "270" }, new[] { 0, 90, 180, 270 });
                _scaleStep = EditorGUILayout.IntPopup("缩放", _scaleStep, new[] { "1x", "1.5x", "2x" }, new[] { 0, 1, 2 });
                _gridMeters = Mathf.Max(1, EditorGUILayout.IntField("网格(m)", _gridMeters, GUILayout.Width(120)));
            }

            var modules = _catalog.Query(_category, TierValue(), _pack, _search);
            EditorGUILayout.LabelField("匹配 " + modules.Length + " 件", EditorStyles.miniBoldLabel);
            _scroll = EditorGUILayout.BeginScrollView(_scroll);
            int shown = 0;
            for (int i = 0; i < modules.Length && shown < 400; i++)
            {
                var m = modules[i];
                if (m == null) continue;
                shown++;
                using (new EditorGUILayout.HorizontalScope(EditorStyles.helpBox))
                {
                    GUILayout.Label(m.tier == 0 ? "★" : "·", GUILayout.Width(14));
                    GUILayout.Label(m.pack + " · " + m.category, EditorStyles.miniLabel, GUILayout.Width(110));
                    GUILayout.Label(m.id, GUILayout.MinWidth(150));
                    GUILayout.Label(m.size.x.ToString("F1") + "×" + m.size.y.ToString("F1") + "×" + m.size.z.ToString("F1") + "m",
                        EditorStyles.miniLabel, GUILayout.Width(118));
                    GUILayout.FlexibleSpace();
                    if (GUILayout.Button("放置", GUILayout.Width(52))) Place(m);
                }
            }
            if (modules.Length == 0) EditorGUILayout.HelpBox("没有匹配模块", MessageType.Info);
            else if (modules.Length > 400) EditorGUILayout.HelpBox("只显示前 400 条，用搜索/层级缩小范围", MessageType.Info);
            EditorGUILayout.EndScrollView();

            EditorGUILayout.Space(4);
            EditorGUILayout.LabelField("地块", EditorStyles.boldLabel);
            _tileMeters = EditorGUILayout.FloatField("尺寸(m)", _tileMeters);
            _origin = EditorGUILayout.Vector3Field("原点", _origin);

            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button("导出地块 + 校验")) ExportAndValidate();
                if (GUILayout.Button("校验当前场景")) UgcPlotChecks.ValidateSceneMenu();
            }
            EditorGUILayout.HelpBox("放置：模块落在场景视野中心，2m 吸附；SceneView 按 R 旋转选中模块 90°。", MessageType.Info);
        }

        // ── 放置 ────────────────────────────────────────────────────
        void Place(PolygonModule module)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(module.prefabPath);
            if (prefab == null) { Debug.LogError("[UGC] prefab 载入失败：" + module.prefabPath); return; }

            var scene = EditorSceneManager.GetActiveScene();
            if (!scene.IsValid()) { Debug.LogError("[UGC] 没有打开的场景"); return; }

            Vector3 hit = SceneCenterOnGround();
            Vector3 pos = new Vector3(
                Snap(hit.x, _gridMeters),
                module.size.y * 0.5f - module.center.y,
                Snap(hit.z, _gridMeters));

            var go = PrefabUtility.InstantiatePrefab(prefab, scene) as GameObject;
            if (go == null) { Debug.LogError("[UGC] 实例化失败：" + module.prefabPath); return; }
            go.transform.position = pos;
            go.transform.rotation = Quaternion.Euler(0f, _yaw, 0f);
            float scale = _scaleStep == 0 ? 1f : (_scaleStep == 1 ? 1.5f : 2f);
            go.transform.localScale = Vector3.one * scale;

            var tag = go.GetComponent<UgcModuleInstance>();
            if (tag == null) tag = Undo.AddComponent<UgcModuleInstance>(go);
            tag.moduleId = module.id;
            tag.yaw = _yaw;
            tag.scaleStep = _scaleStep;

            Undo.RegisterCreatedObjectUndo(go, "Place UGC module");
            Selection.activeGameObject = go;
            SceneView.RepaintAll();
            Debug.Log("[UGC] placed " + module.id + " at " + pos);
        }

        static float Snap(float v, int grid)
        {
            if (grid <= 0) return v;
            return Mathf.Round(v / grid) * grid;
        }

        static Vector3 SceneCenterOnGround()
        {
            var sv = SceneView.lastActiveSceneView;
            if (sv == null) return Vector3.zero;
            Ray ray = sv.camera.ViewportPointToRay(new Vector3(0.5f, 0.5f, 0f));
            var plane = new Plane(Vector3.up, Vector3.zero);
            float enter;
            return plane.Raycast(ray, out enter) ? ray.GetPoint(enter) : sv.pivot;
        }

        // ── 场景内旋转 ──────────────────────────────────────────────
        void OnSceneGui(SceneView view)
        {
            var e = Event.current;
            if (e == null || e.type != EventType.KeyDown || e.keyCode != KeyCode.R) return;
            var sel = Selection.gameObjects;
            bool changed = false;
            for (int i = 0; i < sel.Length; i++)
            {
                var tag = sel[i].GetComponent<UgcModuleInstance>();
                if (tag == null) continue;
                Undo.RecordObject(tag, "Rotate UGC module");
                Undo.RecordObject(sel[i].transform, "Rotate UGC module");
                tag.yaw = (tag.yaw + 90) % 360;
                sel[i].transform.rotation = Quaternion.Euler(0f, tag.yaw, 0f);
                changed = true;
            }
            if (changed)
            {
                e.Use();
                EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());
                view.Repaint();
            }
        }

        // ── 导出 ────────────────────────────────────────────────────
        void ExportAndValidate()
        {
            var plot = UgcPlotChecks.BuildPlotFromScene(_tileMeters, _gridMeters, _origin, "scene/" + EditorSceneManager.GetActiveScene().name);
            var issues = UgcPlotValidator.Validate(plot, _catalog);
            Directory.CreateDirectory(Path.GetDirectoryName(ExportPath));
            File.WriteAllText(ExportPath, JsonUtility.ToJson(plot, true), new UTF8Encoding(false));
            Debug.Log("[UGC] 导出 " + ExportPath + " · placements=" + plot.placements.Length + " issues=" + issues.Length);
            for (int i = 0; i < issues.Length; i++) Debug.LogWarning("[UGC] " + issues[i]);
            AssetDatabase.Refresh();
        }
    }
}
#endif
