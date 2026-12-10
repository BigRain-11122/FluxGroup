// 硅基宇宙原创实现，2026-12-09。单图场景构建器（Editor·最小可编译版）。
// 一张图 = 一个 scene = 1km x 1km = 1 张合并网格 + 1 个材质（1 个 draw call）。
// 天气/大气/水体组件当前不在盘上（并行会话切分支误删），先保住"地形+相机+天空+换图"主链。
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using SiliconEarth.World;
using SiliconEarth.CameraRig;
using SiliconEarth.UI;
using SiliconEarth.Diagnostics;
using Debug = UnityEngine.Debug;

namespace SiliconEarth.EditorTools
{
    public static class SiMapSceneBuilder
    {
        private const string MapScenePath = "Assets/Scenes/Map_01.unity";

        public static void BuildMap01()
        {
            int exit = 1;
            try { exit = DoBuild() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("[SIMAP] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        [MenuItem("subsidiaries/cph4/tools/Silicon Earth/Build Map Scene (1km, Map_01)")]
        public static void BuildFromMenu() => BuildMap01();

        private static bool DoBuild()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Vector3 center = SiMapLayout.MapCenter;

            var camGo = new GameObject("Main Camera");
            camGo.tag = "MainCamera";
            var cam = camGo.AddComponent<Camera>();
            cam.fieldOfView = 45f;
            cam.nearClipPlane = 0.1f; cam.farClipPlane = 1500f;
            cam.clearFlags = CameraClearFlags.Skybox;
            camGo.AddComponent<AudioListener>();
            // 必须先给 target，否则 OnValidate->Apply() 会用默认 (0,0,0) 把相机拽回原点
            var rig = camGo.AddComponent<TopDownCameraRig>();
            rig.target = center;
            rig.framing = TopDownCameraRig.Framing.Overview;
            camGo.AddComponent<SiPerfSampler>();
            rig.Apply();

            var skyShader = Shader.Find("SiliconToon/Sky");
            if (skyShader != null)
            {
                var dome = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                UnityEngine.Object.DestroyImmediate(dome.GetComponent<Collider>());
                dome.name = "SiSkyDome";
                dome.transform.SetParent(camGo.transform, false);
                dome.transform.localPosition = Vector3.zero;
                dome.transform.localScale = Vector3.one * 900f;
                dome.GetComponent<Renderer>().sharedMaterial = new Material(skyShader) { name = "SI_Sky_Runtime" };
                dome.GetComponent<Renderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }

            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(SiMapLayout.MapMeshPath);
            var mat = AssetDatabase.LoadAssetAtPath<Material>(SiMapLayout.SharedMaterialPath);
            if (mesh == null || mat == null)
            {
                Debug.LogError("[SIMAP] terrain assets missing: run SiTerrainBlockGenerator.RunMap1km first");
                return false;
            }
            var ground = new GameObject("Ground");
            ground.AddComponent<MeshFilter>().sharedMesh = mesh;
            ground.AddComponent<MeshRenderer>().sharedMaterial = mat;
            GameObjectUtility.SetStaticEditorFlags(ground,
                StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccludeeStatic);

            var waterGo = GameObject.CreatePrimitive(PrimitiveType.Plane);
            waterGo.name = "Water";
            // 水面必须落在水位线（SiHeightField.waterLevel = -0.35），
            // 原来 0.02 会让一半洼地被水淹（地形基线是 0）。
            waterGo.transform.position = new Vector3(center.x, -0.35f, center.z);
            waterGo.transform.localScale = new Vector3(SiMapLayout.MapMeters / 10f, 1f, SiMapLayout.MapMeters / 10f);
            UnityEngine.Object.DestroyImmediate(waterGo.GetComponent<Collider>());
            var waterShader = Shader.Find("SiliconToon/WaterSurface");
            if (waterShader != null)
                waterGo.GetComponent<Renderer>().sharedMaterial = new Material(waterShader) { name = "SI_Water_Runtime" };
            waterGo.GetComponent<Renderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;

            var canvasGo = new GameObject("Canvas", typeof(Canvas), typeof(UnityEngine.UI.CanvasScaler), typeof(UnityEngine.UI.GraphicRaycaster));
            canvasGo.GetComponent<Canvas>().renderMode = RenderMode.ScreenSpaceOverlay;
            canvasGo.AddComponent<UIScaleAdapter>();
            new GameObject("EventSystem", typeof(UnityEngine.EventSystems.EventSystem), typeof(UnityEngine.EventSystems.StandaloneInputModule));

            if (UnityEngine.Object.FindObjectOfType<SiSceneTransition>() == null)
                new GameObject("Scene Transition").AddComponent<SiSceneTransition>();
            if (UnityEngine.Object.FindObjectOfType<SiMapCatalog>() == null)
                new GameObject("Map Catalog").AddComponent<SiMapCatalog>();

            var lightGo = new GameObject("Sun Light");
            var light = lightGo.AddComponent<Light>();
            light.type = LightType.Directional;
            light.intensity = 1f;
            light.shadows = LightShadows.Soft;
            lightGo.transform.rotation = Quaternion.Euler(50f, -30f, 0f);
            RenderSettings.sun = light;

            bool saved = EditorSceneManager.SaveScene(scene, MapScenePath);
            AddToBuildSettings(MapScenePath);
            Debug.Log("[SIMAP] Build " + (saved ? "OK" : "FAILED") + " scene=" + MapScenePath +
                      " mapMeters=" + SiMapLayout.MapMeters + " verts=" + mesh.vertexCount + " renderers=1");
            return saved;
        }

        private static void AddToBuildSettings(string path)
        {
            var list = new List<EditorBuildSettingsScene>(EditorBuildSettings.scenes);
            foreach (var s in list) if (s.path == path) return;
            list.Insert(0, new EditorBuildSettingsScene(path, true));
            EditorBuildSettings.scenes = list.ToArray();
        }
    }
}
#endif
