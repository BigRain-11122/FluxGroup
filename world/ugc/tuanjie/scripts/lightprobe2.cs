// 探针2：从贴图像素定位灯头/招牌（自发光/材质图质心）→ 世界坐标；并把点光切到 Additive(1) 验证光池
using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.IO;
using System.Text;
var scene = EditorSceneManager.OpenScene("Assets/Scenes/FluxStreet.unity", OpenSceneMode.Single);
var sb = new StringBuilder();
System.Func<string, Color32[]> load = rel => { var t = new Texture2D(2, 2); t.LoadImage(File.ReadAllBytes(rel)); var px = t.GetPixels32(); Object.DestroyImmediate(t); return px; };
System.Func<string, float, float, Vector2> centroid = (rel, target, tol) => {
    var px = load(rel); int w = 1152; double sx = 0, sy = 0; int n = 0;
    for (int y = 0; y < 1152; y++) for (int x = 0; x < w; x++) { var c = px[y * w + x]; if (c.a < 128) continue; float v = (c.r + c.g + c.b) / 3f; if (Mathf.Abs(v - target) <= tol) { sx += x; sy += y; n++; } }
    if (n == 0) return Vector2.zero; return new Vector2((float)(sx / n), (float)(sy / n));
};
foreach (var go in scene.GetRootGameObjects()) {
    var sr = go.GetComponent<SpriteRenderer>();
    if (sr == null || sr.sprite == null) continue;
    var id = sr.sprite.name.Replace(".albedo", "");
    if (!(id.StartsWith("lamp") || id.StartsWith("shop"))) continue;
    sb.AppendLine(go.name + " pos=" + go.transform.position + " scale=" + go.transform.localScale);
    // 自发光质心（emissive 亮度 > 0.2）
    var epx = load("Assets/Flux/Tex/" + id + ".emissive.png"); double ex = 0, ey = 0; int en = 0; double minX = 9999, maxX = -1, minY = 9999, maxY = -1;
    for (int y = 0; y < 1152; y++) for (int x = 0; x < 1152; x++) { var c = epx[y * 1152 + x]; if (c.a < 128) continue; if (c.r + c.g + c.b > 60) { ex += x; ey += y; en++; if (x < minX) minX = x; if (x > maxX) maxX = x; if (y < minY) minY = y; if (y > maxY) maxY = y; } }
    if (en > 0) { var ec = new Vector2((float)(ex / en), (float)(ey / en)); sb.AppendLine("  emissive n=" + en + " centroid(px,bottom-origin)=(" + ec.x + "," + ec.y + ") bbox x[" + minX + "," + maxX + "] y[" + minY + "," + maxY + "] colorSample=" + epx[(int)ec.y * 1152 + (int)ec.x]); }
    // 材质图：sign=17*9=153, lamp=18*9=162, glassLit=16*9=144
    foreach (var kv in new[] { new KeyValuePair<string, float>("sign", 153f), new KeyValuePair<string, float>("lamp", 162f), new KeyValuePair<string, float>("glassLit", 144f) }) {
        var c = centroid("Assets/Flux/Tex/" + id + ".material.png", kv.Value, 3.5f);
        var n = 0; var mpx = load("Assets/Flux/Tex/" + id + ".material.png"); for (int i = 0; i < mpx.Length; i++) if (mpx[i].a >= 128 && Mathf.Abs((mpx[i].r + mpx[i].g + mpx[i].b) / 3f - kv.Value) <= 3.5f) n++;
        if (n > 0) sb.AppendLine("  material " + kv.Key + " n=" + n + " centroid(px,bottom-origin)=(" + c.x + "," + c.y + ")");
    }
    // 遮罩最低不透明行（地面线）
    var m = load("Assets/Flux/Tex/" + id + ".mask.png"); int low = -1, high = -1, lx = 9999, hx = -1;
    for (int y = 0; y < 1152; y++) for (int x = 0; x < 1152; x++) if (m[y * 1152 + x].a > 128) { if (low < 0) low = y; high = y; if (x < lx) lx = x; if (x > hx) hx = x; }
    sb.AppendLine("  mask opaque rows(bottom-origin) [" + low + "," + high + "] cols[" + lx + "," + hx + "] => baseY_obj=" + ((low - 576) / 96f) + " maskSample=" + m[(low + 10) * 1152 + (lx + 10)]);
}
// 点光切 Additive(1) 验证
foreach (var l2 in Object.FindObjectsOfType<Light2D>()) {
    if (l2.lightType != Light2D.LightType.Point) continue;
    var so = new SerializedObject(l2);
    so.FindProperty("m_BlendStyleIndex").intValue = 1;
    so.ApplyModifiedPropertiesWithoutUndo();
    sb.AppendLine(l2.name + " -> blendStyle=1 pos=" + l2.transform.position);
}
return sb.ToString();
