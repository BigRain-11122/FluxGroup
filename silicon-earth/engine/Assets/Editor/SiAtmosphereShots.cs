#if UNITY_EDITOR
// 硅基世界原创编辑器工具，2026-12-10。大气栈离屏取证：真场景 + 四个时点 + 世界天气取样。
// 复用已验证的 RenderTexture + cam.Render() 批处理范式（SiliconVisualCapture 同源），不依赖 GUI 窗口。
// 关键纪律：天气不抽签——只在快照给出的九区里挑已有对应天气的区来拍。
// 用法：-batchmode -executeMethod SiAtmosphereShots.Run -logFile <log>
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using SiliconEarth.Weather;

namespace SiliconEarth.EditorTools
{
    public static class SiAtmosphereShots
    {
        const string TAG = "SI-SHOT";
        const string ScenePath = "Assets/Scenes/SiliconEarth_Main.unity";
        const string OUT = "subsidiaries/cph4/tools/closure-reports/atmosphere-20261210";
        const int W = 1600, H = 900;

        public static void Run()
        {
            int exit = 1;
            try { exit = DoRun() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("[" + TAG + "] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        static bool DoRun()
        {
            string root = Directory.GetCurrentDirectory();
            string dir = Path.Combine(root, OUT);
            Directory.CreateDirectory(dir);

            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

            var cam = Camera.main;
            if (cam == null) cam = UnityEngine.Object.FindObjectOfType<Camera>();
            if (cam == null) { Debug.LogError("[" + TAG + "] 场景里没有相机"); return false; }

            FrameCity(cam);

            // URP 相机的后处理默认是关的：不开它，Volume（我们的四相位档 + 卡通收口）全部被跳过，
            // 画面看起来"没改过"。本轮实测就是栽在这里。
            var camData = cam.GetUniversalAdditionalCameraData();
            camData.renderPostProcessing = true;
            Debug.Log("[" + TAG + "] camera postProcessing=" + camData.renderPostProcessing +
                      " volumeMask=" + camData.volumeLayerMask.value);

            var atmo = UnityEngine.Object.FindObjectOfType<SiWorldAtmosphere>();
            if (atmo == null) { Debug.LogError("[" + TAG + "] 场景里没有 SiWorldAtmosphere，先跑 SiAtmosphereSetup"); return false; }

            // 关掉旧宿主（若有）避免两个写者抢全局：以场景保存状态为准，这里只兜底。
            atmo.publishGlobals = true;
            atmo.autoAdvance = false;
            atmo.Reload();

            Debug.Log(string.Format("[{0}] scene={1} day={2} season={3} hasWeather={4} cozy={5}",
                TAG, scene.name, atmo.WorldDay, atmo.SeasonName, atmo.HasWorldWeather,
                UnityEngine.Object.FindObjectOfType<DistantLands.Cozy.CozyWeather>() != null));

            var rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32) { antiAliasing = 1 };
            rt.Create();
            var prevTarget = cam.targetTexture;
            cam.targetTexture = rt;

            var shots = new List<(string id, float hour, string region)>
            {
                ("t06_dawn", 6f, atmo.regionId),
                ("t09_morning", 9f, atmo.regionId),
                ("t12_noon", 12f, atmo.regionId),
                ("t18_dusk", 18f, atmo.regionId),
                ("t00_night", 0f, atmo.regionId),
            };

            // 世界天气取样：挑快照里"本来就"有雨/雪/雾/雷的区，不自己造天气。
            if (atmo.Weather != null && atmo.Weather.regions != null)
            {
                string[] wanted = { "rain", "snow", "fog", "storm", "cloudy" };
                foreach (string kind in wanted)
                {
                    foreach (var region in atmo.Weather.regions)
                    {
                        if (region != null && region.kind == kind)
                        {
                            shots.Add(("weather_" + kind + "_" + region.region, 15f, region.region));
                            break;
                        }
                    }
                }
            }

            int ok = 0, fail = 0;
            foreach (var shot in shots)
            {
                atmo.SetRegion(shot.region);
                atmo.SetHour(shot.hour);
                UnityEngine.Object.FindObjectOfType<SiAtmosphereVolumeDriver>()?.SendMessage("Update", SendMessageOptions.DontRequireReceiver);
                // COZY 在自己 Update 里读时间；批处理下手工催一次，让天空跟上注入的小时。
                var cozy = UnityEngine.Object.FindObjectOfType<DistantLands.Cozy.CozyWeather>();
                if (cozy != null) cozy.transform.position = cam.transform.position;
                cam.Render();
                Canvas.ForceUpdateCanvases();

                var tex = RenderTexture.active;
                RenderTexture.active = rt;
                var tex2d = new Texture2D(W, H, TextureFormat.RGB24, false);
                tex2d.ReadPixels(new Rect(0, 0, W, H), 0, 0);
                tex2d.Apply();
                RenderTexture.active = tex;

                byte[] png = tex2d.EncodeToPNG();
                string file = Path.Combine(dir, shot.id + ".png");
                File.WriteAllBytes(file, png);
                float mean, deviation;
                Moments(tex2d, out mean, out deviation);
                Debug.Log(string.Format("[{0}] {1} hour={2} region={3} kind={4} luma={5:F4} sd={6:F4} bytes={7}",
                    TAG, shot.id, shot.hour, shot.region, atmo.Region != null ? atmo.Region.kind : "?",
                    mean, deviation, png.Length));
                UnityEngine.Object.DestroyImmediate(tex2d);
                // 方差判据：整屏天空色（或全黑）标准差≈0，那不算拍到了城市。
                // 本条是负控——没有它，上一轮"相机在地下"的 6 张空图会被判 PASS（假绿）。
                if (png.Length > 20000 && mean > 0.01f && deviation > 0.02f) ok++; else fail++;
            }

            cam.targetTexture = prevTarget;
            rt.Release();
            UnityEngine.Object.DestroyImmediate(rt);

            string report = Path.Combine(dir, "report.json");
            File.WriteAllText(report, "{\"phase\":\"ATMOSPHERE-SHOTS\",\"day\":" + atmo.WorldDay +
                ",\"season\":\"" + atmo.SeasonName + "\",\"ok\":" + ok + ",\"fail\":" + fail +
                ",\"verdict\":\"" + (fail == 0 ? "PASS" : "FAIL") + "\"}");
            Debug.Log("[" + TAG + "] SUMMARY ok=" + ok + " fail=" + fail + " dir=" + dir +
                      " VERDICT=" + (fail == 0 ? "PASS" : "FAIL"));
            return fail == 0;
        }

        /// <summary>
        /// 按街区包围盒取景：透视 34° 垂直 FOV / 56° 俯角（CAMERA-DECISION-v2 定值）。
        /// 批处理相机不会自己找构图，不框住街区就只能拍到空水面。
        /// </summary>
        static void FrameCity(Camera cam)
        {
            var blocks = new List<Renderer>();
            foreach (var r in UnityEngine.Object.FindObjectsOfType<Renderer>())
            {
                if (r == null || r.name == null) continue;
                if (r.name.StartsWith("Block_") || r.name.StartsWith("Ground")) blocks.Add(r);
            }
            if (blocks.Count == 0)
            {
                Debug.LogWarning("[" + TAG + "] 没找到 Block_*/Ground 渲染体，相机保持原位");
                return;
            }
            Bounds bounds = blocks[0].bounds;
            for (int i = 1; i < blocks.Count; i++) bounds.Encapsulate(blocks[i].bounds);

            cam.orthographic = false;
            cam.fieldOfView = 34f;
            cam.nearClipPlane = 0.3f;
            cam.farClipPlane = 2000f;

            float radius = Mathf.Max(1f, bounds.extents.magnitude);
            float pitch = 56f * Mathf.Deg2Rad;
            float distance = radius / Mathf.Tan(17f * Mathf.Deg2Rad) * 1.05f;
            // 相机在城区"上方偏南"，朝中心看。写成 center - dir*d 会把相机放到地下（本轮实测踩过：
            // 拍出来是一整屏天空色），所以这里显式给 +Y 方向并 LookAt。
            Vector3 offset = new Vector3(0f, Mathf.Sin(pitch), -Mathf.Cos(pitch)) * distance;
            cam.transform.position = bounds.center + offset;
            cam.transform.LookAt(bounds.center, Vector3.up);
            Debug.Log(string.Format("[{0}] framed city center={1} radius={2:F1} dist={3:F1}",
                TAG, bounds.center, radius, distance));
        }

        static void Moments(Texture2D tex, out float mean, out float deviation)
        {
            var px = tex.GetPixels32();
            int step = Mathf.Max(1, px.Length / 4096);
            int count = 0;
            double sum = 0, sumSq = 0;
            for (int i = 0; i < px.Length; i += step)
            {
                var c = px[i];
                double l = (0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b) / 255.0;
                sum += l;
                sumSq += l * l;
                count++;
            }
            if (count == 0) { mean = 0f; deviation = 0f; return; }
            double m = sum / count;
            mean = (float)m;
            deviation = (float)System.Math.Sqrt(System.Math.Max(0.0, sumSq / count - m * m));
        }
    }
}
#endif
