#if UNITY_EDITOR
// Humanoid程序化动作V2: 照抄库内真实Take 001的muscle属性名(带空格显示名), 生成生效的8动作。
// 根因修复: 之前用m_LeftUpperLeg(Unity内部名)不生效, 正确是"Left Upper Leg Front-Back"(显示名)。
using System;
using UnityEditor;
using UnityEngine;
using Debug = UnityEngine.Debug;
public static class HumanoidAnimsV2
{
    const string Dir = "Assets/Art/CharacterPipeline/Animations";
    const string Pf = "Assets/Art/CharacterPipeline/Hero_Toon.prefab";

    // 核心muscle通道(从真实clip的propSummary抄来), 值域约[-1,1]
    static readonly string[] MUSCLES = {
        "Spine Front-Back","Spine Left-Right","Spine Twist Left-Right",
        "Chest Front-Back","Chest Twist Left-Right",
        "Left Upper Leg Front-Back","Left Upper Leg In-Out","Left Lower Leg Stretch",
        "Right Upper Leg Front-Back","Right Upper Leg In-Out","Right Lower Leg Stretch",
        "Left Arm Down-Up","Left Arm Front-Back","Left Forearm Stretch",
        "Right Arm Down-Up","Right Arm Front-Back","Right Forearm Stretch",
        "Head Nod Down-Up","Head Turn Left-Right"
    };

    static void Run()
    {
        try {
            // 每个动作: 返回某muscle在归一化时间t的目标值(度->muscle单位, 约/60)
            // Idle: 手臂自然下垂(约30度)+轻微呼吸, 不用T-pose
            Make("V2_Idle",    2.0f, (m,t)=>{
                float breath=0.02f*Mathf.Sin(t*Mathf.PI*2);
                if(m=="Left Arm Down-Up") return 0.45f+breath;   // 手臂下垂
                if(m=="Right Arm Down-Up") return 0.45f+breath;
                if(m=="Spine Front-Back") return -0.05f+breath;  // 轻微含胸
                return breath;
            });
            Make("V2_Walk",    1.0f, (m,t)=>WalkMuscle(m,t,0.55f));
            Make("V2_Run",     0.7f, (m,t)=>WalkMuscle(m,t,0.85f));
            Make("V2_Jump",    1.2f, (m,t)=>JumpMuscle(m,t));
            Make("V2_Attack",  0.8f, (m,t)=>AttackMuscle(m,t));
            Make("V2_Cast",    1.4f, (m,t)=>CastMuscle(m,t));
            Make("V2_Wave",    1.2f, (m,t)=>WaveMuscle(m,t));
            Make("V2_Crouch",  1.0f, (m,t)=>CrouchMuscle(m,t));
            AssetDatabase.SaveAssets();

            // 验证: 采样各clip读骨骼角度
            var pf=AssetDatabase.LoadAssetAtPath<GameObject>(Pf);
            var go=(GameObject)PrefabUtility.InstantiatePrefab(pf);
            foreach(var a in new[]{"V2_Idle","V2_Walk","V2_Run","V2_Jump","V2_Attack","V2_Cast","V2_Wave","V2_Crouch"}) {
                var c=AssetDatabase.LoadAssetAtPath<AnimationClip>(Dir+"/"+a+".anim");
                if(c==null)continue;
                c.SampleAnimation(go,c.length*0.3f);
                var l=go.transform.Find("Root/Hips/UpperLeg_L");
                var sh=go.transform.Find("Root/Hips/Spine_01/Spine_02/Clavicle_L/Shoulder_L");
                Debug.Log("[V2] "+a+" human="+c.isHumanMotion+" curves="+AnimationUtility.GetCurveBindings(c).Length
                    +" L="+(l?Quaternion.Angle(Quaternion.identity,l.localRotation).ToString("F1"):"NULL")
                    +" sh="+(sh?Quaternion.Angle(Quaternion.identity,sh.localRotation).ToString("F1"):"NULL"));
            }
            UnityEngine.Object.DestroyImmediate(go);
            Debug.Log("[V2] DONE");
        } catch(Exception e){Debug.LogError("[V2] EX "+e);}
        finally{EditorApplication.Exit(0);}
    }

    static float WalkMuscle(string m,float t,float amp)
    {
        float s=Mathf.Sin(t*Mathf.PI*2);
        if(m=="Left Upper Leg Front-Back") return amp*s;
        if(m=="Right Upper Leg Front-Back") return -amp*s;
        if(m=="Left Lower Leg Stretch") return Mathf.Max(0,-s)*amp*0.6f;
        if(m=="Right Lower Leg Stretch") return Mathf.Max(0,s)*amp*0.6f;
        if(m=="Left Arm Front-Back") return -amp*0.5f*s;
        if(m=="Right Arm Front-Back") return amp*0.5f*s;
        if(m=="Spine Twist Left-Right") return 0.08f*s;
        return 0;
    }
    static float JumpMuscle(string m,float t)
    {
        float p=Mathf.Sin(t*Mathf.PI);
        if(m=="Left Upper Leg Front-Back"||m=="Right Upper Leg Front-Back") return -0.7f*p;
        if(m=="Left Lower Leg Stretch"||m=="Right Lower Leg Stretch") return 0.8f*p;
        if(m=="Left Arm Down-Up"||m=="Right Arm Down-Up") return -0.5f*p;
        if(m=="Spine Front-Back") return 0.2f*p;
        return 0;
    }
    static float AttackMuscle(string m,float t)
    {
        float p=Mathf.Sin(t*Mathf.PI);
        if(m=="Right Arm Front-Back") return -1.0f*p;
        if(m=="Right Arm Down-Up") return 0.4f*p;
        if(m=="Spine Twist Left-Right") return 0.4f*p;
        if(m=="Right Forearm Stretch") return 0.3f*p;
        return 0;
    }
    static float CastMuscle(string m,float t)
    {
        float p=Mathf.Sin(t*Mathf.PI);
        if(m=="Left Arm Down-Up"||m=="Right Arm Down-Up") return -0.8f*p;
        if(m=="Left Forearm Stretch"||m=="Right Forearm Stretch") return 0.5f*p;
        if(m=="Head Nod Down-Up") return -0.2f*p;
        return 0;
    }
    static float WaveMuscle(string m,float t)
    {
        float s=Mathf.Sin(t*Mathf.PI*3);
        if(m=="Right Arm Down-Up") return -0.7f;
        if(m=="Right Forearm Stretch") return 0.5f+0.4f*s;
        if(m=="Head Turn Left-Right") return 0.15f*s;
        return 0;
    }
    static float CrouchMuscle(string m,float t)
    {
        float p=Mathf.Sin(t*Mathf.PI);
        if(m=="Left Upper Leg Front-Back"||m=="Right Upper Leg Front-Back") return 0.7f*p;
        if(m=="Left Lower Leg Stretch"||m=="Right Lower Leg Stretch") return 0.9f*p;
        if(m=="Spine Front-Back") return 0.3f*p;
        return 0;
    }

    static void Make(string name,float dur,Func<string,float,float> fn)
    {
        var clip=new AnimationClip{name=name,frameRate=30,wrapMode=WrapMode.Loop,legacy=false};
        int steps=12;
        foreach(var m in MUSCLES){
            var keys=new Keyframe[steps+1];
            for(int k=0;k<=steps;k++){
                float t=k/(float)steps;
                keys[k]=new Keyframe(t*dur,fn(m,t));
            }
            // Humanoid muscle: path="", type=Animator, propertyName=显示名, 单float曲线
            clip.SetCurve("",typeof(Animator),m,new AnimationCurve(keys));
        }
        AssetDatabase.CreateAsset(clip,Dir+"/"+name+".anim");
    }
}
#endif
