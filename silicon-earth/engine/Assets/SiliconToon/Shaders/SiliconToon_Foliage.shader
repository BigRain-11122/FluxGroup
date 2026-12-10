// 硅基世界原创卡通植被 shader（2026-12-09，B2 clean-room）。
// 版权：silicon earth 原创。功能对标：顶点风 + 踩踏交互（opoi375 interactive grass / COZY wind）；
// 实现：我方自研色阶化摆动 + 世界坐标圆交互，吃 _SW_WeatherWind 与 SiliconToon 色板；不复制商业代码。
Shader "SiliconToon/Foliage"
{
    Properties
    {
        [HDR] _BaseColor("Base Color", Color) = (0.28, 0.55, 0.36, 1)
        _WindStrength("Wind Strength", Range(0, 2)) = 1
        _WindFrequency("Wind Frequency", Float) = 1.2
        _WindHeightBias("Height Bias", Range(0, 1)) = 0.8
        _InteractRadius("Interact Radius (m)", Float) = 1.5
        _InteractStrength("Interact Strength", Range(0, 2)) = 0.6
        _SiBands("Bands", Range(2, 6)) = 3
        _SiBandSoftness("Band Softness", Range(0, 0.5)) = 0.08
        [HDR] _SiShadowTint("Shadow Tint", Color) = (0.42, 0.48, 0.55)
        [HDR] _SiMidTint("Mid Tint", Color) = (0.82, 0.85, 0.89)
        [HDR] _SiLightTint("Light Tint", Color) = (1.0, 0.95, 0.86)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "RenderPipeline"="UniversalPipeline" }
        LOD 150

        Pass
        {
            Name "SiFoliageForward"
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma target 2.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_instancing
            #pragma multi_compile_fog
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            #include "Includes/SiliconToonCore.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                float _WindStrength; float _WindFrequency; float _WindHeightBias;
                float _InteractRadius; float _InteractStrength;
                half _SiBands; half _SiBandSoftness;
                half4 _SiShadowTint; half4 _SiMidTint; half4 _SiLightTint;
            CBUFFER_END

            float4 _SiInteractPos;   // xyz = world position, w = active
            float _SW_WeatherWind;

            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                half3 normalWS : TEXCOORD1;
                half shade : TEXCOORD2;
                half fogFactor : TEXCOORD3;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            Varyings Vert(Attributes input)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);

                float3 posWS = TransformObjectToWorld(input.positionOS.xyz);
                float3 normalWS = TransformObjectToWorldNormal(input.normalOS);

                // Wind: height-weighted sway; cel-quantized amplitude from weather wind channel.
                float wind = saturate(_SW_WeatherWind) * _WindStrength;
                float sway = sin(_Time.y * _WindFrequency + posWS.x * 0.7 + posWS.z * 0.5);
                float heightW = saturate(input.positionOS.y * _WindHeightBias + 0.15);
                posWS.x += sway * wind * heightW * 0.12;
                posWS.z += cos(_Time.y * _WindFrequency * 0.8 + posWS.z * 0.6) * wind * heightW * 0.09;

                // Interaction: push away from a world-space point (player footfall).
                if (_SiInteractPos.w > 0.5)
                {
                    float2 delta = posWS.xz - _SiInteractPos.xz;
                    float d = length(delta);
                    if (d < _InteractRadius && d > 0.001)
                    {
                        float push = (1.0 - d / _InteractRadius) * _InteractStrength * heightW;
                        posWS.xz += normalize(delta) * push;
                    }
                }

                Light main = GetMainLight();
                half ndl = dot(normalWS, normalize(main.direction)) * 0.5 + 0.5;
                // Vertex stage cannot use fwidth(); quantize with plain floor here.
                half bands = max(1.0h, _SiBands - 1.0h);
                o.shade = floor(saturate(ndl) * bands) / bands;
                o.positionWS = posWS;
                o.normalWS = normalWS;
                o.positionCS = TransformWorldToHClip(posWS);
                o.fogFactor = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half3 ramp = SiliconToonRampColor(i.shade, _SiShadowTint.rgb, _SiMidTint.rgb, _SiLightTint.rgb);
                // Foliage used to ignore the main light colour entirely, so grass stayed bright at
                // night. Multiply by main light colour, and apply the seasonal tint on top.
                Light mainL = GetMainLight();
                half3 col = SiliconSeasonTint(_BaseColor.rgb) * ramp * mainL.color;
                // Additional lights: foliage was lit only by the main light, so lamps/neon
                // never touched grass or trees at night.
                #ifdef _ADDITIONAL_LIGHTS
                    half3 addN = normalize(i.normalWS);
                    uint addCount = GetAdditionalLightsCount();
                    for (uint li = 0u; li < addCount; li++)
                    {
                        Light add = GetAdditionalLight(li, i.positionWS);
                        half ndl = saturate(dot(addN, add.direction));
                        col += _BaseColor.rgb * add.color * add.distanceAttenuation * add.shadowAttenuation
                             * SiliconToonStep(ndl, _SiBands, _SiBandSoftness) * 0.5h;
                    }
                #endif

                col = MixFog(col, i.fogFactor);
                return half4(col, 1);
            }
            ENDHLSL
        }

        // 深度/阴影 pass：植被此前只有 ForwardLit，导致**完全不投影**、也不进深度
        // （软粒子、SSAO、雨湿、水面深度泡沫全部拿不到草树）。补两个最小 pass。
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }
            ZWrite On ZTest LEqual ColorMask 0
            HLSLPROGRAM
            #pragma target 2.5
            #pragma vertex ShadowVert
            #pragma fragment ShadowFrag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                float _WindStrength; float _WindFrequency; float _WindHeightBias;
                float _InteractRadius; float _InteractStrength;
                half _SiBands; half _SiBandSoftness;
                half4 _SiShadowTint; half4 _SiMidTint; half4 _SiLightTint;
            CBUFFER_END
            float3 _LightDirection; float3 _LightPosition;
            struct A { float4 posOS : POSITION; float3 normalOS : NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 posCS : SV_POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            V ShadowVert(A input)
            {
                V o = (V)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                float3 p = TransformObjectToWorld(input.posOS.xyz);
                float3 n = TransformObjectToWorldNormal(input.normalOS);
                float4 c = TransformWorldToHClip(ApplyShadowBias(p, n, _LightDirection));
                #if UNITY_REVERSED_Z
                    c.z = min(c.z, UNITY_NEAR_CLIP_VALUE);
                #else
                    c.z = max(c.z, UNITY_NEAR_CLIP_VALUE);
                #endif
                o.posCS = c;
                return o;
            }
            half4 ShadowFrag(V i) : SV_Target { return 0; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ZWrite On ColorMask 0 Cull Off
            HLSLPROGRAM
            #pragma target 2.5
            #pragma vertex DepthVert
            #pragma fragment DepthFrag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                float _WindStrength; float _WindFrequency; float _WindHeightBias;
                float _InteractRadius; float _InteractStrength;
                half _SiBands; half _SiBandSoftness;
                half4 _SiShadowTint; half4 _SiMidTint; half4 _SiLightTint;
            CBUFFER_END
            struct A { float4 posOS : POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 posCS : SV_POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            V DepthVert(A input)
            {
                V o = (V)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                o.posCS = TransformObjectToHClip(input.posOS.xyz);
                return o;
            }
            half4 DepthFrag(V i) : SV_Target { return 0; }
            ENDHLSL
        }
    }
    FallBack "Universal Render Pipeline/Unlit"
}
