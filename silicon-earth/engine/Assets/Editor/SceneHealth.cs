#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
public static class SceneHealth {
  public static void Run(){ int total=0;
    string[] scenes={"Assets/Scenes/FirstStreet.unity","Assets/Scenes/StylizedTerrainShowcase.unity"};
    foreach(var p in scenes){
      if(!System.IO.File.Exists(p)){ Debug.Log("[SCENEHEALTH] MISSING FILE "+p); total+=1; continue; }
      EditorSceneManager.OpenScene(p, OpenSceneMode.Single);
      int miss=0; foreach(var go in Object.FindObjectsOfType<GameObject>()){ miss+=GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(go); }
      Debug.Log("[SCENEHEALTH] "+p+" missingScripts="+miss);
      total+=miss;
    }
    Debug.Log("[SCENEHEALTH] SUMMARY totalMissing="+total+" VERDICT="+(total==0?"PASS":"FAIL"));
    EditorApplication.Exit(total==0?0:1);
  }
}
#endif
