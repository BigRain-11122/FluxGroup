// 硅基宇宙原创水面（简化等价版，2026-12-10）。
// 目的：按对标（SW2）的**合成顺序与四项主控**重写一版干净实现，用于对拍基线；
// 复杂效果（SSS/折射/冠泡/雨纹）在基线"像"之后再逐项加回。
// 合成顺序（抄 Reflections.hlsl + ForwardPass.hlsl）：
//   albedo = depthColor → 泡沫混合 → horizon 色带
//   reflections = envProbe(reflect(-V,N))
//   final = lerp(albedo, reflections, _ReflectionStrength * pow(max(0,1.000293-dot(N,V)), _ReflectionFresnel))
// 状态（2026-12-10）：WIP——albedo 渲染为白（疑似 depth01 或 depth 采样异常），未接入对拍。
// 结构已按对标写好，修好后替换 M_WaterCompare 的 shader 即可。
Shader "SiliconToon/WaterSimple"
{
    Properties
    {
        [HDR] _ShallowColor("Shallow", Color) = (0, 1, 0.98, 1)
        [HDR] _BaseColor("Base", Color) = (0, 0.165, 0.34, 1)
        [HDR] _HorizonColor("Horizon", Color) = (0.68, 1, 0.99, 1)
        _HorizonDistance("Horizon Distance (m)", Float) = 8
        _HorizonWeight("Horizon Weight", Range(0,1)) = 0.15
        _DepthVertical("Depth Vertical (m)", Float) = 8
        _DepthHorizontal("Depth Horizontal (m)", Float) = 1
        _NormalStrength("Normal Detail", Range(0,0.6)) = 0.18
        _NormalScale("Normal Scale", Float) = 2.0
        _ReflectionStrength("Reflection Strength", Range(0,2)) = 1
        _ReflectionFresnel("Reflection Fresnel", Float) = 6
        _ReflectionDistortion("Reflection Distortion", Range(0,1)) = 0.146
        _FoamColor("Foam Color", Color) = (1,1,1,0.93)
        _FoamWidth("Foam Width (m)", Float) = 0.35
        _FoamScale("Foam Tiling", Float) = 0.1
        _FoamSpeed("Foam Speed", Float) = 0.06
        _Opacity("Opacity", Range(0,1)) = 0.95
        _DebugDepth("Debug Depth", Float) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Name "SiSimpleWater"
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            ZTest LEqual
            Cull[_Cull]

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _ShallowColor; half4 _BaseColor; half4 _HorizonColor;
                float _HorizonDistance; half _HorizonWeight;
                float _DepthVertical; float _DepthHorizontal;
                half _NormalStrength; float _NormalScale;
                half _ReflectionStrength; half _ReflectionFresnel; half _ReflectionDistortion;
                half4 _FoamColor; float _FoamWidth; float _FoamScale; float _FoamSpeed;
                half _Opacity; half _Cull; half _DebugDepth;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float4 screenPos : TEXCOORD1;
                half fogFactor : TEXCOORD2;
                float3 normalWS : TEXCOORD3;
            };

            float Hash2(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
            float ValueNoise(float2 p)
            {
                float2 i = floor(p), f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                float a = Hash2(i), b = Hash2(i + float2(1,0)), c = Hash2(i + float2(0,1)), d = Hash2(i + float2(1,1));
                return lerp(lerp(a, b, f.x), lerp(c, d, f.x), f.y);
            }
            float2 NoiseGrad(float2 p)
            {
                const float e = 0.08;
                float c = ValueNoise(p);
                return float2(ValueNoise(p + float2(e,0)) - c, ValueNoise(p + float2(0,e)) - c) / e;
            }

            Varyings Vert(Attributes v)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(v);
                o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.screenPos = ComputeScreenPos(o.positionCS);
                o.fogFactor = ComputeFogFactor(o.positionCS.z);
                o.normalWS = float3(0,1,0);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float t = _Time.y;
                float2 uv = i.screenPos.xy / max(1e-5, i.screenPos.w);

                // 1) 深度：垂直/水平两个尺度（对标 _DepthVertical/_DepthHorizontal + 指数）
                float sceneEye = LinearEyeDepth(SampleSceneDepth(uv), _ZBufferParams);
                float surfaceEye = max(0.01, -TransformWorldToView(i.positionWS).z);
                float depthDiff = max(0.0, sceneEye - surfaceEye);
                half dV = saturate(depthDiff / max(0.01, _DepthVertical));
                half dH = saturate(depthDiff / max(0.01, _DepthHorizontal));
                half depth01 = pow(saturate(0.5h * (dV + dH)), 0.75h);
                half3 albedo = lerp(_ShallowColor.rgb, _BaseColor.rgb, depth01);
                // DEBUG-DEPTH（_DebugDepth=1）：R=depthDiff/8, G=sceneEye/200, B=surfaceEye/200
                if (_DebugDepth > 0.5h && _DebugDepth < 1.5h)
                    return half4(saturate(depthDiff / 8.0), saturate(sceneEye / 200.0), saturate(surfaceEye / 200.0), 1);

                // 2) 细节法线（自研程序化，替代对标法线贴图；两频叠加 + 距离淡出）
                half2 g1 = NoiseGrad(i.positionWS.xz * _NormalScale + float2(t * 0.05, t * 0.03));
                half2 g2 = NoiseGrad(i.positionWS.xz * _NormalScale * 2.7 - float2(t * 0.11, t * 0.07));
                half2 g = (g1 + g2) * (_NormalStrength * 0.35h);
                float camDist = distance(_WorldSpaceCameraPos.xz, i.positionWS.xz);
                half farFade = saturate(1.0h - camDist / 120.0h);
                g *= lerp(0.25h, 1.0h, farFade);
                float3 N = normalize(float3(g.x, 1.0, g.y));

                // 3) 泡沫：深度带 mask + 双频噪声（对标 _FoamTiling/_FoamSpeed + smoothstep）
                half shore = saturate(1.0h - (half)(depthDiff / max(0.01, _FoamWidth)));
                float2 fu1 = i.positionWS.xz * _FoamScale + float2(t * _FoamSpeed, -t * _FoamSpeed * 0.6);
                float2 fu2 = i.positionWS.xz * _FoamScale * 2.3 - float2(t * _FoamSpeed * 1.7, t * _FoamSpeed);
                half foamTex = saturate(half(ValueNoise(fu1) * 0.7 + ValueNoise(fu2) * 0.55));
                half foam = smoothstep(shore, shore + 0.35h, foamTex) * saturate(_FoamColor.a);
                albedo = lerp(albedo, _FoamColor.rgb, foam);

                // DEBUG：2=albedo(泡沫后)，3=foam
                if (_DebugDepth > 1.5h && _DebugDepth < 2.5h) return half4(albedo, 1);
                if (_DebugDepth > 2.5h) return half4(foam, foam, foam, 1);

                // 4) 地平线色带（抄 _HorizonColor + _HorizonDistance）
                half hz = saturate((half)((camDist - _HorizonDistance) / max(0.01, _HorizonDistance)));
                albedo = lerp(albedo, _HorizonColor.rgb, hz * _HorizonWeight);

                // 5) 反射：环境探针 + 对标菲涅尔式
                float3 V = SafeNormalize(_WorldSpaceCameraPos.xyz - i.positionWS);
                float3 Nref = normalize(lerp(N, normalize(N + float3(0,1,0)), _ReflectionDistortion));
                half3 refl = GlossyEnvironmentReflection(reflect(-V, Nref), i.positionWS, 0.02h, 1.0h, uv).rgb;
                half cosV = saturate(dot(N, V));
                half fres = pow(max(0.0h, 1.000293h - cosV), max(1.0h, _ReflectionFresnel));
                half mask = saturate(_ReflectionStrength * fres);
                mask = saturate(mask - foam);
                half3 col = lerp(albedo, refl, mask);

                col = MixFog(col, i.fogFactor * 0.35h);
                half alpha = lerp(_Opacity, 1.0h, foam);
                return half4(col, alpha);
            }
            ENDHLSL
        }
    }
    FallBack "Hidden/InternalErrorShader"   // 编译失败显示洋红，便于区分「白=fallback」
}
