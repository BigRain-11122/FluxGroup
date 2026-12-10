#if UNITY_EDITOR
// 硅基世界原创实现，2026-12-09。
// SiToonPostContract：卡通渲染体系契约闸（机检，可 -executeMethod 跑，失败返回非 0）。
// 为什么不用 Unity Test Framework：本机 -runTests 会 abort_threads + licensing 无 XML（见 engine/STATUS.md），
// 所以把契约做成可独立执行的闸，CI 与交互都能跑，判据与 UTF 等价（存在/一致/生效三类）。
// 每条断言都必须是"能被打红"的：删掉对应实现即 FAIL（负控见 subsidiaries/cph4/tools/closure-reports）。
// 用法：-batchmode -executeMethod SiliconEarth.EditorTools.SiToonPostContract.Run -logFile <log>
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using SiliconEarth.Rendering;
using Debug = UnityEngine.Debug;

namespace SiliconEarth.EditorTools
{
    public static class SiToonPostContract
    {
        private const string TAG = "SI-CONTRACT";
        private const string SHADER_DIR = "Assets/SiliconToon/Shaders";
        private const string VOL_DIR = "Assets/Settings/Volumes";
        private const string REPORT = "subsidiaries/cph4/tools/closure-reports/toon-contract.json";

        public static void Run()
        {
            int exit = 1;
            try { exit = DoRun() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("[" + TAG + "] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        [MenuItem("subsidiaries/cph4/tools/Silicon Earth/Toon Render Contract")]
        public static void RunFromMenu() => Run();

        private static bool DoRun()
        {
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            int pass = 0, fail = 0;
            var failures = new List<string>();

            void Check(string name, bool ok, string detail)
            {
                if (ok) { pass++; Debug.Log("[" + TAG + "] PASS " + name + " " + detail); }
                else { fail++; failures.Add(name + " :: " + detail); Debug.LogError("[" + TAG + "] FAIL " + name + " " + detail); }
            }

            // ---------- A. shader 存在 + 真编译 ----------
            string[] expectShaders =
            {
                "SiliconToon/Ground","SiliconToon/Building","SiliconToon/Character","SiliconToon/Simple",
                "SiliconToon/Sky","SiliconToon/Particle","SiliconToon/Water","SiliconToon/Foliage",
                "SiliconToon/Terrain","Hidden/SiliconToon/Post"
            };
            foreach (var n in expectShaders)
            {
                var s = Shader.Find(n);
                bool found = s != null;
                bool noErr = found && !ShaderUtil.ShaderHasError(s);
                Check("shader.exists:" + n, found, found ? "ok" : "Shader.Find returned null");
                if (found)
                {
                    string msg = "ok";
                    if (!noErr)
                    {
                        var list = ShaderUtil.GetShaderMessages(s);
                        msg = "ShaderHasError=true msgs=" + (list == null ? 0 : list.Length);
                        if (list != null)
                            foreach (var m in list) msg += " | line=" + m.line + " " + m.message;
                    }
                    Check("shader.compiles:" + n, noErr, msg);
                }
            }

            // ---------- B. CBUFFER 跨 pass 逐字一致（SRP Batcher 硬要求）----------
            foreach (var file in Directory.GetFiles(SHADER_DIR, "*.shader", SearchOption.AllDirectories))
            {
                string text = File.ReadAllText(file);
                var blocks = Regex.Matches(text, "CBUFFER_START\\(UnityPerMaterial\\)(.*?)CBUFFER_END", RegexOptions.Singleline)
                    .Cast<Match>().Select(m => Normalize(m.Groups[1].Value)).ToList();
                if (blocks.Count <= 1) continue;
                bool same = blocks.All(b => b == blocks[0]);
                Check("cbuffer.identical:" + Path.GetFileName(file), same,
                    same ? "passes=" + blocks.Count : "passes=" + blocks.Count + " layouts differ -> SRP Batcher 会掉批");
            }

            // ---------- C. 法线贴图必须真采样（防"只有 pragma 的假功能"）----------
            string[] normalmapShaders = { "SiliconToon_Ground.shader", "SiliconToon_Building.shader", "SiliconToon_Character.shader" };
            foreach (var f in normalmapShaders)
            {
                string p = Path.Combine(SHADER_DIR, f);
                if (!File.Exists(p)) { Check("normalmap.file:" + f, false, "missing"); continue; }
                string t = File.ReadAllText(p);
                bool hasPragma = t.Contains("_NORMALMAP");
                bool samples = Regex.IsMatch(t, @"SAMPLE_TEXTURE2D\(_BumpMap");
                bool tbn = t.Contains("tangentWS") && t.Contains("bitangentWS");
                Check("normalmap.real:" + f, hasPragma && samples && tbn,
                    "pragma=" + hasPragma + " sample=" + samples + " tbn=" + tbn);
            }

            // ---------- C2. 域 pass 契约：不透明域必须有 ShadowCaster + DepthOnly ----------
            // 缺这两个 pass = 不投影、不进深度（软粒子/SSAO/雨湿/水面深度泡沫全部失效）。
            string[] shadowableShaders = { "SiliconToon_Ground.shader", "SiliconToon_Building.shader",
                                           "SiliconToon_Character.shader", "SiliconToon_Simple.shader",
                                           "SiliconToon_Foliage.shader", "SiliconToon_Terrain.shader" };
            foreach (var f in shadowableShaders)
            {
                string pp = Path.Combine(SHADER_DIR, f);
                if (!File.Exists(pp)) { Check("pass.shadow:" + f, false, "missing"); continue; }
                string tt = File.ReadAllText(pp);
                bool shadow = tt.Contains("\"LightMode\" = \"ShadowCaster\"");
                bool depth = tt.Contains("\"LightMode\" = \"DepthOnly\"");
                Check("pass.shadow:" + f, shadow && depth, "shadow=" + shadow + " depth=" + depth);
            }

            // ---------- D. 描边必须是屏幕像素口径（旧 0.0015*dist 在 1080p ≈ 0.2px）----------
            foreach (var file in Directory.GetFiles(SHADER_DIR, "*.shader", SearchOption.TopDirectoryOnly))
            {
                string t = File.ReadAllText(file);
                if (!t.Contains("\"SiToonOutline\"")) continue;
                // 先剥注释：说明文字里会引用旧写法，直接全文匹配会假阳性。
                string code = string.Join("\n", t.Split('\n').Select(l =>
                {
                    int ci = l.IndexOf("//", StringComparison.Ordinal);
                    return ci >= 0 ? l.Substring(0, ci) : l;
                }));
                bool legacy = Regex.IsMatch(code, @"_SiOutlineWidth\s*\*\s*0\.0015");
                bool pixel = code.Contains("perPixel") || code.Contains("SiliconToonOutlineExpand");
                Check("outline.pixel:" + Path.GetFileName(file), !legacy && pixel,
                    "legacy=" + legacy + " pixel=" + pixel);
            }

            // ---------- E. 后处理 Feature 注册到每个 renderer 且 shader 引用非空 ----------
            var rpGuids = AssetDatabase.FindAssets("t:UniversalRenderPipelineAsset", new[] { "Assets/Settings" });
            int renderers = 0, features = 0;
            foreach (var g in rpGuids)
            {
                var rp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(AssetDatabase.GUIDToAssetPath(g));
                if (rp == null) continue;
                var so = new SerializedObject(rp);
                var list = so.FindProperty("m_RendererDataList");
                var dvp = so.FindProperty("m_DefaultVolumeProfile");
                Check("urp.defaultVolume:" + rp.name, dvp != null && dvp.objectReferenceValue != null,
                    dvp == null ? "field missing" : (dvp.objectReferenceValue == null ? "null" : "ok"));
                if (list == null) continue;
                for (int i = 0; i < list.arraySize; i++)
                {
                    var rd = list.GetArrayElementAtIndex(i).objectReferenceValue as ScriptableRendererData;
                    if (rd == null) continue;
                    renderers++;
                    var fso = new SerializedObject(rd);
                    var feats = fso.FindProperty("m_RendererFeatures");
                    bool ok = false;
                    for (int k = 0; k < feats.arraySize; k++)
                    {
                        var feat = feats.GetArrayElementAtIndex(k).objectReferenceValue as SiliconToonPostFeature;
                        if (feat == null) continue;
                        var fs = new SerializedObject(feat);
                        var ps = fs.FindProperty("postShader");
                        ok = ps != null && ps.objectReferenceValue != null;
                        if (ok) features++;
                    }
                    Check("post.feature:" + rd.name, ok, ok ? "ok" : "missing feature or shader ref");
                }
            }
            Check("post.renderers.covered", renderers > 0 && features >= renderers,
                "renderers=" + renderers + " features=" + features);

            // ---------- F. 四时段 Volume 必须真落盘（不是空壳 components=[0,0,0]）----------
            string[] phases = { "Si_Dawn", "Si_Day", "Si_Dusk", "Si_Night", "Si_ToonBase" };
            foreach (var ph in phases)
            {
                var vp = AssetDatabase.LoadAssetAtPath<VolumeProfile>(VOL_DIR + "/" + ph + ".asset");
                bool exists = vp != null;
                int comps = exists ? vp.components.Count : -1;
                bool hasPost = exists && vp.TryGet<SiliconToonPostVolume>(out _);
                // 注（2026-12-09 平行线会话）：原写法 out var tm 被 && 短路，CS0165。
                // 只补"先声明再 out"，语义不变。
                Tonemapping tm = null;
                bool hasTonemap = exists && vp.TryGet<Tonemapping>(out tm);
                bool neutral = hasTonemap && tm.mode.value == TonemappingMode.Neutral;
                // 空壳判据：Unity 会保留 null 槽，components 里全是 null 也是 3~5 个"组件"。
                bool shells = exists && vp.components.All(c => c == null);
                Check("volume." + ph, exists && !shells && hasPost && neutral,
                    "exists=" + exists + " comps=" + comps + " nullShells=" + shells +
                    " post=" + hasPost + " neutralTonemap=" + neutral);
            }

            // ---------- G. 材质描边值落在新像素区间 ----------
            foreach (var matPath in Directory.GetFiles("Assets/SiliconToon/Materials", "*.mat", SearchOption.TopDirectoryOnly))
            {
                var mat = AssetDatabase.LoadAssetAtPath<Material>(matPath);
                if (mat == null || !mat.HasProperty("_SiOutlineWidth")) continue;
                float w = mat.GetFloat("_SiOutlineWidth");
                Check("material.outline:" + mat.name, w >= 0.2f && w <= 6f,
                    "width=" + w + "px（旧系数 0.9 已无意义）");
            }

            string json = "{" +
                "\"phase\":\"TOON-CONTRACT\"," +
                "\"time\":\"" + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "\"," +
                "\"pass\":" + pass + "," +
                "\"fail\":" + fail + "," +
                "\"failures\":[" + string.Join(",", failures.Select(f => "\"" + f.Replace("\"", "'") + "\"")) + "]," +
                "\"verdict\":\"" + (fail == 0 ? "PASS" : "FAIL") + "\"}";
            string outPath = Path.Combine(Directory.GetCurrentDirectory(), REPORT);
            Directory.CreateDirectory(Path.GetDirectoryName(outPath));
            File.WriteAllText(outPath, json);
            Debug.Log("[" + TAG + "] SUMMARY " + json);
            return fail == 0;
        }

        private static string Normalize(string s)
        {
            return Regex.Replace(s ?? "", @"\s+", "").Replace("half", "float").Replace("half4", "float4");
        }
    }
}
#endif
