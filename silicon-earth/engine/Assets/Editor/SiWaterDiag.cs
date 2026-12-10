// 临时诊断探针（诊断用，收尾时删除）。硅基世界原创。
#if UNITY_EDITOR
using System;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Debug = UnityEngine.Debug;

namespace SiliconEarth.EditorTools
{
    public static class SiWaterDiag
    {
        public static void Run()
        {
            int exit = 1;
            try { exit = DoRun() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("[SIWDIAG] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        private static bool DoRun()
        {
            var sb = new StringBuilder();
            sb.AppendLine("[SIWDIAG] ==== START ====");

            // ---------- 1) 地形网格的水下深度分布 ----------
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(SiliconEarth.World.SiMapLayout.MapMeshPath);
            if (mesh == null) { sb.AppendLine("[SIWDIAG] MESH NULL"); }
            else
            {
                var v = mesh.vertices;
                const float WL = -0.35f;
                int below = 0;
                var depths = new System.Collections.Generic.List<float>(v.Length);
                float minY = float.MaxValue, maxY = float.MinValue;
                for (int i = 0; i < v.Length; i++)
                {
                    if (v[i].y < minY) minY = v[i].y;
                    if (v[i].y > maxY) maxY = v[i].y;
                    if (v[i].y < WL) { below++; depths.Add(WL - v[i].y); }
                }
                sb.AppendLine("[SIWDIAG] MESH verts=" + v.Length + " minY=" + minY.ToString("F3") + " maxY=" + maxY.ToString("F3"));
                sb.AppendLine("[SIWDIAG] UNDERWATER verts=" + below + " pct=" + (100.0 * below / Math.Max(1, v.Length)).ToString("F1"));
                if (below > 0)
                {
                    depths.Sort();
                    float P(float q) => depths[Mathf.Clamp((int)(q * (depths.Count - 1)), 0, depths.Count - 1)];
                    sb.AppendLine("[SIWDIAG] DEPTH_M p01=" + P(0.01f).ToString("F3") + " p10=" + P(0.10f).ToString("F3") +
                                  " p25=" + P(0.25f).ToString("F3") + " p50=" + P(0.50f).ToString("F3") +
                                  " p75=" + P(0.75f).ToString("F3") + " p90=" + P(0.90f).ToString("F3") +
                                  " p99=" + P(0.99f).ToString("F3"));
                    int b1 = 0, b2 = 0, b3 = 0;
                    for (int i = 0; i < depths.Count; i++)
                    {
                        if (depths[i] < 0.45f) b1++;
                        else if (depths[i] < 1.6f) b2++;
                        else b3++;
                    }
                    sb.AppendLine("[SIWDIAG] BANDS [0,0.45)=" + b1 + " [0.45,1.6)=" + b2 + " [1.6,inf)=" + b3);
                }
            }

            // ---------- 2) URP 资产 ----------
            var rp = GraphicsSettings.currentRenderPipeline as UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset;
            if (rp == null) sb.AppendLine("[SIWDIAG] URP ASSET NULL");
            else sb.AppendLine("[SIWDIAG] URP name=" + rp.name + " depthTex=" + rp.supportsCameraDepthTexture +
                               " opaqueTex=" + rp.supportsCameraOpaqueTexture + " msaa=" + rp.msaaSampleCount +
                               " hdr=" + rp.supportsHDR + " renderer=" + rp.scriptableRenderer.GetType().Name);

            // ---------- 3) 场景水面材质 ----------
            EditorSceneManager.OpenScene("Assets/Scenes/Map_01.unity", OpenSceneMode.Single);
            var go = GameObject.Find("Water");
            if (go == null) sb.AppendLine("[SIWDIAG] WATER GO NULL");
            else
            {
                var mr = go.GetComponent<MeshRenderer>();
                var mf = go.GetComponent<MeshFilter>();
                sb.AppendLine("[SIWDIAG] WATER layer=" + go.layer + " mesh=" + (mf != null && mf.sharedMesh != null ? mf.sharedMesh.name + " verts=" + mf.sharedMesh.vertexCount : "?"));
                var mat = mr != null ? mr.sharedMaterial : null;
                if (mat == null) sb.AppendLine("[SIWDIAG] WATER MAT NULL");
                else
                {
                    sb.AppendLine("[SIWDIAG] MAT name=" + mat.name + " shader=" + mat.shader.name + " queue=" + mat.renderQueue +
                                  " passCount=" + mat.passCount + " isSupported=" + mat.shader.isSupported);
                    var kw = mat.shaderKeywords;
                    sb.AppendLine("[SIWDIAG] KEYWORDS n=" + kw.Length + " [" + string.Join(",", kw) + "]");
                    int pc = mat.shader.GetPropertyCount();
                    for (int i = 0; i < pc; i++)
                    {
                        var nm = mat.shader.GetPropertyName(i);
                        var ty = mat.shader.GetPropertyType(i);
                        if (ty == UnityEngine.Rendering.ShaderPropertyType.Color)
                        {
                            var c = mat.GetColor(nm);
                            sb.AppendLine("[SIWDIAG] P " + nm + " = C(" + c.r.ToString("F3") + "," + c.g.ToString("F3") + "," + c.b.ToString("F3") + ")");
                        }
                        else if (ty == UnityEngine.Rendering.ShaderPropertyType.Float || ty == UnityEngine.Rendering.ShaderPropertyType.Range)
                        {
                            sb.AppendLine("[SIWDIAG] P " + nm + " = " + mat.GetFloat(nm).ToString("F4"));
                        }
                        else if (ty == UnityEngine.Rendering.ShaderPropertyType.Texture)
                        {
                            var t = mat.GetTexture(nm);
                            sb.AppendLine("[SIWDIAG] P " + nm + " = TEX " + (t == null ? "<null>" : t.name));
                        }
                    }
                }
            }

            // ---------- 4) 全局量 ----------
            var sunDir = Shader.GetGlobalVector("_SW_SunDir");
            var lightCol = Shader.GetGlobalColor("_SW_LightColor");
            sb.AppendLine("[SIWDIAG] G _SW_SunDir=" + sunDir.ToString("F3") + " _SW_LightColor=" + lightCol.ToString("F3") +
                          " _SiWaveHeight=" + Shader.GetGlobalFloat("_SiWaveHeight").ToString("F3") +
                          " _SiWaveSpan=" + Shader.GetGlobalFloat("_SiWaveSpan").ToString("F3") +
                          " _SW_FogDensity=" + Shader.GetGlobalFloat("_SW_FogDensity").ToString("F3"));

            int lights = 0;
            foreach (var l in UnityEngine.Object.FindObjectsOfType<Light>()) if (l.type == LightType.Directional) lights++;
            sb.AppendLine("[SIWDIAG] DIRECTIONAL_LIGHTS=" + lights);
            sb.AppendLine("[SIWDIAG] ==== END ====");
            Debug.Log(sb.ToString());
            return true;
        }
    }
}
#endif
