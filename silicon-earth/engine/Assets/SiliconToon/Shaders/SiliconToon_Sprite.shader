// 硅基世界原创实现，2026-12-10。SiliconToon/Sprite — 2D 域（D7）卡通 Sprite/Tilemap/UI 特效。
// 定位：2D 与 3D 共享同一套视觉语言（三色板/色阶/描边），但不背 3D 的 PBR 成本。
// 能力：SDF 描边（距离场膨胀，比 alpha 膨胀干净）、调色（饱和/对比/色调）、HDR 发光、像素吸附、Alpha 裁剪。
// 说明：本支是 Unlit 路径，任何 URP Renderer 都可用；2D 光照（Light2D）需独立 Renderer2D 资产，见 RENDER-TAXONOMY-v1.md §7。
Shader "SiliconToon/Sprite"
{
    Properties
    {
        [PerRendererData] _MainTex("Sprite Texture", 2D) = "white" {}
        [MainColor] _Color("Tint", Color) = (1,1,1,1)

        [Header(SDF Outline)]
        [ToggleUI] _UseSDF("Use SDF (Alpha = distance)", Float) = 0
        _OutlineWidth("Outline Width (px)", Range(0.0, 16.0)) = 1.5
        _SDFThreshold("SDF Threshold", Range(0.0, 1.0)) = 0.5
        [HDR] _OutlineColor("Outline Color", Color) = (0.05, 0.07, 0.09, 1)

        [Header(Grade)]
        _Saturation("Saturation", Range(0.0, 2.0)) = 1.0
        _Contrast("Contrast", Range(0.5, 2.0)) = 1.0
        [HDR] _GlowColor("Glow Color", Color) = (1, 1, 1, 1)
        _GlowIntensity("Glow Intensity", Range(0.0, 8.0)) = 0.0

        [Header(Pixel)]
        [ToggleUI] _PixelSnap("Pixel Snap", Float) = 0
        [ToggleUI] _AlphaClip("__clip", Float) = 0.0
        _Cutoff("Alpha Cutoff", Range(0.0, 1.0)) = 0.5

        [HideInInspector] _RendererColor("RendererColor", Color) = (1,1,1,1)
        [HideInInspector] _Flip("Flip", Vector) = (1,1,1,1)
        [HideInInspector] _AlphaTex("External Alpha", 2D) = "white" {}
        [HideInInspector] _EnableExternalAlpha("Enable External Alpha", Float) = 0
    }

    SubShader
    {
        Tags
        {
            "Queue" = "Transparent"
            "IgnoreProjector" = "True"
            "RenderType" = "Transparent"
            "PreviewType" = "Plane"
            "CanUseSpriteAtlas" = "True"
            "RenderPipeline" = "UniversalPipeline"
        }

        Cull Off
        Lighting Off
        ZWrite Off
        Blend One OneMinusSrcAlpha   // 预乘 alpha：2D 叠层不发灰

        Pass
        {
            Name "SpriteForward"
            Tags { "LightMode" = "UniversalForward" }

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_instancing

            #pragma shader_feature_local _SDF_OUTLINE
            #pragma shader_feature_local_fragment _ALPHATEST_ON
            #pragma shader_feature_local_vertex _PIXEL_SNAP
            #pragma shader_feature_local_fragment _GLOW

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);
            float4 _MainTex_TexelSize;

            CBUFFER_START(UnityPerMaterial)
                float4 _Color;
                float4 _OutlineColor;
                float  _OutlineWidth;
                float  _SDFThreshold;
                float  _Saturation;
                float  _Contrast;
                float4 _GlowColor;
                float  _GlowIntensity;
                float  _UseSDF;
                float  _PixelSnap;
                float  _Cutoff;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float4 color      : COLOR;
                float2 uv         : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float4 color      : COLOR;
                float2 uv         : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings Vert(Attributes v)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.positionCS = TransformObjectToHClip(v.positionOS.xyz);
                o.uv = v.uv;
                o.color = v.color * _Color;
                #ifdef _PIXEL_SNAP
                    // 像素吸附：把 UV 落到贴图纹素中心，防半像素抖动（像素画风必需）。
                    o.uv = (floor(o.uv * _MainTex_TexelSize.zw) + 0.5) * _MainTex_TexelSize.xy;
                #endif
                return o;
            }

            // SDF 描边：Alpha 通道存距离场，四方向采样取最大，得到"外扩一圈"的干净描边。
            half SampleSDF(float2 uv) { return SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, uv).a; }

            half4 Frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);

                half4 c = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv) * i.color;

                #ifdef _SDF_OUTLINE
                {
                    half d = c.a;
                    float2 t = _MainTex_TexelSize.xy * max(0.0, _OutlineWidth);
                    half m = d;
                    m = max(m, SampleSDF(i.uv + float2( t.x, 0)));
                    m = max(m, SampleSDF(i.uv + float2(-t.x, 0)));
                    m = max(m, SampleSDF(i.uv + float2(0,  t.y)));
                    m = max(m, SampleSDF(i.uv + float2(0, -t.y)));
                    m = max(m, SampleSDF(i.uv + float2( t.x,  t.y) * 0.7071));
                    m = max(m, SampleSDF(i.uv + float2(-t.x,  t.y) * 0.7071));
                    m = max(m, SampleSDF(i.uv + float2( t.x, -t.y) * 0.7071));
                    m = max(m, SampleSDF(i.uv + float2(-t.x, -t.y) * 0.7071));

                    half inside  = step(_SDFThreshold, d);
                    half outside = step(_SDFThreshold, m) * (1.0 - inside);
                    c.rgb = lerp(c.rgb, _OutlineColor.rgb, outside * _OutlineColor.a);
                    c.a = max(c.a, outside * _OutlineColor.a);
                }
                #endif

                #ifdef _ALPHATEST_ON
                    clip(c.a - _Cutoff);
                #endif

                // 调色：保持 2D 与 3D 的色调一致（饱和度/对比以中性 1.0 为原点）。
                half L = dot(c.rgb, half3(0.2126, 0.7152, 0.0722));
                c.rgb = lerp((half3)L, c.rgb, _Saturation);
                c.rgb = (c.rgb - 0.5h) * _Contrast + 0.5h;

                #ifdef _GLOW
                    c.rgb += _GlowColor.rgb * _GlowIntensity * c.a;
                #endif

                return c;
            }
            ENDHLSL
        }
    }

    FallBack "Sprites/Default"
}
