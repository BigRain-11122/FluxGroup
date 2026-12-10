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
        [HDR] _SiShallowCol("Shallow", Color) = (0, 1, 0.98, 1)
        [HDR] _SiBaseCol("Base", Color) = (0, 0.165, 0.34, 1)
        [HDR] _SiHorizonCol("Horizon", Color) = (0.68, 1, 0.99, 1)
        _HorizonDistance("Horizon Distance (m)", Float) = 8
        _HorizonWeight("Horizon Weight", Range(0,1)) = 0.15
        _DepthVertical("Depth Vertical (m)", Float) = 8
        _DepthHorizontal("Depth Horizontal (m)", Float) = 1
        _NormalStrength("Normal Detail", Range(0,0.6)) = 0.18
        _NormalScale("Normal Scale", Float) = 2.0
        _ReflectionStrength("Reflection Strength", Range(0,2)) = 1
        _ReflectionFresnel("Reflection Fresnel", Float) = 6
        _ReflectionDistortion("Reflection Distortion", Range(0,1)) = 0.146
        _SiFoamCol("Foam Color", Color) = (1,1,1,0.93)
        _FoamWidth("Foam Width (m)", Float) = 0.35
        _FoamScale("Foam Tiling", Float) = 0.1
        _FoamSpeed("Foam Speed", Float) = 0.06
        _Opacity("Opacity", Range(0,1)) = 0.95
        _EdgeFade("Edge Fade (m)", Float) = 18.7
        _EdgeFadeUV("Edge Fade (UV)", Range(0.001,0.5)) = 0.06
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

            // 2026-12-10 夜班：材质 float4 颜色属性实测进不到 shader（float 能进），
            // 改用全局通道并在脚本里 SetGlobalColor；alpha>0.5 表示"全局已设置"。
            float4 _SiGBase; float4 _SiGShallow; float4 _SiGHorizon; float4 _SiGFoam;
            float2 _WaterSize;   // 水面网格 XZ 尺寸（米），脚本按 mesh.bounds 写入

            CBUFFER_START(UnityPerMaterial)
                half4 _SiShallowCol; half4 _SiBaseCol; half4 _SiHorizonCol;
                float _HorizonDistance; half _HorizonWeight;
                float _DepthVertical; float _DepthHorizontal;
                half _NormalStrength; float _NormalScale;
                half _ReflectionStrength; half _ReflectionFresnel; half _ReflectionDistortion;
                half4 _SiFoamCol; float _FoamWidth; float _FoamScale; float _FoamSpeed;
                half _Opacity; half _Cull; half _DebugDepth; float _EdgeFade; half _EdgeFadeUV;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float4 screenPos : TEXCOORD1;
                half fogFactor : TEXCOORD2;
                float3 normalWS : TEXCOORD3;
                float2 meshUV : TEXCOORD4;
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
                o.meshUV = v.uv;
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                if (_DebugDepth > 8.5h) return half4(1, 0, 1, 1);   // 绑定验证
                if (_DebugDepth > 3.5h && _DebugDepth < 4.5h) return half4(_SiBaseCol.rgb, 1);
                if (_DebugDepth > 4.5h && _DebugDepth < 5.5h) return half4(_SiShallowCol.rgb, 1);

                float t = _Time.y;
                float2 uv = i.screenPos.xy / max(1e-5, i.screenPos.w);

                // ===== 抄 ForwardPass.hlsl:433-446：GetWaterDensity + lerp(shallow, base, d) =====
                float sceneEye = LinearEyeDepth(SampleSceneDepth(uv), _ZBufferParams);
                float surfaceEye = max(0.01, -TransformWorldToView(i.positionWS).z);
                float vDepth = max(0.0, sceneEye - surfaceEye);
                float3 toCam = _WorldSpaceCameraPos.xyz - i.positionWS;
                float viewLen = max(1e-3, length(toCam));
                // 垂直深度 ≈ 视线深度 × |视线方向·up|
                float verticalDepth = vDepth * abs(toCam.y / viewLen);

                float depthAtten  = 1.0 - exp(-vDepth * _DepthHorizontal * 0.1);
                float heightAtten = saturate(verticalDepth * _DepthVertical);   // _DepthExp=0 分支
                float density = saturate(max(depthAtten, heightAtten));

                float3 cShallow = _SiGShallow.a > 0.5 ? _SiGShallow.rgb : _SiShallowCol.rgb;
                float3 cBase    = _SiGBase.a    > 0.5 ? _SiGBase.rgb    : _SiBaseCol.rgb;
                float  aBase    = _SiGBase.a    > 0.5 ? _SiGBase.a      : _SiBaseCol.a;
                float3 cHorizon = _SiGHorizon.a > 0.5 ? _SiGHorizon.rgb : _SiHorizonCol.rgb;
                float3 cFoam    = _SiGFoam.a    > 0.5 ? _SiGFoam.rgb    : _SiFoamCol.rgb;

                float3 albedo = lerp(cShallow, cBase, density);
                float alpha = aBase;

                if (_DebugDepth > 5.5h) return half4(saturate(sceneEye / 200.0), saturate(surfaceEye / 200.0), 0, 1);
                if (_DebugDepth > 0.5h && _DebugDepth < 1.5h)
                    return half4(density, saturate(vDepth / 20.0), saturate(verticalDepth), 1);

                // 细节法线：全部 float，避免大坐标下 half 精度爆掉（之前白/albedo 异常的怀疑源）
                float camDist = distance(_WorldSpaceCameraPos.xz, i.positionWS.xz);
                float fade = saturate(1.0 - camDist / 120.0);
                float2 p = i.positionWS.xz;
                float2 g1 = NoiseGrad(p * _NormalScale + float2(t * 0.05, t * 0.03));
                float2 g2 = NoiseGrad(p * _NormalScale * 2.7 - float2(t * 0.11, t * 0.07));
                float2 g = (g1 + g2) * (_NormalStrength * 0.35) * lerp(0.25, 1.0, fade);
                g = clamp(g, float2(-0.6, -0.6), float2(0.6, 0.6));
                float3 N = normalize(float3(g.x, 1.0, g.y));

                // ==== 泡沫（抄 SW2 Foam.hlsl 结构，W4）====
                // 对标：PackedUV 双 UV（主/次 + 各自速度）→ sample → 相加 → smoothstep(foamMask, foamMask+1, tex)
                float2 foamUV = p * _FoamScale;
                float2 uvMain = foamUV + float2(t * _FoamSpeed, t * _FoamSpeed * 0.35);
                float2 uvSub  = foamUV * 2.3 - float2(t * _FoamSpeed * 1.7, t * _FoamSpeed * 0.8);
                float f1 = ValueNoise(uvMain);
                float f2 = ValueNoise(uvSub);
                // 斜坡泡沫：法线越倾斜泡沫越强（对标 slopeMask），这里用 1-|N.y| 近似
                float slopeMask = saturate(1.0 - abs(N.y));
                float foamTex = saturate(f1 * 0.75 + f2 * 0.55 + slopeMask * 0.25);
                // 深度 mask：0=深水不封口，1=浅水满泡沫（对标 foamMask 语义）
                float foamMask = saturate(1.0 - vDepth / max(0.01, _FoamWidth));
                // 关键：用 mask 当阈值下界、mask+1 当上界（对标原式），深海 mask=0 时需 tex>1 才出沫 → 不出
                float foam = smoothstep(foamMask, foamMask + 1.0, foamTex * (0.6 + 0.9 * foamMask)) * _SiFoamCol.a;
                albedo = lerp(albedo, cFoam, foam);

                if (_DebugDepth > 1.5h && _DebugDepth < 2.5h) return half4(albedo, 1);
                if (_DebugDepth > 2.5h && _DebugDepth < 3.5h) return half4(foam, foam, foam, 1);

                // 地平线色带
                float hz = saturate((camDist - _HorizonDistance) / max(0.01, _HorizonDistance));
                albedo = lerp(albedo, cHorizon, hz * _HorizonWeight);

                // 环境反射 + 对标菲涅尔
                float3 V = normalize(toCam);
                float3 Nref = normalize(lerp(N, normalize(N + float3(0, 1, 0)), _ReflectionDistortion));
                half3 refl = GlossyEnvironmentReflection(reflect(-V, Nref), i.positionWS, 0.02h, 1.0h, uv).rgb;
                float cosV = saturate(dot(N, V));
                float fres = pow(max(0.0, 1.000293 - cosV), max(1.0, _ReflectionFresnel));
                float mask = saturate(_ReflectionStrength * fres);
                mask = saturate(mask - foam);
                float3 col = lerp(albedo, refl, mask);

                col = MixFog(col, i.fogFactor * 0.35);
                // W5 边缘淡出（对标 _EdgeFade 18.7m）：网格是 44m 见方的水面，到边距离 < fade 时淡出
                float2 u = saturate(i.meshUV);
                float edgeDist01 = min(min(u.x, u.y), min(1.0 - u.x, 1.0 - u.y));
                float edge = saturate(edgeDist01 / max(0.001, _EdgeFadeUV));
                return half4(col, lerp(alpha, 1.0, foam) * edge);
            }

            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ZWrite On
            ColorMask 0
            Cull[_Cull]
            HLSLPROGRAM
            #pragma vertex DepthVert
            #pragma fragment DepthFrag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            struct A { float4 positionOS : POSITION; float2 uv : TEXCOORD0; };
            struct V { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; };
            V DepthVert(A v) { V o; o.positionCS = TransformObjectToHClip(v.positionOS.xyz); o.uv = v.uv; return o; }
            half DepthFrag(V i) : SV_Target { return 0; }
            ENDHLSL
        }
    }
    FallBack "Hidden/InternalErrorShader"   // 编译失败显示洋红，便于区分「白=fallback」
}
