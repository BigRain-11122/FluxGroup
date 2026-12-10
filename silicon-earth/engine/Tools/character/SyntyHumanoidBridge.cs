#if UNITY_EDITOR
// SyntyHumanoidBridge —— 把 Synty(POLYGON) 统一骨架建为 Unity Humanoid Avatar，
// 从而让 Mixamo / Kaykit(CC0) / AI 生成的任意人形 clip 通过 retarget 驱动全库角色。
//
// 为什么必须做这一步：
//   现有 48 个 POLYGON 包的人形角色是 Generic rig，骨架命名是 Synty 私有词
//   (Shoulder_L=上臂, Elbow_L=前臂, Ankle_L=脚, Ball_L=脚掌)，Unity 不认识它，
//   所以既不能吃外部动画、也不能跨体型复用同一 clip。
//   建成 Humanoid 后：一套 clip × 一套逻辑 × 全部角色。
//
// 用法（本文件不参与编译，需复制进 Assets/Editor/）：
//   菜单  subsidiaries/cph4/tools/Character/Build Synty Humanoid Avatar
//   或    tuanjie.exe -batchmode -projectPath <engine> -executeMethod SyntyHumanoidBridge.Run -quit
//
// 产物：Assets/Art/CharacterPipeline/SyntyHumanoid.avatar
// 判据：avatar.isHuman == true 且 avatar.isValid == true（两者任一为假即视为失败退出）

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

public static class SyntyHumanoidBridge
{
    // 样本优先用单角色 prefab：AD-042 的 prefab 内嵌 19 具角色 + 19 套同名骨架，
    // 按名字索引会串到别的角色上，所以只有在单角色 prefab 缺失时才回退到它。
    static readonly string[] SampleCandidates =
    {
        "Assets/Art/CharacterPipeline/Hero_Toon.prefab",
        "Assets/_External/Reference/_Reference/POLYGON/AD-042/PolygonCityCharacters/Prefabs/Character_Biker_01.prefab",
    };
    const string OutAvatar    = "Assets/Art/CharacterPipeline/SyntyHumanoid.avatar";

    // Synty 骨名 -> Unity HumanBodyBones。逐条都有实据：
    // AD-042 单 prefab 内实测到 Root/Hips/Spine_01..03/Neck/Head/Eyes/
    // Clavicle_[LR]/Shoulder_[LR]/Elbow_[LR]/Hand_[LR]/UpperLeg_[LR]/LowerLeg_[LR]/
    // Ankle_[LR]/Ball_[LR]/Toes_[LR] + 手指(Thumb_/IndexFinger_/Finger_)；
    // 层级顺序取自 CharacterPipeline.cs 既有实跑路径 "Root/Hips/Spine_01/Spine_02/Spine_03/Neck/Head"。
    static readonly (HumanBodyBones bone, string synty)[] MAP =
    {
        (HumanBodyBones.Hips,        "Hips"),
        (HumanBodyBones.Spine,       "Spine_01"),
        (HumanBodyBones.Chest,       "Spine_02"),
        (HumanBodyBones.UpperChest,  "Spine_03"),
        (HumanBodyBones.Neck,        "Neck"),
        (HumanBodyBones.Head,        "Head"),

        (HumanBodyBones.LeftShoulder, "Clavicle_L"),
        (HumanBodyBones.LeftUpperArm, "Shoulder_L"),
        (HumanBodyBones.LeftLowerArm, "Elbow_L"),
        (HumanBodyBones.LeftHand,     "Hand_L"),
        (HumanBodyBones.RightShoulder,"Clavicle_R"),
        (HumanBodyBones.RightUpperArm,"Shoulder_R"),
        (HumanBodyBones.RightLowerArm,"Elbow_R"),
        (HumanBodyBones.RightHand,    "Hand_R"),

        (HumanBodyBones.LeftUpperLeg, "UpperLeg_L"),
        (HumanBodyBones.LeftLowerLeg, "LowerLeg_L"),
        (HumanBodyBones.LeftFoot,     "Ankle_L"),
        (HumanBodyBones.LeftToes,     "Ball_L"),
        (HumanBodyBones.RightUpperLeg,"UpperLeg_R"),
        (HumanBodyBones.RightLowerLeg,"LowerLeg_R"),
        (HumanBodyBones.RightFoot,    "Ankle_R"),
        (HumanBodyBones.RightToes,    "Ball_R"),
    };

    public static void Run()
    {
        int exit = 1;
        try { exit = Build() ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[SyntyHB] EXCEPTION " + e); }
        finally { EditorApplication.Exit(exit); }
    }

    [MenuItem("subsidiaries/cph4/tools/Character/Build Synty Humanoid Avatar")]
    static bool Build()
    {
        GameObject prefab = null;
        string usedPath = null;
        foreach (var c in SampleCandidates)
        {
            prefab = AssetDatabase.LoadAssetAtPath<GameObject>(c);
            if (prefab != null) { usedPath = c; break; }
        }
        if (prefab == null) { Debug.LogError("[SyntyHB] no sample prefab found"); return false; }
        Debug.Log("[SyntyHB] sample = " + usedPath);

        var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
        go.name = "SyntyHumanoidRig";
        try
        {
            var all = go.GetComponentsInChildren<Transform>(true);

            // 骨骼解析限定在 Hips 子树内：避免同一 prefab 里多具角色骨架重名串号
            var hips = all.FirstOrDefault(t => t.name == "Hips");
            if (hips == null) { Debug.LogError("[SyntyHB] Hips not found"); return false; }
            var byName = new Dictionary<string, Transform>();
            foreach (var t in hips.GetComponentsInChildren<Transform>(true))
                if (!byName.ContainsKey(t.name)) byName[t.name] = t;

            var human = new List<HumanBone>();
            var missing = new List<string>();
            foreach (var (bone, synty) in MAP)
            {
                if (!byName.TryGetValue(synty, out var tr)) { missing.Add(synty + "(" + bone + ")"); continue; }
                // HumanBone.boneName = 相对 avatar root 的 transform 路径（不是枚举名）
                // HumanBone.humanName = HumanTrait.BoneName[枚举索引]
                human.Add(new HumanBone
                {
                    boneName = AnimationUtility.CalculateTransformPath(tr, go.transform),
                    humanName = HumanTrait.BoneName[(int)bone],
                    limit = new HumanLimit { useDefaultValues = true }
                });
            }
            if (missing.Count > 0)
            {
                Debug.LogError("[SyntyHB] missing bones: " + string.Join(", ", missing));
                return false;
            }

            // skeleton 必须覆盖整棵层级，否则 avatar 无效。
            // 从 Hips 向上到 avatar root 的链路 + Hips 子树，覆盖该角色的全部骨。
            var chain = new List<Transform>();
            for (var t = hips; t != null && t != go.transform.parent; t = t.parent) chain.Add(t);
            chain.Reverse();
            var skeletonTransforms = chain.Concat(hips.GetComponentsInChildren<Transform>(true)).Distinct().ToList();

            var skeleton = new List<SkeletonBone>();
            foreach (var t in skeletonTransforms)
            {
                skeleton.Add(new SkeletonBone
                {
                    name = AnimationUtility.CalculateTransformPath(t, go.transform),
                    position = t.localPosition,
                    rotation = t.localRotation,
                    scale = t.localScale
                });
            }

            var desc = new HumanDescription
            {
                human = human.ToArray(),
                skeleton = skeleton.ToArray(),
                upperArmTwist = 0.5f,
                lowerArmTwist = 0.5f,
                upperLegTwist = 0.5f,
                lowerLegTwist = 0.5f,
                armStretch = 0.05f,
                legStretch = 0.05f,
                feetSpacing = 0f,
                hasTranslationDoF = true
            };

            var avatar = AvatarBuilder.BuildHumanAvatar(go, desc);
            if (avatar == null) { Debug.LogError("[SyntyHB] BuildHumanAvatar returned null"); return false; }

            Debug.Log("[SyntyHB] isHuman=" + avatar.isHuman + " isValid=" + avatar.isValid);

            Directory.CreateDirectory(Path.GetDirectoryName(OutAvatar));
            AssetDatabase.DeleteAsset(OutAvatar);
            AssetDatabase.CreateAsset(avatar, OutAvatar);
            AssetDatabase.SaveAssets();

            if (!avatar.isHuman || !avatar.isValid)
            {
                Debug.LogError("[SyntyHB] avatar invalid, see HumanDescription above");
                return false;
            }
            Debug.Log("[SyntyHB] OK avatar saved: " + OutAvatar);
            return true;
        }
        finally
        {
            UnityEngine.Object.DestroyImmediate(go);
        }
    }

    // 第二阶段工具：把外部动画 FBX 批量设为 Humanoid 并指向 Synty avatar（Unity 自动 retarget）
    [MenuItem("subsidiaries/cph4/tools/Character/Retarget Folder To Synty Avatar")]
    static void RetargetFolder()
    {
        var avatar = AssetDatabase.LoadAssetAtPath<Avatar>(OutAvatar);
        if (avatar == null || !avatar.isValid) { Debug.LogError("[SyntyHB] build avatar first"); return; }

        var dir = EditorUtility.OpenFolderPanel("选择动画 FBX 所在目录", "Assets", "");
        if (string.IsNullOrEmpty(dir)) return;
        if (dir.StartsWith(Application.dataPath))
            dir = "Assets" + dir.Substring(Application.dataPath.Length).Replace('\\', '/');

        int n = 0;
        foreach (var guid in AssetDatabase.FindAssets("t:Model", new[] { dir }))
        {
            var path = AssetDatabase.GUIDToAssetPath(guid);
            if (!(AssetImporter.GetAtPath(path) is ModelImporter mi)) continue;
            if (mi.animationType == ModelImporterAnimationType.None) continue;

            mi.animationType = ModelImporterAnimationType.Human;
            mi.avatarSetup = ModelImporterAvatarSetup.CopyFromOther;
            mi.sourceAvatar = avatar;
            mi.SaveAndReimport();
            n++;
            Debug.Log("[SyntyHB] retarget set: " + path);
        }
        Debug.Log("[SyntyHB] retarget done, models=" + n);
    }
}
#endif
