#if UNITY_EDITOR
// 用库内真实动画clip驱动角色: 提取CharacterPose.fbx的clip, 建Controller, 采样截图验证。
using System;
using System.IO;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using Debug = UnityEngine.Debug;
public static class RealAnim
{
    const string Fbx = "Assets/_External/Reference/_Reference/POLYGON/AD-011/PolygonFantasyHeroCharacters/Scenes/DemoFiles/CharacterPose.fbx";
    const string Out = "Assets/Art/CharacterPipeline";
    const string Shot = @"D:\FluxGroup\subsidiaries\media\StylizedTerrain\CharacterPipeline";
    static void Run()
    {
        try {
            AssetDatabase.ImportAsset(Fbx, ImportAssetOptions.ForceUpdate);
            var all = AssetDatabase.LoadAllAssetsAtPath(Fbx);
            var clips = new System.Collections.Generic.List<AnimationClip>();
            foreach (var a in all) if (a is AnimationClip c) { clips.Add(c); Debug.Log("[RA] clip="+c.name+" len="+c.length+" curves="+AnimationUtility.GetCurveBindings(c).Length); }
            var pf = AssetDatabase.LoadAssetAtPath<GameObject>(Out+"/Hero_Toon.prefab");
            var go = (GameObject)PrefabUtility.InstantiatePrefab(pf);
            var anim = go.GetComponent<Animator>();
            var hips = go.transform.Find("Root/Hips");
            Debug.Log("[RA] hips="+ (hips!=null) +" animator="+(anim!=null));
            // 逐个clip采样, 打印骨骼角度签名
            foreach (var c in clips) {
                float t = c.length*0.3f;
                c.SampleAnimation(go, t);
                string sig = "";
                foreach (var bp in new[]{"Root/Hips/UpperLeg_L","Root/Hips/UpperLeg_R","Root/Hips/Spine_01"}) {
                    var tr = go.transform.Find(bp);
                    sig += (tr==null?"NULL":Quaternion.Angle(Quaternion.identity,tr.localRotation).ToString("F1"))+",";
                }
                Debug.Log("[RA] sampled "+c.name+" t="+t.ToString("F2")+" bones="+sig);
            }
            // 建Controller: 每个真实clip一个状态
            string cp = Out+"/HeroReal.controller";
            var ctl = AnimatorController.CreateAnimatorControllerAtPath(cp);
            var sm = ctl.layers[0].stateMachine;
            for (int i=0;i<clips.Count;i++) {
                var st = sm.AddState(clips[i].name);
                st.motion = clips[i];
                if (i==0) sm.defaultState = st;
            }
            AssetDatabase.SaveAssets();
            if (anim!=null) anim.runtimeAnimatorController = ctl;
            Debug.Log("[RA] controller states="+clips.Count+" DONE");
            UnityEngine.Object.DestroyImmediate(go);
        } catch(Exception e){ Debug.LogError("[RA] EX "+e); }
        finally { EditorApplication.Exit(0); }
    }
}
#endif
