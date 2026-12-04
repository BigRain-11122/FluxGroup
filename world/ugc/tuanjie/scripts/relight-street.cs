// relight-street.cs — 第 1 步（机械布线）：纹理导入 → relight 材质 → 点光修复 → 投影 → 后处理重建 → FluxTimeOfDay 三预设 → 保存
// 用法：Get-Content 本文件 -Raw -Encoding UTF8 | tuanjie.exe command eval --stdin
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.Reflection;
using System.Text;
using System.IO;

var sb = new StringBuilder();
var bf = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
var tLight = typeof(Light2D);
var texDir = "Assets/Flux/Tex";
var ids = new[] { "shop-repair-p60-x96", "lamp-street-p60-x96", "tree-street-p60-x96" };

// 场景必须是 FluxStreet
var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
if (scene.name != "FluxStreet") scene = EditorSceneManager.OpenScene("Assets/Scenes/FluxStreet.unity", OpenSceneMode.Single);
sb.AppendLine("scene=" + scene.name + " path=" + scene.path);

// ---------------------------------------------------------------- 1) 纹理导入
System.Action<string> importDefault = (rel) => {
    var p = texDir + "/" + rel;
    var ti = AssetImporter.GetAtPath(p) as TextureImporter;
    if (ti == null) { sb.AppendLine("MISSING " + p); return; }
    ti.textureType = TextureImporterType.Default;
    ti.sRGBTexture = false;
    ti.textureCompression = TextureImporterCompression.Uncompressed;
    ti.wrapMode = TextureWrapMode.Clamp;
    ti.mipmapEnabled = false;
    ti.maxTextureSize = 2048;
    ti.SaveAndReimport();
};
System.Action<string> importSprite = (rel) => {
    var p = texDir + "/" + rel;
    var ti = AssetImporter.GetAtPath(p) as TextureImporter;
    if (ti == null) { sb.AppendLine("MISSING " + p); return; }
    ti.textureType = TextureImporterType.Sprite;
    ti.spriteImportMode = SpriteImportMode.Single;
    ti.spritePixelsPerUnit = 96f;
    ti.sRGBTexture = true;
    ti.alphaIsTransparency = true;
    ti.textureCompression = TextureImporterCompression.Uncompressed;
    ti.wrapMode = TextureWrapMode.Clamp;
    ti.mipmapEnabled = false;
    ti.maxTextureSize = 2048;
    ti.SaveAndReimport();
};
foreach (var id in ids) {
    importDefault(id + ".normal.png");
    importDefault(id + ".ao.png");
    importDefault(id + ".emissive.png");
    importSprite(id + ".mask.png");
}
sb.AppendLine("textures: normal/ao/emissive=Default,linear,uncompressed,clamp; mask=Sprite 96");

// 地面用的常量法线小贴图（正面 (0,0,-1) → RGB(128,128,255)）
var nrmPath = texDir + "/normal-front.png";
var nrmAbs = Application.dataPath + "/Flux/Tex/normal-front.png";
if (!File.Exists(nrmAbs)) {
    var nt = new Texture2D(4, 4, TextureFormat.RGBA32, false);
    var px = new Color32[16];
    for (int i = 0; i < 16; i++) px[i] = new Color32(128, 128, 255, 255);
    nt.SetPixels32(px); nt.Apply();
    File.WriteAllBytes(nrmAbs, nt.EncodeToPNG());
    UnityEngine.Object.DestroyImmediate(nt);
    AssetDatabase.ImportAsset(nrmPath, ImportAssetOptions.ForceUpdate);
}
importDefault("normal-front.png");

// ---------------------------------------------------------------- 2) relight 材质
var relightShader = Shader.Find("Flux/SpriteRelight");
var shadowShader = Shader.Find("Flux/ShadowProjector");
if (relightShader == null || shadowShader == null) return "ERR shader missing: relight=" + (relightShader == null) + " shadow=" + (shadowShader == null);
if (!AssetDatabase.IsValidFolder("Assets/Flux/Materials")) AssetDatabase.CreateFolder("Assets/Flux", "Materials");
System.Func<string, Material> makeRelit = (id) => {
    var path = "Assets/Flux/Materials/" + id + ".relight.mat";
    if (AssetDatabase.LoadAssetAtPath<Material>(path) != null) AssetDatabase.DeleteAsset(path);
    var m = new Material(relightShader);
    m.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture2D>(texDir + "/" + id + ".albedo.png"));
    m.SetTexture("_NormalMap", AssetDatabase.LoadAssetAtPath<Texture2D>(texDir + "/" + id + ".normal.png"));
    m.SetTexture("_AOMap", AssetDatabase.LoadAssetAtPath<Texture2D>(texDir + "/" + id + ".ao.png"));
    m.SetTexture("_EmissiveMap", AssetDatabase.LoadAssetAtPath<Texture2D>(texDir + "/" + id + ".emissive.png"));
    m.SetFloat("_AOStrength", 0.6f);
    m.SetFloat("_EnableNormalMap", 1f);
    AssetDatabase.CreateAsset(m, path);
    return m;
};
var shopMat = makeRelit("shop-repair-p60-x96");
var lampMat = makeRelit("lamp-street-p60-x96");
var treeMat = makeRelit("tree-street-p60-x96");

var shopGo = GameObject.Find("shop-repair-p60-x96.albedo");
var lampGo = GameObject.Find("lamp-street-p60-x96.albedo");
var treeGo = GameObject.Find("tree-street-p60-x96.albedo");
var groundGo = GameObject.Find("Ground");
var shopSr = shopGo.GetComponent<SpriteRenderer>();
var lampSr = lampGo.GetComponent<SpriteRenderer>();
var treeSr = treeGo.GetComponent<SpriteRenderer>();
var groundSr = groundGo.GetComponent<SpriteRenderer>();
shopSr.sharedMaterial = shopMat; lampSr.sharedMaterial = lampMat; treeSr.sharedMaterial = treeMat;
sb.AppendLine("materials: shop=" + shopMat.name + " lamp=" + lampMat.name + " tree=" + treeMat.name + " AO=0.6");
foreach (var m in new[] { shopMat, lampMat, treeMat })
    sb.AppendLine("  " + m.name + " main=" + (m.GetTexture("_MainTex") != null) + " nrm=" + (m.GetTexture("_NormalMap") != null) + " ao=" + (m.GetTexture("_AOMap") != null) + " emi=" + (m.GetTexture("_EmissiveMap") != null));

// 地面（可选）：FluxSpriteRelight + 常量正面法线，使其与贴片同一套太阳/环境色调
Renderer groundRenderer = null;
try {
    var gpath = "Assets/Flux/Materials/ground.relight.mat";
    if (AssetDatabase.LoadAssetAtPath<Material>(gpath) != null) AssetDatabase.DeleteAsset(gpath);
    var gm = new Material(relightShader);
    gm.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture2D>(texDir + "/ground-sidewalk.png"));
    gm.SetTexture("_NormalMap", AssetDatabase.LoadAssetAtPath<Texture2D>(nrmPath));
    gm.SetFloat("_AOStrength", 0f);
    gm.SetFloat("_EnableNormalMap", 1f);
    AssetDatabase.CreateAsset(gm, gpath);
    groundSr.sharedMaterial = gm;
    groundRenderer = groundSr;
    sb.AppendLine("ground relit: " + gm.name);
} catch (System.Exception e) { sb.AppendLine("ground relit skipped: " + e.Message); }

// ---------------------------------------------------------------- 3) 点光修复（已验证三层根因）
// 列出 Light2D 序列化属性名里含 Distance/Radius/Angle/Normal/Blend 的字段（按任务要求先列再写）
var globalLight = GameObject.Find("Global Light").GetComponent<Light2D>();
var lampLightGo = GameObject.Find("Lamp Light"); var lampLight = lampLightGo.GetComponent<Light2D>();
var signLightGo = GameObject.Find("Sign Light"); var signLight = signLightGo.GetComponent<Light2D>();
{
    var it = new SerializedObject(lampLight).GetIterator(); bool enter = true; var names = new StringBuilder();
    while (it.NextVisible(enter)) {
        enter = false;
        if (it.propertyPath.Contains("Distance") || it.propertyPath.Contains("Radius") || it.propertyPath.Contains("Normal") || it.propertyPath.Contains("BlendStyle") || it.propertyPath.Contains("Angle"))
            names.Append(it.propertyPath + (it.propertyType == SerializedPropertyType.Float ? "=" + it.floatValue : it.propertyType == SerializedPropertyType.Integer ? "=" + it.intValue : "") + "; ");
    }
    sb.AppendLine("Light2D fields: " + names);
}
System.Action<Light2D, Vector3, Vector3, float, float, float, Color> configureLight = (l, pos, eul, outer, inner, nmd, col) => {
    l.transform.position = pos;
    l.transform.rotation = Quaternion.Euler(eul);
    l.lightType = Light2D.LightType.Point;
    l.color = col;
    var so = new SerializedObject(l);
    so.FindProperty("m_BlendStyleIndex").intValue = 1;            // 1 = Additive
    so.FindProperty("m_NormalMapQuality").intValue = 1;          // 本版本 1 = Accurate（2 = Disabled）
    var un = so.FindProperty("m_UseNormalMap"); if (un != null) un.boolValue = true;
    so.FindProperty("m_NormalMapDistance").floatValue = nmd;     // 本版本没有 m_PointLightDistance，法线照明距离在此
    so.FindProperty("m_PointLightOuterRadius").floatValue = outer;
    so.FindProperty("m_PointLightInnerRadius").floatValue = inner;
    so.FindProperty("m_PointLightOuterAngle").floatValue = 360f;
    so.FindProperty("m_PointLightInnerAngle").floatValue = 360f;
    var lay = so.FindProperty("m_ApplyToSortingLayers");
    if (lay != null && lay.arraySize == 0) { lay.arraySize = 1; lay.GetArrayElementAtIndex(0).intValue = 0; }
    so.ApplyModifiedPropertiesWithoutUndo();
    // 关键：编辑态下不调这两个，光没有 mesh / 包围球 → 截图永远没有光池
    tLight.GetMethod("UpdateMesh", bf, null, new[] { typeof(bool) }, null).Invoke(l, new object[] { true });
    tLight.GetMethod("UpdateBoundingSphere", bf, null, Type.EmptyTypes, null).Invoke(l, null);
    var mesh = tLight.GetField("m_Mesh", bf).GetValue(l) as Mesh;
    var chk = new SerializedObject(l);
    sb.AppendLine(l.name + " pos=" + pos.ToString("F2") + " eul=" + eul + " outer=" + chk.FindProperty("m_PointLightOuterRadius").floatValue + " inner=" + chk.FindProperty("m_PointLightInnerRadius").floatValue
        + " blend=" + chk.FindProperty("m_BlendStyleIndex").intValue + " nmq=" + chk.FindProperty("m_NormalMapQuality").intValue + " nmd=" + chk.FindProperty("m_NormalMapDistance").floatValue
        + " mesh=" + (mesh == null ? "null" : "v" + mesh.vertexCount) + " layers=" + chk.FindProperty("m_ApplyToSortingLayers").arraySize);
};
// 路灯点光：灯底、光片贴地（euler 90）、outer 6 / inner 2.5
configureLight(lampLight, new Vector3(5.18f, -1.49f, 0f), new Vector3(90f, 0f, 0f), 6f, 2.5f, 3f, new Color(1f, 0.86f, 0.55f, 1f));
// 招牌点光：招牌条处竖片，半径≈3.5
configureLight(signLight, new Vector3(1.5f, 4.0f, -0.2f), new Vector3(0f, 0f, 0f), 3.5f, 1.2f, 3f, new Color(0.35f, 1f, 0.9f, 1f));
// 全局光保持 blend 0（Multiply）做昼夜压暗
{
    var so = new SerializedObject(globalLight);
    so.FindProperty("m_BlendStyleIndex").intValue = 0;
    so.FindProperty("m_ApplyToSortingLayers").arraySize = 1; so.FindProperty("m_ApplyToSortingLayers").GetArrayElementAtIndex(0).intValue = 0;
    so.ApplyModifiedPropertiesWithoutUndo();
    tLight.GetMethod("UpdateMesh", bf, null, new[] { typeof(bool) }, null).Invoke(globalLight, new object[] { true });
    tLight.GetMethod("UpdateBoundingSphere", bf, null, Type.EmptyTypes, null).Invoke(globalLight, null);
    sb.AppendLine("Global Light blend=0 (Multiply)");
}
// 2D 渲染器混合样式（核对 0=Multiply 1=Additive）
try {
    var rdata = AssetDatabase.LoadAssetAtPath<ScriptableRendererData>("Assets/Settings/Renderer2D.asset");
    var rso = new SerializedObject(rdata);
    SerializedProperty styles = null; var pit = rso.GetIterator(); bool pe = true;
    while (pit.NextVisible(pe)) { pe = false; if (pit.isArray && pit.propertyPath.Contains("BlendStyle")) { styles = pit; break; } }
    if (styles != null) { var s = new StringBuilder(); for (int i = 0; i < styles.arraySize; i++) { var el = styles.GetArrayElementAtIndex(i); var bm = el.FindPropertyRelative("blendMode"); s.Append("[" + i + "]" + el.FindPropertyRelative("name").stringValue + "=" + (bm == null ? "?" : bm.intValue.ToString()) + " "); } sb.AppendLine("blend styles: " + s); }
    else sb.AppendLine("blend styles: property not found");
} catch (System.Exception e) { sb.AppendLine("blend styles: " + e.Message); }

// ---------------------------------------------------------------- 4) 维修店投影对象
var oldShadow = GameObject.Find("shop-repair-shadow"); if (oldShadow != null) UnityEngine.Object.DestroyImmediate(oldShadow);
var shadowMatPath = "Assets/Flux/Materials/shop-repair.shadow.mat";
if (AssetDatabase.LoadAssetAtPath<Material>(shadowMatPath) != null) AssetDatabase.DeleteAsset(shadowMatPath);
var shadowMat = new Material(shadowShader);
shadowMat.SetTexture("_MaskTex", AssetDatabase.LoadAssetAtPath<Texture2D>(texDir + "/shop-repair-p60-x96.mask.png"));
shadowMat.SetFloat("_BaseY", -3.383f);
shadowMat.SetVector("_SpriteSize", new Vector4(12f, 12f, 0f, 0f));
shadowMat.SetFloat("_SunAzimuth", 240f); shadowMat.SetFloat("_SunElevation", 14f); shadowMat.SetFloat("_ShadowLength", 0.32f);
shadowMat.SetFloat("_Squash", 0.25f);
var sc = shadowMat.GetColor("_ShadowColor"); sc.a = 0.6f; shadowMat.SetColor("_ShadowColor", sc);
AssetDatabase.CreateAsset(shadowMat, shadowMatPath);
var shadowGo = new GameObject("shop-repair-shadow");
shadowGo.transform.position = shopGo.transform.position; shadowGo.transform.rotation = shopGo.transform.rotation; shadowGo.transform.localScale = shopGo.transform.localScale;
var shadowSr = shadowGo.AddComponent<SpriteRenderer>();
shadowSr.sprite = AssetDatabase.LoadAssetAtPath<Sprite>(texDir + "/shop-repair-p60-x96.mask.png");
shadowSr.sortingOrder = 1;
shadowSr.sharedMaterial = shadowMat;
sb.AppendLine("shadow: sprite=" + (shadowSr.sprite != null ? shadowSr.sprite.name : "null") + " order=1 baseY=-3.383 size=(12,12)");

// ---------------------------------------------------------------- 5) 删掉空的 post.asset 重建 profile
var vol = GameObject.Find("Post").GetComponent<Volume>();
var postPath = "Assets/Flux/FluxStreet.post.asset";
var oldProfile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(postPath);
if (oldProfile != null) AssetDatabase.DeleteAsset(postPath);
var profile = ScriptableObject.CreateInstance<VolumeProfile>();
AssetDatabase.CreateAsset(profile, postPath);
System.Action<VolumeComponent> addComp = (c) => { if (c != null && !AssetDatabase.Contains(c)) AssetDatabase.AddObjectToAsset(c, profile); };
var bloom = profile.Add<Bloom>(true); addComp(bloom); bloom.intensity.Override(0.6f); bloom.threshold.Override(0.95f); bloom.scatter.Override(0.6f);
var ca = profile.Add<ColorAdjustments>(true); addComp(ca); ca.colorFilter.Override(Color.white); ca.saturation.Override(0f); ca.contrast.Override(0f);
var vg = profile.Add<Vignette>(true); addComp(vg); vg.intensity.Override(0.3f);
EditorUtility.SetDirty(profile);
AssetDatabase.SaveAssets();
var reloaded = AssetDatabase.LoadAllAssetsAtPath(postPath);
vol.sharedProfile = profile; vol.isGlobal = true;
sb.AppendLine("post profile rebuilt: subassets=" + reloaded.Length + " components=" + profile.components.Count + " (Bloom 0.6/0.95, ColorAdjustments, Vignette 0.3)");

// ---------------------------------------------------------------- 6) FluxTimeOfDay + 三预设
var todGo = GameObject.Find("TimeOfDay"); if (todGo == null) todGo = new GameObject("TimeOfDay");
var tod = todGo.GetComponent<Flux.FluxTimeOfDay>(); if (tod == null) tod = todGo.AddComponent<Flux.FluxTimeOfDay>();
tod.dawn = new Flux.FluxTodPreset {
    name = "dawn", sunAzimuth = 75f, sunElevation = 22f,
    sunColor = new Color(1.0f, 0.95f, 0.82f, 1f), ambientColor = new Color(0.42f, 0.50f, 0.68f, 1f), emissiveColor = new Color(0.6f, 0.6f, 0.6f, 1f),
    globalColor = new Color(1f, 0.97f, 0.94f, 1f), globalIntensity = 0.9f,
    lampColor = new Color(1f, 0.86f, 0.55f, 1f), lampIntensity = 0.5f, signColor = new Color(0.35f, 1f, 0.9f, 1f), signIntensity = 0.3f,
    shadowAlpha = 0.45f, shadowLength = 0.25f,
    colorFilter = Color.white, saturation = 5f, contrast = 5f, bloomIntensity = 0.35f, bloomThreshold = 1.0f, vignette = 0.25f };
tod.dusk = new Flux.FluxTodPreset {
    name = "dusk", sunAzimuth = 240f, sunElevation = 14f,
    sunColor = new Color(1.6f, 0.72f, 0.32f, 1f), ambientColor = new Color(0.38f, 0.30f, 0.46f, 1f), emissiveColor = new Color(1.4f, 1.4f, 1.4f, 1f),
    globalColor = new Color(1f, 0.9f, 0.85f, 1f), globalIntensity = 0.75f,
    lampColor = new Color(1f, 0.86f, 0.55f, 1f), lampIntensity = 1.6f, signColor = new Color(0.35f, 1f, 0.9f, 1f), signIntensity = 1.4f,
    shadowAlpha = 0.6f, shadowLength = 0.32f,
    colorFilter = new Color(1f, 0.97f, 0.93f, 1f), saturation = 12f, contrast = 12f, bloomIntensity = 0.6f, bloomThreshold = 0.9f, vignette = 0.3f };
tod.night = new Flux.FluxTodPreset {
    name = "night", sunAzimuth = 300f, sunElevation = 40f,
    sunColor = new Color(0.22f, 0.28f, 0.45f, 1f), ambientColor = new Color(0.10f, 0.13f, 0.25f, 1f), emissiveColor = new Color(3.2f, 3.2f, 3.2f, 1f),
    globalColor = new Color(0.6f, 0.7f, 1.0f, 1f), globalIntensity = 0.35f,
    lampColor = new Color(1f, 0.86f, 0.55f, 1f), lampIntensity = 3.0f, signColor = new Color(0.35f, 1f, 0.9f, 1f), signIntensity = 2.2f,
    shadowAlpha = 0.2f, shadowLength = 0.2f,
    colorFilter = new Color(0.9f, 0.95f, 1f, 1f), saturation = -5f, contrast = 10f, bloomIntensity = 0.9f, bloomThreshold = 0.95f, vignette = 0.35f };
tod.globalLight = globalLight; tod.lampLight = lampLight; tod.signLight = signLight; tod.volume = vol;
var relit = new System.Collections.Generic.List<Renderer> { shopSr, lampSr, treeSr };
if (groundRenderer != null) relit.Add(groundRenderer);
tod.relitSprites = relit.ToArray();
tod.shadowSprites = new Renderer[] { shadowSr };
tod.preset = Flux.FluxTimeOfDayPreset.Dusk;
tod.Apply(Flux.FluxTimeOfDayPreset.Dusk);
foreach (var r in tod.relitSprites) if (r != null && r.sharedMaterial != null) EditorUtility.SetDirty(r.sharedMaterial);
foreach (var r in tod.shadowSprites) if (r != null && r.sharedMaterial != null) EditorUtility.SetDirty(r.sharedMaterial);
sb.AppendLine("FluxTimeOfDay on '" + todGo.name + "': relit=" + tod.relitSprites.Length + " shadow=" + tod.shadowSprites.Length + " preset=dusk sunDir=" + Flux.FluxTimeOfDay.SunDirection(240f, 14f).ToString("F3"));

// 点光/全局光再刷一次 mesh + 包围球（Apply 改了颜色强度后再保险一次）
foreach (var l in UnityEngine.Object.FindObjectsOfType<Light2D>()) {
    tLight.GetMethod("UpdateMesh", bf, null, new[] { typeof(bool) }, null).Invoke(l, new object[] { true });
    tLight.GetMethod("UpdateBoundingSphere", bf, null, Type.EmptyTypes, null).Invoke(l, null);
}

// ---------------------------------------------------------------- 7) 保存
EditorSceneManager.MarkSceneDirty(scene);
bool saved = EditorSceneManager.SaveScene(scene);
AssetDatabase.SaveAssets();
EditorApplication.QueuePlayerLoopUpdate();
UnityEditorInternal.InternalEditorUtility.RepaintAllViews();
SceneView.RepaintAll();
sb.AppendLine("scene saved=" + saved + " -> " + scene.path);
return sb.ToString();
