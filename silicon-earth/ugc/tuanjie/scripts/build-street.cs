// 团结引擎 · 首条街 v1（编辑器内执行）：体素原生资产 → 2D 光照 + 后处理
// 机位口径：正交、俯角 60°、正北朝上；资产 96 px/m（Sprite PPU = 96 ⇒ 1 unit = 1 m）
// 用法：Get-Content 本文件 -Raw | tuanjie command eval --stdin
using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.IO;

var texDir = "Assets/Flux/Tex";
foreach (var f in new[] { "shop-repair-p60-x96.albedo.png", "lamp-street-p60-x96.albedo.png", "tree-street-p60-x96.albedo.png" }) {
    var p = texDir + "/" + f;
    var ti = AssetImporter.GetAtPath(p) as TextureImporter;
    if (ti == null) { Debug.LogError("missing texture " + p); continue; }
    ti.textureType = TextureImporterType.Sprite;
    ti.spriteImportMode = SpriteImportMode.Single;
    ti.spritePixelsPerUnit = 96f;
    ti.sRGBTexture = true;
    ti.mipmapEnabled = false;
    ti.alphaIsTransparency = true;
    ti.textureCompression = TextureImporterCompression.Uncompressed;
    ti.maxTextureSize = 2048;
    ti.SaveAndReimport();
}
var groundTi = AssetImporter.GetAtPath(texDir + "/ground-sidewalk.png") as TextureImporter;
if (groundTi != null) {
    groundTi.textureType = TextureImporterType.Sprite;
    groundTi.spriteImportMode = SpriteImportMode.Single;
    groundTi.spritePixelsPerUnit = 192f;
    groundTi.sRGBTexture = true;
    groundTi.wrapMode = TextureWrapMode.Repeat;
    groundTi.textureCompression = TextureImporterCompression.Compressed;
    groundTi.maxTextureSize = 1024;
    groundTi.SaveAndReimport();
}

var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

var camGo = new GameObject("Main Camera"); camGo.tag = "MainCamera";
var cam = camGo.AddComponent<Camera>();
cam.orthographic = true; cam.orthographicSize = 7.4f; cam.nearClipPlane = 0.1f; cam.farClipPlane = 100f;
cam.backgroundColor = new Color(0.05f, 0.06f, 0.09f); cam.clearFlags = CameraClearFlags.SolidColor;
// 相机：对准点取楼的半高（正交下距离无关，只要不裁切）
var target = new Vector3(2.5f, 4.2f, 0f);
var fwd = Quaternion.Euler(60f, 0f, 0f) * Vector3.forward;
camGo.transform.position = target - fwd * 20f;
camGo.transform.rotation = Quaternion.Euler(60f, 0f, 0f);
var camData = cam.GetUniversalAdditionalCameraData();
camData.renderPostProcessing = true;
var litMat = new Material(Shader.Find("Universal Render Pipeline/2D/Sprite-Lit-Default"));

var groundGo = new GameObject("Ground");
var groundSp = AssetDatabase.LoadAssetAtPath<Sprite>(texDir + "/ground-sidewalk.png");
var gsr = groundGo.AddComponent<SpriteRenderer>();
gsr.sprite = groundSp; gsr.drawMode = SpriteDrawMode.Tiled; gsr.size = new Vector2(60f, 60f); gsr.sortingOrder = 0; gsr.sharedMaterial = litMat;
groundGo.transform.position = new Vector3(2f, 4f, 2f);

System.Func<string, Vector3, GameObject> addSprite = (file, pos) => {
    var sp = AssetDatabase.LoadAssetAtPath<Sprite>(texDir + "/" + file);
    var go = new GameObject(Path.GetFileNameWithoutExtension(file));
    var sr = go.AddComponent<SpriteRenderer>();
    sr.sprite = sp; sr.sortingOrder = 10; sr.sharedMaterial = litMat;
    var gb = File.ReadAllText(texDir + "/" + file.Replace(".albedo.png", ".gb.json"));
    var m = new System.Text.RegularExpressions.Regex("\"originPx\":\\s*\\[\\s*([-0-9.]+),\\s*([-0-9.]+)").Match(gb);
    var ox = float.Parse(m.Groups[1].Value, System.Globalization.CultureInfo.InvariantCulture);
    var oy = float.Parse(m.Groups[2].Value, System.Globalization.CultureInfo.InvariantCulture);
    var px = sp.rect.width;
    go.transform.position = pos + new Vector3((px / 2 - ox) / 96f, (oy - px / 2) / 96f, 0f);
    return go;
};
var shop = addSprite("shop-repair-p60-x96.albedo.png", new Vector3(-2.5f, 0f, 0f));
var lamp = addSprite("lamp-street-p60-x96.albedo.png", new Vector3(4.8f, -1.5f, 0f));
var tree = addSprite("tree-street-p60-x96.albedo.png", new Vector3(8f, 1.5f, 0f));

var glGo = new GameObject("Global Light"); var gl = glGo.AddComponent<Light2D>();
gl.lightType = Light2D.LightType.Global; gl.color = new Color(1f, 0.82f, 0.68f); gl.intensity = 0.85f;
var lampGo = new GameObject("Lamp Light"); var pl = lampGo.AddComponent<Light2D>();
pl.lightType = Light2D.LightType.Point; pl.color = new Color(1f, 0.86f, 0.55f); pl.intensity = 2.2f;
lampGo.transform.position = lamp.transform.position + new Vector3(0f, 6.2f, -0.3f);
var signGo = new GameObject("Sign Light"); var sl = signGo.AddComponent<Light2D>();
sl.lightType = Light2D.LightType.Point; sl.color = new Color(0.35f, 1f, 0.9f); sl.intensity = 1.6f;
signGo.transform.position = shop.transform.position + new Vector3(0f, 6.6f, -0.4f);
System.Action<Light2D, float, float> tune = (l, dist, falloff) => {
    var so = new SerializedObject(l);
    var d = so.FindProperty("m_PointLightDistance"); if (d != null) d.floatValue = dist;
    var f = so.FindProperty("m_FalloffIntensity"); if (f != null) f.floatValue = falloff;
    so.ApplyModifiedProperties();
};
tune(pl, 7f, 1.2f); tune(sl, 5f, 1.0f);

var volGo = new GameObject("Post"); var vol = volGo.AddComponent<Volume>(); vol.isGlobal = true;
var profile = ScriptableObject.CreateInstance<VolumeProfile>();
AssetDatabase.CreateAsset(profile, "Assets/Flux/FluxStreet.post.asset");
var bloom = profile.Add<Bloom>(true); bloom.intensity.Override(0.6f); bloom.threshold.Override(0.95f); bloom.scatter.Override(0.5f);
var ca = profile.Add<ColorAdjustments>(true); ca.saturation.Override(12); ca.contrast.Override(12); ca.colorFilter.Override(new Color(1f, 0.96f, 0.9f));
var vg = profile.Add<Vignette>(true); vg.intensity.Override(0.32f);
vol.sharedProfile = profile;

EditorSceneManager.SaveScene(scene, "Assets/Scenes/FluxStreet.unity");
AssetDatabase.SaveAssets();
return "FluxStreet scene built: " + scene.rootCount + " roots; camera " + camGo.transform.eulerAngles;
