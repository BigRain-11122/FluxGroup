#if UNITY_EDITOR
// 角色PBR产线: 库内角色(AD-011 ModularCharacters) -> 卡通材质 -> 程序化动作 -> Animator -> 场景。
// 硬约束: 不动_Reference原件, 产物写Assets/Art/CharacterPipeline/。动作曲线本地生成(非云端)。
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using UnityEngine.Rendering;
using Debug = UnityEngine.Debug;

public static class CharacterPipeline
{
    const string SrcPrefab = "Assets/_External/Reference/_Reference/POLYGON/AD-011/PolygonFantasyHeroCharacters/Prefabs/ModularCharacters.prefab";
    const string OutRoot = "Assets/Art/CharacterPipeline";
    const string AnimDir = OutRoot + "/Animations";
    const string MatDir = OutRoot + "/Materials";
    const string ControllerPath = OutRoot + "/Hero.controller";
    const string ScenePath = "Assets/Scenes/CharacterPipelineShowcase.unity";
    const string ShotDir = @"D:\FluxGroup\subsidiaries\media\StylizedTerrain\CharacterPipeline";

    static int Run()
    {
        int exit = 1;
        try { exit = Do() ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[CharPipe] EXCEPTION " + e); }
        finally { EditorApplication.Exit(exit); }
        return exit;
    }

    static bool Do()
    {
        Directory.CreateDirectory(OutRoot);
        Directory.CreateDirectory(AnimDir);
        Directory.CreateDirectory(MatDir);
        Directory.CreateDirectory(ShotDir);

        var src = AssetDatabase.LoadAssetAtPath<GameObject>(SrcPrefab);
        if (src == null) { Debug.LogError("[CharPipe] src prefab missing"); return false; }
        // Synty角色用mask贴图+颜色参数合成(自带Built-in shader在URP全白),
        // 换成本项目URP卡通复刻shader, 逐属性拷贝保留mask与全部颜色
        var toonChar = Shader.Find("CharacterPipeline/SyntyToon");
        if (toonChar == null) { Debug.LogError("[CharPipe] SyntyToon shader missing"); return false; }
        string[] copyTex = { "_Texture","_Mask_01","_Mask_02","_Mask_03","_Mask_04","_Mask_05" };
        string[] copyCol = { "_Color_Primary","_Color_Secondary","_Color_Leather_Primary","_Color_Leather_Secondary",
            "_Color_Metal_Primary","_Color_Metal_Secondary","_Color_Metal_Dark","_Color_Hair","_Color_Skin",
            "_Color_Stubble","_Color_Scar","_Color_Eyes","_Color_BodyArt" };

        int matN = 0;
        var srcRenderers = src.GetComponentsInChildren<SkinnedMeshRenderer>(true);
        var matMap = new Dictionary<Material, Material>();
        foreach (var r in srcRenderers)
        {
            foreach (var m in r.sharedMaterials)
            {
                if (m == null || matMap.ContainsKey(m)) continue;
                var nm = new Material(toonChar) { name = m.name + "_Toon" };
                foreach (var p in copyTex) if (m.HasProperty(p) && m.GetTexture(p) != null) nm.SetTexture(p, m.GetTexture(p));
                foreach (var p in copyCol) if (m.HasProperty(p)) nm.SetColor(p, m.GetColor(p));
                if (m.HasProperty("_BodyArt_Amount")) nm.SetFloat("_BodyArt_Amount", m.GetFloat("_BodyArt_Amount"));
                if (m.HasProperty("_Emission")) nm.SetFloat("_Emission", m.GetFloat("_Emission"));
                nm.SetFloat("_Bands", 3f);
                nm.SetColor("_ShadowTint", new Color(0.45f, 0.50f, 0.60f, 1f));
                string mp = MatDir + "/" + nm.name + ".mat";
                AssetDatabase.CreateAsset(nm, mp);
                matMap[m] = nm; matN++;
            }
        }
        Debug.Log("[CharPipe] toon materials=" + matN);

        // 2) 复制 prefab 实例到现役, 换材质
        var inst = (GameObject)PrefabUtility.InstantiatePrefab(src);
        inst.name = "Hero_Toon";
        foreach (var r in inst.GetComponentsInChildren<SkinnedMeshRenderer>(true))
        {
            var ms = r.sharedMaterials;
            for (int i = 0; i < ms.Length; i++) if (ms[i] != null && matMap.TryGetValue(ms[i], out var nm)) ms[i] = nm;
            r.sharedMaterials = ms;
        }
        var heroPrefab = PrefabUtility.SaveAsPrefabAsset(inst, OutRoot + "/Hero_Toon.prefab");
        UnityEngine.Object.DestroyImmediate(inst);

        // 3) 程序化生成动作 AnimationClip (Humanoid 标准骨骼路径)
        string[] bones = { "Root/Hips/UpperLeg_L", "Root/Hips/UpperLeg_R", "Root/Hips/Spine_01/Spine_02/Clavicle_L/Shoulder_L", "Root/Hips/Spine_01/Spine_02/Clavicle_R/Shoulder_R", "Root/Hips/Spine_01/Spine_02/Spine_03/Neck/Head" };
        MakeClip("Idle", 2f, (t, i) => Quaternion.Euler(0, 0, Mathf.Sin(t * Mathf.PI * 2) * 2f));
        MakeClip("Walk", 1f, (t, i) => (i < 2) ? Quaternion.Euler(Mathf.Sin(t * Mathf.PI * 2 + i * Mathf.PI) * 35f, 0, 0) : Quaternion.Euler(Mathf.Sin(t * Mathf.PI * 2 + (i - 2) * Mathf.PI) * 20f, 0, 0));
        MakeClip("Run", 0.7f, (t, i) => (i < 2) ? Quaternion.Euler(Mathf.Sin(t * Mathf.PI * 2 + i * Mathf.PI) * 55f, 0, 0) : Quaternion.Euler(Mathf.Sin(t * Mathf.PI * 2 + (i - 2) * Mathf.PI) * 38f, 0, 0));
        MakeClip("Jump", 1.2f, (t, i) => (i < 2) ? Quaternion.Euler(Mathf.Sin(t * Mathf.PI) * -50f, 0, 0) : Quaternion.Euler(0, 0, 0));
        MakeClip("Attack", 0.8f, (t, i) => (i == 3) ? Quaternion.Euler(0, 0, Mathf.Sin(t * Mathf.PI) * -70f) : Quaternion.Euler(Mathf.Sin(t * Mathf.PI * 2) * 8f, 0, 0));
        MakeClip("Cast", 1.4f, (t, i) => (i >= 2 && i <= 3) ? Quaternion.Euler(Mathf.Sin(t * Mathf.PI * 2) * -45f, 0, 0) : Quaternion.Euler(0, 0, 0));
        MakeClip("Wave", 1.2f, (t, i) => (i == 3) ? Quaternion.Euler(0, 0, Mathf.Sin(t * Mathf.PI * 2) * 60f + 20f) : Quaternion.Euler(0, 0, 0));
        MakeClip("Crouch", 1f, (t, i) => (i < 2) ? Quaternion.Euler(Mathf.Sin(t * Mathf.PI) * 40f, 0, 0) : Quaternion.Euler(0, 0, 0));
        AssetDatabase.SaveAssets();

        // 4) AnimatorController: 8状态 + 8触发参数
        var ctl = AnimatorController.CreateAnimatorControllerAtPath(ControllerPath);
        var sm = ctl.layers[0].stateMachine;
        string[] acts = { "Idle", "Walk", "Run", "Jump", "Attack", "Cast", "Wave", "Crouch" };
        var states = new Dictionary<string, AnimatorState>();
        foreach (var a in acts)
        {
            var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(AnimDir + "/" + a + ".anim");
            var st = sm.AddState(a);
            st.motion = clip;
            states[a] = st;
            if (a == "Idle") sm.defaultState = st;
        }
        foreach (var a in acts)
        {
            ctl.AddParameter(a, AnimatorControllerParameterType.Trigger);
            var tr = sm.AddAnyStateTransition(states[a]);
            tr.hasExitTime = false; tr.duration = 0.1f;
            tr.AddCondition(AnimatorConditionMode.If, 0, a);
        }
        AssetDatabase.SaveAssets();
        Debug.Log("[CharPipe] controller states=" + acts.Length);

        // 5) 场景 + 连续动作截帧
        buildScene(heroPrefab, acts);
        Debug.Log("[CharPipe] DONE");
        return true;
    }

    static void MakeClip(string name, float dur, Func<float, int, Quaternion> curve)
    {
        var clip = new AnimationClip { name = name, frameRate = 30f, wrapMode = WrapMode.Loop };
        string[] bones = { "Root/Hips/UpperLeg_L", "Root/Hips/UpperLeg_R", "Root/Hips/Spine_01/Spine_02/Clavicle_L/Shoulder_L", "Root/Hips/Spine_01/Spine_02/Clavicle_R/Shoulder_R", "Root/Hips/Spine_01/Spine_02/Spine_03/Neck/Head" };
        for (int i = 0; i < bones.Length; i++)
        {
            // quaternion本地旋转需4条曲线(x/y/z/w), SetCurve第4参数是AnimationCurve
            var cx = new Keyframe[13]; var cy = new Keyframe[13]; var cz = new Keyframe[13]; var cw = new Keyframe[13];
            for (int k = 0; k <= 12; k++)
            {
                float t = k / 12f; var q = curve(t, i);
                cx[k] = new Keyframe(t * dur, q.x); cy[k] = new Keyframe(t * dur, q.y);
                cz[k] = new Keyframe(t * dur, q.z); cw[k] = new Keyframe(t * dur, q.w);
            }
            clip.SetCurve(bones[i], typeof(Transform), "localRotation.x", new AnimationCurve(cx));
            clip.SetCurve(bones[i], typeof(Transform), "localRotation.y", new AnimationCurve(cy));
            clip.SetCurve(bones[i], typeof(Transform), "localRotation.z", new AnimationCurve(cz));
            clip.SetCurve(bones[i], typeof(Transform), "localRotation.w", new AnimationCurve(cw));
        }
        AssetDatabase.CreateAsset(clip, AnimDir + "/" + name + ".anim");
    }

    static void buildScene(GameObject heroPrefab, string[] acts)
    {
        var scene = UnityEditor.SceneManagement.EditorSceneManager.NewScene(UnityEditor.SceneManagement.NewSceneSetup.EmptyScene, UnityEditor.SceneManagement.NewSceneMode.Single);
        RenderSettings.ambientMode = AmbientMode.Flat;
        RenderSettings.ambientLight = new Color(0.72f, 0.76f, 0.82f);
        int w = 960, h = 720;
        var cam = new GameObject("cam").AddComponent<Camera>();
        cam.transform.position = new Vector3(2.5f, 1.6f, 4.5f);
        cam.transform.LookAt(new Vector3(0, 0.9f, 0));
        cam.fieldOfView = 42f;
        cam.backgroundColor = new Color(0.14f, 0.15f, 0.18f);
        cam.clearFlags = CameraClearFlags.SolidColor;
        var key = new GameObject("key").AddComponent<Light>();
        key.type = LightType.Directional; key.intensity = 1.5f;
        key.color = new Color(1f, 0.94f, 0.86f);
        key.transform.rotation = Quaternion.Euler(50f, 140f, 0f);
        var fill = new GameObject("fill").AddComponent<Light>();
        fill.type = LightType.Directional; fill.intensity = 0.4f;
        fill.transform.rotation = Quaternion.Euler(20f, -40f, 0f);

        var hero = (GameObject)PrefabUtility.InstantiatePrefab(heroPrefab);
        hero.transform.position = Vector3.zero;
        var anim = hero.GetComponent<Animator>();
        var ctl = AssetDatabase.LoadAssetAtPath<AnimatorController>(ControllerPath);
        if (anim != null && ctl != null) anim.runtimeAnimatorController = ctl;

        var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32) { antiAliasing = 2 };
        cam.targetTexture = rt;
        Shader.WarmupAllShaders();
        // 每个动作截一帧: batchmode下Animator.Play不推进时间, 改用clip.SampleAnimation直接采样骨骼
        if (anim != null) anim.enabled = false;  // 禁Animator防覆盖采样
        var skinners = hero.GetComponentsInChildren<SkinnedMeshRenderer>(true);
        for (int i = 0; i < acts.Length; i++)
        {
            var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(AnimDir + "/" + acts[i] + ".anim");
            if (clip != null)
            {
                float sampleT = clip.length * (0.25f + 0.1f * (i % 3));  // 每动作不同采样点, 姿态不同
                clip.SampleAnimation(hero, sampleT);
                // batchmode下SampleAnimation改骨骼但不自动重算蒙皮矩阵, 反射调用内部Refresh强制更新
                foreach (var smr in skinners)
                {
                    var mi = typeof(SkinnedMeshRenderer).GetMethod("Refresh",
                        System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic);
                    if (mi == null) mi = typeof(SkinnedMeshRenderer).GetMethod("UpdateSkinningMatrices",
                        System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic);
                    if (mi != null) mi.Invoke(smr, null);
                    smr.enabled = false; smr.enabled = true;  // 兜底: 触发重建
                }
            }
            cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, w, h), 0, 0); tex.Apply();
            File.WriteAllBytes(ShotDir + "/action_" + acts[i] + ".png", tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(tex);
        }
        if (anim != null) anim.enabled = true;
        RenderTexture.active = null; cam.targetTexture = null;
        UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene, ScenePath);
        UnityEngine.Object.DestroyImmediate(rt);
        Debug.Log("[CharPipe] shots=" + acts.Length + " dir=" + ShotDir);
    }
}
#endif
