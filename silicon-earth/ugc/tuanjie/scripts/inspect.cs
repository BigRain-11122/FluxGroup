using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.Text;
var sb = new StringBuilder();
foreach (var f in new[] { "shop-repair-p60-x96", "lamp-street-p60-x96", "tree-street-p60-x96" }) {
    foreach (var s in new[] { "albedo", "normal", "mask", "ao", "emissive", "depth" }) {
        var p = "Assets/Flux/Tex/" + f + "." + s + ".png";
        var t = AssetDatabase.LoadAssetAtPath<Texture2D>(p);
        var ti = AssetImporter.GetAtPath(p) as TextureImporter;
        sb.AppendLine(f + "." + s + ": " + (t == null ? "NULL" : t.width + "x" + t.height + " fmt=" + t.format) + " | type=" + (ti == null ? "?" : ti.textureType.ToString()) + " sRGB=" + (ti == null ? "?" : ti.sRGBTexture.ToString()) + " comp=" + (ti == null ? "?" : ti.textureCompression.ToString()) + " wrap=" + (ti == null ? "?" : ti.wrapMode.ToString()));
    }
}
var sp = AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Flux/Tex/shop-repair-p60-x96.albedo.png");
sb.AppendLine("shop sprite: rect=" + sp.rect + " pivot=" + sp.pivot + " ppu=" + sp.pixelsPerUnit + " bounds=" + sp.bounds);
sb.AppendLine("gb: " + System.IO.File.ReadAllText("Assets/Flux/Tex/shop-repair-p60-x96.gb.json"));
var scene = EditorSceneManager.OpenScene("Assets/Scenes/FluxStreet.unity", OpenSceneMode.Single);
foreach (var root in scene.GetRootGameObjects()) {
    sb.Append(root.name + " pos=" + root.transform.position + " euler=" + root.transform.eulerAngles);
    var sr = root.GetComponent<SpriteRenderer>();
    if (sr != null) sb.Append(" sprite=" + (sr.sprite ? sr.sprite.name : "null") + " so=" + sr.sortingOrder + " layer=" + sr.sortingLayerName + " mat=" + (sr.sharedMaterial ? sr.sharedMaterial.name : "null") + " size=" + sr.size + " drawMode=" + sr.drawMode + " bounds=" + sr.bounds);
    var l2 = root.GetComponent<Light2D>();
    if (l2 != null) {
        var so = new SerializedObject(l2);
        var d = so.FindProperty("m_PointLightDistance");
        var names = new System.Collections.Generic.List<string>();
        var p = so.GetIterator(); bool enter = true; while (p.NextVisible(enter)) { enter = false; names.Add(p.name); }
        sb.Append(" light type=" + l2.lightType + " color=" + l2.color + " int=" + l2.intensity + " shadowInt=" + l2.shadowIntensity + " nmq=" + l2.normalMapQuality + " nmDist=" + l2.normalMapDistance + " dist=" + (d == null ? "N/A" : d.floatValue.ToString()) + " props=" + string.Join(",", names));
    }
    var vol = root.GetComponent<Volume>();
    if (vol != null && vol.sharedProfile != null) foreach (var c in vol.sharedProfile.components) sb.Append(" | pp " + c.GetType().Name);
    var cam = root.GetComponent<Camera>();
    if (cam != null) sb.Append(" cam ortho=" + cam.orthographic + " size=" + cam.orthographicSize + " rect=" + cam.rect + " pos=" + cam.transform.position);
    sb.AppendLine();
}
var rpa = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
sb.AppendLine("pipeline=" + (rpa ? rpa.name : "null"));
var rdata = AssetDatabase.LoadAssetAtPath<ScriptableRendererData>("Assets/Settings/Renderer2D.asset");
sb.AppendLine("Renderer2D.asset=" + (rdata ? rdata.GetType().Name + " " + rdata.name : "null"));
return sb.ToString();
