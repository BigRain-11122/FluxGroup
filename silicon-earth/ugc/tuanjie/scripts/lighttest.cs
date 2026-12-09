using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.Text;
var scene = EditorSceneManager.OpenScene("Assets/Scenes/FluxStreet.unity", OpenSceneMode.Single);
var sb = new StringBuilder();
foreach (var root in scene.GetRootGameObjects()) {
    var l2 = root.GetComponent<Light2D>();
    if (l2 == null) continue;
    var so = new SerializedObject(l2);
    sb.Append(root.name + ": enabled=" + l2.enabled + " active=" + root.activeInScene + " blend=" + so.FindProperty("m_BlendStyleIndex").intValue + " outerR=" + so.FindProperty("m_PointLightOuterRadius").floatValue + " innerR=" + so.FindProperty("m_PointLightInnerRadius").floatValue + " falloff=" + so.FindProperty("m_FalloffIntensity").floatValue + " layers=" + so.FindProperty("m_ApplyToSortingLayers").arraySize + " targetCount=" + l2.targetSortingLayers.Length);
    foreach (var l in l2.targetSortingLayers) sb.Append(" [" + l + "]");
    sb.AppendLine();
}
var lights = Object.FindObjectsOfType<Light2D>();
lights[0].color = Color.green; lights[0].intensity = 3f;
lights[1].color = Color.red; lights[1].intensity = 12f;
return sb.ToString();
