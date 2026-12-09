// 验证：两个着色器无编译错误、FluxTimeOfDay 类型已编入
using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEditor;
using System.Text;
var sb = new StringBuilder();
foreach (var sn in new[] { "Flux/SpriteRelight", "Flux/ShadowProjector", "Universal Render Pipeline/2D/Sprite-Lit-Default" }) {
    var sh = Shader.Find(sn);
    if (sh == null) { sb.AppendLine("SHADER " + sn + ": NOT FOUND"); continue; }
    sb.Append("SHADER " + sn + ": id=" + sh.GetInstanceID() + " supported=" + sh.isSupported + " passes=" + sh.passCount + " hasError=" + ShaderUtil.ShaderHasError(sh));
    var msgs = ShaderUtil.GetShaderMessages(sh);
    if (msgs != null && msgs.Length > 0) foreach (var m in msgs) sb.Append(" | " + m.severity + ": " + m.message + " @" + m.file + ":" + m.line);
    sb.AppendLine();
}
System.Type found = null;
foreach (var asm in System.AppDomain.CurrentDomain.GetAssemblies()) {
    var t = asm.GetType("Flux.FluxTimeOfDay");
    if (t != null) { found = t; sb.AppendLine("TYPE Flux.FluxTimeOfDay in " + asm.GetName().Name + " asm=" + asm.FullName); break; }
}
if (found == null) sb.AppendLine("TYPE Flux.FluxTimeOfDay: NOT FOUND");
else {
    foreach (var m in found.GetMethods(System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.DeclaredOnly)) sb.Append(" method " + m.Name);
    sb.AppendLine();
}
var go = new GameObject("__probe_tod");
try { var c = go.AddComponent(found); sb.AppendLine("AddComponent OK: " + (c != null)); } catch (System.Exception e) { sb.AppendLine("AddComponent FAIL: " + e.Message); }
Object.DestroyImmediate(go);
var rdata = AssetDatabase.LoadAssetAtPath<ScriptableRendererData>("Assets/Settings/Renderer2D.asset");
sb.AppendLine("Renderer2D=" + (rdata ? rdata.GetType().Name : "null"));
return sb.ToString();
