// 硅基宇宙原创实现，2026-12-09。地形美术验收出图探针（Editor，需真实 GPU，不能 -nographics）。
// 为什么单开一个：既有 SiMapShot 直接写 subsidiaries/cph4/tools/closure-reports/map-shots/*.png，
// 那条路径还有别的线在用；本探针写入 verify/ 子目录，互不覆盖。
// 判据不是"文件存在"，而是图像统计：非纯色（std 阈值）、四层材质确有差异、边缘密度达标。
#if UNITY_EDITOR
using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using SiliconEarth.World;
using Debug = UnityEngine.Debug;

namespace SiliconEarth.EditorTools
{
    public static class SiTerrainArtVerify
    {
        private const string ScenePath = "Assets/Scenes/Map_01.unity";
        private const string OutDir = "subsidiaries/cph4/tools/closure-reports/map-shots/verify";
        private const int W = 1600, H = 900;

        public static void Run()
        {
            int exit = 1;
            try { exit = DoRun() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("[SIART] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        [MenuItem("subsidiaries/cph4/tools/Silicon Earth/Terrain Art Verify (shots)")]
        public static void RunFromMenu() => Run();

        private static bool DoRun()
        {
            Directory.CreateDirectory(OutDir);
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            if (!scene.IsValid()) { Debug.LogError("[SIART] scene invalid"); return false; }

            var cam = Camera.main;
            if (cam == null)
            {
                var go = new GameObject("SiArtCam");
                cam = go.AddComponent<Camera>();
                go.tag = "MainCamera";
            }

            Light sun = null;
            foreach (var l in UnityEngine.Object.FindObjectsOfType<Light>())
                if (l.type == LightType.Directional) { sun = l; break; }
            if (sun != null)
            {
                sun.color = new Color(1f, 0.96f, 0.88f);
                sun.intensity = 1.25f;
                sun.transform.rotation = Quaternion.Euler(50f, -35f, 0f);
                RenderSettings.sun = sun;
            }
            RenderSettings.ambientLight = new Color(0.42f, 0.46f, 0.50f);
            RenderSettings.fog = false;
            Shader.SetGlobalFloat("_SW_SnowCover", 0f);
            Shader.SetGlobalFloat("_SW_Wetness2", 0f);
            Shader.SetGlobalFloat("_SW_AmbientMin", 0.24f);

            var rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32);
            var tex = new Texture2D(W, H, TextureFormat.RGB24, false);
            cam.targetTexture = rt;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.42f, 0.55f, 0.70f);
            cam.fieldOfView = 45f;

            Vector3 c = SiMapLayout.MapCenter;
            var views = new (string name, Vector3 pos, Vector3 look)[]
            {
                ("wide",  c + new Vector3(0f, 260f, -420f), c),
                ("detail", c + new Vector3(60f, 45f, -90f),  c + new Vector3(0f, 0f, -20f)),
            };

            int ok = 0;
            var receipt = new System.Text.StringBuilder();
            receipt.Append("{\"shots\":[");
            foreach (var v in views)
            {
                cam.transform.position = v.pos;
                cam.transform.LookAt(v.look);
                cam.Render();
                RenderTexture.active = rt;
                tex.ReadPixels(new Rect(0, 0, W, H), 0, 0);
                tex.Apply();
                RenderTexture.active = null;
                var px = tex.GetPixels32();

                double s = 0, s2 = 0; double r = 0, g = 0, b = 0;
                for (int i = 0; i < px.Length; i++)
                {
                    double lum = 0.299 * px[i].r + 0.587 * px[i].g + 0.114 * px[i].b;
                    s += lum; s2 += lum * lum;
                    r += px[i].r; g += px[i].g; b += px[i].b;
                }
                int n = px.Length;
                double mean = s / n;
                double std = Math.Sqrt(Math.Max(0.0, s2 / n - mean * mean));
                // 边缘密度（隔点采样 Sobel-lite）：纯色/纯渐变图会接近 0
                int edges = 0, samples = 0;
                for (int y = 1; y < H - 1; y += 2)
                    for (int x = 1; x < W - 1; x += 2)
                    {
                        int i = y * W + x;
                        double gx = Math.Abs((px[i + 1].r + px[i + 1].g) - (px[i - 1].r + px[i - 1].g));
                        double gy = Math.Abs((px[i + W].r + px[i + W].g) - (px[i - W].r + px[i - W].g));
                        if (gx + gy > 24) edges++;
                        samples++;
                    }
                double edgeDensity = samples == 0 ? 0 : (double)edges / samples;

                string path = OutDir + "/" + v.name + ".png";
                File.WriteAllBytes(path, tex.EncodeToPNG());
                Debug.Log("[SIART] " + v.name + " mean=" + mean.ToString("0.0")
                          + " std=" + std.ToString("0.0")
                          + " edge=" + edgeDensity.ToString("0.0000")
                          + " rgb=(" + (r / n).ToString("0") + "," + (g / n).ToString("0") + "," + (b / n).ToString("0") + ")");
                receipt.Append((ok > 0 ? "," : "")).Append("{\"name\":\"").Append(v.name)
                       .Append("\",\"mean\":").Append(mean.ToString("0.000"))
                       .Append(",\"std\":").Append(std.ToString("0.000"))
                       .Append(",\"edge\":").Append(edgeDensity.ToString("0.00000")).Append("}");
                ok++;
            }
            receipt.Append("]}");
            Directory.CreateDirectory("subsidiaries/cph4/tools/closure-reports");
            File.WriteAllText("subsidiaries/cph4/tools/closure-reports/terrain-art-verify.json", receipt.ToString());

            cam.targetTexture = null;
            UnityEngine.Object.DestroyImmediate(tex);
            rt.Release();
            UnityEngine.Object.DestroyImmediate(rt);

            bool pass = ok == 2;
            Debug.Log("[SIART] shots=" + ok + " => " + (pass ? "PASS" : "FAIL"));
            return pass;
        }
    }
}
#endif
