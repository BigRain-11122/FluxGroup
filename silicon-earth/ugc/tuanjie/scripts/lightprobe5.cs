// 探针5：检查场景点光 mesh/包围球（反射），建一个 Additive 红光，强制 PlayerLoop + 重绘后截图
using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.Reflection;
using System.Text;
var scene = EditorSceneManager.OpenScene("Assets/Scenes/FluxStreet.unity", OpenSceneMode.Single);
var sb = new StringBuilder();
var t = typeof(Light2D);
var bf = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
foreach (var l in Object.FindObjectsOfType<Light2D>()) {
    var mesh = (Mesh)t.GetField("m_Mesh", bf).GetValue(l);
    var bs = t.GetProperty("boundingSphere", bf).GetValue(l);
    sb.AppendLine(l.name + " mesh=" + (mesh == null ? "null" : "v=" + mesh.vertexCount + " tri=" + mesh.triangles.Length + " b=" + mesh.bounds) + " bs=" + bs + " nmq=" + t.GetField("m_NormalMapQuality", bf).GetValue(l) + " nmd=" + t.GetField("m_NormalMapDistance", bf).GetValue(l) + " vol=" + l.volumeIntensity + " shadows=" + l.shadowsEnabled);
}
var probe = new GameObject("__ProbeLight"); probe.transform.position = new Vector3(2.5f, 4.2f, 0f);
var pl = probe.AddComponent<Light2D>(); pl.lightType = Light2D.LightType.Point; pl.color = Color.red; pl.intensity = 8f;
var so = new SerializedObject(pl);
var lay = so.FindProperty("m_ApplyToSortingLayers"); lay.arraySize = 1; lay.GetArrayElementAtIndex(0).intValue = 0;
so.FindProperty("m_BlendStyleIndex").intValue = 1; so.FindProperty("m_PointLightOuterRadius").floatValue = 7f; so.FindProperty("m_PointLightInnerRadius").floatValue = 3f;
so.ApplyModifiedPropertiesWithoutUndo();
t.GetMethod("UpdateMesh", bf, null, new[] { typeof(bool) }, null).Invoke(pl, new object[] { true });
t.GetMethod("UpdateBoundingSphere", bf, null, Type.EmptyTypes, null).Invoke(pl, null);
var pm = (Mesh)t.GetField("m_Mesh", bf).GetValue(pl);
sb.AppendLine("probe mesh v=" + (pm == null ? -1 : pm.vertexCount) + " bs=" + t.GetProperty("boundingSphere", bf).GetValue(pl));
EditorApplication.QueuePlayerLoopUpdate();
UnityEditorInternal.InternalEditorUtility.RepaintAllViews();
SceneView.RepaintAll();
return sb.ToString();
