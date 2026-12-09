// 硅基世界原创风格化水面渲染层（2026-12-09，C3 clean-room）。
// 版权：silicon earth 原创实现。算法为公开 Gerstner/深度差/菲涅尔原理的独立表达；
// 只依赖我方 SiliconToonCore / SiliconWaterCore 与 URP 官方库；不引用任何商业资产。
// 差异化：色阶化深浅/泡沫/高光（与 SiliconToon 同语言）+ 吃 _SW_* 天气 + CPU/GPU 单一波场真值。
Shader "SiliconToon/WaterSurface"
{
    Properties
    {
        [HDR] _SiSurfShallow("Shallow", Color) = (0.42, 0.78, 0.78, 1)
        [HDR] _SiSurfMid("Mid", Color) = (0.18, 0.52, 0.62, 1)
        [HDR] _SiSurfDeep("Deep", Color) = (0.05, 0.22, 0.38, 1)
        [HDR] _SiSurfFoam("Foam", Color) = (0.92, 0.97, 1, 1)
        _SiSurfDepthRange("Depth Range (m)", Float) = 6
        _SiSurfFoamWidth("Foam Width (m)", Float) = 0.6
        _SiSurfFoamBands("Foam Bands", Range(1,4)) = 2
        _SiRefractionStrength("Refraction Strength", Range(0,1)) = 0.12
        _SiRefractionScale("Refraction Scale", Float) = 0.35
        _SiSurfDetailStrength("Detail Normal Strength", Range(0,0.6)) = 0.14
        _SiSurfSSSStrength("Subsurface Strength", Range(0,1)) = 0.35
        _SiWhitecapStrength("Whitecap Strength", Range(0,1)) = 0.8
        _SiSurfNoiseScale("Foam Noise Scale", Float) = 2
        _SiSurfFresnelPower("Fresnel Power", Float) = 3
        _SiSurfFresnelBands("Fresnel Bands", Range(1,4)) = 2
        _SiSurfGlintBands("Glint Bands", Range(1,4)) = 2
        _SiSurfOpacity("Opacity", Range(0,1)) = 0.82
        _SiSurfRippleStrength("Ripple Strength", Range(0,1)) = 1
        [Toggle] _SiUseVertexMask("Use Vertex Mask (RGBA=depth/foam/wave/emissive)", Float) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent" "RenderPipeline"="UniversalPipeline" }
        LOD 200

        Pass
        {
            Name "SiSurfForward"
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull[_Cull]

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_instancing
            #pragma multi_compile_fog
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma shader_feature_local _SI_PLANAR_REFLECTION
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareOpaqueTexture.hlsl"
            #include "Includes/SiliconToonCore.hlsl"
            #include "Includes/SiliconWaterCore.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _SiSurfShallow; half4 _SiSurfMid; half4 _SiSurfDeep; half4 _SiSurfFoam;
                float _SiSurfDepthRange; float _SiSurfFoamWidth; half _SiSurfFoamBands;
                float _SiSurfNoiseScale; float _SiSurfFresnelPower; half _SiSurfFresnelBands;
                half _SiSurfGlintBands; half _SiSurfOpacity; half _SiSurfRippleStrength;
            half _SiRefractionStrength; float _SiRefractionScale;
            half _SiSurfDetailStrength;
            half _SiSurfSSSStrength;
            half _SiWhitecapStrength;

            half SurfNoise(float2 p);   // 前向声明（定义在 frag 之前，此处先引用）

            // 程序化噪声梯度（无贴图）：给"双层法线滚动"提供方向，不需要外部法线资产
            half2 SurfNoiseGrad(float2 p)
            {
                const float e = 0.15;
                half c = SurfNoise(p);
                return half2(SurfNoise(p + float2(e, 0)) - c,
                             SurfNoise(p + float2(0, e)) - c) / e;
            }
                half _SiUseVertexMask;
                half _Cull;
            CBUFFER_END

            // Shared wave field from SiliconWaveState globals (_SiWave*).
            float4 _SiWaveDirs;
            float _SiWaveHeight;
            float _SiWaveSpan;
            float _SiWaveSteep;
            float _SiWaveSpeed;
            float _SW_WeatherRain;
            float _SW_WeatherWind;
            float _SW_WeatherStorm;
            float4 _SiRiverFlow;   // xy=dir, z=speed, w=enabled
            float _SiRiverHeight;
            #if _SI_PLANAR_REFLECTION
                sampler2D _SiReflectionTex;
                float _SiReflectionStrength;
            #endif
            // _SW_FogDensity / _SW_FogColor are declared in SiliconToonCore.hlsl; do not redeclare.

            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 rawWS : TEXCOORD1;
                float4 screenPos : TEXCOORD2;
                half fogFactor : TEXCOORD3;
                float4 vertexMask : TEXCOORD4;  // SiVertexMask: r=depth bias, g=foam, b=wave, a=emissive
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            SiWave SurfWave(int i, float height)
            {
                SiWave w;
                float2 d0 = _SiWaveDirs.xy;
                float2 d1 = _SiWaveDirs.zw;
                float2 d2 = -_SiWaveDirs.yx;
                float2 d3 = _SiWaveDirs.wz;
                float2 dir = d0;
                if ((i & 3) == 1) dir = d1;
                else if ((i & 3) == 2) dir = d2;
                else if ((i & 3) == 3) dir = d3;
                // River mode: single direction flow (matches SiliconWaveState.SampleHeight).
                if (_SiRiverFlow.w > 0.5)
                {
                    w.dir = normalize(_SiRiverFlow.xy + float2(1e-5, 0));
                    w.wavelength = max(0.5, _SiWaveSpan);
                    w.amplitude = _SiRiverHeight;
                    w.steep = saturate(_SiWaveSteep * 0.5);
                    w.speed = _SiRiverFlow.z;
                    return w;
                }
                w.dir = normalize(dir + float2(1e-5, 0));
                w.wavelength = max(0.5, _SiWaveSpan * pow(0.6, i));
                w.amplitude = height * pow(0.62, i);
                w.steep = saturate(_SiWaveSteep);
                w.speed = _SiWaveSpeed * (1 + i * 0.08);
                return w;
            }

            Varyings Vert(Attributes input)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                float3 raw = TransformObjectToWorld(input.positionOS.xyz);
                float boost = 1 + saturate(_SW_WeatherWind) * 0.35 + saturate(_SW_WeatherStorm) * 0.9;
                float t = _Time.y;
                float3 disp; float3 tangentWS; float3 binormalWS;
                SiliconGerstnerWaves(raw, t,
                    SurfWave(0, _SiWaveHeight * boost), SurfWave(1, _SiWaveHeight * boost),
                    SurfWave(2, _SiWaveHeight * boost), SurfWave(3, _SiWaveHeight * boost),
                    disp, tangentWS, binormalWS);
                o.positionWS = disp;
                o.rawWS = raw;
                o.vertexMask = input.color;  // propagated from mesh vertex colors
                o.positionCS = TransformWorldToHClip(disp);
                o.screenPos = ComputeScreenPos(o.positionCS);
                o.fogFactor = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            half SurfNoise(float2 p)
            {
                float2 i = floor(p); float2 f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                half a = frac(sin(dot(i, float2(127.1, 311.7))) * 43758.5453);
                half b = frac(sin(dot(i + float2(1,0), float2(127.1, 311.7))) * 43758.5453);
                half c = frac(sin(dot(i + float2(0,1), float2(127.1, 311.7))) * 43758.5453);
                half d = frac(sin(dot(i + float2(1,1), float2(127.1, 311.7))) * 43758.5453);
                return lerp(lerp(a,b,f.x), lerp(c,d,f.x), f.y);
            }

            half4 Frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                float boost = 1 + saturate(_SW_WeatherWind) * 0.35 + saturate(_SW_WeatherStorm) * 0.9;
                float t = _Time.y;
                float3 disp; float3 tangentWS; float3 binormalWS;
                SiliconGerstnerWaves(i.rawWS, t,
                    SurfWave(0, _SiWaveHeight * boost), SurfWave(1, _SiWaveHeight * boost),
                    SurfWave(2, _SiWaveHeight * boost), SurfWave(3, _SiWaveHeight * boost),
                    disp, tangentWS, binormalWS);
                half3 normalWS = SiliconWaterNormal(tangentWS, binormalWS);

                // Rain ripple: high-frequency normal perturbation from our own weather global.
                half rain = saturate(_SW_WeatherRain) * _SiSurfRippleStrength;
                float2 rp = i.rawWS.xz * 1.6 + t * 0.35;
                half ripple = sin(rp.x * 11.0 + sin(rp.y * 7.0)) * 0.012 * rain;
                normalWS = normalize(normalWS + half3(ripple, 0, ripple));

                half3 viewDir = SafeNormalize(_WorldSpaceCameraPos.xyz - i.positionWS);
                float2 uv = i.screenPos.xy / max(1e-5, i.screenPos.w);
                float sceneRaw = SampleSceneDepth(uv);
                float sceneLinear = LinearEyeDepth(sceneRaw, _ZBufferParams);
                float surfaceLinear = max(0.01, -TransformWorldToView(i.positionWS).z);
                half depthDiff = max(0, sceneLinear - surfaceLinear);
                // Vertex mask (optional): r biases shoreline depth, g scales foam, b scales wave.
                float depthBias = lerp(1.0, lerp(0.4, 1.8, i.vertexMask.r), _SiUseVertexMask);
                half depth01 = saturate(depthDiff * depthBias / max(0.1, _SiSurfDepthRange));
                half3 col = SiliconWaterDepthRamp(depth01, 3, _SiSurfShallow.rgb, _SiSurfMid.rgb, _SiSurfDeep.rgb);

                half noise = SurfNoise(i.rawWS.xz * _SiSurfNoiseScale);
                half maskFoam = lerp(1.0, saturate(i.vertexMask.g + 0.01) * 2.0, _SiUseVertexMask);
                half foamWidth = _SiSurfFoamWidth * (1 + rain * 0.6) * maskFoam;
                half foam = SiliconWaterFoam(depthDiff, noise, foamWidth, _SiSurfFoamBands);
                col = lerp(col, _SiSurfFoam.rgb, foam * 0.75);

                // ---- 折射（净室实现）：屏幕 UV 用波形法线 xz 偏移；浅水强、深水弱、泡沫处不折 ----
                // 走 URP 的 _CameraOpaqueTexture（PC_Medium.asset 已 m_RequireOpaqueTexture=1），不用 GrabPass。
                half refrW = _SiRefractionStrength * (1.0h - depth01) * (1.0h - foam);
                if (refrW > 0.002h)
                {
                    float2 refrUV = uv + normalWS.xz * (refrW * _SiRefractionScale);
                    // 前景拒绝：偏移后若采到比水面更近的深度，说明偏移穿到水上物体，退回原 UV
                    float refrDepth = LinearEyeDepth(SampleSceneDepth(saturate(refrUV)), _ZBufferParams);
                    if (refrDepth < surfaceLinear) refrUV = uv;
                    col = lerp(col, SampleSceneColor(saturate(refrUV)), refrW);
                }

                // ---- 双层法线滚动（净室：程序化梯度，不用 SW2 的法线贴图） ----
                // 两层不同频率/速度反向滚动，叠加到解析波法线上；远距自然衰减（梯度按世界尺度算）。
                half2 gA = SurfNoiseGrad(i.rawWS.xz * 0.35 + float2(t * 0.030, t * 0.020));
                half2 gB = SurfNoiseGrad(i.rawWS.xz * 0.90 - float2(t * 0.055, t * 0.040));
                normalWS = normalize(normalWS + half3((gA.x + gB.x) * _SiSurfDetailStrength, 0,
                                                       (gA.y + gB.y) * _SiSurfDetailStrength));

                // ---- 冠泡（whitecaps）：只在波峰出现，噪声撕裂边缘 ----
                // 判据：泡沫应集中在水位高处（disp.y 占波高比例），而不是均匀铺开。
                half crest = saturate((disp.y / max(0.01h, max(0.05h, _SiWaveHeight)) - 0.55h) * 2.2h);
                half capNoise = SurfNoise(i.rawWS.xz * 1.7 + _Time.y * 0.2h);
                half whitecap = smoothstep(0.45h, 0.75h, crest * (0.6h + capNoise * 0.6h));
                col = lerp(col, _SiSurfFoam.rgb, whitecap * _SiWhitecapStrength);

                half fres = SiliconWaterFresnel(normalWS, viewDir, max(0.1, _SiSurfFresnelPower), _SiSurfFresnelBands);
                col = lerp(col, lerp(_SiSurfMid.rgb, half3(0.45,0.62,0.72), 0.5), fres * 0.35);

                Light main = GetMainLight();
                half glint = SiliconWaterSunGlint(normalWS, viewDir, main.direction, 0.8, _SiSurfGlintBands);
                col += min(main.color, half3(1,1,1)) * glint * 0.18;

                #if _SI_PLANAR_REFLECTION
                    float2 reflUV = uv;
                    reflUV.y = 1.0 - reflUV.y;
                    half3 refl = tex2D(_SiReflectionTex, reflUV).rgb;
                    col = lerp(col, lerp(col, refl, 0.6), saturate(_SiReflectionStrength) * fres * 0.5);
                #endif
                // ---- 次表面散射近似（净室）：逆光时浪背透出浅水色 ----
                // pow(dot(-V,L),k) × 波面朝向（法线越斜越透）× 低太阳角增强
                half3 sssL = main.direction;
                half backLit = pow(saturate(dot(-viewDir, sssL)), 4.0h);
                half slopeMask = saturate(1.0h - abs(normalWS.y) * 1.2h);
                half lowSun = saturate(1.0h - sssL.y * 2.2h);
                col += _SiSurfShallow.rgb * backLit * slopeMask * (0.35h + lowSun * 0.65h)
                     * _SiSurfSSSStrength;

                col = SiliconWaterDayNightTint(col);
                // Seasons also tint water slightly (winter colder, autumn deeper).
                col = (col);

                // Additional lights (lamps/neon reflecting on water), distance+shadow attenuated.
                #ifdef _ADDITIONAL_LIGHTS
                    uint addCount = GetAdditionalLightsCount();
                    for (uint li = 0u; li < addCount; li++)
                    {
                        Light add = GetAdditionalLight(li, i.positionWS);
                        half ndl = saturate(dot(normalWS, add.direction));
                        col += add.color * add.distanceAttenuation * add.shadowAttenuation
                             * SiliconToonStep(ndl, 3, 0.05h) * 0.25h;
                    }
                #endif

                // Single fog path (URP MixFog only). The extra _SW_FogColor lerp double-fogged
                // water vs land, making it darker/more colour-shifted in fog weather.
                col = MixFog(col, i.fogFactor);
                half alpha = lerp(_SiSurfOpacity, 1, saturate(foam + fres * 0.5));
                return half4(col, alpha);
            }
            ENDHLSL
        }
    }
    FallBack "Universal Render Pipeline/Unlit"
}
