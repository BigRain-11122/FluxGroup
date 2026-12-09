// 硅基世界原创实现，2026-12-08。SiliconToon/Sky — 卡通天空穹顶（24h 昼夜天气系统的画布）。
// 版权：硅基世界原创，仅参考 URP 14.2.0-t1 框架与公开卡通渲染思路，不复制第三方代码。
// 分支化性能：无光照/无阴影/无法线/无贴图变体；仅 1 个 Forward pass，2 档 keyword。
Shader "SiliconToon/Sky"
{
    Properties
    {
        // 24h 控制器通过 Shader.SetGlobal* 写入这些同名全局值（见 SiliconWeather/Runtime）
        [HDR] _SiSkyTop("Sky Top", Color) = (0.16, 0.26, 0.38, 1)
        [HDR] _SiSkyHorizon("Sky Horizon", Color) = (0.63, 0.72, 0.78, 1)
        [HDR] _SiGroundColor("Ground Color", Color) = (0.22, 0.24, 0.27, 1)
        _SiSunDirection("Sun Direction (XYZ)", Vector) = (0.4, 0.8, 0.3, 0)
        [HDR] _SiSunColor("Sun Color", Color) = (1.0, 0.88, 0.72, 1)
        _SiSunSize("Sun Size", Range(0.001, 0.3)) = 0.03
        _SiStarStrength("Star Strength", Range(0, 1)) = 0
        _SiExposure("Exposure", Range(0.1, 4)) = 1
    }

    SubShader
    {
        Tags
        {
            "RenderType" = "Background"
            "Queue" = "Background"
            "RenderPipeline" = "UniversalPipeline"
        }
        LOD 100

        Pass
        {
            Name "SkyForward"
            Tags { "LightMode" = "UniversalForward" }
            ZWrite Off
            ZTest LEqual
            Cull Off

            HLSLPROGRAM
            #pragma target 2.5
            #pragma vertex Vert
            #pragma fragment Frag

            // 天空是背景穹顶，不吃雾（雾会遮住天穹）；刻意不声明 multi_compile_fog，省变体。
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            // 天空是单一穹顶、不参与 SRP Batcher 合批；这些值由 SiliconWeatherSystem
            // 用 Shader.SetGlobal* 每帧写入。刻意放在 CBUFFER 外作为全局 uniform，
            // 否则 SetGlobal 写全局、per-material 读材质实例，昼夜色永远不生效。
            half4 _SiSkyTop;
            half4 _SiSkyHorizon;
            half4 _SiGroundColor;
            float4 _SiSunDirection;
            half4 _SiSunColor;
            half _SiSunSize;
            half _SiStarStrength;
            half _SiExposure;

            // 程序化星点：世界方向 hash，夜晚上限由 _SiStarStrength 控制。
            half StarField(float3 dir)
            {
                float3 g = floor(dir * 220.0);
                half h = frac(sin(dot(g, float3(12.9898, 78.233, 45.164))) * 43758.5453);
                return step(0.9975h, h);
            }

            struct Attributes
            {
                float4 positionOS : POSITION;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 dirWS : TEXCOORD0;
            };

            Varyings Vert(Attributes input)
            {
                Varyings o = (Varyings)0;
                VertexPositionInputs pos = GetVertexPositionInputs(input.positionOS.xyz);
                o.positionCS = pos.positionCS;
                // 用模型空间方向作天空方向（穹顶网格随相机平移，不旋转），避免顶点世界位置导致天幕漂移。
                o.dirWS = normalize(input.positionOS.xyz);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float3 dir = normalize(i.dirWS);
                half h = dir.y;

                // 天顶→地平线→地面 三段渐变；smoothstep 给卡通但不生硬的过渡。
                half skyT = smoothstep(-0.05h, 0.55h, h);
                half3 sky = lerp(_SiSkyHorizon.rgb, _SiSkyTop.rgb, skyT);
                half groundT = smoothstep(-0.35h, -0.02h, h);
                half3 col = lerp(_SiGroundColor.rgb, sky, groundT);

                // 卡通太阳：硬边圆盘 + 一圈暖色光晕，不做体积散射（俯视角看不到）。
                float3 sunDir = normalize(_SiSunDirection.xyz);
                half sd = distance(dir, sunDir);
                half disc = 1.0h - smoothstep(_SiSunSize * 0.85h, _SiSunSize, sd);
                half halo = (1.0h - smoothstep(_SiSunSize, _SiSunSize * 4.0h, sd)) * 0.35h;
                col += _SiSunColor.rgb * smoothstep(0.02h, 0.08h, sunDir.y) * (disc + halo) * 2.2h;

                // 星点只在夜半球出现，硬阈值避免地平线附近闪烁。
                half night = 1.0h - smoothstep(-0.1h, 0.15h, h);
                col += half3(0.9h, 0.94h, 1.0h) * StarField(dir) * night * _SiStarStrength;

                col *= _SiExposure;
                return half4(col, 1.0h);
            }
            ENDHLSL
        }
    }
}
