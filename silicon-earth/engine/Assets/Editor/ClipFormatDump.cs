#if UNITY_EDITOR
// 诊断: dump库内真实Take 001 clip的曲线绑定格式(path/property/type), 对比程序化clip差异。
using System;
using UnityEditor;
using UnityEngine;
using Debug = UnityEngine.Debug;
public static class ClipFormatDump
{
    static void Run()
    {
        try {
            string fbx = "Assets/_External/Reference/_Reference/POLYGON/AD-011/PolygonFantasyHeroCharacters/Scenes/DemoFiles/CharacterPose.fbx";
            var all = AssetDatabase.LoadAllAssetsAtPath(fbx);
            foreach (var a in all) {
                var c = a as AnimationClip;
                if (c == null || c.name == "__preview__Take 001") continue;
                var binds = AnimationUtility.GetCurveBindings(c);
                Debug.Log("[CF] clip="+c.name+" curves="+binds.Length+" isHuman="+c.isHumanMotion);
                for (int i=0;i<Mathf.Min(binds.Length,14);i++) {
                    var b=binds[i];
                    Debug.Log("[CF]   path='"+b.path+"' prop='"+b.propertyName+"' type="+b.type);
                }
                // 属性名统计
                var props = new System.Collections.Generic.Dictionary<string,int>();
                foreach (var b in binds) { if(!props.ContainsKey(b.propertyName)) props[b.propertyName]=0; props[b.propertyName]++; }
                string sum=""; foreach(var kv in props) sum+=kv.Key+"="+kv.Value+";";
                Debug.Log("[CF] propSummary="+sum);
                break;
            }
            // 对比程序化clip
            var pc = AssetDatabase.LoadAssetAtPath<AnimationClip>("Assets/Art/CharacterPipeline/Animations/Walk.anim");
            if (pc!=null) {
                var pb=AnimationUtility.GetCurveBindings(pc);
                Debug.Log("[CF] PROG Walk curves="+pb.Length+" isHuman="+pc.isHumanMotion);
                for (int i=0;i<Mathf.Min(pb.Length,4);i++) Debug.Log("[CF]   P path='"+pb[i].path+"' prop='"+pb[i].propertyName+"' type="+pb[i].type);
            }
            Debug.Log("[CF] DONE");
        } catch(Exception e){Debug.LogError("[CF] EX "+e);}
        finally{EditorApplication.Exit(0);}
    }
}
#endif
