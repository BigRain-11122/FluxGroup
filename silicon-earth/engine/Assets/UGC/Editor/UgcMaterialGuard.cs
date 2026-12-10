#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;

namespace SiliconEarth.Ugc.Editor
{
    /// <summary>材质守卫：POLYGON 少数 prefab 的材质不是 URP shader，在 URP 下会整片洋红。
    /// 抽成公共类，建造窗口 / 自动搭街 / 导入地块统一调用——不能只在 QA 脚本里修。
    /// 只替换内存里的 sharedMaterial，不写回 prefab（_Reference 是只读参考库）。</summary>
    public static class UgcMaterialGuard
    {
        /// <summary>返回修了几处（0 = 本来就干净）。</summary>
        public static int Fix(GameObject go)
        {
            if (go == null) return 0;
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            if (lit == null) return 0;

            int fixedCount = 0;
            var renderers = go.GetComponentsInChildren<Renderer>(true);
            for (int r = 0; r < renderers.Length; r++)
            {
                var mats = renderers[r].sharedMaterials;
                if (mats == null || mats.Length == 0) continue;
                bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    var src = mats[i];
                    if (src == null) continue;
                    if (src.shader != null && src.shader.name.StartsWith("Universal Render Pipeline/", System.StringComparison.Ordinal))
                        continue;

                    var clone = new Material(lit) { name = src.name + "_URP" };
                    if (src.HasProperty("_MainTex")) clone.SetTexture("_BaseMap", src.GetTexture("_MainTex"));
                    if (src.HasProperty("_BaseMap")) clone.SetTexture("_BaseMap", src.GetTexture("_BaseMap"));
                    if (src.HasProperty("_Color")) clone.SetColor("_BaseColor", src.GetColor("_Color"));
                    if (src.HasProperty("_BaseColor")) clone.SetColor("_BaseColor", src.GetColor("_BaseColor"));
                    mats[i] = clone;
                    changed = true;
                    fixedCount++;
                }
                if (changed) renderers[r].sharedMaterials = mats;
            }
            return fixedCount;
        }
    }
}
#endif
