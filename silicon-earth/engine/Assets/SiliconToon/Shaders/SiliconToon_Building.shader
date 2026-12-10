// 硅基世界原创实现，2026-12-08。SiliconToon/Building — 建筑/雨棚/招牌卡通材质。
// 版权：硅基世界原创，仅参考 URP 14.2.0-t1 框架与公开卡通渲染思路，不复制第三方代码。
// 分支化性能：相对 Ground 增加描边 pass（Render Objects Feature 用 SiToonOutline PassNames 驱动）
// 与窗发光；不做 PBR  metallic/roughness 全分支，高光仅招牌按需开关。
Shader "SiliconToon/Building"
{
    Properties
    {
        [MainTexture] _BaseMap("Albedo", 2D) = "white" {}
        [MainColor] _BaseColor("Color", Color) = (1,1,1,1)
        _Cutoff("Alpha Cutoff", Range(0.0, 1.0)) = 0.5
        _BumpMap("Normal Map", 2D) = "bump" {}
        _BumpScale("Scale", Float) = 1.0
        // 卡通 PBR：招牌金属/高光
        _Metallic("Metallic", Range(0.0, 1.0)) = 0.0
        _Smoothness("Smoothness", Range(0.0, 1.0)) = 0.3
        _SiSpecTint("Specular Tint (stylized)", Color) = (1.0, 0.95, 0.86, 1)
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

        // 卡通色阶
        _SiBands("Toon Bands", Range(2, 8)) = 4
        _SiBandSoftness("Band Softness", Range(0, 0.5)) = 0.05
        _SiSpecBands("Specular Bands", Range(1, 4)) = 2
        _SiShadowTint("Shadow Tint", Color) = (0.40, 0.46, 0.54)
        _SiMidTint("Mid Tint", Color) = (0.82, 0.85, 0.89)
        _SiLightTint("Light Tint", Color) = (1.0, 0.95, 0.86)
        _SiAmbientMin("Ambient Floor", Range(0, 1)) = 0.26

        // 窗/招牌发光（独立 HDR 通道，夜晚提亮不吞轮廓）
        _SiWindowIntensity("Window Intensity", Range(0, 8)) = 2.5

        // 描边（Render Objects Feature 驱动）
        _SiOutlineWidth("Outline Width (px)", Range(0.2, 6)) = 1.6
        _SiOutlineColor("Outline Color", Color) = (0.06, 0.08, 0.10, 1)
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
        LOD 250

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
                half _SiAmbientMin; half _SiWindowIntensity;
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

                Light mainLight = GetMainLight(i.shadowCoord);
                #ifdef _RECEIVE_SHADOWS_OFF
                    mainLight.shadowAttenuation = 1.0h;
                #endif
                half3 n = normalize(i.normalWS);
                // 法线贴图真正采样（此前只有 pragma 不采样）。手写 TBN，零额外依赖。
                #ifdef _NORMALMAP
                    half3 normalTS = SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, i.uv).xyz * 2.0h - 1.0h;
                    normalTS.xy *= _BumpScale;
                    normalTS = normalize(normalTS);
                    n = normalize(normalTS.x * i.tangentWS + normalTS.y * i.bitangentWS + normalTS.z * n);
                #endif

                // 卡通 PBR：招牌金属/高光靠 metallic/roughness，窗发光走独立 HDR 通道。
                half3 lit = SiliconToonPBR(
                    albedo.rgb, _Metallic, 1.0h - _Smoothness,
                    n, normalize(i.viewDirWS), mainLight.direction, mainLight.color,
                    mainLight.shadowAttenuation,
                    _SiBands, _SiBandSoftness, _SiSpecBands,
                    _SiShadowTint.rgb, _SiMidTint.rgb, _SiLightTint.rgb,
                    _SiSpecTint.rgb, _SiAmbientMin);

                // v2 边缘光（全局驱动，默认 _SiRimStrengthG=0 → 零回归）
                lit += SiliconToonRimG(n, normalize(i.viewDirWS));

                lit += SampleSH(n) * albedo.rgb * _SiAmbientMin;

                #ifdef _EMISSION
                    half3 emission = SAMPLE_TEXTURE2D(_EmissionMap, sampler_EmissionMap, i.uv).rgb
                                     * _EmissionColor.rgb * _SiWindowIntensity;
                    // 窗灯只在夜晚亮：用天气 AmbientMin(夜0.22/昼0.06) 反推夜权重，
                    // 白天压到接近 0，避免发光吞掉轮廓（ART-DIRECTION 退件条件）。
                    half nightWeight = saturate((_SW_AmbientMin - 0.06h) / 0.16h);
                    lit += emission * lerp(0.15h, 1.0h, nightWeight);
                #endif

                lit = MixFog(lit, i.fogFactor);
                return half4(lit, albedo.a);
            }
            ENDHLSL
        }

        // 描边 pass：独立 LightMode，由 URP Render Objects Feature 的 PassNames="SiToonOutline" 绘制。
        // 正面剔除 + 沿法线外扩 + Constant-size 按屏幕像素，俯视角远近描边一致。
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
                half _SiAmbientMin; half _SiWindowIntensity;
                half _SiOutlineWidth; half4 _SiOutlineColor;
            CBUFFER_END

            struct A { float4 posOS : POSITION; float3 normalOS : NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 posCS : SV_POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };

            V OutlineVert(A input)
            {
                V o = (V)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                float3 nWS = TransformObjectToWorldNormal(input.normalOS);
                float3 posWS = TransformObjectToWorld(input.posOS.xyz);
                // 屏幕像素等宽（与 SilimToonCore.SiliconToonOutlineExpand 同一口径）：
                // 先算"一个像素在该深度对应的世界尺寸"，再乘 _SiOutlineWidth(px)。
                // 旧写法 _SiOutlineWidth*0.0015*dist 在 1080p 下仅约 0.2px，等于没有描边。
                half screenH = max(1.0h, _ScreenParams.y);
                half perPixel;
                if (unity_OrthoParams.w > 0.5h)
                    perPixel = (2.0h * abs(unity_OrthoParams.y)) / screenH;
                else
                {
                    half depth = max(0.05h, abs(TransformWorldToView(posWS).z));
                    half cot = max(0.01h, unity_CameraProjection[1][1]);
                    perPixel = (2.0h * depth / cot) / screenH;
                }
                posWS += nWS * (_SiOutlineWidth * perPixel);
                o.posCS = TransformWorldToHClip(posWS);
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
                half _SiAmbientMin; half _SiWindowIntensity;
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
                float3 dir = _LightDirection;
                float4 c = TransformWorldToHClip(ApplyShadowBias(p, n, dir));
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
                half _SiAmbientMin; half _SiWindowIntensity;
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
