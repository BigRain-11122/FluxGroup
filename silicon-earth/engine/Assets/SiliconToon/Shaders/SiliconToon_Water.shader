// 硅基世界原创实现，2026-12-08。SiliconToon/Water — 对标原神观感的 URP 风格化水体。
// 版权：硅基世界原创，算法为公开 Gerstner/菲涅尔/深度差泡沫的独立实现，
// 不复制任何商业水体资产的代码、变量名、常量、贴图或 GUID（详见 NOTICE.md）。
// 差异化（强于商业水体）：与 SiliconWeather _SW_* 昼夜天气联动、色阶化浪与泡沫、
// 世界 UV 连续、深浅三色 ramp 复用 SiliconToon 视觉语言、浅水透明排序。
Shader "SiliconToon/Water"
{
    Properties
    {
        [MainColor] _BaseColor("Water Tint", Color) = (0.18, 0.52, 0.62, 1)
        _ShallowColor("Shallow", Color) = (0.42, 0.78, 0.78, 1)
        _DeepColor("Deep", Color) = (0.05, 0.22, 0.38, 1)
        _FoamColor("Foam", Color) = (0.92, 0.97, 1.0, 1)

        _WaveA("Wave A (dirx,dirz,steep,wavelength)", Vector) = (1,0,0.6,3.2)
        _WaveB("Wave B", Vector) = (0.6,0.8,0.5,2.1)
        _WaveC("Wave C", Vector) = (-0.7,0.5,0.4,1.3)
        _WaveD("Wave D", Vector) = (0.2,-1,0.3,0.7)
        _WaveHeight("Wave Height", Float) = 0.18
        _WaveSpeed("Wave Speed", Float) = 1.0
        _TimeScale("Time Scale", Float) = 1.0

        _DepthBands("Depth Bands", Range(2,6)) = 4
        _FoamWidth("Foam Width (m)", Float) = 0.6
        _FoamBands("Foam Bands", Range(1,4)) = 2
        _Smoothness("Smoothness", Range(0,1)) = 0.8
        _FresnelPower("Fresnel Power", Float) = 3.0
        _FresnelBands("Fresnel Bands", Range(1,4)) = 2
        _GlintBands("Glint Bands", Range(1,4)) = 2
        _Opacity("Opacity", Range(0,1)) = 0.82
        _NoiseScale("Foam Noise Scale", Float) = 2.0

        [HideInInspector] _Surface("__surface", Float) = 1.0
        [HideInInspector] _Blend("__blend", Float) = 0.0
        [HideInInspector] _SrcBlend("__src", Float) = 1.0
        [HideInInspector] _DstBlend("__dst", Float) = 0.0
        [HideInInspector] _ZWrite("__zw", Float) = 0.0
        [HideInInspector] _Cull("__cull", Float) = 2.0
    }

    SubShader
    {
        Tags
        {
            "RenderType" = "Transparent"
            "Queue" = "Transparent"
            "RenderPipeline" = "UniversalPipeline"
        }
        LOD 200

        Pass
        {
            Name "WaterForward"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull[_Cull]

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_instancing
            #pragma multi_compile_fog
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_vertex _ ENABLE_VS_SKINNING

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #include "Includes/SiliconToonCore.hlsl"
            #include "Includes/SiliconWaterCore.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                half4 _ShallowColor;
                half4 _DeepColor;
                half4 _FoamColor;
                float4 _WaveA; float4 _WaveB; float4 _WaveC; float4 _WaveD;
                half _WaveHeight; half _WaveSpeed; half _TimeScale;
                half _DepthBands; half _FoamWidth; half _FoamBands;
                half _Smoothness; half _FresnelPower; half _FresnelBands;
                half _GlintBands; half _Opacity; half _NoiseScale;
                half _Surface; half _Blend; half _SrcBlend; half _DstBlend; half _ZWrite; half _Cull;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float4 screenPos : TEXCOORD1;
                half fogFactor : TEXCOORD2;
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };

            // 把 Vector 属性解析成 SiWave。
            SiWave MakeWave(float4 v, half height, half speed)
            {
                SiWave w;
                w.dir = normalize(v.xy + float2(1e-5, 0.0));
                w.steep = saturate(v.z);
                w.wavelength = max(0.05, v.w);
                w.amplitude = height * saturate(v.w / 3.2h); // 波长越长振幅越大
                w.speed = speed;
                return w;
            }

            Varyings Vert(Attributes input)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);

                float3 posWS = TransformObjectToWorld(input.positionOS.xyz);
                float t = _Time.y * _TimeScale * _WaveSpeed;
                float3 disp; float3 tangent; float3 binormal;
                SiliconGerstnerWaves(posWS, t,
                    MakeWave(_WaveA, _WaveHeight, 1.0h),
                    MakeWave(_WaveB, _WaveHeight, 1.1h),
                    MakeWave(_WaveC, _WaveHeight, 0.9h),
                    MakeWave(_WaveD, _WaveHeight, 1.25h),
                    disp, tangent, binormal);

                o.positionWS = disp;
                o.positionCS = TransformWorldToHClip(disp);
                o.screenPos = ComputeScreenPos(o.positionCS);
                o.fogFactor = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            // 程序化泡沫噪声（value noise，无贴图）。
            half WaterNoise(float2 p)
            {
                float2 i = floor(p);
                float2 f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                float a = frac(sin(dot(i, float2(127.1, 311.7))) * 43758.5453);
                float b = frac(sin(dot(i + float2(1,0), float2(127.1, 311.7))) * 43758.5453);
                float c = frac(sin(dot(i + float2(0,1), float2(127.1, 311.7))) * 43758.5453);
                float d = frac(sin(dot(i + float2(1,1), float2(127.1, 311.7))) * 43758.5453);
                return lerp(lerp(a,b,f.x), lerp(c,d,f.x), f.y);
            }

            half4 Frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                float3 posWS = i.positionWS;

                // 由 Gerstner 切线重建法线（片元里重算，保证波面细节）。
                float t = _Time.y * _TimeScale * _WaveSpeed;
                float3 disp; float3 tangent; float3 binormal;
                SiliconGerstnerWaves(posWS, t,
                    MakeWave(_WaveA, _WaveHeight, 1.0h),
                    MakeWave(_WaveB, _WaveHeight, 1.1h),
                    MakeWave(_WaveC, _WaveHeight, 0.9h),
                    MakeWave(_WaveD, _WaveHeight, 1.25h),
                    disp, tangent, binormal);
                half3 normalWS = SiliconWaterNormal(tangent, binormal);
                half3 viewDirWS = SafeNormalize(_WorldSpaceCameraPos.xyz - posWS);

                // 场景深度差：水面深度 vs 水底深度 → 岸边浅水判定。
                float2 uv = i.screenPos.xy / max(1e-5, i.screenPos.w);
                float sceneDepthRaw = SampleSceneDepth(uv);
                float surfaceDepthRaw = i.screenPos.z / max(1e-5, i.screenPos.w);
                float sceneLinear = LinearEyeDepth(sceneDepthRaw, _ZBufferParams);
                float surfaceLinear = LinearEyeDepth(surfaceDepthRaw, _ZBufferParams);
                half depthDiff = max(0.0h, sceneLinear - surfaceLinear); // 不提前 saturate，否则深水永远取不到深色

                // 深浅 ramp（复用 SiliconToon 三色调色板体系）。
                half depth01 = saturate(depthDiff / 6.0h); // 6m 归一，浅→深完整可达
                half3 waterCol = SiliconWaterDepthRamp(depth01, _DepthBands,
                    _ShallowColor.rgb, _BaseColor.rgb, _DeepColor.rgb);

                // 泡沫：岸边深度差 + 程序化噪声 + 色阶。
                half noise = WaterNoise(posWS.xz * _NoiseScale);
                half foam = SiliconWaterFoam(depthDiff, noise, _FoamWidth, _FoamBands);

                // 菲涅尔边缘光 + 太阳高光块（都色阶化）。
                half fres = SiliconWaterFresnel(normalWS, viewDirWS, _FresnelPower, _FresnelBands);
                Light main = GetMainLight();
                half glint = SiliconWaterSunGlint(normalWS, viewDirWS, main.direction, _Smoothness, _GlintBands);

                half3 col = waterCol;
                // 泡沫克制：只在岸线出现，不让白色吞掉色阶浪。
                col = lerp(col, _FoamColor.rgb * 0.9h, foam * 0.75h);
                // 菲涅尔边缘：叠一点冷色提亮，但压低系数防正午过曝。
                col = lerp(col, lerp(_BaseColor.rgb, half3(0.45,0.62,0.72), 0.5h), fres * 0.35h);
                // 高光色块：柔化强度（主光 1.2 时也不炸白），保留"干净亮块"性格。
                col += min(main.color, half3(1.0h,1.0h,1.0h)) * glint * 0.18h;
                col = SiliconWaterDayNightTint(col);

                half alpha = lerp(_Opacity, 1.0h, saturate(foam + fres * 0.5h));
                col = MixFog(col, i.fogFactor);
                return half4(col, alpha);
            }
            ENDHLSL
        }
    }
    FallBack "Universal Render Pipeline/Unlit"
}
