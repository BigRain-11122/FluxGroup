#if UNITY_EDITOR
// 硅基世界原创编辑器工具，2026-12-09。天气/昼夜/后处理的一次性接线（幂等，可反复跑）。
// 只做三件事：①把空壳 Volume 资产修成真正的全局后处理档；②开启团结 URP 自带的 TuanjieGI；
// ③把 SiWorldAtmosphere / 体积驱动 / COZY 驱动挂进 SiliconEarth_Main 并保存。
// 不手改 YAML：工程 meta 是团结 60 位加密 GUID，文本替换必失效（判例 2026-12-03）。
// 用法：-batchmode -executeMethod SiAtmosphereSetup.Run -logFile <log>
using System;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using SiliconEarth.Weather;
using SiliconEarth.Weather.Cozy;

public static class SiAtmosphereSetup
{
    const string TAG = "SI-ATMOS";
    const string VolumeDir = "Assets/Settings/Volumes";
    // 2026-12-10 整合：卡通后处理线已建好 Si_ToonBase（Neutral 色调 + SiliconToonPostVolume），
    // 本工具改成"往它上面补 TJGI"，不再另立 Si_Runtime（两份 profile 抢 Tonemapping 会互相盖）。
    const string VolumeAsset = VolumeDir + "/Si_ToonBase.asset";
    const string ScenePath = "Assets/Scenes/SiliconEarth_Main.unity";
    const string CozyPrefab = "Assets/_External/Vendor/ThirdParty/VFX/COZY/Packages/com.distantlands.cozy.core/Content/Prefabs/Cozy Weather Sphere.prefab";
    const string UrpDir = "Assets/Settings/URP";

    public static void Run()
    {
        int exit = 1;
        try { exit = DoRun() ? 0 : 1; }
        catch (Exception e) { Debug.LogError("[" + TAG + "] EXCEPTION " + e); }
        finally { EditorApplication.Exit(exit); }
    }

    static bool DoRun()
    {
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        int ok = 0, fail = 0;

        if (BuildVolumeProfile()) ok++; else fail++;
        if (EnableTuanjieGI()) ok++; else fail++;
        if (WireScene()) ok++; else fail++;

        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        bool pass = fail == 0;
        Debug.Log("[" + TAG + "] SUMMARY ok=" + ok + " fail=" + fail + " VERDICT=" + (pass ? "PASS" : "FAIL"));
        return pass;
    }

    // ── 1. 全局后处理档 ────────────────────────────────────────────────
    static bool BuildVolumeProfile()
    {
        if (!AssetDatabase.IsValidFolder("Assets/Settings")) AssetDatabase.CreateFolder("Assets", "Settings");
        if (!AssetDatabase.IsValidFolder(VolumeDir)) AssetDatabase.CreateFolder("Assets/Settings", "Volumes");

        var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(VolumeAsset);
        if (profile == null)
        {
            profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, VolumeAsset);
            Debug.Log("[" + TAG + "] created " + VolumeAsset);
        }

        // 只补缺，不清空：这份 profile 的所有者还包括卡通后处理线（SiliconToonPostVolume），
        // 清空等于删别人的活。
        var tone = EnsureComp<Tonemapping>(profile);
        if (tone.mode.value != TonemappingMode.Neutral)
        {
            tone.mode.Override(TonemappingMode.Neutral); // ACES 会洗掉卡通的干净色块
            Debug.Log("[" + TAG + "] tonemap -> Neutral（卡通口径）");
        }

        var color = EnsureComp<ColorAdjustments>(profile);
        color.postExposure.Override(0f);
        color.contrast.Override(12f);
        color.saturation.Override(1f);
        color.colorFilter.Override(Color.white);

        var bloom = EnsureComp<Bloom>(profile);
        bloom.threshold.Override(0.95f);
        bloom.intensity.Override(0.6f);
        bloom.scatter.Override(0.62f);
        bloom.highQualityFiltering.Override(true);

        var vig = EnsureComp<Vignette>(profile);
        vig.intensity.Override(0.25f);
        vig.smoothness.Override(0.42f);

        var wb = EnsureComp<WhiteBalance>(profile);
        wb.temperature.Override(0f);
        wb.tint.Override(0f);

        int tuanjieGi = AddTuanjieGi(profile);

        EditorUtility.SetDirty(profile);
        AssetDatabase.SaveAssets();
        AssetDatabase.ImportAsset(VolumeAsset, ImportAssetOptions.ForceUpdate);

        var check = AssetDatabase.LoadAssetAtPath<VolumeProfile>(VolumeAsset);
        Debug.Log("[" + TAG + "] volume components=" + (check == null ? -1 : check.components.Count) +
                  " tuanjieGI=" + tuanjieGi);
        return check != null && check.components.Count >= 5;
    }

    static T EnsureComp<T>(VolumeProfile profile) where T : VolumeComponent
    {
        T comp;
        if (profile.TryGet(out comp) && comp != null) return comp;
        return profile.Add<T>(true);
    }

    /// <summary>TJGI 只在团结编译器定义 UNITY_TUANJIEGI 时存在，用反射加，编译期零依赖。</summary>
    static int AddTuanjieGi(VolumeProfile profile)
    {
        Type type = ReflectionType("UnityEngine.Rendering.Universal.TuanjieGlobalIllumination");
        if (type == null)
        {
            Debug.LogWarning("[" + TAG + "] TuanjieGlobalIllumination 类型不可见（非团结 GI 编译），跳过");
            return 0;
        }
        // 已有就不再重复加（重复 override 会叠两层，参数互相覆盖）。
        for (int i = 0; i < profile.components.Count; i++)
            if (profile.components[i] != null && profile.components[i].GetType() == type) return 1;
        var component = profile.Add(type, true);
        if (component == null) return 0;

        // 俯视城市：拉长 GI 作用距离，别让远处楼群吃不到天光。
        SetFloat(component, "TJGI_SceneDistance", 2.0f);
        SetFloat(component, "TJGI_MaxDistance", 260f);
        SetFloat(component, "TJGI_MinGIDetail", 0.6f);
        SetFloat(component, "TJGI_UpdateSpeed", 2.0f);
        SetBool(component, "TJGI_EnableScreenTrace", true);
        SetBool(component, "TJGI_EnableReflection", true);
        SetBool(component, "TJGI_UseFastScreenIntegrate", true);
        Debug.Log("[" + TAG + "] added TuanjieGlobalIllumination override");
        return 1;
    }

    static void SetFloat(object component, string field, float value)
    {
        var f = component.GetType().GetField(field, BindingFlags.Public | BindingFlags.Instance);
        var param = f?.GetValue(component);
        if (param == null) return;
        var overrideMethod = param.GetType().GetMethod("Override", new[] { typeof(float) });
        overrideMethod?.Invoke(param, new object[] { value });
    }

    static void SetBool(object component, string field, bool value)
    {
        var f = component.GetType().GetField(field, BindingFlags.Public | BindingFlags.Instance);
        var param = f?.GetValue(component);
        if (param == null) return;
        var overrideMethod = param.GetType().GetMethod("Override", new[] { typeof(bool) });
        overrideMethod?.Invoke(param, new object[] { value });
    }

    static Type ReflectionType(string fullName)
    {
        foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
        {
            var t = asm.GetType(fullName, false);
            if (t != null) return t;
        }
        return null;
    }

    // ── 2. 开启 TuanjieGI（GraphicsSettings + 画质档资产）──────────────
    static bool EnableTuanjieGI()
    {
        bool globalOk = false;
        var gsType = ReflectionType("UnityEngine.Rendering.GraphicsSettings");
        var prop = gsType?.GetProperty("enableTuanjieGI", BindingFlags.Public | BindingFlags.Static);
        // enableTuanjieGI 是只读属性（实测 2026-12-09），真正的写入口是 SetTuanjieGIEnabled(bool)。
        var setter = gsType?.GetMethod("SetTuanjieGIEnabled", BindingFlags.Public | BindingFlags.Static);
        if (setter != null)
        {
            setter.Invoke(null, new object[] { true });
            globalOk = prop != null && (bool)prop.GetValue(null);
            Debug.Log("[" + TAG + "] SetTuanjieGIEnabled(true) -> enableTuanjieGI=" + globalOk);
        }
        else if (prop != null && prop.CanWrite)
        {
            prop.SetValue(null, true);
            globalOk = true;
            Debug.Log("[" + TAG + "] GraphicsSettings.enableTuanjieGI = true（属性可写）");
        }
        else
        {
            // 类型找到了但成员名不是这个：把含 Tuanjie 的成员全打出来，下一轮照实接。
            var flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance;
            var names = new System.Text.StringBuilder();
            if (gsType != null)
            {
                foreach (var m in gsType.GetMembers(flags))
                    if (m.Name.IndexOf("anjie", StringComparison.OrdinalIgnoreCase) >= 0)
                        names.Append(m.MemberType).Append(':').Append(m.Name).Append(' ');
            }
            Debug.LogWarning("[" + TAG + "] GraphicsSettings 无 enableTuanjieGI 属性；含 Tuanjie 的成员=[" + names + "]");
        }

        int touched = 0;
        string[] guids = AssetDatabase.FindAssets("t:UniversalRenderPipelineAsset");
        foreach (string guid in guids)
        {
            string path = AssetDatabase.GUIDToAssetPath(guid);
            if (!path.StartsWith(UrpDir) && path != "Assets/Settings/VoxelForgeURP.asset") continue;
            var rp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(path);
            if (rp == null) continue;
            var so = new SerializedObject(rp);
            var flag = so.FindProperty("m_EnableTuanjieGI");
            var prefilter = so.FindProperty("m_PrefilterUseTuanjieGI");
            if (flag == null) { Debug.LogWarning("[" + TAG + "] " + path + " 缺 m_EnableTuanjieGI 字段"); continue; }
            // 只在 High/Ultra/默认档开 GI：低配档保持关，留给性能。
            bool wantOn = path.Contains("Ultra") || path.Contains("High") || path.Contains("VoxelForgeURP");
            flag.intValue = wantOn ? 1 : 0;
            if (prefilter != null) prefilter.intValue = wantOn ? 1 : 0;
            so.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(rp);
            touched++;
            Debug.Log("[" + TAG + "] " + path + " enableTuanjieGI=" + (wantOn ? 1 : 0));
        }
        AssetDatabase.SaveAssets();
        return touched > 0 && globalOk;
    }

    // ── 3. 场景接线 ──────────────────────────────────────────────────
    static bool WireScene()
    {
        if (!System.IO.File.Exists(ScenePath))
        {
            Debug.LogError("[" + TAG + "] 找不到场景 " + ScenePath);
            return false;
        }

        Scene scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);

        var weatherGo = GameObject.Find("Weather System");
        if (weatherGo == null)
        {
            weatherGo = new GameObject("Weather System");
            Debug.Log("[" + TAG + "] 场景无 Weather System，已新建");
        }

        var atmo = weatherGo.GetComponent<SiWorldAtmosphere>();
        if (atmo == null) atmo = weatherGo.AddComponent<SiWorldAtmosphere>();

        var sun = GameObject.Find("Sun Light");
        if (sun != null) atmo.sunLight = sun.GetComponent<Light>();
        atmo.dayLengthSeconds = 600f;
        atmo.startHour = 9f;
        atmo.regionId = "R01";

        // 旧宿主让位：两个都写 _SW_* 会互相盖，谁后写谁赢（帧序不定）＝画面抽搐。
        var legacyHost = weatherGo.GetComponent<SiliconAtmosphereHost>();
        if (legacyHost != null && legacyHost.driveSunlight) legacyHost.driveSunlight = false;
        var legacyBridge = weatherGo.GetComponent<SiClimateVisualBridge>();
        if (legacyBridge != null && legacyBridge.autoUpdate) legacyBridge.autoUpdate = false;

        // COZY：场景没有就放一套（天空/云/雾交给它，我们只喂口径）。
        bool cozyPresent = UnityEngine.Object.FindObjectOfType<DistantLands.Cozy.CozyWeather>() != null;
        if (!cozyPresent)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(CozyPrefab);
            if (prefab == null)
            {
                Debug.LogError("[" + TAG + "] 找不到 COZY 预制体 " + CozyPrefab);
            }
            else
            {
                var inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene);
                inst.transform.position = Vector3.zero;
                Debug.Log("[" + TAG + "] 实例化 COZY 天气球");
            }
        }

        var cozyDriver = weatherGo.GetComponent<SiCozyDriver>();
        if (cozyDriver == null) cozyDriver = weatherGo.AddComponent<SiCozyDriver>();
        cozyDriver.atmosphere = atmo;

        // 全局 Volume：没有就建，profile 指向 Si_Runtime。
        var volume = UnityEngine.Object.FindObjectOfType<Volume>();
        if (volume == null)
        {
            var go = new GameObject("SI Global Volume");
            volume = go.AddComponent<Volume>();
            Debug.Log("[" + TAG + "] 新建全局 Volume 对象");
        }
        volume.isGlobal = true;
        volume.priority = 0;
        var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(VolumeAsset);
        if (profile != null) volume.sharedProfile = profile;

        var volDriver = volume.GetComponent<SiAtmosphereVolumeDriver>();
        if (volDriver == null) volDriver = volume.gameObject.AddComponent<SiAtmosphereVolumeDriver>();
        volDriver.volume = volume;
        volDriver.atmosphere = atmo;

        // URP 相机的 renderPostProcessing 默认 false —— 不开它，Volume 里的四相位档与卡通收口
        // 在游戏里完全不生效（本轮取证实锤：开关前后同一机位亮度 0.3884 -> 0.3603）。
        var mainCam = Camera.main;
        if (mainCam != null)
        {
            var camData = mainCam.GetUniversalAdditionalCameraData();
            camData.renderPostProcessing = true;
            EditorUtility.SetDirty(camData);
            Debug.Log("[" + TAG + "] Main Camera renderPostProcessing=true");
        }
        else
        {
            Debug.LogWarning("[" + TAG + "] 找不到 Main Camera，后处理开关未设");
        }

        EditorUtility.SetDirty(atmo);
        EditorUtility.SetDirty(volDriver);
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);

        bool ok = weatherGo.GetComponent<SiWorldAtmosphere>() != null &&
                  UnityEngine.Object.FindObjectOfType<Volume>() != null &&
                  UnityEngine.Object.FindObjectOfType<DistantLands.Cozy.CozyWeather>() != null;
        Debug.Log("[" + TAG + "] scene wired atmo=" + (atmo != null) +
                  " volume=" + (volume != null) +
                  " cozy=" + (UnityEngine.Object.FindObjectOfType<DistantLands.Cozy.CozyWeather>() != null) +
                  " legacyHostMuted=" + (legacyHost != null) +
                  " saved=" + ScenePath);
        return ok;
    }
}
#endif
