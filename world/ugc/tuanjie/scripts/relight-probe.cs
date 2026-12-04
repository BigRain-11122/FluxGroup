// relight-probe.cs — 诊断探针（不保存场景）：__ACTION__ = dump | lamp0 | lamp1 | sign0 | sign1 | nmq2 | nmq0 | nmq1 | rot0 | rot90
using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEditor;
using System.Reflection;
using System.Text;
using System.Collections.Generic;
const string action = "__ACTION__";

var sb = new StringBuilder();
var bf = BindingFlags.Instance | BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public;
var tLight = typeof(Light2D);
var mgrT = tLight.Assembly.GetType("UnityEngine.Rendering.Universal.Light2DManager");
var lightsProp = mgrT == null ? null : mgrT.GetProperty("lights", bf);
var lightsField = mgrT == null ? null : mgrT.GetField("m_Lights", bf);
var mgrNames = new StringBuilder(); if (mgrT != null) foreach (var fi in mgrT.GetFields(bf)) mgrNames.Append(fi.Name + " ");
System.Func<IList<Light2D>> getManaged = () => {
    object v = null;
    if (lightsProp != null) v = lightsProp.GetValue(null, null);
    if (v == null && lightsField != null) v = lightsField.GetValue(null);
    return v as IList<Light2D>;
};
System.Action<Light2D> refresh = (l) => {
    tLight.GetMethod("UpdateMesh", bf, null, new[] { typeof(bool) }, null).Invoke(l, new object[] { true });
    tLight.GetMethod("UpdateBoundingSphere", bf, null, Type.EmptyTypes, null).Invoke(l, null);
};
System.Action<Light2D, string, object> setProp = (l, name, v) => {
    var so = new SerializedObject(l); var p = so.FindProperty(name);
    if (p == null) { sb.AppendLine("  no prop " + name); return; }
    if (v is int) p.intValue = (int)v; else if (v is bool) p.boolValue = (bool)v; else if (v is float) p.floatValue = (float)v;
    so.ApplyModifiedPropertiesWithoutUndo();
};
var lamp = GameObject.Find("Lamp Light").GetComponent<Light2D>();
var sign = GameObject.Find("Sign Light").GetComponent<Light2D>();
var glob = GameObject.Find("Global Light").GetComponent<Light2D>();

switch (action) {
    case "lamp0": lamp.intensity = 0f; break;
    case "lamp1": lamp.intensity = 3.0f; break;
    case "sign0": sign.intensity = 0f; break;
    case "sign1": sign.intensity = 2.2f; break;
    case "nmq2": setProp(lamp, "m_NormalMapQuality", 2); setProp(lamp, "m_UseNormalMap", false); setProp(sign, "m_NormalMapQuality", 2); setProp(sign, "m_UseNormalMap", false); refresh(lamp); refresh(sign); break;
    case "nmq0": setProp(lamp, "m_NormalMapQuality", 0); setProp(lamp, "m_UseNormalMap", true); setProp(sign, "m_NormalMapQuality", 0); setProp(sign, "m_UseNormalMap", true); refresh(lamp); refresh(sign); break;
    case "nmq1": setProp(lamp, "m_NormalMapQuality", 1); setProp(lamp, "m_UseNormalMap", true); setProp(sign, "m_NormalMapQuality", 1); setProp(sign, "m_UseNormalMap", true); refresh(lamp); refresh(sign); break;
    case "rot0": lamp.transform.rotation = Quaternion.identity; refresh(lamp); break;
    case "rot90": lamp.transform.rotation = Quaternion.Euler(90f, 0f, 0f); refresh(lamp); break;
    case "nmd6": setProp(lamp, "m_NormalMapDistance", 6f); refresh(lamp); break;
    case "nmd3": setProp(lamp, "m_NormalMapDistance", 3f); refresh(lamp); break;
    case "delprobe": foreach (var go in UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects()) if (go.name == "__ProbeLight") UnityEngine.Object.DestroyImmediate(go); break;
    case "regmgr": foreach (var l in new[] { lamp, sign, glob }) { l.enabled = false; l.enabled = true; } refresh(lamp); refresh(sign); refresh(glob); break;
}

var managed = getManaged();
foreach (var l in UnityEngine.Object.FindObjectsOfType<Light2D>()) {
    var so = new SerializedObject(l);
    var mesh = tLight.GetField("m_Mesh", bf).GetValue(l) as Mesh;
    var bsObj = tLight.GetProperty("boundingSphere", bf).GetValue(l);
    var bsT = bsObj.GetType(); var bsPos = (Vector3)bsT.GetField("position", bf).GetValue(bsObj); var bsR = (float)bsT.GetField("radius", bf).GetValue(bsObj);
    bool inMgr = false; if (managed != null) foreach (var m in managed) if (m == l) inMgr = true;
    sb.AppendLine(l.name + ": en=" + l.enabled + " type=" + l.lightType + " pos=" + l.transform.position.ToString("F2") + " eul=" + l.transform.eulerAngles.ToString("F0")
        + " col=" + l.color.ToString("F2") + " I=" + l.intensity + " blend=" + (so.FindProperty("m_BlendStyleIndex") == null ? -1 : so.FindProperty("m_BlendStyleIndex").intValue)
        + " nmq=" + (so.FindProperty("m_NormalMapQuality") == null ? -1 : so.FindProperty("m_NormalMapQuality").intValue) + " useNM=" + (so.FindProperty("m_UseNormalMap") == null ? -1 : so.FindProperty("m_UseNormalMap").boolValue)
        + " nmd=" + (so.FindProperty("m_NormalMapDistance") == null ? -1 : so.FindProperty("m_NormalMapDistance").floatValue)
        + " mesh=" + (mesh == null ? "null" : "v" + mesh.vertexCount + " b=" + mesh.bounds.center.ToString("F1") + "/" + mesh.bounds.extents.ToString("F1"))
        + " bs=" + bsPos.ToString("F1") + "/" + bsR.ToString("F1") + " inMgr=" + inMgr + " layers=" + so.FindProperty("m_ApplyToSortingLayers").arraySize);
}
sb.AppendLine("manager lights=" + (managed == null ? "?" : managed.Count.ToString()) + " fields=[" + mgrNames + "] action=" + action);
// 变化最明显的区域：以路灯光心为中心的 9 点亮度快照（灯底 (1307,909) ±170px）
sb.AppendLine("snapshot done");
EditorApplication.QueuePlayerLoopUpdate();
UnityEditorInternal.InternalEditorUtility.RepaintAllViews();
SceneView.RepaintAll();
return sb.ToString();
