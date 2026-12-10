#if UNITY_EDITOR
// 硅基世界原创编辑器工具，2026-12-08。三个玩法垂直切片的无头展示出片器。
// 照 SiToonPolygonProof 的写法：新建空场景 → 从 POLYGON prefab 实例化建筑/地表/道具/角色/水体
// → 克隆材质并把 shader 换成 SiliconToon 对应档（同名属性自动保留，不落盘 .mat）
// → 共用一台 56° 正交俯视机位 + 一个 SiliconWeatherSystem 驱动昼夜 → A/B/C 各出一张 PNG。
// 单次 batchmode 跑完三张；prefab 缺失只告警不崩；不调用 AssetDatabase.MoveAsset。
// 用法：-batchmode -executeMethod SiToonPlaySlices.Run -logFile <log>
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using SiliconEarth.Weather;

public static class SiToonPlaySlices
{
    const string TAG = "SI-PLAY-SLICES";
    const string OUT = "Assets/SiliconToon/Showcase/Slices";

    const string SH_GROUND = "SiliconToon/Ground";
    const string SH_BUILDING = "SiliconToon/Building";
    const string SH_SIMPLE = "SiliconToon/Simple";
    const string SH_CHARACTER = "SiliconToon/Character";
    const string SH_WATER = "SiliconToon/Water";
    const string SH_SKY = "SiliconToon/Sky";

    sealed class SliceDef
    {
        public string Id;
        public string Name;
        public float Hour;
        public string[] Ground;
        public string[] Building;
        public string[] Prop;
        public string[] Character;
        public string[] Water;
    }

    // 所有路径均已用 glob / Test-Path 在 Assets/_External/Reference/_Reference/POLYGON 下逐一核实。
    // 三个切片共用同一世界原点，靠 root.SetActive 互斥显隐，避免镜头取景跨越百米。
    static readonly SliceDef[] SLICES = new SliceDef[]
    {
        // 切片 A · 首街维修店（产能方三件套 + AD-042 居民）
        new SliceDef {
            Id = "A", Name = "首街维修店", Hour = 12f,
            Ground = new string[] {
                "Assets/_External/Reference/_Reference/POLYGON/AD-027/PolygonConstruction/Prefabs/Generic/SM_Generic_Ground_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-022/PolygonCity/Prefabs/Environments/SM_Env_Sidewalk_Straight_02.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-021/PolygonTown/Prefabs/Generic/SM_Generic_Ground_01.prefab"
            },
            Building = new string[] {
                "Assets/_External/Reference/_Reference/POLYGON/AD-027/PolygonConstruction/Prefabs/Buildings/SM_Bld_House_Wall_Door_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-022/PolygonCity/Prefabs/Buildings/SM_Bld_Shop_05.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-021/PolygonTown/Prefabs/Buildings/SM_Bld_House_ExteriorWall_GarageDoor_01.prefab"
            },
            Prop = new string[] {
                "Assets/_External/Reference/_Reference/POLYGON/AD-027/PolygonConstruction/Prefabs/Props/SM_Prop_Trestle_Table_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-027/PolygonConstruction/Prefabs/Props/SM_Prop_Crate_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-027/PolygonConstruction/Prefabs/Props/SM_Prop_Roadblock_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-022/PolygonCity/Prefabs/Props/SM_Prop_Cone_01.prefab"
            },
            Character = new string[] {
                "Assets/_External/Reference/_Reference/POLYGON/AD-027/PolygonConstruction/Prefabs/Characters/SM_Chr_Builder_Singlet_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-042/POLYGONCityCharacters/Prefabs/Character_Roadworker_01.prefab"
            },
            Water = null
        },
        // 切片 B · 能量方断供日（旧电站 + 管线/战壕 + 极地站设备，黄昏断电时刻）
        new SliceDef {
            Id = "B", Name = "能量方断供日", Hour = 18f,
            Ground = new string[] {
                "Assets/_External/Reference/_Reference/POLYGON/AD-001/PolygonApocalypse/Prefabs/Generic/SM_Generic_Ground_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-019/PolygonWarMap/Prefabs/Environment/SM_Env_Trench_Deep_Straight_01.prefab"
            },
            Building = new string[] {
                "Assets/_External/Reference/_Reference/POLYGON/AD-001/PolygonApocalypse/Prefabs/Buildings/SM_Bld_WaterTank_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-001/PolygonApocalypse/Prefabs/Buildings/SM_Bld_AutoRepair_01.prefab"
            },
            Prop = new string[] {
                "Assets/_External/Reference/_Reference/POLYGON/AD-001/PolygonApocalypse/Prefabs/Props/SM_Prop_Generator_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-001/PolygonApocalypse/Prefabs/Props/SM_Prop_Transformer_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-001/PolygonApocalypse/Prefabs/Props/SM_Prop_Powerpole_Broken_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-001/PolygonApocalypse/Prefabs/Environment/SM_Env_StormCanal_Pipe_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-047/PolygonSnow/Prefabs/Props/SM_Prop_SnowMaker_01.prefab"
            },
            Character = new string[] {
                "Assets/_External/Reference/_Reference/POLYGON/AD-001/PolygonApocalypse/Prefabs/Characters/SM_Chr_Hazmat_Male_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-047/PolygonSnow/Prefabs/Characters/Character_Snowboarder_01.prefab"
            },
            Water = new string[] {
                "Assets/_External/Reference/_Reference/POLYGON/AD-019/PolygonWarMap/Prefabs/Environment/SM_Env_Crater_Water_01.prefab"
            }
        },
        // 切片 C · 边境记忆黑市（帮派棚屋 + 浪人暗巷 + 人格交易摊，午夜霓虹时刻）
        new SliceDef {
            Id = "C", Name = "边境记忆黑市", Hour = 0f,
            Ground = new string[] {
                "Assets/_External/Reference/_Reference/POLYGON/AD-029/PolygonGangWarfare/Prefabs/Generic/SM_Generic_Ground_01.prefab"
            },
            Building = new string[] {
                "Assets/_External/Reference/_Reference/POLYGON/AD-029/PolygonGangWarfare/Prefabs/Buildings/SM_Bld_Exterior_Shade_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-038/PolygonSamurai/Prefabs/Buildings/SM_Bld_House_Base_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-029/PolygonGangWarfare/Prefabs/Buildings/SM_Bld_Fence_01.prefab"
            },
            Prop = new string[] {
                "Assets/_External/Reference/_Reference/POLYGON/AD-029/PolygonGangWarfare/Prefabs/Props/SM_Prop_Container_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-029/PolygonGangWarfare/Prefabs/Props/SM_Prop_Table_Metal_Preset_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-029/PolygonGangWarfare/Prefabs/Props/SM_Prop_Billboard_Sign_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-029/PolygonGangWarfare/Prefabs/Props/SM_Prop_Light_Wall_01.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-038/PolygonSamurai/Prefabs/Props/SM_Prop_Bell_01.prefab"
            },
            Character = new string[] {
                "Assets/_External/Reference/_Reference/POLYGON/AD-038/PolygonSamurai/Prefabs/Characters/Character_Ninja_Black.prefab",
                "Assets/_External/Reference/_Reference/POLYGON/AD-036/PolygonFantasyCharacters/Prefabs/Character_Female_Gypsy_01.prefab"
            },
            Water = null
        }
    };

    [MenuItem("subsidiaries/cph4/tools/SiliconToon/Render Play Slices")]
    public static void Run()
    {
        int exit = 1;
        try { exit = DoRun() ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[" + TAG + "] EXCEPTION " + e); }
        finally
        {
            // batchmode 必须显式退出；从菜单手动点时不关编辑器。
            if (Application.isBatchMode) EditorApplication.Exit(exit);
        }
    }

    static bool DoRun()
    {
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        Shader shGround = Shader.Find(SH_GROUND);
        Shader shBuilding = Shader.Find(SH_BUILDING);
        Shader shSimple = Shader.Find(SH_SIMPLE);
        Shader shCharacter = Shader.Find(SH_CHARACTER);
        Shader shWater = Shader.Find(SH_WATER);
        Shader shSky = Shader.Find(SH_SKY);
        if (shGround == null || shBuilding == null || shSimple == null ||
            shCharacter == null || shWater == null || shSky == null)
        {
            Debug.LogError("[" + TAG + "] missing SiliconToon shader; abort.");
            return false;
        }

        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        RenderSettings.skybox = null;
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
        RenderSettings.fog = false;
        QualitySettings.shadowDistance = 200f;

        // 共用天气系统：一个时钟 + 一个主光，三切片只切 SetHour。
        var host = new GameObject("WeatherSystem");
        var sys = host.AddComponent<SiliconWeatherSystem>();
        sys.cycleSeconds = 240f; sys.autoAdvance = false;
        sys.EnsureInitialized(); // 坑：EditMode Awake 不保证触发
        var sun = new GameObject("Sun").AddComponent<Light>();
        sun.type = LightType.Directional; sun.intensity = 1.2f; sun.shadows = LightShadows.Soft;
        sys.targetSunLight = sun;

        // 共用俯视机位（CAMERA-DECISION-v2）：透视、俯角56°、垂直FOV34°（窄FOV=星魔兽/玩具感，
        // 与 CAMERA-PARAMS-RESEARCH-v1 的 SC2/War3 一致，不是正交）。
        var camGo = new GameObject("SliceCamera");
        var cam = camGo.AddComponent<Camera>();
        cam.orthographic = false;
        cam.fieldOfView = 34f;
        cam.nearClipPlane = 0.3f; cam.farClipPlane = 2000f;
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color(0.10f, 0.11f, 0.14f);

        // [PROTO 取景修复 2026-12-09] 原 SkyDome(scale=300) 把正交相机包在球内，
        // 渲染出整个蓝色球内壁、场景缩成一点。切片验证聚焦"资产+SiliconToon 材质+天气光色"，
        // 天空穹顶不参与取景；背景用纯色，光照仍由 SiliconWeatherSystem 全局驱动。
        var tempMats = new List<Material>();

        string outDir = Path.Combine(Directory.GetCurrentDirectory(), OUT);
        Directory.CreateDirectory(outDir);

        int instantiated = 0, skipped = 0, swapped = 0, skinned = 0;
        bool allWritten = true;

        for (int i = 0; i < SLICES.Length; i++)
        {
            var def = SLICES[i];
            var root = new GameObject("Slice_" + def.Id + "_" + def.Name);
            root.SetActive(false);

            var rends = new List<Renderer>();
            PlaceGroup(def.Ground, shGround, new Vector3(0f, 0f, 0f), "Ground", root, rends,
                       ref instantiated, ref skipped, ref swapped, ref skinned, tempMats);
            PlaceGroup(def.Building, shBuilding, new Vector3(-6f, 0f, -2f), "Building", root, rends,
                       ref instantiated, ref skipped, ref swapped, ref skinned, tempMats);
            PlaceGroup(def.Prop, shSimple, new Vector3(5f, 0f, -1f), "Prop", root, rends,
                       ref instantiated, ref skipped, ref swapped, ref skinned, tempMats);
            PlaceGroup(def.Character, shCharacter, new Vector3(1.5f, 0f, 2.5f), "Character", root, rends,
                       ref instantiated, ref skipped, ref swapped, ref skinned, tempMats);
            if (def.Water != null)
                PlaceGroup(def.Water, shWater, new Vector3(6f, 0f, 4f), "Water", root, rends,
                           ref instantiated, ref skipped, ref swapped, ref skinned, tempMats);

            if (rends.Count == 0)
            {
                Debug.LogWarning("[" + TAG + "] slice " + def.Id + " has no renderers; skip render.");
                allWritten = false;
                continue;
            }
            root.SetActive(true);
            Physics.SyncTransforms();
            // POLYGON 部分预置体网格/轴心离原点极远（本例 GarageDoor 子件在 y=241），会把整件飘到高空、
            // 把取景中心拉到半空。逐件按自身包围盒把"底面压回地面 + footprint 中心对齐安放点"。
            for (int c = 0; c < root.transform.childCount; c++)
            {
                var ch = root.transform.GetChild(c);
                Bounds cb = new Bounds(ch.position, Vector3.zero);
                bool ci = false;
                var crs = ch.GetComponentsInChildren<Renderer>(true);
                for (int r2 = 0; r2 < crs.Length; r2++)
                {
                    if (crs[r2] == null || !crs[r2].enabled) continue;
                    if (!ci) { cb = crs[r2].bounds; ci = true; } else cb.Encapsulate(crs[r2].bounds);
                }
                if (ci) { Vector3 pl = ch.position; ch.position += new Vector3(pl.x - cb.center.x, -cb.min.y, pl.z - cb.center.z); }
            }
            Physics.SyncTransforms();

            // 透视取景（CAMERA-DECISION-v2）：剔除异常超大件（POLYGON 巨型地面/特效可达 240+ 单位，
            // 会把包围盒拉飞到 radius>100、相机退到 500+ 使画面缩成点——A 即此症）。按绝对尺寸上限 80 过滤后取景。
            Physics.SyncTransforms();
            Bounds frame = new Bounds(Vector3.zero, new Vector3(48f, 16f, 48f));
            bool have = false;
            int nbs = 0, nk = 0;
            for (int k = 0; k < rends.Count; k++)
            {
                var bb = rends[k].bounds;
                if (bb.size.sqrMagnitude < 1e-6f) continue;
                nbs++;
                if (bb.size.magnitude > 80f || bb.center.y > 30f || bb.center.y < -5f) continue; // 排除巨型件与飘在高空的坏碎片
                nk++;
                if (!have) { frame = bb; have = true; } else frame.Encapsulate(bb);
            }
            Vector3 center = frame.center;
            float vHalf = cam.fieldOfView * 0.5f * Mathf.Deg2Rad;
            float aspect = 960f / 540f;
            float hHalf = Mathf.Atan(Mathf.Tan(vHalf) * aspect);
            // 正确取景：按盒的横/深/高分别对水平/垂直FOV求距离取最大（不再用球半径塞最小角）。
            float extX = Mathf.Max(frame.extents.x, 2f);
            float extZ = Mathf.Max(frame.extents.z, 2f);
            float extY = Mathf.Max(frame.extents.y, 1.5f);
            float dW = extX / Mathf.Tan(hHalf);
            float dV = (extZ + extY) / Mathf.Tan(vHalf);
            float dist = Mathf.Clamp(Mathf.Max(dW, dV) * 1.15f, 6f, 200f);
            Debug.Log("[" + TAG + "] frame " + def.Id + " nbs=" + nbs + " kept=" + nk + " size=" + frame.size.ToString("F1") + " dist=" + dist.ToString("F1"));
            Vector3 dir = new Vector3(0f, Mathf.Sin(56f * Mathf.Deg2Rad), -Mathf.Cos(56f * Mathf.Deg2Rad));
            cam.transform.position = center + dir * dist;
            cam.transform.rotation = Quaternion.LookRotation(center - cam.transform.position, Vector3.up);

            sys.SetHour(def.Hour);
            Debug.Log("[" + TAG + "] slice " + def.Id + " " + def.Name + " hour=" + def.Hour +
                      " _SW_AmbientMin=" + Shader.GetGlobalFloat("_SW_AmbientMin").ToString("F3") +
                      " _SW_LightColor=" + Shader.GetGlobalColor("_SW_LightColor").ToString());

            Render(cam, OUT + "/slice_" + def.Id + ".png");
            if (!File.Exists(Path.Combine(outDir, "slice_" + def.Id + ".png"))) allWritten = false;
            Debug.Log("[" + TAG + "] slice " + def.Id + " renderers=" + rends.Count + " -> slice_" + def.Id + ".png");

            root.SetActive(false);
        }

        // 清理运行时克隆材质，绝不污染资产库（不写任何 .mat）。
        foreach (var m in tempMats)
            if (m != null) UnityEngine.Object.DestroyImmediate(m);

        Debug.Log("[" + TAG + "] SUMMARY instantiated=" + instantiated + " skipped=" + skipped +
                  " swapped=" + swapped + " skinned=" + skinned + " shots=" + SLICES.Length +
                  " VERDICT=" + (instantiated > 0 && swapped > 0 && allWritten ? "PASS" : "FAIL"));
        return instantiated > 0 && swapped > 0 && allWritten;
    }

    static void PlaceGroup(string[] paths, Shader target, Vector3 origin, string label,
                           GameObject root, List<Renderer> rends,
                           ref int instantiated, ref int skipped, ref int swapped, ref int skinned,
                           List<Material> tempMats)
    {
        if (paths == null) return;
        for (int i = 0; i < paths.Length; i++)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(paths[i]);
            if (prefab == null)
            {
                Debug.LogWarning("[" + TAG + "] prefab missing: " + paths[i]);
                skipped++;
                continue;
            }
            var go = PrefabUtility.InstantiatePrefab(prefab) as GameObject;
            if (go == null)
            {
                Debug.LogWarning("[" + TAG + "] instantiate failed: " + paths[i]);
                skipped++;
                continue;
            }
            go.name = label + "_" + Path.GetFileNameWithoutExtension(paths[i]);
            go.transform.SetParent(root.transform, false);
            go.transform.localPosition = origin + new Vector3(i * 3.2f, 0f, 0f);
            go.transform.localScale = Vector3.one;
            instantiated++;

            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                var src = r.sharedMaterials;
                var dst = new Material[src.Length];
                for (int m = 0; m < src.Length; m++)
                {
                    if (src[m] == null) { dst[m] = null; continue; }
                    var clone = new Material(src[m]);            // 克隆，不动 prefab / 磁盘 .mat
                    clone.shader = target;                       // 同名属性自动保留：BaseMap/BaseColor/BumpMap/.../Smoothness
                    clone.name = "SI_" + target.name + "_" + src[m].name;
                    if (r is SkinnedMeshRenderer)
                    {
                        // T3 Character 的 ENABLE_VS_SKINNING 变体需显式点亮，避免绑姿十字形。
                        clone.EnableKeyword("ENABLE_VS_SKINNING");
                        skinned++;
                    }
                    dst[m] = clone;
                    tempMats.Add(clone);
                    swapped++;
                }
                r.sharedMaterials = dst;
                rends.Add(r);
            }
            Debug.Log("[" + TAG + "] placed " + label + " <- " + paths[i]);
        }
    }

    static void Render(Camera cam, string rel)
    {
        int w = 960, h = 540;
        var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
        cam.targetTexture = rt; cam.Render();
        RenderTexture.active = rt;
        var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, w, h), 0, 0); tex.Apply();
        RenderTexture.active = null; cam.targetTexture = null;
        var path = Path.Combine(Directory.GetCurrentDirectory(), rel);
        File.WriteAllBytes(path, tex.EncodeToPNG());
        Debug.Log("[" + TAG + "] wrote " + path);
        UnityEngine.Object.DestroyImmediate(rt);
        UnityEngine.Object.DestroyImmediate(tex);
    }
}
#endif
