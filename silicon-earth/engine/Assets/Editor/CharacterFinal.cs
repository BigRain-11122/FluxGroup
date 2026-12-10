#if UNITY_EDITOR
// 最终整合: V2 Humanoid动作 -> Controller -> 全8动作骨骼验证 -> 场景截图。
using System;
using System.IO;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using UnityEngine.Rendering;
using Debug = UnityEngine.Debug;
public static class CharacterFinal
{
    const string Dir="Assets/Art/CharacterPipeline/Animations";
    const string Pf="Assets/Art/CharacterPipeline/Hero_Toon.prefab";
    const string CtlPath="Assets/Art/CharacterPipeline/HeroFinal.controller";
    const string ScenePath="Assets/Scenes/CharacterFinalShowcase.unity";
    const string Shot=@"D:\FluxGroup\subsidiaries\media\StylizedTerrain\CharacterPipeline";
    static readonly string[] ACTS={"V2_Idle","V2_Walk","V2_Run","V2_Jump","V2_Attack","V2_Cast","V2_Wave","V2_Crouch"};
    // 正确骨骼路径(从CharacterProbe的BONE输出)
    static readonly string[] BONES={
        "Root/Hips/UpperLeg_L","Root/Hips/UpperLeg_R",
        "Root/Hips/Spine_01/Spine_02/Spine_03/Clavicle_L/Shoulder_L",
        "Root/Hips/Spine_01/Spine_02/Spine_03/Clavicle_R/Shoulder_R"
    };
    static void Run()
    {
        try{
            // 1) Controller: 删旧重建(幂等, 避免AnyStateTransitions去重API版本问题)
            var old=AssetDatabase.LoadAssetAtPath<AnimatorController>(CtlPath);
            if(old!=null) AssetDatabase.DeleteAsset(CtlPath);
            var ctl=AnimatorController.CreateAnimatorControllerAtPath(CtlPath);
            var sm=ctl.layers[0].stateMachine;
            foreach(var a in ACTS){
                var st=sm.AddState(a);
                st.motion=AssetDatabase.LoadAssetAtPath<AnimationClip>(Dir+"/"+a+".anim");
            }
            foreach(var a in ACTS){
                ctl.AddParameter(a,AnimatorControllerParameterType.Trigger);
                var tr=sm.AddAnyStateTransition(FindState(sm,a));
                tr.hasExitTime=false;tr.duration=0.1f;tr.AddCondition(AnimatorConditionMode.If,0,a);
            }
            AssetDatabase.SaveAssets();
            Debug.Log("[FIN] controller states="+sm.states.Length);

            // 2) 骨骼验证: 采样8动作, 打印4骨骼角度签名
            var pf=AssetDatabase.LoadAssetAtPath<GameObject>(Pf);
            var go=(GameObject)PrefabUtility.InstantiatePrefab(pf);
            foreach(var a in ACTS){
                var c=AssetDatabase.LoadAssetAtPath<AnimationClip>(Dir+"/"+a+".anim");
                if(c==null)continue;
                c.SampleAnimation(go,c.length*0.3f);
                string sig="";
                foreach(var bp in BONES){
                    var t=go.transform.Find(bp);
                    sig+=(t==null?"NULL":Quaternion.Angle(Quaternion.identity,t.localRotation).ToString("F1"))+",";
                }
                Debug.Log("[FIN] "+a+" sig="+sig);
            }
            UnityEngine.Object.DestroyImmediate(go);

            // 3) 场景截图: 用Animator运行时播放
            BuildScene();
            Debug.Log("[FIN] DONE");
        }catch(Exception e){Debug.LogError("[FIN] EX "+e);}
        finally{EditorApplication.Exit(0);}
    }
    static AnimatorState FindState(AnimatorStateMachine sm,string name){
        foreach(var s in sm.states) if(s.state.name==name)return s.state;
        return null;
    }
    static void BuildScene()
    {
        var scene=UnityEditor.SceneManagement.EditorSceneManager.NewScene(
            UnityEditor.SceneManagement.NewSceneSetup.EmptyScene,
            UnityEditor.SceneManagement.NewSceneMode.Single);
        RenderSettings.ambientMode=AmbientMode.Flat;
        RenderSettings.ambientLight=new Color(0.72f,0.76f,0.82f);
        // 地面: 深灰平面给角色落地参照
        var ground=GameObject.CreatePrimitive(PrimitiveType.Plane);
        ground.name="ground";
        ground.transform.localScale=new Vector3(2f,1f,2f);
        ground.transform.position=new Vector3(0,-0.02f,0);
        var gm=new Material(Shader.Find("Universal Render Pipeline/Lit")){name="GroundMat"};
        gm.SetColor("_BaseColor",new Color(0.22f,0.24f,0.28f,1f));
        gm.SetFloat("_Smoothness",0.25f);
        ground.GetComponent<Renderer>().sharedMaterial=gm;
        var cam=new GameObject("cam").AddComponent<Camera>();
        cam.transform.position=new Vector3(1.6f,1.25f,2.8f);
        cam.transform.LookAt(new Vector3(0,0.85f,0));
        cam.fieldOfView=38f;
        cam.backgroundColor=new Color(0.10f,0.11f,0.14f);
        cam.clearFlags=CameraClearFlags.SolidColor;
        // 三点布光: 主光+补光+轮廓光
        var key=new GameObject("key").AddComponent<Light>();
        key.type=LightType.Directional;key.intensity=1.6f;
        key.color=new Color(1f,0.95f,0.88f);
        key.transform.rotation=Quaternion.Euler(50f,140f,0f);
        var fill=new GameObject("fill").AddComponent<Light>();
        fill.type=LightType.Directional;fill.intensity=0.55f;
        fill.color=new Color(0.75f,0.84f,1f);
        fill.transform.rotation=Quaternion.Euler(25f,-50f,0f);
        var rim=new GameObject("rim").AddComponent<Light>();
        rim.type=LightType.Directional;rim.intensity=0.7f;
        rim.color=new Color(0.9f,0.95f,1f);
        rim.transform.rotation=Quaternion.Euler(10f,200f,0f);
        var hero=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Pf));
        var anim=hero.GetComponent<Animator>();
        var ctl=AssetDatabase.LoadAssetAtPath<AnimatorController>(CtlPath);
        if(anim!=null)anim.runtimeAnimatorController=ctl;
        int w=640,h=480;
        var rt=new RenderTexture(w,h,24,RenderTextureFormat.ARGB32);
        cam.targetTexture=rt;
        Shader.WarmupAllShaders();
        for(int i=0;i<ACTS.Length;i++){
            if(anim!=null){anim.Play(ACTS[i],0,0.3f);anim.Update(0.3f);}
            cam.Render();
            RenderTexture.active=rt;
            var tex=new Texture2D(w,h,TextureFormat.RGB24,false);
            tex.ReadPixels(new Rect(0,0,w,h),0,0);tex.Apply();
            File.WriteAllBytes(Shot+"/final_"+ACTS[i]+".png",tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(tex);
        }
        RenderTexture.active=null;cam.targetTexture=null;
        UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene,ScenePath);
        UnityEngine.Object.DestroyImmediate(rt);
        Debug.Log("[FIN] shots="+ACTS.Length);
    }
}
#endif
