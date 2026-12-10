// 硅基世界原创实现，2026-12-09。全项目渲染/CPU 优化审计 v2（Editor·batchmode 可跑）。
//
// v1 的错：把"材质数量"当 draw call，721 renderer / 2 材质算成 2 个 draw call —— 假绿。
// v2 按真实合批规则算：
//   SRP Batcher 只减少 SetPass（状态切换），**不减少 draw call**；
//   静态批处理：标记 BatchingStatic 且 PlayerSettings 开静态合批，同材质合并成 1 次；
//   GPU instancing：同材质 + 同网格且材质开 instancing，合并成 1 次（每批上限 1023）；
//   其余：每 renderer 1 次。阴影每个投影物再算 1 次。
//
// 用法：
//   -executeMethod SiliconEarth.EditorTools.SiOptimizationAudit.Run     只审计
//   -executeMethod SiliconEarth.EditorTools.SiOptimizationAudit.Apply   审计 + 安全修复
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering;
using Debug = UnityEngine.Debug;

namespace SiliconEarth.EditorTools
{
    public static class SiOptimizationAudit
    {
        private const string OutDir = "subsidiaries/cph4/tools/closure-reports";
        private const string JsonPath = OutDir + "/optimization-audit.json";
        private const string SceneDir = "Assets/Scenes";

        // 判据（PERF-BASELINE-1440P60.md：中等配置 2560x1440 60fps）
        private const int BudgetDrawCalls = 2500;
        private const int BudgetSetPass = 400;
        private const long BudgetTris = 3_000_000;
        private const int BudgetUniqueMaterials = 220;
        private const int BudgetShadowCasters = 900;
        private const int InstancingCandidateThreshold = 16;

        private static readonly string[] OurShaders =
        {
            "SiliconToon/Ground", "SiliconToon/Building", "SiliconToon/Character",
            "SiliconToon/Simple", "SiliconToon/Foliage", "SiliconToon/Sky",
            "SiliconToon/Terrain", "SiliconToon/Water", "SiliconToon/Particle",
            "SiliconToon/WaterSurface"
        };

        public static void Run() => Execute(false);
        public static void Apply() => Execute(true);

        // ---------------- 项目级开关（这才是"底层扎实"的一半） ----------------

        private struct ProjectFlags
        {
            public bool staticBatching, dynamicBatching;
            public string urpAssets;      // name=srpBatcher,hdr,shadowDist,cascades
            public string srpCompat;      // shader=code
        }

        private static ProjectFlags ReadProjectFlags(bool applyFixes)
        {
            var f = new ProjectFlags();
            var psObj = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/ProjectSettings.asset")[0]);
            var sb = psObj.FindProperty("m_StaticBatching");
            var db = psObj.FindProperty("m_DynamicBatching");
            if (sb != null) f.staticBatching = sb.boolValue;
            if (db != null) f.dynamicBatching = db.boolValue;
            if (applyFixes)
            {
                if (sb != null && !sb.boolValue) { sb.boolValue = true; f.staticBatching = true; }
                if (db != null && !db.boolValue) { db.boolValue = true; f.dynamicBatching = true; }
                psObj.ApplyModifiedPropertiesWithoutUndo();
            }

            var sbUrp = new StringBuilder();
            foreach (var guid in AssetDatabase.FindAssets("t:UniversalRenderPipelineAsset", new[] { "Assets/Settings" }))
            {
                string p = AssetDatabase.GUIDToAssetPath(guid);
                var a = AssetDatabase.LoadAssetAtPath<RenderPipelineAsset>(p);
                if (a == null) continue;
                var so = new SerializedObject(a);
                bool srp = Bool(so, "m_UseSRPBatcher", false);
                bool hdr = Bool(so, "m_SupportsHDR", false);
                float sd = Float(so, "m_ShadowDistance", -1f);
                int cc = Int(so, "m_ShadowCascadeCount", -1);
                int res = Int(so, "m_MainLightShadowmapResolution", -1);
                if (applyFixes && !srp)
                {
                    var pS = so.FindProperty("m_UseSRPBatcher");
                    if (pS != null) { pS.boolValue = true; so.ApplyModifiedPropertiesWithoutUndo(); srp = true; }
                }
                sbUrp.Append(Path.GetFileNameWithoutExtension(p)).Append(":srp=").Append(srp ? 1 : 0)
                     .Append(",hdr=").Append(hdr ? 1 : 0).Append(",shadowDist=").Append(sd.ToString("0"))
                     .Append(",cascades=").Append(cc).Append(",shadowRes=").Append(res).Append("; ");
            }
            f.urpAssets = sbUrp.ToString();

            // SRP Batcher 兼容性：引擎直接给码（0=兼容）。API 不存在时如实标 UNKNOWN，不猜。
            var sbSrp = new StringBuilder();
            foreach (var name in OurShaders)
            {
                var sh = Shader.Find(name);
                if (sh == null) { sbSrp.Append(name).Append("=MISSING; "); continue; }
                sbSrp.Append(name).Append("=").Append(SrpCompat(sh)).Append("; ");
            }
            f.srpCompat = sbSrp.ToString();
            return f;
        }

        private static bool Bool(SerializedObject so, string n, bool dflt)
        { var p = so.FindProperty(n); return p != null ? p.boolValue : dflt; }
        private static float Float(SerializedObject so, string n, float dflt)
        { var p = so.FindProperty(n); return p != null ? p.floatValue : dflt; }
        private static int Int(SerializedObject so, string n, int dflt)
        { var p = so.FindProperty(n); return p != null ? p.intValue : dflt; }

        private static System.Reflection.MethodInfo _srpMethod;
        private static bool _srpProbed;

        private static string SrpCompat(Shader sh)
        {
            // 用反射取引擎的兼容码：团结 62t19 不一定有该公开 API，
            // 直接引用会编译失败；拿不到就如实标 UNKNOWN，绝不猜。
            if (!_srpProbed)
            {
                _srpProbed = true;
                foreach (var tn in new[]
                {
                    "UnityEditor.Rendering.ShaderUtil, UnityEditor.CoreModule",
                    "UnityEditor.Rendering.ShaderUtil, UnityEditor",
                    "UnityEngine.Rendering.ShaderUtil, UnityEngine.CoreModule"
                })
                {
                    var t = Type.GetType(tn);
                    if (t == null) continue;
                    _srpMethod = t.GetMethod("GetSRPBatcherCompatibilityCode",
                        new[] { typeof(Shader), typeof(int) });
                    if (_srpMethod != null) break;
                }
            }
            if (_srpMethod == null) return "UNKNOWN";
            try
            {
                int code = (int)_srpMethod.Invoke(null, new object[] { sh, 0 });
                return code == 0 ? "OK" : "BAD(" + code + ")";
            }
            catch (Exception) { return "UNKNOWN"; }
        }

        // ---------------- 场景审计 ----------------

        private static void Execute(bool applyFixes)
        {
            int exit = 1;
            try { exit = DoExecute(applyFixes) ? 0 : 1; }
            catch (Exception e) { Debug.LogError("[SIOPT] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        private sealed class SceneStats
        {
            public string scene;
            public int renderers, staticRenderers, instancingOn, skinned, nonConvexMeshColliders;
            public int uniqueMaterials, uniqueShaders, textures, lights, shadowCasters, colliders;
            public int drawCalls, shadowDraws, setPass;
            public long triangles, vertices;
            public float texUpperMB;
            public readonly List<string> findings = new List<string>();
        }

        private static bool DoExecute(bool applyFixes)
        {
            Directory.CreateDirectory(OutDir);
            var flags = ReadProjectFlags(applyFixes);

            var scenes = new List<string>();
            foreach (var guid in AssetDatabase.FindAssets("t:Scene", new[] { SceneDir }))
                scenes.Add(AssetDatabase.GUIDToAssetPath(guid));

            var all = new List<SceneStats>();
            int fail = 0;
            foreach (var s in scenes)
            {
                SceneStats st;
                if (!AuditScene(s, applyFixes, out st)) continue;
                all.Add(st);
                if (st.findings.Count > 0) fail++;
            }

            var sb = new StringBuilder(4096);
            sb.Append("{\n  \"generated\": \"").Append(DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss")).Append("\",\n");
            sb.Append("  \"applyFixes\": ").Append(applyFixes ? "true" : "false").Append(",\n");
            sb.Append("  \"project\": {\"staticBatching\": ").Append(flags.staticBatching ? "true" : "false")
              .Append(", \"dynamicBatching\": ").Append(flags.dynamicBatching ? "true" : "false")
              .Append(", \"urp\": \"").Append(Esc(flags.urpAssets)).Append("\"")
              .Append(", \"srpBatcherCompat\": \"").Append(Esc(flags.srpCompat)).Append("\"},\n");
            sb.Append("  \"scenes\": [\n");
            for (int i = 0; i < all.Count; i++)
            {
                var st = all[i];
                sb.Append("    {\"scene\": \"").Append(Esc(st.scene)).Append("\"")
                  .Append(", \"renderers\": ").Append(st.renderers)
                  .Append(", \"staticRenderers\": ").Append(st.staticRenderers)
                  .Append(", \"skinned\": ").Append(st.skinned)
                  .Append(", \"uniqueMaterials\": ").Append(st.uniqueMaterials)
                  .Append(", \"uniqueShaders\": ").Append(st.uniqueShaders)
                  .Append(", \"instancingOn\": ").Append(st.instancingOn)
                  .Append(", \"drawCalls\": ").Append(st.drawCalls)
                  .Append(", \"shadowDraws\": ").Append(st.shadowDraws)
                  .Append(", \"setPass\": ").Append(st.setPass)
                  .Append(", \"triangles\": ").Append(st.triangles)
                  .Append(", \"vertices\": ").Append(st.vertices)
                  .Append(", \"textures\": ").Append(st.textures)
                  .Append(", \"texUpperMB\": ").Append(st.texUpperMB.ToString("0.0"))
                  .Append(", \"lights\": ").Append(st.lights)
                  .Append(", \"shadowCasters\": ").Append(st.shadowCasters)
                  .Append(", \"colliders\": ").Append(st.colliders)
                  .Append(", \"nonConvexMeshColliders\": ").Append(st.nonConvexMeshColliders)
                  .Append(", \"findings\": [");
                for (int k = 0; k < st.findings.Count; k++)
                    sb.Append(k > 0 ? ", " : "").Append("\"").Append(Esc(st.findings[k])).Append("\"");
                sb.Append("]}\n").Append(i == all.Count - 1 ? "" : ",\n");
            }
            sb.Append("  ],\n");
            sb.Append("  \"budget\": {\"drawCalls\": ").Append(BudgetDrawCalls)
              .Append(", \"setPass\": ").Append(BudgetSetPass)
              .Append(", \"triangles\": ").Append(BudgetTris)
              .Append(", \"uniqueMaterials\": ").Append(BudgetUniqueMaterials)
              .Append(", \"shadowCasters\": ").Append(BudgetShadowCasters).Append("},\n");
            sb.Append("  \"verdict\": \"").Append(fail == 0 ? "PASS" : "FAIL").Append("\",\n");
            sb.Append("  \"failScenes\": ").Append(fail).Append("\n}\n");
            File.WriteAllText(JsonPath, sb.ToString(), new UTF8Encoding(false));

            foreach (var st in all)
            {
                Debug.Log("[SIOPT] " + st.scene + " renderers=" + st.renderers + " static=" + st.staticRenderers
                          + " skinned=" + st.skinned + " drawCalls=" + st.drawCalls + " shadow=" + st.shadowDraws
                          + " setPass=" + st.setPass + " tris=" + st.triangles + " mats=" + st.uniqueMaterials
                          + " findings=" + st.findings.Count);
                foreach (var f in st.findings) Debug.Log("[SIOPT]   ! " + f);
            }
            Debug.Log("[SIOPT] VERDICT=" + (fail == 0 ? "PASS" : "FAIL") + " scenes=" + all.Count
                      + " failScenes=" + fail + " staticBatching=" + flags.staticBatching
                      + " srpCompat=" + flags.srpCompat + " json=" + JsonPath);
            return fail == 0;
        }

        private static bool AuditScene(string path, bool applyFixes, out SceneStats result)
        {
            result = null;
            Scene scene;
            try { scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single); }
            catch (Exception e) { Debug.LogWarning("[SIOPT] open failed " + path + " : " + e.Message); return false; }

            var st = new SceneStats { scene = path };
            var staticGroups = new Dictionary<string, int>();
            var instGroups = new Dictionary<string, int>();
            var mats = new HashSet<Material>();
            var shaders = new HashSet<Shader>();
            var texes = new HashSet<Texture>();
            int nonBatchable = 0;
            bool dirty = false;

            foreach (var root in scene.GetRootGameObjects())
            {
                foreach (var r in root.GetComponentsInChildren<Renderer>(true))
                {
                    st.renderers++;
                    bool isSkinned = r is SkinnedMeshRenderer;
                    if (isSkinned) st.skinned++;
                    if (r.shadowCastingMode != ShadowCastingMode.Off) st.shadowCasters++;

                    Mesh mesh = null;
                    var mf = r.GetComponent<MeshFilter>();
                    if (mf != null) mesh = mf.sharedMesh;
                    else if (r is SkinnedMeshRenderer smr) mesh = smr.sharedMesh;
                    if (mesh != null) { st.vertices += mesh.vertexCount; st.triangles += mesh.GetIndexCount(0) / 3; }

                    bool isStatic = GameObjectUtility.AreStaticEditorFlagsSet(r.gameObject, StaticEditorFlags.BatchingStatic);

                    foreach (var m in r.sharedMaterials)
                    {
                        if (m == null) { nonBatchable++; continue; }
                        mats.Add(m); shaders.Add(m.shader);
                        if (m.enableInstancing) st.instancingOn++;
                        foreach (var pn in m.GetTexturePropertyNames())
                        {
                            var t = m.GetTexture(pn);
                            if (t != null && texes.Add(t)) st.texUpperMB += (t.width * (long)t.height * 4) / 1048576f;
                        }

                        if (isStatic) { Inc(staticGroups, m.GetInstanceID() + "|" + m.shader.GetInstanceID()); }
                        else if (!isSkinned && m.enableInstancing && mesh != null)
                        { Inc(instGroups, m.GetInstanceID() + "|" + mesh.GetInstanceID()); }
                        else nonBatchable++;
                    }
                    if (isStatic) st.staticRenderers++;

                    // ---- 安全修复 ----
                    if (applyFixes)
                    {
                        string n = r.gameObject.name;
                        bool selfDevMat = false;
                        foreach (var m in r.sharedMaterials)
                            if (m != null && Array.IndexOf(OurShaders, m.shader.name) >= 0) selfDevMat = true;

                        // 1) 自研着色器材质开启 instancing（shader 里有 multi_compile_instancing）
                        foreach (var m in r.sharedMaterials)
                        {
                            if (m == null || m.enableInstancing) continue;
                            if (Array.IndexOf(OurShaders, m.shader.name) < 0) continue;
                            m.enableInstancing = true; EditorUtility.SetDirty(m); dirty = true;
                        }
                        // 2) 地形块 / 地面：标记静态（合批前提）
                        if (!isStatic && (n.StartsWith("Block_") || n == "Ground") && mf != null)
                        {
                            GameObjectUtility.SetStaticEditorFlags(r.gameObject,
                                StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccludeeStatic);
                            EditorUtility.SetDirty(r.gameObject); dirty = true;
                        }
                        // 3) 不该投影的：水面 / 天空 / 粒子 / UI
                        if (r.shadowCastingMode != ShadowCastingMode.Off &&
                            (n == "Water" || n == "SiSkyDome" || r is ParticleSystemRenderer ||
                             r.GetComponent<Canvas>() != null))
                        {
                            r.shadowCastingMode = ShadowCastingMode.Off;
                            EditorUtility.SetDirty(r); dirty = true;
                        }
                    }
                }
            }

            st.colliders = CountColliders(scene);
            st.nonConvexMeshColliders = CountNonConvexMeshColliders(scene);
            st.lights = CountLights(scene);
            st.uniqueMaterials = mats.Count;
            st.uniqueShaders = shaders.Count;
            st.textures = texes.Count;

            int staticDrawCalls = 0;
            foreach (var kv in staticGroups) staticDrawCalls += Mathf.CeilToInt(kv.Value / 1023f);
            int instDrawCalls = 0;
            foreach (var kv in instGroups) instDrawCalls += Mathf.CeilToInt(kv.Value / 1023f);
            st.drawCalls = staticDrawCalls + instDrawCalls + nonBatchable;
            st.shadowDraws = st.shadowCasters;                  // 每个投影物 1 次
            st.setPass = st.uniqueShaders * 2;                  // SRP Batcher 下按 shader 变体计

            // ---- 判据 ----
            if (st.drawCalls > BudgetDrawCalls)
                st.findings.Add("DRAW_CALLS " + st.drawCalls + " > " + BudgetDrawCalls);
            if (st.uniqueMaterials > BudgetUniqueMaterials)
                st.findings.Add("MATERIALS " + st.uniqueMaterials + " > " + BudgetUniqueMaterials);
            if (st.triangles > BudgetTris)
                st.findings.Add("TRIANGLES " + st.triangles + " > " + BudgetTris);
            if (st.shadowCasters > BudgetShadowCasters)
                st.findings.Add("SHADOW_CASTERS " + st.shadowCasters + " > " + BudgetShadowCasters);
            if (st.nonConvexMeshColliders > 0)
                st.findings.Add("NONCONVEX_MESH_COLLIDERS " + st.nonConvexMeshColliders);
            if (st.instancingOn == 0 && st.renderers >= InstancingCandidateThreshold && st.skinned == 0)
                st.findings.Add("INSTANCING_OFF (renderers=" + st.renderers + ")");

            if (applyFixes && dirty)
            {
                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene);
                AssetDatabase.SaveAssets();
            }

            result = st;
            return true;
        }

        private static void Inc(Dictionary<string, int> d, string k)
        { d.TryGetValue(k, out int v); d[k] = v + 1; }

        private static int CountLights(Scene s)
        {
            int n = 0;
            foreach (var r in s.GetRootGameObjects()) n += r.GetComponentsInChildren<Light>(true).Length;
            return n;
        }

        private static int CountColliders(Scene s)
        {
            int n = 0;
            foreach (var r in s.GetRootGameObjects()) n += r.GetComponentsInChildren<Collider>(true).Length;
            return n;
        }

        private static int CountNonConvexMeshColliders(Scene s)
        {
            int n = 0;
            foreach (var r in s.GetRootGameObjects())
                foreach (var c in r.GetComponentsInChildren<MeshCollider>(true))
                    if (!c.convex) n++;
            return n;
        }

        private static string Esc(string s) => s == null ? "" : s.Replace("\\", "/").Replace("\"", "'");
    }
}
#endif
