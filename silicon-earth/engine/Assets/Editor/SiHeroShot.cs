// Silicon Earth original hero-shot renderer, 2026-12-09. Produces presentable city scenes:
// real POLYGON prefabs + SiliconToon cel materials + weather/sun global contract, top-down 3D compose.
// Reuses proven offscreen RenderTexture pattern; needs graphical device (no -nographics).
// Usage: -batchmode -quit -executeMethod SiliconEarth.EditorTools.SiHeroShot.Run -logFile <log>
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace SiliconEarth.EditorTools
{
    public static class SiHeroShot
    {
        private const string TAG = "SI-HERO";
        private const string OUT = "subsidiaries/cph4/tools/closure-reports/hero-shots";
        private const int W = 1280, H = 720;
        private const string P = "Assets/_External/Reference/_Reference/POLYGON/";
        private const string SH_GROUND = "SiliconToon/Ground";
        private const string SH_BUILDING = "SiliconToon/Building";
        private const string SH_CHAR = "SiliconToon/Character";
        private const string SH_FOLIAGE = "SiliconToon/Foliage";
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

            Shader shGround = Shader.Find(SH_GROUND);
            Shader shBld = Shader.Find(SH_BUILDING);
            Shader shChar = Shader.Find(SH_CHAR);
            Shader shFol = Shader.Find(SH_FOLIAGE);
            Shader shWater = Shader.Find(SH_WATER);
            if (shGround == null || shBld == null || shChar == null || shFol == null)
            {
                Debug.LogError("[" + TAG + "] missing SiliconToon shaders");
                return false;
            }

            int built = 0, skipped = 0;
            var tempMats = new List<Material>();

            // Two lighting moods from the same composed scene.
            var moods = new[] {
                new { Id="hero_sunset", Hour=17.5f, Daylight=0.35f, Warm=true },
                new { Id="hero_noon",   Hour=12f,   Daylight=1.0f,  Warm=false }
            };

            bool allOk = true;
            for (int m = 0; m < moods.Length; m++)
            {
                var mood = moods[m];
                EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
                RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
                RenderSettings.fog = false;

                var sceneRoot = new GameObject("CityScene");

                // Ground plane (large, muted green-grey) so frame is filled, not black void.
                var ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
                ground.name = "Ground";
                ground.transform.localScale = new Vector3(70f, 1f, 70f);
                ground.transform.SetParent(sceneRoot.transform, true);
                var gmat = new Material(shGround) { name = "SI_Hero_Ground" };
                gmat.SetColor("_BaseColor", mood.Warm ? new Color(0.36f,0.46f,0.30f) : new Color(0.40f,0.55f,0.32f));
                ground.GetComponent<Renderer>().sharedMaterial = gmat;
                tempMats.Add(gmat);

                // Narrow river band to one side; keep it out of the building block so the
                // ground reads as terrain, not a full-screen water noise field.
                var water = GameObject.CreatePrimitive(PrimitiveType.Plane);
                water.name = "Water";
                // Parked outside frustum: the transparent shallow-cyan water shader reads as
                // ground noise under a top-down camera and ruins the terrain read. Keep the scene
                // ground-only so buildings/trees/characters are the subject.
                water.transform.position = new Vector3(500f, 0.03f, 0f);
                water.transform.localScale = new Vector3(50f, 1f, 8f);
                water.transform.SetParent(sceneRoot.transform, true);
                if (shWater != null)
                {
                    var wmat = new Material(shWater) { name = "SI_Hero_Water" };
                    water.GetComponent<Renderer>().sharedMaterial = wmat;
                    tempMats.Add(wmat);
                }

                // Buildings: a tight downtown cluster.
                string[] blds = {
                    P+"AD-022/PolygonCity/Prefabs/Buildings/SM_Bld_Apartment_01.prefab",
                    P+"AD-022/PolygonCity/Prefabs/Buildings/SM_Bld_Apartment_02.prefab",
                    P+"AD-022/PolygonCity/Prefabs/Buildings/SM_Bld_Apartment_Corner_01.prefab",
                    P+"AD-022/PolygonCity/Prefabs/Buildings/SM_Bld_Shop_05.prefab",
                    P+"AD-022/PolygonCity/Prefabs/Buildings/SM_Bld_Station_01.prefab",
                    P+"AD-021/PolygonTown/Prefabs/Buildings/SM_Bld_Church_01.prefab"
                };
                Vector3[] bpos = {
                    new Vector3(-9f,0f,-4f), new Vector3(-3f,0f,-5f), new Vector3(3f,0f,-4f),
                    new Vector3(9f,0f,-3f),  new Vector3(-6f,0f,3f),  new Vector3(6f,0f,4f)
                };
                for (int i = 0; i < blds.Length; i++)
                {
                    if (Place(blds[i], shBld, bpos[i], Quaternion.Euler(0f, i*30f, 0f), sceneRoot, tempMats))
                        built++; else skipped++;
                }

                // Trees / bushes filling the street gaps.
                string[] trees = {
                    P+"AD-015/PolygonNature/Prefabs/Plants/SM_Plant_01.prefab",
                    P+"AD-015/PolygonNature/Prefabs/Plants/SM_Plant_03.prefab",
                    P+"AD-015/PolygonNature/Prefabs/Plants/SM_Plant_Bush_01.prefab",
                    P+"AD-015/PolygonNature/Prefabs/Plants/SM_Plant_05.prefab",
                    P+"AD-015/PolygonNature/Prefabs/Plants/SM_Plant_02.prefab",
                    P+"AD-015/PolygonNature/Prefabs/Plants/SM_Plant_Bush_02.prefab"
                };
                Vector3[] tpos = {
                    new Vector3(-14f,0f,4f), new Vector3(-1f,0f,1f), new Vector3(13f,0f,7f),
                    new Vector3(-10f,0f,10f), new Vector3(8f,0f,11f), new Vector3(3f,0f,13f)
                };
                for (int i = 0; i < trees.Length; i++)
                    if (Place(trees[i], shFol, tpos[i], Quaternion.identity, sceneRoot, tempMats)) built++; else skipped++;

                // Characters on the open street in front of buildings for scale.
                string[] chars = {
                    P+"AD-042/POLYGONCityCharacters/Prefabs/Character_Biker_01.prefab",
                    P+"AD-042/POLYGONCityCharacters/Prefabs/Character_GamerGirl_01.prefab",
                    P+"AD-042/POLYGONCityCharacters/Prefabs/Character_FireFighter_01.prefab"
                };
                Vector3[] cpos = { new Vector3(-5f,0f,12f), new Vector3(0f,0f,13f), new Vector3(5f,0f,12f) };
                for (int i = 0; i < chars.Length; i++)
                    if (Place(chars[i], shChar, cpos[i], Quaternion.Euler(0f, 180f, 0f), sceneRoot, tempMats)) built++; else skipped++;

                // Sun + weather global contract (colors chosen for a clean stylized read).
                var sunGo = new GameObject("Sun");
                var sun = sunGo.AddComponent<Light>();
                sun.type = LightType.Directional;
                sun.shadows = LightShadows.Soft;
                sun.intensity = Mathf.Lerp(0.45f, 1.3f, mood.Daylight);
                Color sunCol = mood.Warm ? new Color(1f, 0.72f, 0.48f) : new Color(1f, 0.96f, 0.88f);
                sun.color = sunCol;
                sunGo.transform.rotation = Quaternion.Euler(mood.Warm ? 28f : 52f, -35f, 0f);
                Shader.SetGlobalVector("_SW_SunDir", new Vector4(sunGo.transform.forward.x, sunGo.transform.forward.y, sunGo.transform.forward.z, 1f));
                Shader.SetGlobalColor("_SW_LightColor", new Color(sunCol.r, sunCol.g, sunCol.b, sun.intensity));
                Shader.SetGlobalFloat("_SW_AmbientMin", mood.Warm ? 0.34f : 0.24f);
                Shader.SetGlobalFloat("_SW_WeatherWind", 0f);
                Shader.SetGlobalFloat("_SiUnderwaterActive", 0f);
                Shader.SetGlobalFloat("_SW_FogDensity", 0f);
                RenderSettings.ambientLight = Color.Lerp(new Color(0.24f,0.28f,0.38f), new Color(0.42f,0.46f,0.52f), mood.Daylight);

                // Top-down 3D camera: orthographic, framed to fill frame (no tiny-dot syndrome).
                var camGo = new GameObject("HeroCamera");
                var cam = camGo.AddComponent<Camera>();
                cam.orthographic = true;
                cam.orthographicSize = 15f;
                cam.nearClipPlane = 0.1f; cam.farClipPlane = 500f;
                cam.clearFlags = CameraClearFlags.SolidColor;
                cam.backgroundColor = mood.Warm ? new Color(0.22f,0.24f,0.32f) : new Color(0.30f,0.40f,0.52f);
                Vector3 look = new Vector3(0f, 0f, 2f);
                Vector3 dir = new Vector3(0f, Mathf.Sin(48f*Mathf.Deg2Rad), -Mathf.Cos(48f*Mathf.Deg2Rad));
                camGo.transform.position = look + dir * 45f;
                camGo.transform.rotation = Quaternion.LookRotation(-dir, Vector3.up);

                string png = mood.Id + ".png";
                RenderOffscreen(cam, Path.Combine(outDir, png));
                bool ok = File.Exists(Path.Combine(outDir, png));
                if (!ok) allOk = false;
                Debug.Log("[" + TAG + "] " + mood.Id + " built=" + built + " skipped=" + skipped + " -> " + png + " ok=" + ok);
            }

            foreach (var mat in tempMats) if (mat != null) UnityEngine.Object.DestroyImmediate(mat);
            Debug.Log("[" + TAG + "] SUMMARY built=" + built + " skipped=" + skipped + " verdict=" + (allOk && built > 0 ? "PASS" : "FAIL"));
            return allOk && built > 0;
        }

        private static bool Place(string path, Shader target, Vector3 pos, Quaternion rot, GameObject root, List<Material> tempMats)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (prefab == null) { Debug.LogWarning("[" + TAG + "] missing " + path); return false; }
            var go = PrefabUtility.InstantiatePrefab(prefab) as GameObject;
            if (go == null) return false;
            go.transform.SetParent(root.transform, true);
            go.transform.position = pos;
            go.transform.rotation = rot;
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                var src = r.sharedMaterials;
                var dst = new Material[src.Length];
                for (int i = 0; i < src.Length; i++)
                {
                    if (src[i] == null) { dst[i] = null; continue; }
                    var clone = new Material(src[i]);
                    clone.shader = target;
                    clone.name = "SI_Hero_" + target.name;
                    if (r is SkinnedMeshRenderer) clone.EnableKeyword("ENABLE_VS_SKINNING");
                    tempMats.Add(clone);
                    dst[i] = clone;
                }
                r.sharedMaterials = dst;
            }
            return true;
        }

        private static void RenderOffscreen(Camera cam, string path)
        {
            var rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            cam.targetTexture = rt; cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(W, H, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
            RenderTexture.active = null; cam.targetTexture = null;
            File.WriteAllBytes(path, tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(rt);
            UnityEngine.Object.DestroyImmediate(tex);
        }
    }
}
#endif
