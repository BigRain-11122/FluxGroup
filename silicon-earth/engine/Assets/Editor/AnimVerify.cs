#if UNITY_EDITOR
// 决定性验证: 对同一角色采样8个动作, 打印关键骨骼四元数, 证明姿态确实不同(不依赖渲染截图)。
using System;
using UnityEditor;
using UnityEngine;
using Debug = UnityEngine.Debug;
public static class AnimVerify
{
    static void Run()
    {
        try {
            var pf = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Art/CharacterPipeline/Hero_Toon.prefab");
            var go = (GameObject)PrefabUtility.InstantiatePrefab(pf);
            string[] bones = { "Root/Hips/UpperLeg_L", "Root/Hips/UpperLeg_R",
                "Root/Hips/Spine_01/Spine_02/Clavicle_L/Shoulder_L", "Root/Hips/Spine_01/Spine_02/Clavicle_R/Shoulder_R" };
            string[] acts = { "Idle","Walk","Run","Jump","Attack","Cast","Wave","Crouch" };
            foreach (var a in acts) {
                var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>("Assets/Art/CharacterPipeline/Animations/"+a+".anim");
                if (clip == null) { Debug.Log("[AV] MISSING "+a); continue; }
                clip.SampleAnimation(go, clip.length*0.3f);
                string sig = "";
                foreach (var bp in bones) {
                    var t = go.transform.Find(bp);
                    sig += (t==null ? "NULL" : Quaternion.Angle(Quaternion.identity, t.localRotation).ToString("F1")) + ",";
                }
                Debug.Log("[AV] "+a+" bonesAngle="+sig);
            }
            UnityEngine.Object.DestroyImmediate(go);
            Debug.Log("[AV] DONE");
        } catch(Exception e){ Debug.LogError("[AV] EX "+e); }
        finally { EditorApplication.Exit(0); }
    }
}
#endif
