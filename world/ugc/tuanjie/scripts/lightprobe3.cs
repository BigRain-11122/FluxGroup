// 探针3：验证截图是否新鲜（全局光改绿）+ 新建一个屏幕中心的大点光 + 打印 Light2DManager.lights
using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.Reflection;
using System.Text;
var scene = EditorSceneManager.OpenScene("Assets/Scenes/FluxStreet.unity", OpenSceneMode.Single);
var sb = new StringBuilder();
var mgr = typeof(Light2D).Assembly.GetType("UnityEngine.Rendering.Universal.Light2DManager");
var lightsProp = mgr.GetProperty("lights", BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
var list = (System.Collections.IList)lightsProp.GetValue(null);
sb.AppendLine("Light2DManager.lights count=" + list.Count);
foreach (var o in list) { var l = (Light2D)o; sb.AppendLine("  " + l.name + " type=" + l.lightType + " enabled=" + l.enabled + " active=" + l.gameObject.activeInHierarchy + " blend=" + l.blendStyleIndex + " nmq=" + l.normalMapQuality + " nmd=" + l.normalMapDistance + " pos=" + l.transform.position); }
var gl = Object.FindObjectsOfType<Light2D>();
foreach (var l in gl) if (l.lightType == Light2D.LightType.Global) { l.color = new Color(0.2f, 1f, 0.2f); sb.AppendLine("global -> green int=" + l.intensity); }
var probe = new GameObject("__ProbeLight"); probe.transform.position = new Vector3(2.5f, 4.2f, 0f);
var pl = probe.AddComponent<Light2D>(); pl.lightType = Light2D.LightType.Point; pl.color = Color.red; pl.intensity = 8f;
var so = new SerializedObject(pl);
var lay = so.FindProperty("m_ApplyToSortingLayers"); lay.arraySize = 1; lay.GetArrayElementAtIndex(0).intValue = 0;
so.FindProperty("m_BlendStyleIndex").intValue = 1; so.FindProperty("m_PointLightOuterRadius").floatValue = 7f; so.FindProperty("m_PointLightInnerRadius").floatValue = 3f;
so.ApplyModifiedPropertiesWithoutUndo();
sb.AppendLine("probe light blend=" + pl.blendStyleIndex + " registered=" + list.Contains(pl));
return sb.ToString();
