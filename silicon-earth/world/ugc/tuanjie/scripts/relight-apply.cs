// relight-apply.cs — 第 2 步：Apply 指定预设 → 强制 PlayerLoop 刷新 → 保存（随后用 screenshot 命令出图）
// 用法：把 __PRESET__ 替换成 dawn / dusk / night 后：Get-Content 本文件 -Raw -Encoding UTF8 | tuanjie.exe command eval --stdin
using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.Reflection;
using System.Text;
const string presetName = "__PRESET__";

var sb = new StringBuilder();
var bf = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
var tLight = typeof(Light2D);
var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
if (scene.name != "FluxStreet") scene = EditorSceneManager.OpenScene("Assets/Scenes/FluxStreet.unity", OpenSceneMode.Single);
var tod = UnityEngine.Object.FindObjectOfType<Flux.FluxTimeOfDay>();
if (tod == null) return "ERR FluxTimeOfDay not found in " + scene.name;

Flux.FluxTimeOfDayPreset p = presetName == "dawn" ? Flux.FluxTimeOfDayPreset.Dawn
    : presetName == "night" ? Flux.FluxTimeOfDayPreset.Night : Flux.FluxTimeOfDayPreset.Dusk;
tod.Apply(p);

// 编辑态下再刷一次光 mesh / 包围球（防刷新/重载后丢失）
foreach (var l in UnityEngine.Object.FindObjectsOfType<Light2D>()) {
    tLight.GetMethod("UpdateMesh", bf, null, new[] { typeof(bool) }, null).Invoke(l, new object[] { true });
    tLight.GetMethod("UpdateBoundingSphere", bf, null, Type.EmptyTypes, null).Invoke(l, null);
}
foreach (var r in tod.relitSprites) if (r != null && r.sharedMaterial != null) EditorUtility.SetDirty(r.sharedMaterial);
foreach (var r in tod.shadowSprites) if (r != null && r.sharedMaterial != null) EditorUtility.SetDirty(r.sharedMaterial);
if (tod.volume != null && tod.volume.sharedProfile != null) EditorUtility.SetDirty(tod.volume.sharedProfile);
EditorSceneManager.MarkSceneDirty(scene);
bool saved = EditorSceneManager.SaveScene(scene);
AssetDatabase.SaveAssets();
EditorApplication.QueuePlayerLoopUpdate();
UnityEditorInternal.InternalEditorUtility.RepaintAllViews();
SceneView.RepaintAll();

var pr = tod.GetPreset(p);
sb.AppendLine("applied " + presetName + " sunDir=" + Flux.FluxTimeOfDay.SunDirection(pr.sunAzimuth, pr.sunElevation).ToString("F3")
    + " global=" + tod.globalLight.intensity + " lamp=" + tod.lampLight.intensity + " sign=" + tod.signLight.intensity + " saved=" + saved);
foreach (var r in tod.relitSprites) { var m = r.sharedMaterial; sb.AppendLine("  " + r.name + " sunDir=" + m.GetVector("_SunDir").ToString("F3") + " sunCol=" + m.GetColor("_SunColor").ToString("F2") + " amb=" + m.GetColor("_AmbientColor").ToString("F2") + " emis=" + m.GetColor("_EmissiveColor").ToString("F2")); }
foreach (var r in tod.shadowSprites) { var m = r.sharedMaterial; sb.AppendLine("  " + r.name + " az=" + m.GetFloat("_SunAzimuth") + " el=" + m.GetFloat("_SunElevation") + " len=" + m.GetFloat("_ShadowLength") + " alpha=" + m.GetColor("_ShadowColor").a); }
var prof = tod.volume.sharedProfile; Bloom bl;
if (prof != null && prof.TryGet(out bl)) sb.AppendLine("  bloom=" + bl.intensity.value + "/" + bl.threshold.value);
return sb.ToString();
