// 硅基宇宙原创，2026-12-10。SiToonExtensionDriver —— NPR 扩展库 v2 的全局参数驱动。
// 为什么用全局而不是每材质：ramp/matcap/rim 作为「全城统一视觉语言」由一处驱动，
// 零 CBUFFER 改动、零跨 pass 一致性风险；需按材质微调时再下沉到 UnityPerMaterial。
// 默认值 = 米哈游风：冷色边缘光从俯视角把物体与街景分离，ramp 关闭（走程序化三段色）。
#if UNITY_EDITOR
using UnityEditor;
#endif
using UnityEngine;

namespace SiliconEarth.Rendering
{
    [ExecuteAlways]
    [AddComponentMenu("Silicon Earth/Toon Extension Driver")]
    public sealed class SiToonExtensionDriver : MonoBehaviour
    {
        [Header("Rim Light（全局边缘光）")]
        public Color rimColor = new Color(0.35f, 0.72f, 0.82f, 1f); // 冷青，夜景发光感
        [Range(0.5f, 8f)] public float rimPower = 2.5f;
        [Range(0f, 1f)] public float rimSize = 0.55f;
        [Range(0f, 2f)] public float rimStrength = 0.6f;

        [Header("Ramp LUT（默认关，走程序化三段色）")]
        public Texture2D rampTex;
        [Range(0f, 1f)] public float rampOn = 0f;

        [Header("Matcap（金属环境反射，默认关）")]
        public Texture2D matcapTex;
        [Range(0f, 2f)] public float matcapStrength = 0f;

        [Header("Aniso 高光（头发/拉丝金属，默认关）")]
        [Range(0f, 4f)] public float anisoPower = 24f;
        [Range(0f, 2f)] public float anisoStrength = 0f;

        [Header("Dither 溶解（alpha 软边，默认关）")]
        [Range(0f, 1f)] public float ditherOn = 0f;

        static readonly int _RimColor = Shader.PropertyToID("_SiRimColorG");
        static readonly int _RimPower = Shader.PropertyToID("_SiRimPowerG");
        static readonly int _RimSize = Shader.PropertyToID("_SiRimSizeG");
        static readonly int _RimStrength = Shader.PropertyToID("_SiRimStrengthG");
        static readonly int _RampOn = Shader.PropertyToID("_SiRampOn");
        static readonly int _Matcap = Shader.PropertyToID("_SiMatcapStrength");
        static readonly int _RampTex = Shader.PropertyToID("_SiRampTex");
        static readonly int _MatcapTex = Shader.PropertyToID("_SiMatcapTex");
        static readonly int _AnisoPower = Shader.PropertyToID("_SiAnisoPower");
        static readonly int _AnisoStrength = Shader.PropertyToID("_SiAnisoStrength");
        static readonly int _DitherOn = Shader.PropertyToID("_SiDitherOn");

        void OnEnable() => Apply();
        void OnValidate() => Apply();

        public void Apply()
        {
            Shader.SetGlobalColor(_RimColor, rimColor);
            Shader.SetGlobalFloat(_RimPower, rimPower);
            Shader.SetGlobalFloat(_RimSize, rimSize);
            Shader.SetGlobalFloat(_RimStrength, rimStrength);
            Shader.SetGlobalFloat(_RampOn, rampOn);
            Shader.SetGlobalFloat(_Matcap, matcapStrength);
            Shader.SetGlobalFloat(_AnisoPower, anisoPower);
            Shader.SetGlobalFloat(_AnisoStrength, anisoStrength);
            Shader.SetGlobalFloat(_DitherOn, ditherOn);
            if (rampTex != null) Shader.SetGlobalTexture(_RampTex, rampTex);
            if (matcapTex != null) Shader.SetGlobalTexture(_MatcapTex, matcapTex);
        }
    }
}
