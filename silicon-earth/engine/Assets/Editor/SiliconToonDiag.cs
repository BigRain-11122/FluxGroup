#if UNITY_EDITOR
// 硅基世界原创。全量导出 SiliconToon shader 的 ShaderUtil 消息（不限级别）。
using UnityEditor;
using UnityEngine;

public static class SiliconToonDiag
{
    public static void Run()
    {
        string[] names = { "SiliconToon/Ground", "SiliconToon/Building",
                           "SiliconToon/Character", "SiliconToon/Particle" };
        foreach (var n in names)
        {
            Shader s = Shader.Find(n);
            if (s == null) continue;
            bool hasErr = ShaderUtil.ShaderHasError(s);
            var msgs = ShaderUtil.GetShaderMessages(s);
            Debug.Log("[ST-ALL] " + n + " hasError=" + hasErr +
                      " msgCount=" + (msgs == null ? 0 : msgs.Length));
            if (msgs != null)
            {
                foreach (var m in msgs)
                {
                    string msg = m.message != null ? m.message.Replace("\n", " ") : "(null)";
                    Debug.Log("[ST-MSG] " + n + " line=" + m.line + " [" + m.severity + "] " +
                              msg.Substring(0, Mathf.Min(220, msg.Length)));
                }
            }
        }
        EditorApplication.Exit(0);
    }
}
#endif
