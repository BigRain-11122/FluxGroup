#if UNITY_EDITOR
// 骨骼路径诊断: 打印prefab实例真实骨骼路径 + 验证SampleAnimation是否改变骨骼旋转。
using System;
using UnityEditor;
using UnityEngine;
using Debug = UnityEngine.Debug;
public static class BoneDiag
{
    static void Run()
    {
        try {
            var pf = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Art/CharacterPipeline/Hero_Toon.prefab");
            if (pf == null) { Debug.LogError("[BoneDiag] prefab missing"); return; }
            var go = (GameObject)PrefabUtility.InstantiatePrefab(pf);
            var anim = go.GetComponent<Animator>();
            var hips = go.transform.Find("Root/Hips");
            var upperLeg = go.transform.Find("Root/Hips/UpperLeg_L");
            Debug.Log("[BoneDiag] Root=" + (go.transform.Find("Root")!=null) + " Hips=" + (hips!=null) + " UpperLeg_L=" + (upperLeg!=null));
            // 列出前3层所有transform名(带路径)
            int n=0;
            foreach (var t in go.GetComponentsInChildren<Transform>(true)) {
                if (n++ < 25) Debug.Log("[BoneDiag] T " + Path(t, go.transform));
            }
            // SampleAnimation前后对比
            var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>("Assets/Art/CharacterPipeline/Animations/Walk.anim");
            if (clip!=null && upperLeg!=null) {
                var before = upperLeg.localRotation;
                clip.SampleAnimation(go, clip.length*0.25f);
                var after = upperLeg.localRotation;
                Debug.Log("[BoneDiag] Walk sample: before=" + before.eulerAngles + " after=" + after.eulerAngles
                    + " changed=" + (Quaternion.Angle(before,after)>1f));
                Debug.Log("[BoneDiag] clip curves=" + AnimationUtility.GetCurveBindings(clip).Length
                    + " first=" + (AnimationUtility.GetCurveBindings(clip).Length>0 ? AnimationUtility.GetCurveBindings(clip)[0].path : "none"));
            }
            UnityEngine.Object.DestroyImmediate(go);
        } catch (Exception e) { Debug.LogError("[BoneDiag] EX " + e); }
        finally { EditorApplication.Exit(0); }
    }
    static string Path(Transform t, Transform root) {
        string p=t.name;
        while(t.parent!=null && t.parent!=root){t=t.parent;p=t.name+"/"+p;} return p;
    }
}
#endif
