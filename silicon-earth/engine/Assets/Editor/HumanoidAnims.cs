#if UNITY_EDITOR
// Humanoid程序化动作: 用Unity官方humanoid muscle曲线(m_LeftUpperLeg等)驱动, 对Humanoid avatar生效。
using System;
using UnityEditor;
using UnityEngine;
using Debug = UnityEngine.Debug;
public static class HumanoidAnims
{
    const string Dir = "Assets/Art/CharacterPipeline/Animations";
    const string Pf = "Assets/Art/CharacterPipeline/Hero_Toon.prefab";
    // humanoid曲线: path="" property="m_LeftUpperLeg" 四元数x/y/z/w
    static string[][] BODY = new string[][] {
        new[]{"m_LeftUpperLeg","m_RightUpperLeg","m_LeftShoulder","m_RightShoulder","m_Head"},
    };
    static void Run()
    {
        try {
            Make("H_Idle",2.0f,(t,i)=>new Vector3(0,0,2f*Mathf.Sin(t*Mathf.PI*2)));
            Make("H_Walk",1.0f,(t,i)=>new Vector3(i<2?35f*Mathf.Sin(t*Mathf.PI*2+i*Mathf.PI):0,0,0));
            Make("H_Run",0.7f,(t,i)=>new Vector3(i<2?55f*Mathf.Sin(t*Mathf.PI*2+i*Mathf.PI):0,0,0));
            Make("H_Jump",1.2f,(t,i)=>new Vector3(i<2?-50f*Mathf.Sin(t*Mathf.PI):0,0,0));
            Make("H_Attack",0.8f,(t,i)=>new Vector3(i==2?-70f*Mathf.Sin(t*Mathf.PI):0,0,0));
            Make("H_Cast",1.4f,(t,i)=>new Vector3(i>=2?-45f:0,0,0));
            Make("H_Wave",1.2f,(t,i)=>new Vector3(0,0,i==2?60f*Mathf.Sin(t*Mathf.PI*2)+20f:0));
            Make("H_Crouch",1.0f,(t,i)=>new Vector3(i<2?40f:0,0,0));
            AssetDatabase.SaveAssets();
            // 验证: 采样H_Walk/H_Run/H_Attack, 打印骨骼角度
            var pf=AssetDatabase.LoadAssetAtPath<GameObject>(Pf);
            var go=(GameObject)PrefabUtility.InstantiatePrefab(pf);
            foreach(var a in new[]{"H_Idle","H_Walk","H_Run","H_Attack","H_Wave"}) {
                var c=AssetDatabase.LoadAssetAtPath<AnimationClip>(Dir+"/"+a+".anim");
                if(c==null)continue;
                c.SampleAnimation(go,c.length*0.3f);
                var l=go.transform.Find("Root/Hips/UpperLeg_L");
                var r=go.transform.Find("Root/Hips/Spine_01/Spine_02/Clavicle_L/Shoulder_L");
                Debug.Log("[HA] "+a+" L="+(l?Quaternion.Angle(Quaternion.identity,l.localRotation).ToString("F1"):"NULL")
                    +" shoulder="+(r?Quaternion.Angle(Quaternion.identity,r.localRotation).ToString("F1"):"NULL"));
            }
            UnityEngine.Object.DestroyImmediate(go);
            Debug.Log("[HA] DONE");
        } catch(Exception e){Debug.LogError("[HA] EX "+e);}
        finally{EditorApplication.Exit(0);}
    }
    static void Make(string name,float dur,Func<float,int,Vector3> euler)
    {
        var clip=new AnimationClip{name=name,frameRate=30,wrapMode=WrapMode.Loop};
        string[] props={"m_LeftUpperLeg","m_RightUpperLeg","m_LeftShoulder","m_RightShoulder","m_Head"};
        for(int i=0;i<props.Length;i++){
            var cx=new Keyframe[9];var cy=new Keyframe[9];var cz=new Keyframe[9];var cw=new Keyframe[9];
            for(int k=0;k<=8;k++){
                float t=k/8f;var q=Quaternion.Euler(euler(t,i));float tm=t*dur;
                cx[k]=new Keyframe(tm,q.x);cy[k]=new Keyframe(tm,q.y);cz[k]=new Keyframe(tm,q.z);cw[k]=new Keyframe(tm,q.w);
            }
            // humanoid曲线: 空path + m_Xxx属性, 四分量
            clip.SetCurve("",typeof(Animator),props[i]+".x",new AnimationCurve(cx));
            clip.SetCurve("",typeof(Animator),props[i]+".y",new AnimationCurve(cy));
            clip.SetCurve("",typeof(Animator),props[i]+".z",new AnimationCurve(cz));
            clip.SetCurve("",typeof(Animator),props[i]+".w",new AnimationCurve(cw));
        }
        AssetDatabase.CreateAsset(clip,Dir+"/"+name+".anim");
    }
}
#endif
