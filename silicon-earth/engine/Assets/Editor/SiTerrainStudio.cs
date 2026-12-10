// 硅基宇宙原创实现，2026-12-09。地形工作室（UGC 用户可直接上手）。
// UX 参考：暴雪 WC3 World Editor 的常用地形操作（圆形笔刷 + 抬升/压低/平滑/整平 + 快捷键），
// SC2 Galaxy Editor 的分组面板，OW Workshop 的即时反馈（状态栏每次都告诉你"改了几格"）。
// 设计原则：①一步一动作（选中即用，不需先配置）；②全程 Undo（一次拖动=一步）；③快捷键可背；
//          ④危险操作（清空）二次确认；⑤底部常驻提示行，不靠记忆。
#if UNITY_EDITOR
using System.IO;
using UnityEditor;
using UnityEngine;
using SiliconEarth.World;

namespace SiliconEarth.EditorTools
{
    public class SiTerrainStudio : EditorWindow
    {
        private const string SculptPath = "Assets/Art/StylizedTerrain/Generated/Sculpt/map01_sculpt.json";

        private SiTerrainSculpt target;
        private SiBrushType brush = SiBrushType.Raise;
        private float radius = 24f, strength = 0.5f;
        private float[] scratch;
        private string status = "就绪：在场景里按住左键雕刻，Shift 反向";

        [MenuItem("subsidiaries/cph4/tools/Silicon Earth/Terrain Studio %#t")]
        [MenuItem("Silicon Earth/UGC/6. Terrain Studio")]
        public static void Open()
        {
            var w = GetWindow<SiTerrainStudio>("地形工作室");
            w.minSize = new Vector2(330, 430);
            w.TryAutoBind();
            w.Show();
        }

        private void OnEnable()
        {
            SceneView.duringSceneGui += OnSceneGui;
            TryAutoBind();
        }
        private void OnDisable() { SceneView.duringSceneGui -= OnSceneGui; }

        private void TryAutoBind()
        {
            if (target != null) return;
            if (Selection.activeGameObject != null)
                target = Selection.activeGameObject.GetComponent<SiTerrainSculpt>();
            if (target == null) target = Object.FindObjectOfType<SiTerrainSculpt>();
        }

        private float[] EnsureScratch()
        {
            int n = target != null ? target.res * target.res : 0;
            if (n > 0 && (scratch == null || scratch.Length < n)) scratch = new float[n];
            return scratch;
        }

        private void OnGUI()
        {
            TryAutoBind();
            EditorGUILayout.Space(2);
            using (new EditorGUILayout.HorizontalScope())
            {
                EditorGUILayout.LabelField("目标", GUILayout.Width(32));
                target = (SiTerrainSculpt)EditorGUILayout.ObjectField(target, typeof(SiTerrainSculpt), true);
                if (GUILayout.Button("新建", GUILayout.Width(48)))
                {
                    var go = Selection.activeGameObject ?? new GameObject("Terrain Sculpt");
                    var sc = go.GetComponent<SiTerrainSculpt>() ?? go.AddComponent<SiTerrainSculpt>();
                    sc.res = 257; sc.meters = SiMapLayout.MapMeters; sc.EnsureBuffer();
                    Undo.RegisterCreatedObjectUndo(go, "新建雕刻层");
                    target = sc;
                    Selection.activeGameObject = go;
                }
            }
            if (target == null)
            {
                EditorGUILayout.HelpBox("先选中一个带 SiTerrainSculpt 的物体，或点「新建」。", MessageType.Info);
                return;
            }
            target.EnsureBuffer();

            EditorGUILayout.Space(4);
            EditorGUILayout.LabelField("笔刷（快捷键 1–6）", EditorStyles.boldLabel);
            int perRow = 3;
            for (int i = 0; i < SiSculptBrush.Names.Length; i++)
            {
                if (i % perRow == 0) EditorGUILayout.BeginHorizontal();
                bool on = (int)brush == i;
                var old = GUI.backgroundColor;
                if (on) GUI.backgroundColor = new Color(0.45f, 0.85f, 1f);
                if (GUILayout.Button((i + 1) + " " + SiSculptBrush.Names[i], GUILayout.Height(26)))
                    brush = (SiBrushType)i;
                GUI.backgroundColor = old;
                if (i % perRow == perRow - 1 || i == SiSculptBrush.Names.Length - 1) EditorGUILayout.EndHorizontal();
            }

            EditorGUILayout.Space(4);
            radius = EditorGUILayout.Slider(new GUIContent("半径 (m)", "快捷键 [ 缩小 / ] 放大"), radius, 2f, 400f);
            strength = EditorGUILayout.Slider(new GUIContent("强度", "每次拖动的力度；1 = 最猛"), strength, 0.02f, 2f);

            EditorGUILayout.Space(4);
            EditorGUILayout.LabelField("数据（非破坏：基底 + 覆盖）", EditorStyles.boldLabel);
            EditorGUILayout.LabelField("最大偏移", target.MaxAbs().ToString("0.000") + " m");
            EditorGUILayout.LabelField("分辨率", target.res + "²  /  " + target.meters.ToString("0") + " m");

            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button("存盘"))
                {
                    Directory.CreateDirectory(Path.GetDirectoryName(SculptPath));
                    File.WriteAllText(SculptPath, target.ToJson());
                    AssetDatabase.ImportAsset(SculptPath);
                    status = "已存盘 → " + SculptPath;
                }
                if (GUILayout.Button("加载"))
                {
                    if (File.Exists(SculptPath))
                    {
                        Undo.RegisterCompleteObjectUndo(target, "加载雕刻");
                        target.FromJson(File.ReadAllText(SculptPath));
                        EditorUtility.SetDirty(target);
                        status = "已加载 ← " + SculptPath;
                    }
                    else status = "没有存档：" + SculptPath;
                }
                if (GUILayout.Button("清空"))
                {
                    if (EditorUtility.DisplayDialog("清空雕刻", "将把所有高度偏移归零（可 Undo）。", "清空", "取消"))
                    {
                        Undo.RegisterCompleteObjectUndo(target, "清空雕刻");
                        System.Array.Clear(target.delta, 0, target.delta.Length);
                        EditorUtility.SetDirty(target);
                        status = "已清空";
                    }
                }
            }

            EditorGUILayout.Space(4);
            if (GUILayout.Button("应用到地图（重烘地形）", GUILayout.Height(30)))
            {
                File.WriteAllText(SculptPath, target.ToJson());
                AssetDatabase.ImportAsset(SculptPath);
                SiTerrainBlockGenerator.RunMap1km();
                status = "已应用到地图并重烘";
            }

            EditorGUILayout.Space(6);
            EditorGUILayout.HelpBox(
                "左键拖动 = 雕刻　Shift = 反向\n" +
                "1–6 切笔刷　[ ] 调半径\n" +
                "一次拖动 = 一步 Undo（Ctrl+Z）", MessageType.None);
            EditorGUILayout.LabelField("状态：" + status, EditorStyles.miniLabel);
        }

        private void OnSceneGui(SceneView sv)
        {
            TryAutoBind();
            if (target == null) return;
            var e = Event.current;
            Ray ray = HandleUtility.GUIPointToWorldRay(e.mousePosition);
            var plane = new Plane(Vector3.up, Vector3.zero);
            if (!plane.Raycast(ray, out float enter)) return;
            Vector3 p = ray.GetPoint(enter);

            Handles.color = brush == SiBrushType.Lower
                ? new Color(1f, 0.45f, 0.35f, 0.55f)
                : new Color(0.35f, 0.9f, 1f, 0.55f);
            Handles.DrawWireDisc(p, Vector3.up, radius);
            Handles.DrawWireDisc(p, Vector3.up, radius * 0.5f);
            Handles.Label(p + Vector3.up * 2f, SiSculptBrush.Names[(int)brush] + "  r=" + radius.ToString("0") + "m");

            if (e.type == EventType.KeyDown)
            {
                if (e.keyCode >= KeyCode.Alpha1 && e.keyCode <= KeyCode.Alpha6)
                { brush = (SiBrushType)(e.keyCode - KeyCode.Alpha1); e.Use(); Repaint(); }
                else if (e.keyCode == KeyCode.LeftBracket) { radius = Mathf.Max(2f, radius * 0.85f); e.Use(); Repaint(); }
                else if (e.keyCode == KeyCode.RightBracket) { radius = Mathf.Min(400f, radius * 1.18f); e.Use(); Repaint(); }
            }

            if (e.type == EventType.Layout) HandleUtility.AddDefaultControl(GUIUtility.GetControlID(FocusType.Passive));

            bool down = e.type == EventType.MouseDown && e.button == 0;
            bool drag = e.type == EventType.MouseDrag && e.button == 0;
            if ((down || drag) && !e.alt)
            {
                if (down) { Undo.RegisterCompleteObjectUndo(target, "雕刻地形"); target.CaptureState(); }
                SiBrushType t = brush;
                if (e.shift) t = brush == SiBrushType.Raise ? SiBrushType.Lower
                             : brush == SiBrushType.Lower ? SiBrushType.Raise : brush;
                int touched = SiSculptBrush.Apply(target.delta, target.res, target.meters, t,
                                                  p.x, p.z, radius, strength, EnsureScratch());
                EditorUtility.SetDirty(target);
                status = SiSculptBrush.Names[(int)t] + " 影响 " + touched + " 格，最大偏移 "
                       + target.MaxAbs().ToString("0.00") + " m";
                e.Use();
                Repaint();
            }
        }
    }
}
#endif
