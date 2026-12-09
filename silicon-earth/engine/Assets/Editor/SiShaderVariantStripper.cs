// Silicon Earth original shader variant stripper (2026-12-09).
// Large-scale builds must cap variants. This IPreprocessShaders callback removes variant
// combinations the project never uses, at BUILD time only (editor rendering is unaffected).
// Conservative rules: only strip things we can prove are unused here.
//  - _SHADOWS_SOFT_LOW / _SHADOWS_SOFT_MEDIUM / _SHADOWS_SOFT_HIGH: project uses URP quality
//    tiers that select a single soft-shadow filter; keep _SHADOWS_SOFT only.
//  - _ADDITIONAL_LIGHTS_VERTEX: project uses per-pixel additional lights.
//  - _MAIN_LIGHT_SHADOWS_SCREEN: only needed for screen-space shadows (not used).
// Usage: automatic during BuildPlayer (no manual call needed).
#if UNITY_EDITOR
using System.Collections.Generic;
using UnityEditor.Build;
using UnityEditor.Rendering;
using UnityEngine;
using UnityEngine.Rendering;

namespace SiliconEarth.EditorTools
{
    public sealed class SiShaderVariantStripper : IPreprocessShaders
    {
        public int callbackOrder { get { return 0; } }

        private static readonly ShaderKeyword K_SOFT_LOW = new ShaderKeyword("_SHADOWS_SOFT_LOW");
        private static readonly ShaderKeyword K_SOFT_MED = new ShaderKeyword("_SHADOWS_SOFT_MEDIUM");
        private static readonly ShaderKeyword K_SOFT_HIGH = new ShaderKeyword("_SHADOWS_SOFT_HIGH");
        private static readonly ShaderKeyword K_ADD_VERTEX = new ShaderKeyword("_ADDITIONAL_LIGHTS_VERTEX");
        private static readonly ShaderKeyword K_SHADOW_SCREEN = new ShaderKeyword("_MAIN_LIGHT_SHADOWS_SCREEN");

        public void OnProcessShader(Shader shader, ShaderSnippetData snippet, IList<ShaderCompilerData> data)
        {
            // Only touch our own cel shaders; leave third-party packages alone.
            if (shader == null || !shader.name.StartsWith("SiliconToon/")) return;

            int removed = 0;
            for (int i = data.Count - 1; i >= 0; i--)
            {
                var k = data[i].shaderKeywordSet;
                bool drop = false;
                if (k.IsEnabled(K_SOFT_LOW) || k.IsEnabled(K_SOFT_MED) || k.IsEnabled(K_SOFT_HIGH)) drop = true;
                else if (k.IsEnabled(K_ADD_VERTEX)) drop = true;
                else if (k.IsEnabled(K_SHADOW_SCREEN)) drop = true;
                if (drop) { data.RemoveAt(i); removed++; }
            }
            if (removed > 0)
                Debug.Log("[SIVAR-STRIP] " + shader.name + " removed=" + removed + " remaining=" + data.Count);
        }
    }
}
#endif
