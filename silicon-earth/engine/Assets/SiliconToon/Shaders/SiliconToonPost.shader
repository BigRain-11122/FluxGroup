// 硅基世界原创实现，2026-12-09。SiliconToon 卡通后处理（全屏单 pass，零额外依赖）。
// 设计定位：接在 URP 内置后处理（Tonemap/Bloom/DoF）之后，做"卡通化收口"——
// 亮度色阶量化（保色相）、冷暖分离、对比/饱和/抬暗部、径向色差、暗角、颗粒、高度雾。
// 性能纪律：所有效果共用一次全屏采样；关闭项以 uniform 早退，不做额外 pass。
// API 口径：URP 14.2（团结 2022.3.62t19），Blitter 绑定 _BlitTexture/_BlitScaleBias。
Shader "Hidden/SiliconToon/Post"
{
    Properties
    {
        _MainTex ("Source", 2D) = "white" {}
    }

    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" }
        ZTest Always ZWrite Off Cull Off

        Pass
        {
            Name "SiToonPost"
            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

            TEXTURE2D_X(_BlitTexture);
            SAMPLER(sampler_LinearClamp);
            float4 _BlitScaleBias;

            float  _SiStrength;
            float  _SiBands;
            float  _SiBandSoftness;
            float  _SiBandStrength;
            float4 _SiShadowTint;
            float4 _SiHighlightTint;
            float  _SiTintStrength;
            float  _SiContrast;
            float  _SiSaturation;
            float  _SiLift;
            float  _SiCa;
            float  _SiVignette;
            float  _SiGrain;
            float4 _SiFogColor;
            float  _SiFogDensity;
            float  _SiFogHeight;
            float  _SiFogFalloff;
            float  _SiFogStart;

            struct Attributes
            {
                uint vertexID : SV_VertexID;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings Vert(Attributes input)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.positionCS = GetFullScreenTriangleVertexPosition(input.vertexID);
                o.uv = GetFullScreenTriangleTexCoord(input.vertexID) * _BlitScaleBias.xy + _BlitScaleBias.zw;
                return o;
            }

            float SiLuma(float3 c) { return dot(c, float3(0.2126, 0.7152, 0.0722)); }

            float SiHash(float2 p)
            {
                return frac(sin(dot(p, float2(12.9898, 78.233))) * 43758.5453);
            }

            // 保色相色阶量化：只量化亮度，色相/色度按比例保留，暗部不塌成纯色块。
            float3 SiQuantizeLuma(float3 c, float bands, float softness, float strength)
            {
                if (bands < 1.5 || strength <= 0.0) return c;
                float L = SiLuma(c);
                float bn = max(1.0, bands - 1.0);
                float x = saturate(L) * bn;
                float base = floor(x);
                // 【重要】量化取"档中点"而非档下界。
                // 下界量化（base/bn）等价于 floor，会把整幅画面平均压暗约半个色阶
                // （实测 L≈0.45 → 0.25，全屏 MAD≈24、观感"发灰变暗"）。
                // 档中点保持平均亮度不变，同时仍然产生离散色块 —— 这才是卡通要的"分层"而非"变脏"。
                float Lq = (base + 0.5) / bn;
                float scale = (L > 1e-4) ? (Lq / L) : 1.0;
                return lerp(c, c * scale, saturate(strength));
            }

            // 冷暖分离：暗部走 shadowTint，亮部走 highlightTint；乘性为主，少量加性托底防死黑。
            float3 SiSplitTone(float3 c, float3 shadowTint, float3 highTint, float strength)
            {
                if (strength <= 0.0) return c;
                float L = saturate(SiLuma(c));
                float3 tint = lerp(shadowTint, highTint, L);
                float3 toned = c * tint + tint * 0.06 * (1.0 - L);
                return lerp(c, toned, saturate(strength));
            }

            float3 SiGrade(float3 c)
            {
                c = lerp(c, 1.0 - (1.0 - c) * (1.0 - _SiLift), 0.5 * step(1e-4, _SiLift));
                c = (c - 0.5) * _SiContrast + 0.5;
                float L = SiLuma(c);
                c = lerp(L.xxx, c, _SiSaturation);
                return saturate(c);
            }

            // 径向色差：越靠边偏移越大，中心零畸变（避免画面中心发虚）。
            float3 SiChromaticAberration(float3 c, float2 uv, float amount)
            {
                if (amount <= 0.0) return c;
                float2 dir = uv - 0.5;
                float d2 = dot(dir, dir);
                float2 off = dir * d2 * amount * 0.02;
                c.r = SAMPLE_TEXTURE2D_X(_BlitTexture, sampler_LinearClamp, uv - off).r;
                c.b = SAMPLE_TEXTURE2D_X(_BlitTexture, sampler_LinearClamp, uv + off).b;
                return c;
            }

            float SiVignetteFactor(float2 uv, float strength)
            {
                if (strength <= 0.0) return 1.0;
                float2 d = (uv - 0.5) * float2(max(1e-3, _ScreenParams.x / max(1e-3, _ScreenParams.y)), 1.0);
                float v = 1.0 - smoothstep(0.35, 0.95, length(d));
                return lerp(1.0, v, saturate(strength));
            }

            // 高度雾：按世界高度衰减 + 距离起步；天空像素（远平面）不参与。
            float3 SiApplyHeightFog(float3 col, float2 uv)
            {
                if (_SiFogDensity <= 0.0) return col;
                float raw = SampleSceneDepth(uv);
                #if UNITY_REVERSED_Z
                    if (raw <= 1e-6) return col;
                #else
                    if (raw >= 1.0 - 1e-6) return col;
                #endif
                float eye = LinearEyeDepth(raw, _ZBufferParams);
                float3 posWS = ComputeWorldSpacePosition(uv, raw, UNITY_MATRIX_I_VP);
                float h = max(0.0, posWS.y - _SiFogHeight);
                float hFog = 1.0 - saturate(exp(-h * _SiFogFalloff));
                float dFog = saturate((eye - _SiFogStart) / max(1.0, _SiFogStart));
                float fog = saturate(hFog * dFog * _SiFogDensity);
                return lerp(col, _SiFogColor.rgb, fog);
            }

            half4 Frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float2 uv = i.uv;
                float3 c = SAMPLE_TEXTURE2D_X(_BlitTexture, sampler_LinearClamp, uv).rgb;
                float3 orig = c;

                if (_SiStrength > 0.0)
                {
                    c = SiChromaticAberration(c, uv, _SiCa);
                    c = SiQuantizeLuma(c, _SiBands, _SiBandSoftness, _SiBandStrength);
                    c = SiSplitTone(c, _SiShadowTint.rgb, _SiHighlightTint.rgb, _SiTintStrength);
                    c = SiGrade(c);
                    c = SiApplyHeightFog(c, uv);
                    c *= SiVignetteFactor(uv, _SiVignette);
                    if (_SiGrain > 0.0)
                        c += (SiHash(uv * _ScreenParams.xy + _Time.y) - 0.5) * _SiGrain;
                    c = lerp(orig, saturate(c), saturate(_SiStrength));
                }

                return half4(c, 1.0);
            }
            ENDHLSL
        }
    }
}
