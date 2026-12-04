// 引擎收尾：删掉残留的探针灯，重新启用投影对象，保存场景
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;
var scene = SceneManager.GetActiveScene();
int removed = 0, activated = 0;
foreach (var go in scene.GetRootGameObjects()) {
    if (go.name.StartsWith("__Probe")) { Object.DestroyImmediate(go); removed++; }
    if (go.name == "shop-repair-shadow" && !go.activeSelf) { go.SetActive(true); activated++; }
}
EditorSceneManager.MarkSceneDirty(scene);
EditorSceneManager.SaveScene(scene);
AssetDatabase.SaveAssets();
return "probe removed=" + removed + " shadow activated=" + activated + " roots=" + scene.rootCount;
