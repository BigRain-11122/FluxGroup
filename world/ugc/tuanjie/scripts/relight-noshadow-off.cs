// relight-noshadow.cs — 自检辅助：开关投影对象（不保存场景），用于拍「无影」对照图做差分
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.Reflection;
const bool shadowOn = false;
var go = GameObject.Find("shop-repair-shadow");
if (go == null) return "ERR no shadow object";
go.SetActive(shadowOn);
// 投影关掉/打开后刷一次 PlayerLoop 并重绘
EditorApplication.QueuePlayerLoopUpdate();
UnityEditorInternal.InternalEditorUtility.RepaintAllViews();
SceneView.RepaintAll();
return "shadow active=" + shadowOn + " (scene NOT saved)";

