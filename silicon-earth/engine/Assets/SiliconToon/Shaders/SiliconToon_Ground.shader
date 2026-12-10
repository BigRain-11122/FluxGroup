// 硅基世界原创实现，2026-12-08。SiliconToon/Ground — 俯视角卡通地表/街面/地形。
// 版权：硅基世界原创，仅参考 URP 14.2.0-t1 官方框架与公开卡通渲染技术思路，不复制第三方代码。
// 属性名与 URP/Lit 一致 => 924 个 URP/Lit 材质可零映射迁移。
Shader "SiliconToon/Ground"
{
    Properties
    {
        [MainTexture] _BaseMap("Albedo", 2D) = "white" {}
        [MainColor] _BaseColor("Color", Color) = (1,1,1,1)
        _Cutoff("Alpha Cutoff", Range(0.0, 1.0)) = 0.5
        _BumpMap("Normal Map", 2D) = "bump" {}
        _BumpScale("Scale", Float) = 1.0
        _OcclusionMap("Occlusion", 2D) = "white" {}
        _OcclusionStrength("Strength", Range(0.0, 1.0)) = 1.0
        // 卡通 PBR：保留 metallic/roughness 物理参数（地表 24 块 smoothness 0.12~0.72 的差异靠它）
        _Metallic("Metallic", Range(0.0, 1.0)) = 0.0
        _Smoothness("Smoothness", Range(0.0, 1.0)) = 0.28
        _SiSpecTint("Specular Tint (stylized)", Color) = (1.0, 0.96, 0.88, 1)
        [HDR] _EmissionColor("Color", Color) = (0,0,0)
        _EmissionMap("Emission", 2D) = "white" {}

        [ToggleUI] _AlphaClip("__clip", Float) = 0.0
        [HideInInspector] _Surface("__surface", Float) = 0.0
        [HideInInspector] _Blend("__blend", Float) = 0.0
        [HideInInspector] _SrcBlend("__src", Float) = 1.0
        [HideInInspector] _DstBlend("__dst", Float) = 0.0
        [HideInInspector] _ZWrite("__zw", Float) = 1.0
        [HideInInspector] _Cull("__cull", Float) = 2.0
        [ToggleUI] _ReceiveShadows("Receive Shadows", Float) = 1.0

        // 硅基世界卡通参数（本套件自研扩展）
        _SiBands("Toon Bands", Range(2, 8)) = 4
        _SiBandSoftness("Band Softness", Range(0, 0.5)) = 0.08
        _SiSpecBands("Specular Bands", Range(1, 4)) = 2
        _SiShadowTint("Shadow Tint", Color) = (0.42, 0.48, 0.55)
        _SiMidTint("Mid Tint", Color) = (0.80, 0.84, 0.88)
        _SiLightTint("Light Tint", Color) = (1.0, 0.96, 0.88)
        _SiAmbientMin("Ambient Floor", Range(0, 1)) = 0.28
        _SiWorldTile("World Tile (m)", Float) = 12
        _SiUseWorldUV("World-Projected UV", Float) = 0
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
        LOD 300

        // ------------------------------------------------------------------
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

            #pragma shader_feature_local _NORMALMAP
            #pragma shader_feature_local_fragment _ALPHATEST_ON
            #pragma shader_feature_local_fragment _EMISSION
            #pragma shader_feature_local _RECEIVE_SHADOWS_OFF

            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #pragma multi_compile_instancing

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            // CommonMaterial.hlsl 提供 LerpWhiteTo；团结 62t19 的 Lighting/SurfaceInput
            // 在 target 2.5 下会用到它但不总是自行 include，显式前置防 undeclared identifier。
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/SurfaceInput.hlsl"
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/RenderingLayers.hlsl"
            #include "Includes/SiliconToonCore.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor;
                half _Cutoff;
                half _BumpScale;
                half _OcclusionStrength;
                half4 _EmissionColor;
                half _Surface;
                half _Blend;
                half _SrcBlend;
                half _DstBlend;
                half _ZWrite;
                half _Cull;
                half _ReceiveShadows;
                half _SiBands;
                half _SiBandSoftness;
                half _SiSpecBands;
                half _Metallic; half _Smoothness; half4 _SiSpecTint;
                half4 _SiShadowTint;
                half4 _SiMidTint;
                half4 _SiLightTint;
                half _SiAmbientMin;
                half _SiWorldTile;
                half _SiUseWorldUV;
            CBUFFER_END

            // _BumpMap 由 SurfaceInput.hlsl 声明，此处只补 OcclusionMap。
            TEXTURE2D(_OcclusionMap);
            SAMPLER(sampler_OcclusionMap);

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float4 tangentOS : TANGENT;
                float2 uv : TEXCOORD0;
                float2 uv1 : TEXCOORD1;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float2 uv : TEXCOORD2;
                float4 shadowCoord : TEXCOORD3;
                half fogFactor : TEXCOORD4;
                half3 viewDirWS : TEXCOORD5;
                half3 tangentWS : TEXCOORD6;
                half3 bitangentWS : TEXCOORD7;
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings Vert(Attributes input)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);

                VertexPositionInputs posInputs = GetVertexPositionInputs(input.positionOS.xyz);
                VertexNormalInputs normInputs = GetVertexNormalInputs(input.normalOS, input.tangentOS);
                o.positionCS = posInputs.positionCS;
                o.positionWS = posInputs.positionWS;
                o.normalWS = normInputs.normalWS;
                o.uv = TRANSFORM_TEX(input.uv, _BaseMap);
                o.shadowCoord = GetShadowCoord(posInputs);
                o.fogFactor = ComputeFogFactor(posInputs.positionCS.z);
                o.viewDirWS = GetWorldSpaceViewDir(posInputs.positionWS);
                o.tangentWS = normInputs.tangentWS;
                o.bitangentWS = normInputs.bitangentWS;
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);

                float2 uv = i.uv;
                if (_SiUseWorldUV > 0.5h)
                    // 世界投影消 12m 块缝；用 TriplanarUV 按法线主轴选投影面，
                    // 陡坡/立面不再被 XZ 拉成长条（此前死函数零调用，本轮接线）。
                    uv = SiliconToonTriplanarUV(i.positionWS, normalize(i.normalWS),
                                                1.0h / max(0.01h, _SiWorldTile));

                half4 albedo = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv) * _BaseColor;
                #ifdef _ALPHATEST_ON
                    SiliconToonAlphaClip(i.positionCS.xy, albedo.a, _Cutoff);
                #endif

                half3 n = normalize(i.normalWS);
                // 法线贴图真正采样（此前只有 _NORMALMAP pragma 从不采样＝假功能）。
                // 用手写 TBN 合成，避免依赖额外 helper；_BumpScale 复用 URP/Lit 同名字段。
                #ifdef _NORMALMAP
                    half3 normalTS = SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uv).xyz * 2.0h - 1.0h;
                    normalTS.xy *= _BumpScale;
                    normalTS = normalize(normalTS);
                    n = normalize(normalTS.x * i.tangentWS + normalTS.y * i.bitangentWS + normalTS.z * n);
                #endif

                Light mainLight = GetMainLight(i.shadowCoord);
                #ifdef _RECEIVE_SHADOWS_OFF
                    mainLight.shadowAttenuation = 1.0h;
                #endif
                // 卡通 PBR：metallic/roughness + GGX + Fresnel，阴影衰减驱动色阶。
                half3 lit = SiliconToonPBR(
                    albedo.rgb, _Metallic, 1.0h - _Smoothness,
                    n, normalize(i.viewDirWS), mainLight.direction, mainLight.color,
                    mainLight.shadowAttenuation,
                    _SiBands, _SiBandSoftness, _SiSpecBands,
                    _SiShadowTint.rgb, _SiMidTint.rgb, _SiLightTint.rgb,
                    _SiSpecTint.rgb, _SiAmbientMin);

                // v2 边缘光（全局驱动，默认 _SiRimStrengthG=0 → 零回归）
                lit += SiliconToonRimG(n, normalize(i.viewDirWS));

                #ifdef _ADDITIONAL_LIGHTS
                    uint count = GetAdditionalLightsCount();
                    for (uint k = 0; k < count; k++)
                    {
                        Light add = GetAdditionalLight(k, i.positionWS);
                        half ndl = saturate(dot(n, add.direction));
                        lit += albedo.rgb * add.color * SiliconToonStep(ndl, _SiBands, _SiBandSoftness) * 0.5h;
                    }
                #endif

                half ao = SAMPLE_TEXTURE2D(_OcclusionMap, sampler_OcclusionMap, uv).r;
                lit *= lerp(1.0h, ao, _OcclusionStrength);

                #ifdef _EMISSION
                    lit += SAMPLE_TEXTURE2D(_EmissionMap, sampler_EmissionMap, uv).rgb * _EmissionColor.rgb;
                #endif

                half3 ambient = SampleSH(n) * albedo.rgb;
                lit += ambient * _SiAmbientMin;

                lit = MixFog(lit, i.fogFactor);
                return half4(lit, albedo.a);
            }
            ENDHLSL
        }

        // ------------------------------------------------------------------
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
            // 不 include SurfaceInput.hlsl：团结 62t19 下它为 ShadowCaster 注入的
            // AlphaClip 变体引用了未声明的 LerpWhiteTo。本 pass 只需 base map 做 alpha clip，
            // 自行声明纹理即可（也避免与 ForwardLit 的 CBUFFER 重复）。
            TEXTURE2D(_BaseMap);
            SAMPLER(sampler_BaseMap);

            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor;
                half _Cutoff;
                half _BumpScale;
                half _OcclusionStrength;
                half4 _EmissionColor;
                half _Surface; half _Blend; half _SrcBlend; half _DstBlend; half _ZWrite; half _Cull;
                half _ReceiveShadows;
                half _SiBands;
                half _SiBandSoftness;
                half _SiSpecBands;
                half _Metallic; half _Smoothness; half4 _SiSpecTint;
                half4 _SiShadowTint;
                half4 _SiMidTint;
                half4 _SiLightTint;
                half _SiAmbientMin;
                half _SiWorldTile;
                half _SiUseWorldUV;
            CBUFFER_END

            float3 _LightDirection;
            float3 _LightPosition;

            struct A { float4 posOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 posCS : SV_POSITION; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };

            V ShadowVert(A input)
            {
                V o = (V)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                float3 posWS = TransformObjectToWorld(input.posOS.xyz);
                float3 nWS = TransformObjectToWorldNormal(input.normalOS);
                #if _CASTING_PUNCTUAL_LIGHT_SHADOW
                    float3 dir = normalize(posWS - _LightPosition.xyz);
                #else
                    float3 dir = _LightDirection;
                #endif
                float4 posWSClip = TransformWorldToHClip(ApplyShadowBias(posWS, nWS, dir));
                #if UNITY_REVERSED_Z
                    posWSClip.z = min(posWSClip.z, UNITY_NEAR_CLIP_VALUE);
                #else
                    posWSClip.z = max(posWSClip.z, UNITY_NEAR_CLIP_VALUE);
                #endif
                o.posCS = posWSClip;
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
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            TEXTURE2D(_BaseMap);
            SAMPLER(sampler_BaseMap);
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor;
                half _Cutoff;
                half _BumpScale;
                half _OcclusionStrength;
                half4 _EmissionColor;
                half _Surface; half _Blend; half _SrcBlend; half _DstBlend; half _ZWrite; half _Cull;
                half _ReceiveShadows;
                half _SiBands;
                half _SiBandSoftness;
                half _SiSpecBands;
                half _Metallic; half _Smoothness; half4 _SiSpecTint;
                half4 _SiShadowTint;
                half4 _SiMidTint;
                half4 _SiLightTint;
                half _SiAmbientMin;
                half _SiWorldTile;
                half _SiUseWorldUV;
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
