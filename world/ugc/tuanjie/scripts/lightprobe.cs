// 点光探针：读排序层/混合模式/半径， dumping Renderer2D 混合样式；若 ApplyToSortingLayers 为空则补 [0]=Default，并加大半径看光池
using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.Text;
var scene = EditorSceneManager.OpenScene("Assets/Scenes/FluxStreet.unity", OpenSceneMode.Single);
var sb = new StringBuilder();
var tagMgr = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset")[0]);
var sl = tagMgr.FindProperty("m_SortingLayers");
for (int i = 0; i < sl.arraySize; i++) sb.Append("SL[" + i + "]=" + sl.GetArrayElementAtIndex(i).FindPropertyRelative("name").stringValue + " ");
sb.AppendLine();
var rdata = AssetDatabase.LoadAssetAtPath<ScriptableRendererData>("Assets/Settings/Renderer2D.asset");
var rso = new SerializedObject(rdata);
var p = rso.GetIterator(); bool enter = true; var names = new System.Collections.Generic.List<string>();
while (p.NextVisible(enter)) { enter = false; names.Add(p.name); }
sb.AppendLine("Renderer2DData props: " + string.Join(",", names));
var bss = rso.FindProperty("m_LightBlendStyles");
if (bss != null) for (int i = 0; i < bss.arraySize; i++) {
    var e = bss.GetArrayElementAtIndex(i);
    var en = new System.Collections.Generic.List<string>();
    var it = e.Copy(); var ee = true; while (it.NextVisible(ee)) { ee = false; en.Add(it.name + "=" + (it.propertyType == SerializedPropertyType.String ? it.stringValue : it.propertyType == SerializedPropertyType.Enum ? it.enumValueIndex.ToString() : it.propertyType.ToString())); }
    sb.AppendLine("BlendStyle[" + i + "] " + string.Join(";", en));
}
foreach (var l2 in Object.FindObjectsOfType<Light2D>()) {
    var so = new SerializedObject(l2);
    var layers = so.FindProperty("m_ApplyToSortingLayers");
    var lv = new System.Collections.Generic.List<string>(); for (int i = 0; i < layers.arraySize; i++) lv.Add(layers.GetArrayElementAtIndex(i).intValue.ToString());
    sb.AppendLine(l2.name + " type=" + l2.lightType + " blend=" + so.FindProperty("m_BlendStyleIndex").intValue + " layers=[" + string.Join(",", lv) + "] innerR=" + so.FindProperty("m_PointLightInnerRadius").floatValue + " outerR=" + so.FindProperty("m_PointLightOuterRadius").floatValue + " falloff=" + so.FindProperty("m_FalloffIntensity").floatValue + " order=" + so.FindProperty("m_LightOrder").intValue + " z=" + l2.transform.position.z);
    if (l2.lightType == Light2D.LightType.Point) {
        if (layers.arraySize == 0) { layers.arraySize = 1; layers.GetArrayElementAtIndex(0).intValue = 0; sb.AppendLine("  -> 修正 ApplyToSortingLayers=[0]"); }
        so.FindProperty("m_PointLightOuterRadius").floatValue = 6f;
        so.FindProperty("m_PointLightInnerRadius").floatValue = 2f;
        so.FindProperty("m_FalloffIntensity").floatValue = 1f;
        so.ApplyModifiedProperties();
    }
}
var cam = Camera.main;
sb.AppendLine("cam=" + (cam ? cam.name + " mask=" + cam.cullingMask + " type=" + cam.GetUniversalAdditionalCameraData().renderType : "null"));
return sb.ToString();
