// FluxSpriteRelight — 体素原生贴片「法线受光」着色器（团结 / Unity URP 2D Renderer）
// 结构：以引擎自带 Universal Render Pipeline/2D/Sprite-Lit-Default 为底拷贝改名，保留其三个 pass：
//   1) Universal2D      —— 引擎 2D 光照 pass（CombinedShapeLightShared：全局光 + 点光贴图调制）
//   2) NormalsRendering —— 把法线写进渲染器的屏幕空间法线纹理，点光(useNormalMap)据此按法线照亮
//   3) UniversalForward —— 非 2D 渲染器时的 Unlit 回退
// 片元改动：法线用 _NormalMap 的 RG 重建（贴片法线约定：顶面=(0,1,0)、正面=(0,0,-1)，可见面 z<=0 取负根），
//          太阳 Lambert(环境色 + 太阳色×NdotL) 乘到颜色，AO 乘到颜色，自发光在光照后加色（招牌/灯，夜间配合 Bloom 发光）。
Shader "Flux/SpriteRelight"
{
    Properties
    {
        _MainTex("颜色 Albedo (A=遮罩)", 2D) = "white" {}
        _NormalMap("视空间法线 (RGB=法线×0.5+0.5，取 RG 重建)", 2D) = "bump" {}
        _AOMap("AO 灰度 (乘到颜色)", 2D) = "white" {}
        _EmissiveMap("自发光 (招牌/灯)", 2D) = "black" {}
        [Toggle] _EnableNormalMap("启用法线 (关=平面朝相机)", Float) = 1
        _AOStrength("AO 强度", Range(0, 1)) = 0.8
        _SunDir("太阳方向 (世界空间，指向太阳)", Vector) = (0.5, 0.3, -0.8, 0)
        [HDR] _SunColor("太阳颜色×强度", Color) = (1, 0.9, 0.7, 1)
        [HDR] _AmbientColor("环境光颜色×强度", Color) = (0.4, 0.45, 0.55, 1)
        [HDR] _EmissiveColor("自发光颜色×强度", Color) = (1, 1, 1, 1)

        // Legacy（兼容 Sprite-Lit-Default 的材质字段；_MaskTex 供点光 Blend Style 的 Mask 通道使用）
        _MaskTex("Mask", 2D) = "white" {}
        [HideInInspector] _Color("Tint", Color) = (1,1,1,1)
        [HideInInspector] _AlphaTex("External Alpha", 2D) = "white" {}
        [HideInInspector] _EnableExternalAlpha("Enable External Alpha", Float) = 0
    }

    SubShader
    {
        Tags {"Queue" = "Transparent" "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" }

        Blend SrcAlpha OneMinusSrcAlpha, One OneMinusSrcAlpha
        Cull Off
        ZWrite Off

        // ------------------------------------------------------------------ 1) 引擎 2D 光照 pass
        Pass
        {
            Tags { "LightMode" = "Universal2D" }

            HLSLPROGRAM
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/Core2D.hlsl"

            #pragma vertex CombinedShapeLightVertex
            #pragma fragment CombinedShapeLightFragment

            #pragma multi_compile USE_SHAPE_LIGHT_TYPE_0 __
            #pragma multi_compile USE_SHAPE_LIGHT_TYPE_1 __
            #pragma multi_compile USE_SHAPE_LIGHT_TYPE_2 __
            #pragma multi_compile USE_SHAPE_LIGHT_TYPE_3 __
            #pragma multi_compile _ DEBUG_DISPLAY

            struct Attributes
            {
                float3 positionOS   : POSITION;
                float4 color        : COLOR;
                float2  uv          : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4  positionCS  : SV_POSITION;
                half4   color       : COLOR;
                float2  uv          : TEXCOORD0;
                half2   lightingUV  : TEXCOORD1;
                #if defined(DEBUG_DISPLAY)
                float3  positionWS  : TEXCOORD2;
                #endif
                UNITY_VERTEX_OUTPUT_STEREO
            };

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);
            TEXTURE2D(_MaskTex);
            SAMPLER(sampler_MaskTex);
            TEXTURE2D(_NormalMap);
            SAMPLER(sampler_NormalMap);
            TEXTURE2D(_AOMap);
            SAMPLER(sampler_AOMap);
            TEXTURE2D(_EmissiveMap);
            SAMPLER(sampler_EmissiveMap);

            // 三 pass 共用同一 UnityPerMaterial 布局（SRP Batcher 要求一致）
            CBUFFER_START(UnityPerMaterial)
                half4 _MainTex_ST;
                half4 _NormalMap_ST;
                half4 _AOMap_ST;
                half4 _EmissiveMap_ST;
                float4 _Color;
                half _EnableNormalMap;
                half _AOStrength;
                float4 _SunDir;
                half4 _SunColor;
                half4 _AmbientColor;
                half4 _EmissiveColor;
            CBUFFER_END

            Varyings CombinedShapeLightVertex(Attributes v)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);

                SetUpSpriteInstanceProperties();
                v.positionOS = UnityFlipSprite(v.positionOS, unity_SpriteProps.xy);
                o.positionCS = TransformObjectToHClip(v.positionOS);
                #if defined(DEBUG_DISPLAY)
                o.positionWS = TransformObjectToWorld(v.positionOS);
                #endif
                o.uv = TRANSFORM_TEX(v.uv, _MainTex);
                o.lightingUV = half2(ComputeScreenPos(o.positionCS / o.positionCS.w).xy);

                o.color = v.color * _Color * unity_SpriteColor;

                return o;
            }

            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/CombinedShapeLightShared.hlsl"

            // 法线 RG 重建：R=x, G=y，z 取负根（贴片可见面的 z<=0，正面=(0,0,-1)）
            half3 FluxUnpackNormal(half4 packedNormal)
            {
                half2 rg = packedNormal.rg * 2.0h - 1.0h;
                half3 n = half3(rg, -sqrt(saturate(1.0h - dot(rg, rg))));
                return lerp(half3(0.0h, 0.0h, -1.0h), n, _EnableNormalMap);
            }

            half4 CombinedShapeLightFragment(Varyings i) : SV_Target
            {
                const half4 main = i.color * SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv);
                const half4 mask = SAMPLE_TEXTURE2D(_MaskTex, sampler_MaskTex, i.uv);

                half3 n = FluxUnpackNormal(SAMPLE_TEXTURE2D(_NormalMap, sampler_NormalMap, TRANSFORM_TEX(i.uv, _NormalMap)));
                n = normalize(TransformObjectToWorldDir(n));
                half ndl = saturate(dot(n, normalize(_SunDir.xyz)));
                half ao = lerp(1.0h, SAMPLE_TEXTURE2D(_AOMap, sampler_AOMap, TRANSFORM_TEX(i.uv, _AOMap)).r, _AOStrength);

                // 太阳方向光：环境色 + 太阳色 × NdotL，再乘 AO —— 之后交给引擎 2D 光照（全局光/点光）调制
                half4 lit = main;
                lit.rgb *= ao * (_AmbientColor.rgb + _SunColor.rgb * ndl);

                // 自发光：光照后加色，不受全局光/点光影响
                half3 emissive = SAMPLE_TEXTURE2D(_EmissiveMap, sampler_EmissiveMap, TRANSFORM_TEX(i.uv, _EmissiveMap)).rgb
                                * _EmissiveColor.rgb * _EmissiveColor.a * main.a;

                SurfaceData2D surfaceData;
                InputData2D inputData;

                InitializeSurfaceData(lit.rgb, lit.a, mask, surfaceData);
                InitializeInputData(i.uv, i.lightingUV, inputData);

                half4 finalColor = CombinedShapeLightShared(surfaceData, inputData);
                finalColor.rgb += emissive;
                return finalColor;
            }
            ENDHLSL
        }

        // ------------------------------------------------------------------ 2) 法线写入渲染器法线纹理（点光按法线照亮）
        Pass
        {
            Tags { "LightMode" = "NormalsRendering"}

            HLSLPROGRAM
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/Core2D.hlsl"

            #pragma vertex NormalsRenderingVertex
            #pragma fragment NormalsRenderingFragment

            struct Attributes
            {
                float3 positionOS   : POSITION;
                float4 color        : COLOR;
                float2 uv           : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4  positionCS      : SV_POSITION;
                half4   color           : COLOR;
                float2  uv              : TEXCOORD0;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);
            TEXTURE2D(_NormalMap);
            SAMPLER(sampler_NormalMap);

            CBUFFER_START(UnityPerMaterial)
                half4 _MainTex_ST;
                half4 _NormalMap_ST;
                half4 _AOMap_ST;
                half4 _EmissiveMap_ST;
                float4 _Color;
                half _EnableNormalMap;
                half _AOStrength;
                float4 _SunDir;
                half4 _SunColor;
                half4 _AmbientColor;
                half4 _EmissiveColor;
            CBUFFER_END

            Varyings NormalsRenderingVertex(Attributes attributes)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(attributes);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);

                SetUpSpriteInstanceProperties();
                attributes.positionOS = UnityFlipSprite(attributes.positionOS, unity_SpriteProps.xy);

                o.positionCS = TransformObjectToHClip(attributes.positionOS);
                o.uv = TRANSFORM_TEX(attributes.uv, _NormalMap);
                o.color = attributes.color * _Color * unity_SpriteColor;
                return o;
            }

            half4 NormalsRenderingFragment(Varyings i) : SV_Target
            {
                const half4 mainTex = i.color * SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv);
                half2 rg = SAMPLE_TEXTURE2D(_NormalMap, sampler_NormalMap, i.uv).rg * 2.0h - 1.0h;
                half3 n = lerp(half3(0.0h, 0.0h, -1.0h), half3(rg, -sqrt(saturate(1.0h - dot(rg, rg)))), _EnableNormalMap);

                // 贴片法线是「视空间/贴片空间」(x右, y上, z朝相机)；贴片不旋转时即世界空间。
                // 引擎点光把光投影到垂直于视线的平面上再做 dot(dirToLight, normal)，所以顶面(0,1,0)受上方点光、正面(0,0,-1)几乎不受点光。
                half3 normalWS = normalize(TransformObjectToWorldDir(n));

                half4 normalColor;
                normalColor.rgb = 0.5h * (normalWS + 1.0h);
                normalColor.a = mainTex.a;
                return normalColor;
            }
            ENDHLSL
        }

        // ------------------------------------------------------------------ 3) Unlit 回退（非 2D 渲染器）
        Pass
        {
            Tags { "LightMode" = "UniversalForward" "Queue"="Transparent" "RenderType"="Transparent"}

            HLSLPROGRAM
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/Core2D.hlsl"

            #pragma vertex UnlitVertex
            #pragma fragment UnlitFragment

            struct Attributes
            {
                float3 positionOS   : POSITION;
                float4 color        : COLOR;
                float2 uv           : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4  positionCS      : SV_POSITION;
                float4  color           : COLOR;
                float2  uv              : TEXCOORD0;
                #if defined(DEBUG_DISPLAY)
                float3  positionWS  : TEXCOORD2;
                #endif
                UNITY_VERTEX_OUTPUT_STEREO
            };

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);
            TEXTURE2D(_NormalMap);
            SAMPLER(sampler_NormalMap);
            TEXTURE2D(_AOMap);
            SAMPLER(sampler_AOMap);
            TEXTURE2D(_EmissiveMap);
            SAMPLER(sampler_EmissiveMap);

            CBUFFER_START(UnityPerMaterial)
                half4 _MainTex_ST;
                half4 _NormalMap_ST;
                half4 _AOMap_ST;
                half4 _EmissiveMap_ST;
                float4 _Color;
                half _EnableNormalMap;
                half _AOStrength;
                float4 _SunDir;
                half4 _SunColor;
                half4 _AmbientColor;
                half4 _EmissiveColor;
            CBUFFER_END

            Varyings UnlitVertex(Attributes attributes)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(attributes);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);

                SetUpSpriteInstanceProperties();
                attributes.positionOS = UnityFlipSprite(attributes.positionOS, unity_SpriteProps.xy);
                o.positionCS = TransformObjectToHClip(attributes.positionOS);
                #if defined(DEBUG_DISPLAY)
                o.positionWS = TransformObjectToWorld(attributes.positionOS);
                #endif
                o.uv = TRANSFORM_TEX(attributes.uv, _MainTex);

                o.color = attributes.color * _Color * unity_SpriteColor;

                return o;
            }

            half4 UnlitFragment(Varyings i) : SV_Target
            {
                half4 mainTex = i.color * SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv);

                #if defined(DEBUG_DISPLAY)
                SurfaceData2D surfaceData;
                InputData2D inputData;
                half4 debugColor = 0;

                InitializeSurfaceData(mainTex.rgb, mainTex.a, surfaceData);
                InitializeInputData(i.uv, inputData);
                SETUP_DEBUG_DATA_2D_NO_CS(inputData, i.positionWS);

                if(CanDebugOverrideOutputColor(surfaceData, inputData, debugColor))
                {
                    return debugColor;
                }
                #endif

                half3 emissive = SAMPLE_TEXTURE2D(_EmissiveMap, sampler_EmissiveMap, i.uv).rgb * _EmissiveColor.rgb * _EmissiveColor.a * mainTex.a;
                mainTex.rgb += emissive;
                return mainTex;
            }
            ENDHLSL
        }
    }

    Fallback "Sprites/Default"
}
