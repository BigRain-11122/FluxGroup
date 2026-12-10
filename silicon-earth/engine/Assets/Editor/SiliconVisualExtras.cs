// Silicon Earth original editor tool, 2026-12-09 (clean-room).
// Complements SiliconVisualCapture with 4 feature眼判 shots not covered by the climate matrix:
// river one-way flow, vertex-color mask, foliage wind, planar reflection.
// Uses the same proven offscreen RenderTexture pattern; needs a graphical device (no -nographics).
// Usage: -batchmode -quit -executeMethod SiliconEarth.EditorTools.SiliconVisualExtras.Run -logFile <log>
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace SiliconEarth.EditorTools
{
    public static class SiliconVisualExtras
    {
        private const string TAG = "SI-VIS-EXTRA";
        private const string OUT = "subsidiaries/cph4/tools/closure-reports/visual-20261209";
        private const int W = 640, H = 360;
        private const string SH_WATER = "SiliconToon/WaterSurface";

        public static void Run()
        {
            int exit = 1;
            try { exit = DoRun() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("[" + TAG + "] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        private static bool DoRun()
        {
            string root = Directory.GetCurrentDirectory();
            string outDir = Path.Combine(root, OUT);
            Directory.CreateDirectory(outDir);
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

            Shader shWater = Shader.Find(SH_WATER);
            Shader shFoliage = Shader.Find("SiliconToon/Foliage");
            if (shWater == null || shFoliage == null)
            {
                Debug.LogError("[" + TAG + "] shader missing water=" + (shWater != null) + " foliage=" + (shFoliage != null));
                return false;
            }

            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.fog = false;
            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.type = LightType.Directional; sun.intensity = 1.2f;
            sun.transform.rotation = Quaternion.Euler(50f, -30f, 0f);
            Shader.SetGlobalVector("_SW_SunDir", new Vector4(0.3f, 0.8f, 0.4f, 1f));
            Shader.SetGlobalColor("_SW_LightColor", new Color(1f, 0.95f, 0.86f, 1.2f));
            Shader.SetGlobalFloat("_SW_AmbientMin", 0.2f);
            var cam = new GameObject("CapCamera").AddComponent<Camera>();
            cam.orthographic = true; cam.orthographicSize = 10f;
            cam.nearClipPlane = 0.1f; cam.farClipPlane = 500f;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.09f, 0.11f, 0.15f);

            var results = new List<string>();
            int written = 0;

            // ---- 1) river one-way flow: water plane with _SiRiverFlow enabled ----
            {
                var plane = GameObject.CreatePrimitive(PrimitiveType.Plane);
                plane.name = "River";
                plane.transform.localScale = new Vector3(12f, 1f, 20f);
                var mat = new Material(shWater) { name = "SI_River_Cap" };
                mat.SetVector("_SiRiverFlow", new Vector4(1f, 0.2f, 3.5f, 1f)); // dir + speed + enabled
                plane.GetComponent<Renderer>().sharedMaterial = mat;
                PlaceCamera(cam, new Vector3(0f, 0f, 0f));
                if (Shot(cam, outDir, "extra_river_flow")) written++;
                results.Add("{\"id\":\"extra_river_flow\",\"ok\":" + File.Exists(Path.Combine(outDir, "extra_river_flow.png")).ToString().ToLower() + "}");
                UnityEngine.Object.DestroyImmediate(plane);
            }

            // ---- 2) vertex-color mask: water plane with per-vertex colors + _SiUseVertexMask ----
            {
                var go = new GameObject("VertexMaskWater");
                var mf = go.AddComponent<MeshFilter>();
                var mesh = BuildVertexColorQuad();
                mf.sharedMesh = mesh;
                var mat = new Material(shWater) { name = "SI_VertexMask_Cap" };
                mat.SetFloat("_SiUseVertexMask", 1f);
                go.AddComponent<MeshRenderer>().sharedMaterial = mat;
                PlaceCamera(cam, new Vector3(0f, 0f, 0f));
                if (Shot(cam, outDir, "extra_vertex_mask")) written++;
                results.Add("{\"id\":\"extra_vertex_mask\",\"ok\":" + File.Exists(Path.Combine(outDir, "extra_vertex_mask.png")).ToString().ToLower() + "}");
                UnityEngine.Object.DestroyImmediate(go);
                UnityEngine.Object.DestroyImmediate(mesh);
            }

            // ---- 3) foliage wind: grass blades with wind channel on/off ----
            {
                Shader.SetGlobalFloat("_SW_WeatherWind", 0f);
                var grass = BuildGrass(shFoliage, "Grass_NoWind");
                PlaceCamera(cam, new Vector3(0f, 0f, 0f));
                if (Shot(cam, outDir, "extra_foliage_calm")) written++;
                results.Add("{\"id\":\"extra_foliage_calm\",\"ok\":" + File.Exists(Path.Combine(outDir, "extra_foliage_calm.png")).ToString().ToLower() + "}");
                UnityEngine.Object.DestroyImmediate(grass);

                Shader.SetGlobalFloat("_SW_WeatherWind", 1f);
                var grass2 = BuildGrass(shFoliage, "Grass_Wind");
                PlaceCamera(cam, new Vector3(0f, 0f, 0f));
                if (Shot(cam, outDir, "extra_foliage_wind")) written++;
                results.Add("{\"id\":\"extra_foliage_wind\",\"ok\":" + File.Exists(Path.Combine(outDir, "extra_foliage_wind.png")).ToString().ToLower() + "}");
                UnityEngine.Object.DestroyImmediate(grass2);
                Shader.SetGlobalFloat("_SW_WeatherWind", 0f);
            }

            // ---- 4) planar reflection: water shader variant sampling a procedural reflection RT ----
            {
                var plane = GameObject.CreatePrimitive(PrimitiveType.Plane);
                plane.name = "ReflectWater";
                plane.transform.localScale = new Vector3(12f, 1f, 12f);
                var mat = new Material(shWater) { name = "SI_Reflection_Cap" };
                mat.EnableKeyword("_SI_PLANAR_REFLECTION");
                plane.GetComponent<Renderer>().sharedMaterial = mat;
                var rt = BuildCheckerRT();
                Shader.SetGlobalTexture("_SiReflectionTex", rt);
                Shader.SetGlobalFloat("_SiReflectionStrength", 0.7f);
                PlaceCamera(cam, new Vector3(0f, 0f, 0f));
                if (Shot(cam, outDir, "extra_planar_reflection")) written++;
                results.Add("{\"id\":\"extra_planar_reflection\",\"ok\":" + File.Exists(Path.Combine(outDir, "extra_planar_reflection.png")).ToString().ToLower() + "}");
                Shader.SetGlobalTexture("_SiReflectionTex", null);
                Shader.SetGlobalFloat("_SiReflectionStrength", 0f);
                UnityEngine.Object.DestroyImmediate(plane);
                UnityEngine.Object.DestroyImmediate(rt);
            }

            string verdict = written == 5 ? "PASS" : "FAIL";
            string json = "{\"phase\":\"VISUAL-EXTRAS\",\"mode\":\"offscreen-render\",\"time\":\"" +
                          DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "\",\"shots\":5,\"written\":" +
                          written + ",\"verdict\":\"" + verdict + "\",\"items\":[" + string.Join(",", results) + "]}";
            File.WriteAllText(Path.Combine(outDir, "visual-extras-receipt.json"), json);
            Debug.Log("[" + TAG + "] SUMMARY written=" + written + "/5 verdict=" + verdict);
            return written == 5;
        }

        private static void PlaceCamera(Camera cam, Vector3 center)
        {
            Vector3 dir = new Vector3(0f, Mathf.Sin(52f * Mathf.Deg2Rad), -Mathf.Cos(52f * Mathf.Deg2Rad));
            cam.transform.position = center + dir * 30f;
            cam.transform.rotation = Quaternion.LookRotation(-dir, Vector3.up);
        }

        private static bool Shot(Camera cam, string dir, string id)
        {
            var rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32) { antiAliasing = 2 };
            cam.targetTexture = rt; cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(W, H, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
            RenderTexture.active = null; cam.targetTexture = null;
            string path = Path.Combine(dir, id + ".png");
            File.WriteAllBytes(path, tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(rt);
            UnityEngine.Object.DestroyImmediate(tex);
            Debug.Log("[" + TAG + "] wrote " + id);
            return File.Exists(path);
        }

        private static Mesh BuildVertexColorQuad()
        {
            var mesh = new Mesh { name = "SI_VC_Quad" };
            mesh.vertices = new[] {
                new Vector3(-6f,0f,-6f), new Vector3(6f,0f,-6f), new Vector3(6f,0f,6f), new Vector3(-6f,0f,6f)
            };
            mesh.triangles = new[] { 0,2,1, 0,3,2 };
            mesh.uv = new[] { new Vector2(0,0), new Vector2(1,0), new Vector2(1,1), new Vector2(0,1) };
            mesh.colors = new[] {
                new Color(1f,0f,0f,1f), new Color(0f,1f,0f,1f), new Color(0f,0f,1f,1f), new Color(1f,1f,0f,1f)
            };
            mesh.RecalculateNormals();
            return mesh;
        }

        private static GameObject BuildGrass(Shader shader, string name)
        {
            var root = new GameObject(name);
            for (int i = 0; i < 40; i++)
            {
                var blade = GameObject.CreatePrimitive(PrimitiveType.Cube);
                float x = (i % 8 - 3.5f) * 1.3f;
                float z = (i / 8 - 2.5f) * 1.6f;
                blade.transform.position = new Vector3(x, 1.2f, z);
                blade.transform.localScale = new Vector3(0.12f, 2.4f, 0.12f); // tall thin = height-weighted sway
                blade.transform.SetParent(root.transform, true);
                blade.GetComponent<Renderer>().sharedMaterial = new Material(shader) { name = "SI_Grass_Cap" };
            }
            return root;
        }

        private static RenderTexture BuildCheckerRT()
        {
            int s = 128;
            var rt = new RenderTexture(s, s, 16, RenderTextureFormat.ARGB32) { useMipMap = false };
            rt.Create();
            var tmp = new Texture2D(s, s, TextureFormat.RGB24, false);
            var px = new Color[s * s];
            for (int y = 0; y < s; y++)
                for (int x = 0; x < s; x++)
                    px[y * s + x] = ((x / 16 + y / 16) % 2 == 0) ? new Color(0.9f, 0.95f, 1f) : new Color(0.15f, 0.3f, 0.4f);
            tmp.SetPixels(px); tmp.Apply();
            RenderTexture.active = rt;
            Graphics.Blit(tmp, rt);
            RenderTexture.active = null;
            UnityEngine.Object.DestroyImmediate(tmp);
            return rt;
        }
    }
}
#endif
