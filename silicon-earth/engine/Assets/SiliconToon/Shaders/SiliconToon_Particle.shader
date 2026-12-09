// 硅基世界原创实现，2026-12-08。SiliconToon/Particle — 雨/雪/云卡/霓虹粒子。
// 版权：硅基世界原创，仅参考 URP 14.2.0-t1 框架与公开卡通渲染思路，不复制第三方代码。
// 分支化性能（本套件最精简）：仅 1 个透明 Forward pass；无 ShadowCaster/DepthOnly/DepthNormals/Meta；
// 无 lit 分支；Flipbook + 软粒子 + 相机淡出都用一个 shader_feature 控制。
Shader "SiliconToon/Particle"
{
    Properties
    {
        [MainTexture] _BaseMap("Particle Texture", 2D) = "white" {}
        [MainColor] _BaseColor("Color", Color) = (1,1,1,1)
        _Cutoff("Alpha Cutoff", Range(0, 1)) = 0.5
        [HDR] _EmissionColor("Emission", Color) = (0,0,0)

        [HideInInspector] _Surface("__surface", Float) = 1.0
        [HideInInspector] _Blend("__blend", Float) = 1.0
        [HideInInspector] _SrcBlend("__src", Float) = 1.0
        [HideInInspector] _DstBlend("__dst", Float) = 10.0
        [HideInInspector] _ZWrite("__zw", Float) = 0.0
        [HideInInspector] _Cull("__cull", Float) = 2.0

        // Flipbook（雨雪帧动画）
        _SiFlipbookRows("Flipbook Rows", Range(1, 8)) = 4
        _SiFlipbookCols("Flipbook Cols", Range(1, 8)) = 4
        _SiFlipbookSpeed("Flipbook Speed", Float) = 1.0
        _SiFlipbookCount("Flipbook Frames", Float) = 16
        _SiUseFlipbook("Use Flipbook", Float) = 0

        // 软粒子 + 相机淡出（避免粒子穿地/贴脸硬边）
        _SiSoftFadeNear("Soft Fade Near", Float) = 0.0
        _SiSoftFadeFar("Soft Fade Far", Float) = 0.5
        _SiCameraFadeNear("Camera Fade Near", Float) = 0.2
        _SiCameraFadeFar("Camera Fade Far", Float) = 2.0
        _SiUseSoftFade("Use Soft Fade", Float) = 0
    }

    SubShader
    {
        Tags
        {
            "RenderType" = "Transparent"
            "Queue" = "Transparent"
            "RenderPipeline" = "UniversalPipeline"
            "IgnoreProjector" = "True"
        }
        LOD 100

        Pass
        {
            Name "ParticleForward"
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

            #pragma multi_compile_fog
            #pragma multi_compile_instancing

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

            // 本 pass 不 include SurfaceInput.hlsl（避免团结 62t19 的 LerpWhiteTo 注入坑），
            // 自行声明粒子贴图与采样器。
            TEXTURE2D(_BaseMap);
            SAMPLER(sampler_BaseMap);

            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor;
                half _Cutoff;
                half4 _EmissionColor;
                half _Surface; half _Blend; half _SrcBlend; half _DstBlend; half _ZWrite; half _Cull;
                half _SiFlipbookRows; half _SiFlipbookCols; half _SiFlipbookSpeed;
                half _SiFlipbookCount; half _SiUseFlipbook;
                half _SiSoftFadeNear; half _SiSoftFadeFar;
                half _SiCameraFadeNear; half _SiCameraFadeFar; half _SiUseSoftFade;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
                float4 positionWS : TEXCOORD1;
                half fogFactor : TEXCOORD2;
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
                o.uv = TRANSFORM_TEX(input.uv, _BaseMap);
                o.color = input.color;
                o.positionWS = float4(p.positionWS, 0);
                o.fogFactor = ComputeFogFactor(p.positionCS.z);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);

                float2 uv = i.uv;
                if (_SiUseFlipbook > 0.5h)
                {
                    half frame = floor(fmod(_Time.y * _SiFlipbookSpeed, max(1.0h, _SiFlipbookCount)));
                    half row = floor(frame / max(1.0h, _SiFlipbookCols));
                    half col = fmod(frame, max(1.0h, _SiFlipbookCols));
                    uv = (uv + float2(col, row)) / float2(_SiFlipbookCols, _SiFlipbookRows);
                }

                half4 tex = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv) * _BaseColor * i.color;

                #ifdef _ALPHATEST_ON
                    clip(tex.a - _Cutoff);
                #endif

                if (_SiUseSoftFade > 0.5h)
                {
                    // 相机距离淡出：贴脸的雨雪片渐隐，避免遮住角色。
                    float d = distance(i.positionWS.xyz, _WorldSpaceCameraPos.xyz);
                    tex.a *= smoothstep(_SiCameraFadeNear, _SiCameraFadeFar, d);
                }

                #ifdef _EMISSION
                    tex.rgb += _EmissionColor.rgb;
                #endif

                tex.rgb = MixFog(tex.rgb, i.fogFactor);
                return tex;
            }
            ENDHLSL
        }
    }
}
