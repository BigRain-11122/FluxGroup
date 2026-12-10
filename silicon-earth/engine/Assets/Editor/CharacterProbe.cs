#if UNITY_EDITOR
// 角色资源探针: 枚举AD-011角色prefab/骨骼/动画clip, 输出到日志。
using System;
using System.IO;
using UnityEditor;
using UnityEngine;
using Debug = UnityEngine.Debug;

public static class CharacterProbe
{
    static void Run()
    {
        int exit = 1;
        try { exit = Do() ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[Probe] EXCEPTION " + e); }
        finally { EditorApplication.Exit(exit); }
    }

    static bool Do()
    {
        string root = "Assets/_External/Reference/_Reference/POLYGON/AD-011/PolygonFantasyHeroCharacters";
        Debug.Log("[Probe] === PREFABS ===");
        foreach (var f in Directory.GetFiles(root, "*.prefab", SearchOption.AllDirectories))
        {
            string p = f.Replace('\\', '/');
            var go = AssetDatabase.LoadAssetAtPath<GameObject>(p);
            if (go == null) continue;
            var anim = go.GetComponent<Animator>();
            var skinned = go.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            Debug.Log("[Probe] PREFAB " + Path.GetFileName(p) + " animator=" + (anim != null)
                + " skinned=" + skinned.Length + " avatar=" + (anim != null && anim.avatar != null ? anim.avatar.name : "none"));
        }
        Debug.Log("[Probe] === MODELS(anim clips) ===");
        foreach (var f in Directory.GetFiles(root, "*.fbx", SearchOption.AllDirectories))
        {
            string p = f.Replace('\\', '/');
            var clips = AssetDatabase.LoadAllAssetsAtPath(p);
            int nclip = 0; string firstClip = "";
            foreach (var a in clips) if (a is AnimationClip) { nclip++; if (firstClip == "") firstClip = a.name; }
            if (nclip > 0) Debug.Log("[Probe] MODEL " + Path.GetFileName(p) + " clips=" + nclip + " first=" + firstClip);
        }
        Debug.Log("[Probe] === BONES of ModularCharacters ===");
        foreach (var f in Directory.GetFiles(root, "ModularCharacters.fbx", SearchOption.AllDirectories))
        {
            var go = AssetDatabase.LoadAssetAtPath<GameObject>(f.Replace('\\', '/'));
            if (go == null) continue;
            foreach (var t in go.GetComponentsInChildren<Transform>(true))
            {
                Debug.Log("[Probe] BONE " + GetPath(t, go.transform));
            }
        }
        Debug.Log("[Probe] === CONTROLLER states ===");
        string ctl = root + "/Scenes/DemoFiles/Demo.controller";
        var c = AssetDatabase.LoadAssetAtPath<UnityEditor.Animations.AnimatorController>(ctl);
        if (c != null) foreach (var layer in c.layers) foreach (var st in layer.stateMachine.states)
            Debug.Log("[Probe] STATE " + st.state.name + " motion=" + (st.state.motion != null ? st.state.motion.name : "none"));
        Debug.Log("[Probe] DONE");
        return true;
    }

    static string GetPath(Transform t, Transform root)
    {
        string p = t.name;
        while (t.parent != null && t.parent != root) { t = t.parent; p = t.name + "/" + p; }
        return p;
    }
}
#endif
