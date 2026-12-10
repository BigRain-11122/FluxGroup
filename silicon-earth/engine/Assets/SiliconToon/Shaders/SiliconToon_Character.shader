// 硅基世界原创实现，2026-12-08。SiliconToon/Character — 角色/维修工卡通材质。
// 版权：硅基世界原创，仅参考 URP 14.2.0-t1 框架与公开卡通渲染思路，不复制第三方代码。
// 分支化性能：3 档色阶（比地表少一档）+ 边缘光（光学脸可读）+ 独立描边；不含 GI 烘焙分支。
Shader "SiliconToon/Character"
{
    Properties
    {
        [MainTexture] _BaseMap("Albedo", 2D) = "white" {}
        [MainColor] _BaseColor("Color", Color) = (1,1,1,1)
        _Cutoff("Alpha Cutoff", Range(0.0, 1.0)) = 0.5
        _BumpMap("Normal Map", 2D) = "bump" {}
        _BumpScale("Scale", Float) = 1.0
        // 卡通 PBR：陶瓷/石墨/光学分件
        _Metallic("Metallic", Range(0.0, 1.0)) = 0.0
        _Smoothness("Smoothness", Range(0.0, 1.0)) = 0.35
        _SiSpecTint("Specular Tint (stylized)", Color) = (1.0, 0.96, 0.90, 1)
        [HDR] _EmissionColor("Color", Color) = (0,0,0)

        [ToggleUI] _AlphaClip("__clip", Float) = 0.0
        [HideInInspector] _Surface("__surface", Float) = 0.0
        [HideInInspector] _Blend("__blend", Float) = 0.0
        [HideInInspector] _SrcBlend("__src", Float) = 1.0
        [HideInInspector] _DstBlend("__dst", Float) = 0.0
        [HideInInspector] _ZWrite("__zw", Float) = 1.0
        [HideInInspector] _Cull("__cull", Float) = 2.0
        [ToggleUI] _ReceiveShadows("Receive Shadows", Float) = 1.0

        _SiBands("Toon Bands", Range(2, 6)) = 3
        _SiBandSoftness("Band Softness", Range(0, 0.5)) = 0.10
        _SiSpecBands("Specular Bands", Range(1, 4)) = 2
        _SiShadowTint("Shadow Tint", Color) = (0.44, 0.50, 0.58)
        _SiMidTint("Mid Tint", Color) = (0.82, 0.86, 0.90)
        _SiLightTint("Light Tint", Color) = (1.0, 0.96, 0.90)
        _SiAmbientMin("Ambient Floor", Range(0, 1)) = 0.30

        // 边缘光：俯视角下让角色从街景里分离出来（陶瓷/石墨/光学分件靠颜色区分）
        [HDR] _SiRimColor("Rim Color", Color) = (0.35, 0.72, 0.82, 1)
        _SiRimPower("Rim Power", Range(0.5, 8)) = 2.5
        _SiRimSize("Rim Size", Range(0, 1)) = 0.55

        _SiOutlineWidth("Outline Width (px)", Range(0.2, 6)) = 2.0
        _SiOutlineColor("Outline Color", Color) = (0.05, 0.07, 0.09, 1)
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
        LOD 200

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
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #pragma multi_compile_vertex _ ENABLE_VS_SKINNING

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/SurfaceInput.hlsl"
            #include "Includes/SiliconToonCore.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor;
                half _Cutoff;
                half _BumpScale;
                half4 _EmissionColor;
                half _Surface; half _Blend; half _SrcBlend; half _DstBlend; half _ZWrite; half _Cull;
                half _ReceiveShadows;
                half _SiBands; half _SiBandSoftness; half _SiSpecBands;
                half _Metallic; half _Smoothness; half4 _SiSpecTint;
                half4 _SiShadowTint; half4 _SiMidTint; half4 _SiLightTint;
                half _SiAmbientMin;
                half4 _SiRimColor; half _SiRimPower; half _SiRimSize;
                half _SiOutlineWidth; half4 _SiOutlineColor;
            CBUFFER_END

            // _BumpMap 由 SurfaceInput.hlsl 声明，不重复声明。

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float4 tangentOS : TANGENT;
                float2 uv : TEXCOORD0;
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
                VertexPositionInputs p = GetVertexPositionInputs(input.positionOS.xyz);
                VertexNormalInputs n = GetVertexNormalInputs(input.normalOS, input.tangentOS);
                o.positionCS = p.positionCS;
                o.positionWS = p.positionWS;
                o.normalWS = n.normalWS;
                o.uv = TRANSFORM_TEX(input.uv, _BaseMap);
                o.shadowCoord = GetShadowCoord(p);
                o.fogFactor = ComputeFogFactor(p.positionCS.z);
                o.viewDirWS = GetWorldSpaceViewDir(p.positionWS);
                o.tangentWS = n.tangentWS;
                o.bitangentWS = n.bitangentWS;
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half4 albedo = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv) * _BaseColor;
                #ifdef _ALPHATEST_ON
                    SiliconToonAlphaClip(i.positionCS.xy, albedo.a, _Cutoff);
                #endif

                half3 n = normalize(i.normalWS);
                // 法线贴图真正采样（此前只有 pragma 不采样）。蒙皮路径沿用已解算的 TBN。
                #ifdef _NORMALMAP
                    half3 normalTS = SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, i.uv).xyz * 2.0h - 1.0h;
                    normalTS.xy *= _BumpScale;
                    normalTS = normalize(normalTS);
                    n = normalize(normalTS.x * i.tangentWS + normalTS.y * i.bitangentWS + normalTS.z * n);
                #endif
                Light mainLight = GetMainLight(i.shadowCoord);
                #ifdef _RECEIVE_SHADOWS_OFF
                    mainLight.shadowAttenuation = 1.0h;
                #endif
                // 卡通 PBR：陶瓷/石墨/光学分件靠 metallic/roughness，边缘光在下方叠加。
                half3 lit = SiliconToonPBR(
                    albedo.rgb, _Metallic, 1.0h - _Smoothness,
                    n, normalize(i.viewDirWS), mainLight.direction, mainLight.color,
                    mainLight.shadowAttenuation,
                    _SiBands, _SiBandSoftness, _SiSpecBands,
                    _SiShadowTint.rgb, _SiMidTint.rgb, _SiLightTint.rgb,
                    _SiSpecTint.rgb, _SiAmbientMin);

                // 边缘光：视线与法线夹角越大越强，硬阈值给卡通感而非柔和 Fresnel。
                half3 v = normalize(i.viewDirWS);
                half rim = 1.0h - saturate(dot(n, v));
                rim = smoothstep(1.0h - _SiRimSize, 1.0h, rim);
                lit += _SiRimColor.rgb * pow(rim, _SiRimPower) * _SiAmbientMin;

                // 米哈游级 Aniso 拉丝高光（头发/石墨光学件）：沿 tangentWS 生成窄高光条。
                // _SiAnisoStrength 默认 0 → 零回归；驱动打开后仅在金属/半金属上显现。
                half aniso = SiliconToonAnisoSpec(n, normalize(i.tangentWS), v,
                                                  mainLight.direction, max(1.0h, _SiAnisoPower));
                lit += _SiSpecTint.rgb * aniso * saturate(_Metallic + 0.15h) * saturate(_SiAnisoStrength);

                lit += SampleSH(n) * albedo.rgb * _SiAmbientMin;

                #ifdef _EMISSION
                    lit += SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).rgb * _EmissionColor.rgb;
                #endif

                lit = MixFog(lit, i.fogFactor);
                return half4(lit, albedo.a);
            }
            ENDHLSL
        }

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
            #pragma multi_compile_vertex _ ENABLE_VS_SKINNING
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor;
                half _Cutoff;
                half _BumpScale;
                half4 _EmissionColor;
                half _Surface; half _Blend; half _SrcBlend; half _DstBlend; half _ZWrite; half _Cull;
                half _ReceiveShadows;
                half _SiBands; half _SiBandSoftness; half _SiSpecBands;
                half _Metallic; half _Smoothness; half4 _SiSpecTint;
                half4 _SiShadowTint; half4 _SiMidTint; half4 _SiLightTint;
                half _SiAmbientMin;
                half4 _SiRimColor; half _SiRimPower; half _SiRimSize;
                half _SiOutlineWidth; half4 _SiOutlineColor;
            CBUFFER_END
            struct A { float4 posOS : POSITION; float3 normalOS : NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 posCS : SV_POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            V OutlineVert(A input)
            {
                V o = (V)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                // 用标准 helper 以承接 ENABLE_VS_SKINNING 注入（蒙皮角色描边须跟随骨骼）。
                VertexPositionInputs p = GetVertexPositionInputs(input.posOS.xyz);
                VertexNormalInputs n = GetVertexNormalInputs(input.normalOS);
                float3 pWS = p.positionWS;
                // 屏幕像素等宽（与 Simple/Building 同一口径）：旧 0.0015*dist 在 1080p 仅 ~0.2px。
                half screenH = max(1.0h, _ScreenParams.y);
                half perPixel;
                if (unity_OrthoParams.w > 0.5h)
                    perPixel = (2.0h * abs(unity_OrthoParams.y)) / screenH;
                else
                {
                    half depth = max(0.05h, abs(TransformWorldToView(pWS).z));
                    half cot = max(0.01h, unity_CameraProjection[1][1]);
                    perPixel = (2.0h * depth / cot) / screenH;
                }
                pWS += n.normalWS * (_SiOutlineWidth * perPixel);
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
            #pragma multi_compile_vertex _ ENABLE_VS_SKINNING
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            TEXTURE2D(_BaseMap);
            SAMPLER(sampler_BaseMap);
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor;
                half _Cutoff;
                half _BumpScale;
                half4 _EmissionColor;
                half _Surface; half _Blend; half _SrcBlend; half _DstBlend; half _ZWrite; half _Cull;
                half _ReceiveShadows;
                half _SiBands; half _SiBandSoftness; half _SiSpecBands;
                half _Metallic; half _Smoothness; half4 _SiSpecTint;
                half4 _SiShadowTint; half4 _SiMidTint; half4 _SiLightTint;
                half _SiAmbientMin;
                half4 _SiRimColor; half _SiRimPower; half _SiRimSize;
                half _SiOutlineWidth; half4 _SiOutlineColor;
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
            #pragma multi_compile_instancing
            #pragma multi_compile_vertex _ ENABLE_VS_SKINNING
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            TEXTURE2D(_BaseMap);
            SAMPLER(sampler_BaseMap);
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor;
                half _Cutoff;
                half _BumpScale;
                half4 _EmissionColor;
                half _Surface; half _Blend; half _SrcBlend; half _DstBlend; half _ZWrite; half _Cull;
                half _ReceiveShadows;
                half _SiBands; half _SiBandSoftness; half _SiSpecBands;
                half _Metallic; half _Smoothness; half4 _SiSpecTint;
                half4 _SiShadowTint; half4 _SiMidTint; half4 _SiLightTint;
                half _SiAmbientMin;
                half4 _SiRimColor; half _SiRimPower; half _SiRimSize;
                half _SiOutlineWidth; half4 _SiOutlineColor;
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
}
