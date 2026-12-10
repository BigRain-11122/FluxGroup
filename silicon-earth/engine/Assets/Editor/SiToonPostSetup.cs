#if UNITY_EDITOR
// 硅基世界原创实现，2026-12-09。
// SiToonPostSetup：卡通后处理的落盘与注册（幂等，全走 Unity API，不手改 YAML）。
// 做四件事：
//  1) 校验 Hidden/SiliconToon/Post 真实编译（ShaderUtil 真验，不信 batchmode 日志）；
//  2) 把 SiliconToonPostFeature 注册进每个 URP Renderer（含序列化 shader 引用，防打包剥离）；
//  3) 重建四个时段 VolumeProfile（Tonemapping=Neutral，ACES 会洗掉卡通的干净色块）；
//  4) 设 URP asset 的默认 Volume（无场景 Volume 也生效）。
// 用法：-batchmode -nographics -executeMethod SiliconEarth.EditorTools.SiToonPostSetup.Run -logFile <log>
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using SiliconEarth.Rendering;
using Debug = UnityEngine.Debug;

namespace SiliconEarth.EditorTools
{
    public static class SiToonPostSetup
    {
        private const string TAG = "SI-POST-SETUP";
        private const string SHADER_NAME = "Hidden/SiliconToon/Post";
        private const string VOL_DIR = "Assets/Settings/Volumes";
        private const string REPORT = "subsidiaries/cph4/tools/closure-reports/toon-post-setup.json";

        private struct PhaseCfg
        {
            public string name;
            public Color filter;
            public float exposure, contrast, saturation;
            public float bloomIntensity, bloomThreshold;
            public float vignette;
            public float bands, bandStrength, tintStrength, lift;
            public float ca, grain, fogDensity, fogStart;
            public Color shadowTint, highlightTint, fogColor;
        }

        public static void Run()
        {
            int exit = 1;
            try { exit = DoRun() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("[" + TAG + "] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        [MenuItem("subsidiaries/cph4/tools/Silicon Earth/Setup Toon Post Processing")]
        public static void RunFromMenu() => Run();

        private static bool DoRun()
        {
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

            // ---- 1) shader 真编译 ----
            var shader = Shader.Find(SHADER_NAME);
            if (shader == null) { Debug.LogError("[" + TAG + "] shader missing: " + SHADER_NAME); return false; }
            bool shaderErr = ShaderUtil.ShaderHasError(shader);
            var msgs = ShaderUtil.GetShaderMessages(shader);
            int msgCount = msgs == null ? 0 : msgs.Length;
            Debug.Log("[" + TAG + "] shader=" + SHADER_NAME + " hasError=" + shaderErr + " msgs=" + msgCount +
                      " supported=" + shader.isSupported);
            if (msgs != null)
                foreach (var m in msgs) Debug.Log("[" + TAG + "-MSG] line=" + m.line + " " + m.message);
            if (shaderErr) { Debug.LogError("[" + TAG + "] shader has compile errors; abort before touching assets."); return false; }

            // ---- 2) AlwaysIncluded（防打包剥离） ----
            int alwaysAdded = EnsureAlwaysIncluded(shader);

            // ---- 3) 四个时段 Profile ----
            if (!AssetDatabase.IsValidFolder("Assets/Settings")) AssetDatabase.CreateFolder("Assets", "Settings");
            if (!AssetDatabase.IsValidFolder(VOL_DIR)) AssetDatabase.CreateFolder("Assets/Settings", "Volumes");

            var phases = new PhaseCfg[]
            {
                new PhaseCfg { name = "Si_Dawn", filter = new Color(0.94f, 0.95f, 1.02f), exposure = 0.10f, contrast = 1.02f, saturation = 1.02f,
                    bloomIntensity = 0.55f, bloomThreshold = 0.98f, vignette = 0.16f, bands = 5f, bandStrength = 0.50f, tintStrength = 0.55f, lift = 0.055f,
                    ca = 0f, grain = 0f, fogDensity = 0.10f, fogStart = 40f,
                    shadowTint = new Color(0.88f, 0.92f, 1.06f, 1f), highlightTint = new Color(1.08f, 1.00f, 0.92f, 1f),
                    fogColor = new Color(0.80f, 0.84f, 0.94f, 1f) },
                new PhaseCfg { name = "Si_Day", filter = new Color(1.0f, 0.99f, 0.97f), exposure = 0f, contrast = 1.05f, saturation = 1.06f,
                    bloomIntensity = 0.35f, bloomThreshold = 1.05f, vignette = 0.14f, bands = 5f, bandStrength = 0.55f, tintStrength = 0.45f, lift = 0.03f,
                    ca = 0f, grain = 0f, fogDensity = 0.06f, fogStart = 60f,
                    shadowTint = new Color(0.90f, 0.95f, 1.08f, 1f), highlightTint = new Color(1.06f, 1.02f, 0.96f, 1f),
                    fogColor = new Color(0.86f, 0.90f, 0.95f, 1f) },
                new PhaseCfg { name = "Si_Dusk", filter = new Color(1.04f, 0.98f, 0.94f), exposure = 0.05f, contrast = 1.04f, saturation = 1.05f,
                    bloomIntensity = 0.75f, bloomThreshold = 0.92f, vignette = 0.20f, bands = 5f, bandStrength = 0.55f, tintStrength = 0.62f, lift = 0.06f,
                    ca = 0f, grain = 0f, fogDensity = 0.12f, fogStart = 35f,
                    shadowTint = new Color(0.86f, 0.90f, 1.04f, 1f), highlightTint = new Color(1.12f, 1.00f, 0.88f, 1f),
                    fogColor = new Color(0.88f, 0.76f, 0.66f, 1f) },
                new PhaseCfg { name = "Si_Night", filter = new Color(0.94f, 0.97f, 1.06f), exposure = 0.15f, contrast = 1.03f, saturation = 1.0f,
                    bloomIntensity = 0.95f, bloomThreshold = 0.80f, vignette = 0.24f, bands = 5f, bandStrength = 0.50f, tintStrength = 0.60f, lift = 0.085f,
                    ca = 0f, grain = 0f, fogDensity = 0.14f, fogStart = 25f,
                    shadowTint = new Color(0.82f, 0.90f, 1.10f, 1f), highlightTint = new Color(1.02f, 0.98f, 0.98f, 1f),
                    fogColor = new Color(0.56f, 0.66f, 0.86f, 1f) }
            };

            int compsTotal = 0;
            var lines = new List<string>();
            foreach (var cfg in phases)
            {
                var p = BuildOne(cfg, out int comps);
                compsTotal += comps;
                lines.Add("{\"profile\":\"" + cfg.name + "\",\"components\":" + comps + "}");
            }

            // 全局默认 profile：中位参数，任何场景无 Volume 也有统一收口。
            var baseCfg = phases[1];
            baseCfg.name = "Si_ToonBase";
            BuildOne(baseCfg, out int baseComps);
            var baseProfile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(VOL_DIR + "/Si_ToonBase.asset");

            // ---- 4) 注册 Feature + 默认 Volume ----
            var rpList = AssetDatabase.FindAssets("t:UniversalRenderPipelineAsset", new[] { "Assets/Settings" })
                .Select(AssetDatabase.GUIDToAssetPath).Distinct().OrderBy(p => p).ToList();
            if (rpList.Count == 0) { Debug.LogError("[" + TAG + "] no URP assets"); return false; }

            int renderers = 0, created = 0, already = 0, verified = 0, defaultSet = 0;
            foreach (var rpPath in rpList)
            {
                var rp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(rpPath);
                if (rp == null) continue;
                var pso = new SerializedObject(rp);
                var dvp = pso.FindProperty("m_DefaultVolumeProfile");
                if (dvp != null && baseProfile != null)
                {
                    dvp.objectReferenceValue = baseProfile;
                    pso.ApplyModifiedPropertiesWithoutUndo();
                    EditorUtility.SetDirty(rp);
                    defaultSet++;
                }

                var dataList = pso.FindProperty("m_RendererDataList");
                if (dataList == null) continue;
                for (int i = 0; i < dataList.arraySize; i++)
                {
                    var rd = dataList.GetArrayElementAtIndex(i).objectReferenceValue as ScriptableRendererData;
                    if (rd == null) continue;
                    renderers++;
                    if (EnsureFeature(rd, shader, out bool wasCreated)) created++;
                    else already++;
                }
            }
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

            // 回读验证：每个 renderer 上都必须有 SiliconToonPostFeature 且其 postShader 非空。
            var verifiedNames = new List<string>();
            foreach (var rpPath in rpList)
            {
                var rp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(rpPath);
                if (rp == null) continue;
                var pso = new SerializedObject(rp);
                var dataList = pso.FindProperty("m_RendererDataList");
                if (dataList == null) continue;
                for (int i = 0; i < dataList.arraySize; i++)
                {
                    var rd = dataList.GetArrayElementAtIndex(i).objectReferenceValue as ScriptableRendererData;
                    if (rd == null) continue;
                    var fso = new SerializedObject(rd);
                    var features = fso.FindProperty("m_RendererFeatures");
                    if (features == null) continue;
                    for (int f = 0; f < features.arraySize; f++)
                    {
                        var feat = features.GetArrayElementAtIndex(f).objectReferenceValue as SiliconToonPostFeature;
                        if (feat == null) continue;
                        var ffso = new SerializedObject(feat);
                        var ps = ffso.FindProperty("postShader");
                        bool hasShader = ps != null && ps.objectReferenceValue != null;
                        if (hasShader) verified++;
                        verifiedNames.Add(rd.name + "/" + feat.name + "/shader=" + hasShader);
                        Debug.Log("[" + TAG + "] VERIFY " + rd.name + " feature=" + feat.name + " shaderRef=" + hasShader);
                    }
                }
            }

            bool ok = verified > 0 && verified == renderers && compsTotal >= 4 * 5 && defaultSet > 0;
            string json = "{\"phase\":\"TOON-POST-SETUP\",\"time\":\"" + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") +
                          "\",\"shader\":\"" + SHADER_NAME +                           "\",\"shaderErrors\":" + (shaderErr ? 1 : 0) + "," +
                          "\"alwaysIncludedAdded\":" + alwaysAdded + "," +
                          "\"urpAssets\":" + rpList.Count + ",\"renderers\":" + renderers + "," +
                          "\"featuresCreated\":" + created + ",\"featuresAlready\":" + already + "," +
                          "\"featuresVerified\":" + verified + ",\"defaultProfilesSet\":" + defaultSet + "," +
                          "\"baseProfileComponents\":" + baseComps + "," +
                          "\"phaseProfiles\":[" + string.Join(",", lines) + "]," +
                          "\"verdict\":\"" + (ok ? "PASS" : "FAIL") + "\"}";
            string outPath = Path.Combine(Directory.GetCurrentDirectory(), REPORT);
            Directory.CreateDirectory(Path.GetDirectoryName(outPath));
            File.WriteAllText(outPath, json);
            Debug.Log("[" + TAG + "] SUMMARY " + json);
            return ok;
        }

        private static int EnsureAlwaysIncluded(Shader shader)
        {
            var gs = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset");
            if (gs == null || gs.Length == 0) return 0;
            var so = new SerializedObject(gs[0]);
            var arr = so.FindProperty("m_AlwaysIncludedShaders");
            if (arr == null) return 0;
            for (int i = 0; i < arr.arraySize; i++)
                if (arr.GetArrayElementAtIndex(i).objectReferenceValue == shader) return 0;
            arr.InsertArrayElementAtIndex(arr.arraySize);
            arr.GetArrayElementAtIndex(arr.arraySize - 1).objectReferenceValue = shader;
            so.ApplyModifiedPropertiesWithoutUndo();
            AssetDatabase.SaveAssets();
            Debug.Log("[" + TAG + "] alwaysIncluded += " + SHADER_NAME + " total=" + arr.arraySize);
            return 1;
        }

        private static bool EnsureFeature(ScriptableRendererData rd, Shader shader, out bool created)
        {
            created = false;
            var so = new SerializedObject(rd);
            var features = so.FindProperty("m_RendererFeatures");
            var map = so.FindProperty("m_RendererFeatureMap");
            if (features == null || map == null) return false;

            for (int f = 0; f < features.arraySize; f++)
            {
                var existing = features.GetArrayElementAtIndex(f).objectReferenceValue as SiliconToonPostFeature;
                if (existing == null) continue;
                // 已存在：补齐 shader 引用（旧实例可能是编辑期创建的，字段为空）。
                var eso = new SerializedObject(existing);
                var ps = eso.FindProperty("postShader");
                if (ps != null && ps.objectReferenceValue == null)
                {
                    ps.objectReferenceValue = shader;
                    eso.ApplyModifiedPropertiesWithoutUndo();
                    EditorUtility.SetDirty(existing);
                }
                return true;
            }

            var feature = ScriptableObject.CreateInstance<SiliconToonPostFeature>();
            feature.name = "SiToonPost";
            var fso = new SerializedObject(feature);
            var psh = fso.FindProperty("postShader");
            if (psh != null) { psh.objectReferenceValue = shader; fso.ApplyModifiedPropertiesWithoutUndo(); }

            if (EditorUtility.IsPersistent(rd)) AssetDatabase.AddObjectToAsset(feature, rd);
            AssetDatabase.TryGetGUIDAndLocalFileIdentifier(feature, out string _, out long localId);

            features.arraySize++;
            features.GetArrayElementAtIndex(features.arraySize - 1).objectReferenceValue = feature;
            map.arraySize++;
            map.GetArrayElementAtIndex(map.arraySize - 1).longValue = localId;
            so.ApplyModifiedProperties();
            EditorUtility.SetDirty(rd);
            created = true;
            Debug.Log("[" + TAG + "] " + rd.name + " += SiToonPost localId=" + localId);
            return true;
        }

        private static VolumeProfile BuildOne(PhaseCfg cfg, out int componentCount)
        {
            string path = VOL_DIR + "/" + cfg.name + ".asset";

            // 彻底重建，不"就地清空"：历史空壳（components 全是 {fileID:0}）就是就地清空 + Add
            // 没有真正成为子资产造成的。删档重建是最小且可证伪的修法。
            if (AssetDatabase.LoadAssetAtPath<VolumeProfile>(path) != null)
                AssetDatabase.DeleteAsset(path);

            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, path);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);

            var tonemap = AddComp<Tonemapping>(profile);
            tonemap.mode.Override(TonemappingMode.Neutral);

            var color = AddComp<ColorAdjustments>(profile);
            color.colorFilter.Override(cfg.filter);
            color.postExposure.Override(cfg.exposure);
            color.contrast.Override(cfg.contrast);
            color.saturation.Override(cfg.saturation);

            var bloom = AddComp<Bloom>(profile);
            bloom.intensity.Override(cfg.bloomIntensity);
            bloom.threshold.Override(cfg.bloomThreshold);
            bloom.scatter.Override(0.55f);
            bloom.highQualityFiltering.Override(false);

            var vig = AddComp<Vignette>(profile);
            vig.intensity.Override(cfg.vignette);
            vig.smoothness.Override(0.40f);
            vig.color.Override(Color.black);

            var post = AddComp<SiliconToonPostVolume>(profile);
            post.enabled.Override(true);
            post.strength.Override(1f);
            post.bands.Override(Mathf.RoundToInt(cfg.bands));
            post.bandSoftness.Override(0.02f);
            post.bandStrength.Override(cfg.bandStrength);
            post.shadowTint.Override(cfg.shadowTint);
            post.highlightTint.Override(cfg.highlightTint);
            post.tintStrength.Override(cfg.tintStrength);
            post.contrast.Override(1.0f);      // 对比交给 ColorAdjustments，避免双乘
            post.saturation.Override(1.0f);
            post.lift.Override(cfg.lift);
            post.chromaticAberration.Override(cfg.ca);
            post.vignette.Override(0f);        // 暗角交给 Vignette 组件，避免双乘
            post.grain.Override(cfg.grain);
            post.fogColor.Override(cfg.fogColor);
            post.fogDensity.Override(cfg.fogDensity);
            post.fogHeight.Override(0f);
            post.fogFalloff.Override(0.06f);
            post.fogStart.Override(cfg.fogStart);

            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssets();
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);

            // 回读磁盘再判定：内存里 5 个组件不等于磁盘上 5 个（空壳就是内存对、磁盘全 0）。
            var onDisk = AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
            int diskCount = onDisk == null ? -1 : onDisk.components.Count;
            bool noNull = onDisk != null && onDisk.components.All(c => c != null);
            componentCount = noNull ? diskCount : 0;
            Debug.Log("[" + TAG + "] profile=" + cfg.name + " components(disk)=" + diskCount + " noNull=" + noNull);
            return profile;
        }

        // VolumeProfile.Add<T>() 生成的组件必须成为 profile 的子资产，否则 SaveAssets 时写成 fileID:0。
        // 这是"Volume 文件存在、大小正常、但完全不生效"的根因，显式兜一次。
        private static T AddComp<T>(VolumeProfile profile) where T : VolumeComponent
        {
            var c = profile.Add<T>(true);
            if (!AssetDatabase.Contains(c))
                AssetDatabase.AddObjectToAsset(c, profile);
            EditorUtility.SetDirty(c);
            return c;
        }

        // VolumeProfile.components 含 null 槽时 DeleteArrayElementAtIndex 只置空不缩容，必须循环到 0。
        private static void ClearComponents(VolumeProfile profile)
        {
            var so = new SerializedObject(profile);
            var comps = so.FindProperty("components");
            if (comps == null) return;
            int guard = 0;
            while (comps.arraySize > 0 && guard++ < 64)
                comps.DeleteArrayElementAtIndex(comps.arraySize - 1);
            so.ApplyModifiedPropertiesWithoutUndo();
        }
    }
}
#endif
