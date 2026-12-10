// 硅基世界原创实现，2026-12-08。SiliconToon/Simple — 小物件轻量卡通（T1）。
// 版权：硅基世界原创，算法参考 MIT 开源项目（见 ThirdPartyLicenses/NOTICE.md），独立实现。
// 定位：路障/箱子/小招牌/道具等小物件——不做 PBR 物理内核，但共享 SiliconToonCore
// 的同一套色阶+ramp 三色，默认色调与 Ground/Building/Character 完全一致，视觉不割裂。
// 性能：单 ForwardLit pass；无 metallic/法线/GGX/Fresnel/AO；可选 inverted hull 描边。
Shader "SiliconToon/Simple"
{
    Properties
    {
        [MainTexture] _BaseMap("Albedo", 2D) = "white" {}
        [MainColor] _BaseColor("Color", Color) = (1,1,1,1)
        _Cutoff("Alpha Cutoff", Range(0, 1)) = 0.5
        [HDR] _EmissionColor("Emission", Color) = (0,0,0)

        [ToggleUI] _AlphaClip("__clip", Float) = 0.0
        [HideInInspector] _Surface("__surface", Float) = 0.0
        [HideInInspector] _Blend("__blend", Float) = 0.0
        [HideInInspector] _SrcBlend("__src", Float) = 1.0
        [HideInInspector] _DstBlend("__dst", Float) = 0.0
        [HideInInspector] _ZWrite("__zw", Float) = 1.0
        [HideInInspector] _Cull("__cull", Float) = 2.0

        // 与 T3-PBR 完全相同的色调默认值 —— 这是"看起来不差异大"的保证。
        _SiBands("Toon Bands", Range(2, 8)) = 4
        _SiBandSoftness("Band Softness", Range(0, 0.5)) = 0.08
        _SiShadowTint("Shadow Tint", Color) = (0.42, 0.48, 0.55)
        _SiMidTint("Mid Tint", Color) = (0.80, 0.84, 0.88)
        _SiLightTint("Light Tint", Color) = (1.0, 0.96, 0.88)
        _SiAmbientMin("Ambient Floor", Range(0, 1)) = 0.28

        _SiOutlineWidth("Outline Width (px)", Range(0.2, 6)) = 1.4
        _SiOutlineColor("Outline Color", Color) = (0.06, 0.08, 0.10, 1)
        _SiUseOutline("Use Outline", Float) = 1
    }

    SubShader
    {
        Tags
        {
            "RenderType" = "Opaque"
            "Queue" = "Geometry"
            "RenderPipeline" = "UniversalPipeline"
            "UniversalMaterialType" = "Lit"
        }
        LOD 150

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Blend[_SrcBlend][_DstBlend]
            ZWrite[_ZWrite]
            Cull[_Cull]

            HLSLPROGRAM
            #pragma target 2.5
            #pragma vertex Vert
            #pragma fragment Frag

            #pragma shader_feature_local_fragment _ALPHATEST_ON
            #pragma shader_feature_local_fragment _EMISSION

            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #pragma multi_compile_instancing

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/SurfaceInput.hlsl"
            #include "Includes/SiliconToonCore.hlsl"

            // 单 CBUFFER —— 与体系其余 shader 同源布局（此处无阴影 pass，只一份）。
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor;
                half _Cutoff;
                half4 _EmissionColor;
                half _Surface; half _Blend; half _SrcBlend; half _DstBlend; half _ZWrite; half _Cull;
                half _SiBands; half _SiBandSoftness;
                half4 _SiShadowTint; half4 _SiMidTint; half4 _SiLightTint;
                half _SiAmbientMin;
                half _SiOutlineWidth; half4 _SiOutlineColor; half _SiUseOutline;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float2 uv : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 normalWS : TEXCOORD0;
                float2 uv : TEXCOORD1;
                float4 shadowCoord : TEXCOORD2;
                half fogFactor : TEXCOORD3;
                float3 positionWS : TEXCOORD4;
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings Vert(Attributes input)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                VertexPositionInputs p = GetVertexPositionInputs(input.positionOS.xyz);
                o.positionCS = p.positionCS;
                o.normalWS = TransformObjectToWorldNormal(input.normalOS);
                o.positionWS = p.positionWS;
                o.uv = TRANSFORM_TEX(input.uv, _BaseMap);
                o.shadowCoord = GetShadowCoord(p);
                o.fogFactor = ComputeFogFactor(p.positionCS.z);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half4 albedo = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv) * _BaseColor;
                #ifdef _ALPHATEST_ON
                    SiliconToonAlphaClip(i.positionCS.xy, albedo.a, _Cutoff);
                #endif

                Light mainLight = GetMainLight(i.shadowCoord);
                // 纯色阶版（无 PBR），但与 PBR 分支共用同一 SiliconToonLighting + 三色调色板。
                half3 lit = SiliconToonLighting(
                    albedo.rgb, normalize(i.normalWS), mainLight.direction, mainLight.color,
                    _SiBands, _SiBandSoftness,
                    _SiShadowTint.rgb, _SiMidTint.rgb, _SiLightTint.rgb, _SiAmbientMin);

                // v2 边缘光（全局驱动，默认 _SiRimStrengthG=0 → 零回归）
                lit += SiliconToonRimG(normalize(i.normalWS), normalize(_WorldSpaceCameraPos.xyz - i.positionWS));

                #ifdef _EMISSION
                    lit += _EmissionColor.rgb;
                #endif

                lit = MixFog(lit, i.fogFactor);
                return half4(lit, albedo.a);
            }
            ENDHLSL
        }

        // 可选描边：与 T3 同款 inverted hull + 正交/透视等宽补偿（复用 Core 函数）。
        Pass
        {
            Name "Outline"
            Tags { "LightMode" = "SiToonOutline" }
            ZWrite On
            Cull Front
            HLSLPROGRAM
            #pragma target 2.5
            #pragma vertex OutlineVert
            #pragma fragment OutlineFrag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Includes/SiliconToonCore.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor;
                half _Cutoff;
                half4 _EmissionColor;
                half _Surface; half _Blend; half _SrcBlend; half _DstBlend; half _ZWrite; half _Cull;
                half _SiBands; half _SiBandSoftness;
                half4 _SiShadowTint; half4 _SiMidTint; half4 _SiLightTint;
                half _SiAmbientMin;
                half _SiOutlineWidth; half4 _SiOutlineColor; half _SiUseOutline;
            CBUFFER_END
            struct A { float4 posOS : POSITION; float3 normalOS : NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 posCS : SV_POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            V OutlineVert(A input)
            {
                V o = (V)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                float3 pWS = TransformObjectToWorld(input.posOS.xyz);
                float3 nWS = TransformObjectToWorldNormal(input.normalOS);
                // 正交/透视双路补偿：与 Building/Character 描边视觉一致。
                pWS += nWS * (_SiOutlineWidth * SiliconToonOutlineExpand(pWS));
                o.posCS = TransformWorldToHClip(pWS);
                return o;
            }
            half4 OutlineFrag(V i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                return _SiOutlineColor;
            }
            ENDHLSL
        }

        // 深度/阴影 pass：小物件此前只有 ForwardLit，**不投影、不进深度**。补最小两 pass。
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }
            ZWrite On ZTest LEqual ColorMask 0 Cull[_Cull]
            HLSLPROGRAM
            #pragma target 2.5
            #pragma vertex ShadowVert
            #pragma fragment ShadowFrag
            #pragma shader_feature_local_fragment _ALPHATEST_ON
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            TEXTURE2D(_BaseMap);
            SAMPLER(sampler_BaseMap);
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor;
                half _Cutoff;
                half4 _EmissionColor;
                half _Surface; half _Blend; half _SrcBlend; half _DstBlend; half _ZWrite; half _Cull;
                half _SiBands; half _SiBandSoftness;
                half4 _SiShadowTint; half4 _SiMidTint; half4 _SiLightTint;
                half _SiAmbientMin;
                half _SiOutlineWidth; half4 _SiOutlineColor; half _SiUseOutline;
            CBUFFER_END
            float3 _LightDirection; float3 _LightPosition;
            struct A { float4 posOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 posCS : SV_POSITION; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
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
                o.uv = TRANSFORM_TEX(input.uv, _BaseMap);
                return o;
            }
            half4 ShadowFrag(V i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                #ifdef _ALPHATEST_ON
                    clip(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).a - _Cutoff);
                #endif
                return 0;
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ZWrite On ColorMask 0 Cull[_Cull]
            HLSLPROGRAM
            #pragma target 2.5
            #pragma vertex DepthVert
            #pragma fragment DepthFrag
            #pragma shader_feature_local_fragment _ALPHATEST_ON
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            TEXTURE2D(_BaseMap);
            SAMPLER(sampler_BaseMap);
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor;
                half _Cutoff;
                half4 _EmissionColor;
                half _Surface; half _Blend; half _SrcBlend; half _DstBlend; half _ZWrite; half _Cull;
                half _SiBands; half _SiBandSoftness;
                half4 _SiShadowTint; half4 _SiMidTint; half4 _SiLightTint;
                half _SiAmbientMin;
                half _SiOutlineWidth; half4 _SiOutlineColor; half _SiUseOutline;
            CBUFFER_END
            struct A { float4 posOS : POSITION; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 posCS : SV_POSITION; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            V DepthVert(A input)
            {
                V o = (V)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                o.posCS = TransformObjectToHClip(input.posOS.xyz);
                o.uv = TRANSFORM_TEX(input.uv, _BaseMap);
                return o;
            }
            half4 DepthFrag(V i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                #ifdef _ALPHATEST_ON
                    clip(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).a - _Cutoff);
                #endif
                return 0;
            }
            ENDHLSL
        }
    }
}
