// Silicon Earth original full-district renderer, 2026-12-09 (clean-room).
// Builds SiFullDistrictBuilder.Compose() scene once, then renders a matrix of
// time-of-day x weather by driving the _SW_* global contract. Graphical device required.
// Usage: -batchmode -quit -executeMethod SiliconEarth.EditorTools.SiFullDistrictShot.Run -logFile <log>
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SiliconEarth.EditorTools
{
    public static class SiFullDistrictShot
    {
        private const string TAG = "FULLDIST";
        private const string OUT = "subsidiaries/cph4/tools/closure-reports/full-district";
        private const int W = 1280, H = 720;

        private struct Mood { public string Id; public float Hour; public float Daylight; public bool Warm;
            public Mood(string id, float h, float d, bool w){Id=id;Hour=h;Daylight=d;Warm=w;} }
        private struct Weather { public string Id; public float Rain, Snow, Fog, Storm, Wind;
            public Weather(string id, float r, float s, float f, float st, float w){Id=id;Rain=r;Snow=s;Fog=f;Storm=st;Wind=w;} }

        private static readonly Mood[] MOODS = {
            new Mood("dawn",  6f,  0.35f, true),
            new Mood("noon",  12f, 1.0f,  false),
            new Mood("dusk",  18f, 0.30f, true),
            new Mood("night", 0f,  0.05f, false)
        };
        private static readonly Weather[] WEATHERS = {
            new Weather("clear", 0f, 0f, 0f, 0f, 0f),
            new Weather("rain",  1f, 0f, 0.2f, 0f, 0.4f),
            new Weather("snow",  0f, 1f, 0.2f, 0f, 0.2f),
            new Weather("fog",   0f, 0f, 1f, 0f, 0f)
        };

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

            var shaders = new Dictionary<string, Shader>();
            shaders["ground"]    = Shader.Find("SiliconToon/Ground");
            shaders["building"]  = Shader.Find("SiliconToon/Building");
            shaders["character"] = Shader.Find("SiliconToon/Character");
            shaders["foliage"]   = Shader.Find("SiliconToon/Foliage");
            shaders["water"]     = Shader.Find("SiliconToon/WaterSurface");
            if (shaders["ground"] == null || shaders["building"] == null || shaders["character"] == null)
            { Debug.LogError("[" + TAG + "] shaders missing"); return false; }

            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.fog = false;

            var tempMats = new List<Material>();
            var items = SiFullDistrictBuilder.Compose();

            // Ground: prefer the procedural 4-layer terrain (same assets as the main scene);
            // fall back to a flat plane when the generated assets are missing.
            const string TMesh = "Assets/Art/StylizedTerrain/Generated/SiTerrain_Mesh.asset";
            const string TMat = "Assets/Art/StylizedTerrain/Generated/SiTerrain_Mat.mat";
            var tMesh = AssetDatabase.LoadAssetAtPath<Mesh>(TMesh);
            var tMat = AssetDatabase.LoadAssetAtPath<Material>(TMat);
            GameObject ground;
            Material gmat;
            if (tMesh != null && tMat != null)
            {
                ground = new GameObject("Terrain");
                ground.AddComponent<MeshFilter>().sharedMesh = tMesh;
                ground.AddComponent<MeshRenderer>().sharedMaterial = tMat;
                gmat = null;
                Debug.Log("[FULLDIST] ground = procedural terrain");
            }
            else
            {
                ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
                ground.name = "Terrain";
                ground.transform.localScale = new Vector3(120f, 1f, 120f);
                gmat = new Material(shaders["ground"]) { name = "SI_Full_Terrain" };
            }
            if (gmat != null)
            {
                gmat.SetColor("_BaseColor", new Color(0.38f, 0.50f, 0.34f, 1f));
                ground.GetComponent<Renderer>().sharedMaterial = gmat;
                tempMats.Add(gmat);
            }

            // Parked outside frustum: even at a grazing angle a horizontal water plane floods
            // the midground and makes buildings look submerged. Terrain is the base; water is
            // shown in its own dedicated close-angle shot (feature_water_close.png).
            var lake = GameObject.CreatePrimitive(PrimitiveType.Plane);
            lake.name = "Lake";
            lake.transform.position = new Vector3(500f, 0.05f, 0f);
            lake.transform.localScale = new Vector3(12f, 1f, 10f);
            if (shaders["water"] != null)
            {
                var wmat = new Material(shaders["water"]) { name = "SI_Full_Lake" };
                lake.GetComponent<Renderer>().sharedMaterial = wmat;
                tempMats.Add(wmat);
            }

            int skipped;
            int built = SiFullDistrictBuilder.Build(items, shaders, tempMats, out skipped);
            Debug.Log("[" + TAG + "] composed built=" + built + " skipped=" + skipped + " items=" + items.Count);

            // Sun + camera.
            var sunGo = new GameObject("Sun");
            var sun = sunGo.AddComponent<Light>();
            sun.type = LightType.Directional; sun.shadows = LightShadows.Soft;
            var camGo = new GameObject("DistrictCamera");
            var cam = camGo.AddComponent<Camera>();
            // Perspective 3D camera (CEO: no more locked top-down ortho). A 3/4 front view
            // reveals cel-lit building facades, people and animals with real depth.
            cam.orthographic = false;
            cam.fieldOfView = 48f;
            cam.nearClipPlane = 0.1f; cam.farClipPlane = 800f;
            cam.clearFlags = CameraClearFlags.SolidColor;
            Vector3 look = new Vector3(0f, 5f, -2f);
            // Lower grazing 3/4 angle (~15deg): facades dominate, water reads as a band at the
            // bottom of frame instead of blanketing it (steeper angles stretch horizontal planes).
            camGo.transform.position = new Vector3(10f, 15f, -64f);
            camGo.transform.rotation = Quaternion.LookRotation(look - camGo.transform.position, Vector3.up);

            // Sky: OUR SiliconToon/Sky is a DOME shader (direction comes from model-space
            // position). The probe used SolidColor, so no sky was ever drawn and all 24h sky
            // colour work was invisible in every screenshot. Parent the dome to the camera so
            // it can never clip.
            var skyShader = Shader.Find("SiliconToon/Sky");
            if (skyShader != null)
            {
                var dome = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                UnityEngine.Object.DestroyImmediate(dome.GetComponent<Collider>());
                dome.name = "SiSkyDome";
                dome.transform.SetParent(camGo.transform, false);
                dome.transform.localPosition = Vector3.zero;
                dome.transform.localScale = Vector3.one * 700f;
                var skyMat = new Material(skyShader) { name = "SI_Sky_Probe" };
                skyMat.renderQueue = 1000;
                dome.GetComponent<Renderer>().sharedMaterial = skyMat;
                tempMats.Add(skyMat);
            }
            else Debug.LogWarning("[" + TAG + "] SiliconToon/Sky shader missing -> flat background only");

            // Night dimming via URP post-processing (does not touch shaders): a global Volume with
            // ColorAdjustments postExposure, enabled only at night / dusk for real scene darkening.
            var volGo = new GameObject("NightVolume");
            var vol = volGo.AddComponent<Volume>();
            vol.isGlobal = true;
            var volProfile = ScriptableObject.CreateInstance<VolumeProfile>();
            vol.sharedProfile = volProfile;
            var nightAdjust = volProfile.Add<ColorAdjustments>(true);
            nightAdjust.postExposure.Override(0f);
            var nightFilter = new Color(0.55f, 0.65f, 0.95f, 1f);
            nightAdjust.colorFilter.Override(Color.white);

            // Real weather FX: procedural rain streaks + snow flakes with our own SiliconToon/Particle
            // shader, driven by ParticleSystem.Simulate so offscreen cam.Render() captures them.
            Shader shParticle = Shader.Find("SiliconToon/Particle");
            var rainFx = CreatePrecip(cam, shParticle, true, "RainFX");
            var snowFx = CreatePrecip(cam, shParticle, false, "SnowFX");
            if (rainFx != null) rainFx.gameObject.SetActive(false);
            if (snowFx != null) snowFx.gameObject.SetActive(false);

            // True exponential fog (RenderSettings), not just a shader global that nothing samples.
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.fogColor = new Color(0.62f, 0.68f, 0.74f);
            RenderSettings.fogDensity = 0f;

            int written = 0;
            for (int mi = 0; mi < MOODS.Length; mi++)
            {
                var md = MOODS[mi];
                float intensity = Mathf.Lerp(0.05f, 1.25f, md.Daylight);
                Color sunCol = md.Warm ? new Color(1f,0.70f,0.45f) : new Color(1f,0.96f,0.88f);
                // Night is NOT "turn everything off": keep a cool moonlight key so forms read.
                // Previous 0.10 intensity x 0.08 ambient x 0.26 CPU grade = near-black (triple stack).
                if (md.Id == "night") { sunCol = new Color(0.55f,0.65f,0.95f); intensity = 0.22f; }
                sun.color = sunCol; sun.intensity = intensity;
                sunGo.transform.rotation = Quaternion.Euler(md.Warm ? 26f : 50f, -35f, 0f);
                Vector3 sd = sunGo.transform.forward;
                Shader.SetGlobalVector("_SW_SunDir", new Vector4(sd.x, sd.y, sd.z, 1f));
                Shader.SetGlobalColor("_SW_LightColor", new Color(sunCol.r,sunCol.g,sunCol.b,intensity));
                // Match the runtime host floor (SiliconAtmosphereHost uses Lerp(0.22,0.06,daylight)).
                // A probe that is darker than the game is a false impression, not a bug report.
                Shader.SetGlobalFloat("_SW_AmbientMin", md.Id == "night" ? 0.20f : Mathf.Lerp(0.30f, 0.20f, md.Daylight));
                // Sky dome globals (our sky reads _Si*, NOT _SW*). Without these the dome
                // renders black, which is why the probe previously avoided it.
                Color skyTop, skyHor, groundCol, sunSkyCol;
                float sunSize, stars;
                switch (md.Id)
                {
                    case "night":
                        skyTop = new Color(0.015f, 0.025f, 0.075f);
                        skyHor = new Color(0.07f, 0.10f, 0.20f);
                        groundCol = new Color(0.03f, 0.04f, 0.07f);
                        sunSkyCol = new Color(0.70f, 0.78f, 1f);
                        sunSize = 0.018f; stars = 1f; break;
                    case "dusk":
                        skyTop = new Color(0.09f, 0.14f, 0.32f);
                        skyHor = new Color(0.98f, 0.50f, 0.32f);
                        groundCol = new Color(0.13f, 0.12f, 0.13f);
                        sunSkyCol = new Color(1f, 0.62f, 0.36f);
                        sunSize = 0.05f; stars = 0f; break;
                    case "dawn":
                        skyTop = new Color(0.16f, 0.24f, 0.44f);
                        skyHor = new Color(0.96f, 0.66f, 0.46f);
                        groundCol = new Color(0.15f, 0.16f, 0.17f);
                        sunSkyCol = new Color(1f, 0.80f, 0.58f);
                        sunSize = 0.045f; stars = 0.1f; break;
                    default:
                        skyTop = new Color(0.16f, 0.36f, 0.68f);
                        skyHor = new Color(0.66f, 0.80f, 0.93f);
                        groundCol = new Color(0.24f, 0.26f, 0.27f);
                        sunSkyCol = new Color(1f, 0.97f, 0.90f);
                        sunSize = 0.03f; stars = 0f; break;
                }
                Shader.SetGlobalColor("_SiSkyTop", skyTop);
                Shader.SetGlobalColor("_SiSkyHorizon", skyHor);
                Shader.SetGlobalColor("_SiGroundColor", groundCol);
                Shader.SetGlobalColor("_SiSunColor", sunSkyCol);
                Shader.SetGlobalFloat("_SiSunSize", sunSize);
                Shader.SetGlobalFloat("_SiStarStrength", stars);
                Shader.SetGlobalFloat("_SiExposure", 1f);
                // Sky expects the direction TOWARD the sun (light.forward is the travel
                // direction, i.e. downward), so negate it or the disc is always below horizon.
                Shader.SetGlobalVector("_SiSunDirection", new Vector4(-sd.x, -sd.y, -sd.z, 1f));
                RenderSettings.ambientLight = md.Id == "night"
                    ? new Color(0.13f, 0.16f, 0.26f)
                    : Color.Lerp(new Color(0.20f,0.24f,0.34f), new Color(0.42f,0.46f,0.50f), md.Daylight);
                cam.backgroundColor = md.Id == "night" ? new Color(0.05f,0.07f,0.13f)
                                    : md.Warm ? new Color(0.30f,0.32f,0.40f) : new Color(0.34f,0.46f,0.58f);
                // Post-process exposure makes the whole scene (including constant cel palette)
                // genuinely dark at night — shader globals alone could not dim the flat ground.
                nightAdjust.postExposure.Override(
                    md.Id == "night" ? -2.4f : md.Id == "dusk" ? -0.6f : md.Id == "dawn" ? -0.25f : 0f);
                nightAdjust.colorFilter.Override(md.Id == "night" ? new Color(0.62f,0.72f,1f,1f) : Color.white);

                for (int wi = 0; wi < WEATHERS.Length; wi++)
                {
                    var wx = WEATHERS[wi];
                    Shader.SetGlobalFloat("_SW_WeatherRain", wx.Rain);
                    Shader.SetGlobalFloat("_SW_WeatherWind", wx.Wind);
                    Shader.SetGlobalFloat("_SW_WeatherStorm", wx.Storm);
                    Shader.SetGlobalFloat("_SW_Wetness", wx.Rain * 0.8f);
                    Shader.SetGlobalFloat("_SW_Wetness2", wx.Rain * 0.8f);
                    float snowCover = wx.Snow * 0.9f + (md.Id=="night" ? 0f : 0f);
                    Shader.SetGlobalFloat("_SW_Snow", snowCover);
                    Shader.SetGlobalFloat("_SW_SnowCover", snowCover);
                    Shader.SetGlobalFloat("_SW_FogDensity", wx.Fog * 0.02f);
                    Shader.SetGlobalFloat("_SiCloudCover", wx.Storm > 0f ? 0.9f : wx.Rain > 0f ? 0.6f : 0.2f);
                    Shader.SetGlobalFloat("_SiUnderwaterActive", 0f);

                    // REAL weather visuals (the previous version only set numbers => clear/fog
                    // were byte-identical). Enable matching particle FX, simulate them, and set
                    // true RenderSettings fog for the fog case.
                    if (rainFx != null)
                    {
                        bool rainOn = wx.Rain > 0f || wx.Storm > 0f;
                        rainFx.gameObject.SetActive(rainOn);
                        if (rainOn) { rainFx.Clear(); rainFx.Simulate(1.2f, true, true); }
                    }
                    if (snowFx != null)
                    {
                        bool snowOn = wx.Snow > 0f;
                        snowFx.gameObject.SetActive(snowOn);
                        if (snowOn) { snowFx.Clear(); snowFx.Simulate(1.2f, true, true); }
                    }
                    RenderSettings.fog = wx.Fog > 0f;
                    RenderSettings.fogDensity = wx.Fog * 0.012f;
                    RenderSettings.fogColor = Color.Lerp(
                        new Color(0.55f, 0.62f, 0.70f),
                        new Color(0.35f, 0.40f, 0.48f), 1f - md.Daylight);

                    string id = md.Id + "_" + wx.Id;
                    // 0.26 was the third darkening layer. 0.55 keeps night clearly darker than dusk
                    // while leaving readable silhouettes.
                    float expo = md.Id == "night" ? 0.55f : md.Id == "dusk" ? 0.72f
                               : md.Id == "dawn" ? 0.86f : 1f;
                    Color grade = md.Id == "night" ? new Color(0.72f, 0.82f, 1.05f, 1f)
                                : md.Id == "dusk" ? new Color(1.12f, 0.92f, 0.78f, 1f)
                                : md.Id == "dawn" ? new Color(1.06f, 0.96f, 0.9f, 1f)
                                : Color.white;
                    RenderOffscreen(cam, Path.Combine(outDir, id + ".png"), expo, grade,
                                    md.Id == "night" ? 0.018f : 0f);
                    bool ok = File.Exists(Path.Combine(outDir, id + ".png"));
                    if (ok) written++;
                    Debug.Log("[" + TAG + "] " + id + " ok=" + ok);
                }
            }

            // ---- Water close-up: low grazing-angle perspective camera makes the cel water read ----
            if (shaders["water"] != null)
            {
                lake.transform.position = new Vector3(0f, 0f, 0f);
                lake.transform.localScale = new Vector3(40f, 1f, 40f);
                var waterCamGo = new GameObject("WaterCamera");
                var waterCam = waterCamGo.AddComponent<Camera>();
                waterCam.orthographic = false; // perspective, grazing angle
                waterCam.fieldOfView = 55f;
                waterCam.nearClipPlane = 0.1f; waterCam.farClipPlane = 500f;
                waterCam.clearFlags = CameraClearFlags.SolidColor;
                waterCam.backgroundColor = new Color(0.35f, 0.48f, 0.62f);
                waterCamGo.transform.position = new Vector3(0f, 3.2f, -16f);
                waterCamGo.transform.rotation = Quaternion.LookRotation(new Vector3(0f, -0.16f, 1f).normalized, Vector3.up);
                Shader.SetGlobalFloat("_SW_WeatherWind", 0.3f);
                Shader.SetGlobalFloat("_SW_WeatherRain", 0f);
                Shader.SetGlobalFloat("_SiUnderwaterActive", 0f);
                Shader.SetGlobalColor("_SW_LightColor", new Color(1f, 0.92f, 0.78f, 1.2f));
                RenderOffscreen(waterCam, Path.Combine(outDir, "feature_water_close.png"));
                bool wok = File.Exists(Path.Combine(outDir, "feature_water_close.png"));
                if (wok) written++;
                Debug.Log("[" + TAG + "] feature_water_close ok=" + wok);
                // Never leave the giant lake plane near the district after the shot.
                lake.transform.position = new Vector3(500f, 0f, 0f);
            }

            foreach (var mat in tempMats) if (mat != null) UnityEngine.Object.DestroyImmediate(mat);
            string json = "{\"phase\":\"FULL-DISTRICT\",\"built\":" + built + ",\"skipped\":" + skipped +
                          ",\"shots\":" + (MOODS.Length*WEATHERS.Length+1) + ",\"written\":" + written +
                          ",\"verdict\":\"" + (written==MOODS.Length*WEATHERS.Length+1 && built>0 ? "PASS":"FAIL") + "\"}";
            File.WriteAllText(Path.Combine(outDir, "full-district-receipt.json"), json);
            Debug.Log("[" + TAG + "] SUMMARY " + json);
            return written == MOODS.Length*WEATHERS.Length+1 && built > 0;
        }

        // Procedural precipitation particle system using our own SiliconToon/Particle shader.
        // rain = elongated fast-falling streaks; snow = slow drifting dots.
        private static ParticleSystem CreatePrecip(Camera cam, Shader shader, bool rain, string name)
        {
            if (shader == null) { Debug.LogWarning("[" + TAG + "] particle shader missing"); return null; }
            var go = new GameObject(name);
            go.transform.position = new Vector3(0f, 0f, 0f);
            var ps = go.AddComponent<ParticleSystem>();
            var main = ps.main;
            main.loop = true;
            main.playOnAwake = false;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.maxParticles = rain ? 1500 : 900;
            main.startLifetime = rain ? 1.2f : 3.5f;
            main.startSpeed = rain ? 28f : 3.5f;
            main.startSize = rain ? 0.09f : 0.16f;
            main.startColor = rain ? new Color(0.75f, 0.85f, 0.95f, 0.5f) : new Color(1f, 1f, 1f, 0.9f);
            main.gravityModifier = rain ? 0.5f : 0.06f;

            var emission = ps.emission;
            emission.rateOverTime = rain ? 900f : 220f;

            var shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Box;
            shape.scale = rain ? new Vector3(80f, 1f, 60f) : new Vector3(90f, 1f, 70f);
            shape.position = new Vector3(0f, 26f, 0f);

            var renderer = ps.GetComponent<ParticleSystemRenderer>();
            var mat = new Material(shader) { name = rain ? "SI_Rain_Mat" : "SI_Snow_Mat" };
            mat.SetColor("_BaseColor", rain ? new Color(0.78f, 0.88f, 1f, 0.55f) : new Color(1f, 1f, 1f, 0.95f));
            renderer.sharedMaterial = mat;
            renderer.renderMode = ParticleSystemRenderMode.Billboard;
            renderer.alignment = ParticleSystemRenderSpace.View;
            return ps;
        }

        // exposure: 1=day, <1=dusk/night. tint: per-channel color grade (night = cool blue).
        // CPU pixel grading is used instead of URP post Volume because batchmode offscreen
        // cam.Render() does not reliably apply post-processing in this project's URP asset.
        private static void RenderOffscreen(Camera cam, string path, float exposure = 1f, Color? tint = null,
                                            float lift = 0f)
        {
            var rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            cam.targetTexture = rt; cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(W, H, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
            RenderTexture.active = null; cam.targetTexture = null;

            if (exposure < 0.999f || tint.HasValue || lift > 0f)
            {
                var px = tex.GetPixels();
                Color t = tint.HasValue ? tint.Value : Color.white;
                for (int i = 0; i < px.Length; i++)
                {
                    px[i].r = Mathf.Clamp01(px[i].r * exposure * t.r + lift);
                    px[i].g = Mathf.Clamp01(px[i].g * exposure * t.g + lift);
                    px[i].b = Mathf.Clamp01(px[i].b * exposure * t.b + lift);
                }
                tex.SetPixels(px); tex.Apply();
            }

            File.WriteAllBytes(path, tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(rt);
            UnityEngine.Object.DestroyImmediate(tex);
        }
    }
}
#endif
