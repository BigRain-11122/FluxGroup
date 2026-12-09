// 硅基世界原创实现，2026-12-09。SiliconToon/Terrain — 程序化地表 4 层混合。
// 版权：硅基世界原创。算法为公开 terrain splat 混合原理的独立实现，不复制第三方代码。
Shader "SiliconToon/Terrain"
{
    Properties
    {
        _ControlMap("Control (RGBA)", 2D) = "black" {}
        _Layer0Map("Layer0 Albedo", 2D) = "white" {}
        _Layer0Color("Layer0 Tint", Color) = (1,1,1,1)
        _Layer0Tiling("Layer0 Tiling", Float) = 18
        _Layer1Map("Layer1 Albedo", 2D) = "white" {}
        _Layer1Color("Layer1 Tint", Color) = (1,1,1,1)
        _Layer1Tiling("Layer1 Tiling", Float) = 12
        _Layer2Map("Layer2 Albedo", 2D) = "white" {}
        _Layer2Color("Layer2 Tint", Color) = (1,1,1,1)
        _Layer2Tiling("Layer2 Tiling", Float) = 9
        _Layer3Map("Layer3 Albedo", 2D) = "white" {}
        _Layer3Color("Layer3 Tint", Color) = (1,1,1,1)
        _Layer3Tiling("Layer3 Tiling", Float) = 14
        _SiTileMeters("Tile Meters (block size)", Float) = 64
        _SiControlTiles("Control Atlas Tiles (1 = single map)", Float) = 1
        _SiNormalStrength("Normal Strength", Range(0, 4)) = 1.6
        _Layer0Normal("L0 Normal", 2D) = "bump" {}
        _Layer1Normal("L1 Normal", 2D) = "bump" {}
        _Layer2Normal("L2 Normal", 2D) = "bump" {}
        _Layer3Normal("L3 Normal", 2D) = "bump" {}
        _SiControlSharpness("Splat Sharpness", Range(1, 8)) = 3
        _SiBands("Toon Bands", Range(2, 8)) = 4
        _SiBandSoftness("Band Softness", Range(0, 0.5)) = 0.08
        _SiSpecBands("Specular Bands", Range(1, 4)) = 2
        _SiShadowTint("Shadow Tint", Color) = (0.42, 0.48, 0.55)
        _SiMidTint("Mid Tint", Color) = (0.82, 0.85, 0.89)
        _SiLightTint("Light Tint", Color) = (1.0, 0.95, 0.86)
        _SiAmbientMin("Ambient Floor", Range(0, 1)) = 0.28
        _Metallic("Metallic", Range(0, 1)) = 0.0
        _Smoothness("Smoothness", Range(0, 1)) = 0.2
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }
        LOD 300

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile_fog
            #pragma multi_compile_instancing

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            // GetShadowCoord / TransformWorldToShadowCoord 在 Shadows.hlsl（Lighting.hlsl 会再引入它）。
            // 不带这两行时编译报 undeclared identifier 'GetShadowCoord'，材质整片品红。
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            #include "Includes/SiliconToonCore.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float4 _ControlMap_ST;
                float4 _Layer0Map_ST; half4 _Layer0Color; float _Layer0Tiling;
                float4 _Layer1Map_ST; half4 _Layer1Color; float _Layer1Tiling;
                float4 _Layer2Map_ST; half4 _Layer2Color; float _Layer2Tiling;
                float4 _Layer3Map_ST; half4 _Layer3Color; float _Layer3Tiling;
                float _SiTileMeters;
                float _SiControlTiles;
                half _SiNormalStrength;
                half _SiControlSharpness;
                half _SiBands; half _SiBandSoftness; half _SiSpecBands;
                half4 _SiShadowTint; half4 _SiMidTint; half4 _SiLightTint;
                half _SiAmbientMin;
                half _Metallic; half _Smoothness;
            CBUFFER_END

            half _SW_SnowCover;
            half _SW_Wetness2;
            half _SiUnderwaterActive;   // 由 SiUnderwater.cs 每帧写入；此前无任何 shader 消费

            TEXTURE2D(_ControlMap); SAMPLER(sampler_ControlMap);
            TEXTURE2D(_Layer0Map);  SAMPLER(sampler_Layer0Map);
            TEXTURE2D(_Layer1Map);  SAMPLER(sampler_Layer1Map);
            TEXTURE2D(_Layer2Map);  SAMPLER(sampler_Layer2Map);
            TEXTURE2D(_Layer3Map);  SAMPLER(sampler_Layer3Map);
            // 风格化 PBR 套件的法线贴图（24 套齐全，之前完全没用上——地面"平"的主因）
            TEXTURE2D(_Layer0Normal); SAMPLER(sampler_Layer0Normal);
            TEXTURE2D(_Layer1Normal); SAMPLER(sampler_Layer1Normal);
            TEXTURE2D(_Layer2Normal); SAMPLER(sampler_Layer2Normal);
            TEXTURE2D(_Layer3Normal); SAMPLER(sampler_Layer3Normal);

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float2 uv : TEXCOORD0;
                float2 uv2 : TEXCOORD1;   // 控制图集单元原点（不用图集时为 0）
                half4 color : COLOR;      // r=AO g=height01 b=curvature a=macro 噪声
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
                float2 ctrlOrigin : TEXCOORD5;
                half4 vcol : TEXCOORD6;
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
                VertexNormalInputs nrm = GetVertexNormalInputs(input.normalOS);
                o.positionCS = p.positionCS;
                o.positionWS = p.positionWS;
                o.normalWS = nrm.normalWS;
                o.uv = TRANSFORM_TEX(input.uv, _ControlMap);
                o.ctrlOrigin = input.uv2;
                o.vcol = input.color;
                o.shadowCoord = GetShadowCoord(p);
                o.fogFactor = ComputeFogFactor(p.positionCS.z);
                return o;
            }

            // 程序化细节（层贴图接近纯色，细节必须自己算）
            half SiHash21(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
            half SiNoise2(float2 p)
            {
                float2 i = floor(p), f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                half a = SiHash21(i), b = SiHash21(i + float2(1, 0));
                half c = SiHash21(i + float2(0, 1)), d = SiHash21(i + float2(1, 1));
                return lerp(lerp(a, b, f.x), lerp(c, d, f.x), f.y);
            }

            half4 Frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                // 控制图集：uv2 = 本块单元原点；_SiControlTiles>1 时按单元采样，
                // 单元内收半个纹素，避免双线性吃到相邻块权重（接缝）。=1 时退化为单图。
                half2 ctrlUV;
                if (_SiControlTiles > 1.5h)
                {
                    half2 cellSize = 1.0h / _SiControlTiles;
                    half2 inset = cellSize * (0.5h / 128.0h);
                    ctrlUV = i.ctrlOrigin + clamp(saturate(i.uv), inset, 1.0h - inset) * cellSize;
                }
                else
                {
                    ctrlUV = i.uv;
                }
                half4 splat = SAMPLE_TEXTURE2D(_ControlMap, sampler_ControlMap, ctrlUV);
                // 斑块边缘溶解：用低频噪声扰动权重，避免"色块剪纸"硬边
                // 两档抖动：0.06/m 造大块轮廓，1.2/m 破直线；删掉 0.35/m（3m 波长在俯视读作脏噪）
                half edgeJitter = (SiNoise2(i.positionWS.xz * 0.06h) - 0.5h) * 0.18h
                                + (SiNoise2(i.positionWS.xz * 1.2h) - 0.5h) * 0.04h;
                splat.r = saturate(splat.r + edgeJitter);
                splat.g = saturate(splat.g - edgeJitter * 0.7h);
                splat.b = saturate(splat.b + edgeJitter * 0.35h);
                half sum = max(1e-4h, splat.r + splat.g + splat.b + splat.a);
                splat /= sum;
                splat = pow(splat, _SiControlSharpness);
                splat /= max(1e-4h, splat.r + splat.g + splat.b + splat.a);

                // Albedo layers sample in WORLD space so tiles are seamless across 64m blocks;
                // the splat control map stays in block-local UV (0..1).
                half2 wuv = i.positionWS.xz / max(1.0h, _SiTileMeters);
                // 美术层次：双尺度抗平铺 / 坡面岩层 / 宏观色斑 / 烘AO / 低洼湿润
                half2 wp = i.positionWS.xz;
                half macroN = i.vcol.a;
                half blend2 = 0.34h + macroN * 0.36h;
                // 双尺度：第二尺度只调制亮度（不做结构叠加），避免重影与"云状污渍"
                half3 b0 = SAMPLE_TEXTURE2D(_Layer0Map, sampler_Layer0Map, wuv * _Layer0Tiling * 0.37h + 0.61h).rgb;
                half3 c0 = SAMPLE_TEXTURE2D(_Layer0Map, sampler_Layer0Map, wuv * _Layer0Tiling).rgb
                         * lerp(0.88h, 1.12h, dot(b0, half3(0.299h, 0.587h, 0.114h))) * _Layer0Color.rgb;
                half3 b1 = SAMPLE_TEXTURE2D(_Layer1Map, sampler_Layer1Map, wuv * _Layer1Tiling * 0.37h + 0.61h).rgb;
                half3 c1 = SAMPLE_TEXTURE2D(_Layer1Map, sampler_Layer1Map, wuv * _Layer1Tiling).rgb
                         * lerp(0.88h, 1.12h, dot(b1, half3(0.299h, 0.587h, 0.114h))) * _Layer1Color.rgb;
                half3 c2 = lerp(SAMPLE_TEXTURE2D(_Layer2Map, sampler_Layer2Map, wuv * _Layer2Tiling).rgb,
                                SAMPLE_TEXTURE2D(_Layer2Map, sampler_Layer2Map, wuv * _Layer2Tiling * 0.37h + 0.61h).rgb, blend2) * _Layer2Color.rgb;
                half3 c3 = lerp(SAMPLE_TEXTURE2D(_Layer3Map, sampler_Layer3Map, wuv * _Layer3Tiling).rgb,
                                SAMPLE_TEXTURE2D(_Layer3Map, sampler_Layer3Map, wuv * _Layer3Tiling * 0.37h + 0.61h).rgb, blend2) * _Layer3Color.rgb;

                half3 albedo = c0 * splat.r + c1 * splat.g + c2 * splat.b + c3 * splat.a;

                half3 n = normalize(i.normalWS);

                // ---- 风格化 PBR 法线（按 splat 权重混合，地形为水平面：T≈X, B≈Z）----
                half3 n0 = UnpackNormalScale(SAMPLE_TEXTURE2D(_Layer0Normal, sampler_Layer0Normal, wuv * _Layer0Tiling), 1.0h);
                half3 n1 = UnpackNormalScale(SAMPLE_TEXTURE2D(_Layer1Normal, sampler_Layer1Normal, wuv * _Layer1Tiling), 1.0h);
                half3 n2 = UnpackNormalScale(SAMPLE_TEXTURE2D(_Layer2Normal, sampler_Layer2Normal, wuv * _Layer2Tiling), 1.0h);
                half3 n3 = UnpackNormalScale(SAMPLE_TEXTURE2D(_Layer3Normal, sampler_Layer3Normal, wuv * _Layer3Tiling), 1.0h);
                // 能量守恒的混合：先取每层相对"平面"的扰动，再按权重相加，
                // 最后用几何法线构造 TBN（不能用世界 +Y 当 up，缓坡/陡坡姿态会全错）。
                half3 up = half3(0, 1, 0);
                half3 d = (n0 - up) * splat.r + (n1 - up) * splat.g
                        + (n2 - up) * splat.b + (n3 - up) * splat.a;
                half3 nTS = normalize(half3(d.x * _SiNormalStrength, d.z * _SiNormalStrength, 1.0h));
                half3 T = normalize(cross(half3(0, 0, 1), n) + half3(1e-4h, 0, 0));
                half3 B = cross(n, T);
                n = normalize(T * nTS.x + B * nTS.y + n * nTS.z);
                // 微法线：用噪声梯度扰动，让平面/缓坡也有"地面"质感（不是油漆板）
                half mn0 = SiNoise2(wp * 1.7h);
                half mnx = SiNoise2((wp + half2(0.35h, 0)) * 1.7h);
                half mnz = SiNoise2((wp + half2(0, 0.35h)) * 1.7h);
                n = normalize(n + half3(-(mnx - mn0) * 1.6h, 0.0h, -(mnz - mn0) * 1.6h));

                // 坡度只用【几何法线】：法线贴图/微法线只影响明暗，不能参与坡度判定，
                // 否则平地会被判成陡坡、整片盖成岩层（就是那层"刷漆色块"）。
                half steep = saturate((1.0h - i.normalWS.y) * 2.6h);
                half rockN = smoothstep(0.55h, 0.72h, steep + (macroN - 0.5h) * 0.18h);
                albedo = lerp(albedo, c2 * 1.08h, rockN * 0.18h);   // 岩层主要由 splat 承担，这里只补一点边缘

                albedo = lerp(albedo * half3(0.90h, 0.97h, 0.86h),
                              albedo * half3(1.07h, 1.02h, 0.90h), macroN);

                // 去塑料感：整体降饱和 15%（草贴图本身 S≈75%，只靠 tint 压不下来）
                half luma = dot(albedo, half3(0.299h, 0.587h, 0.114h));
                albedo = lerp(half3(luma, luma, luma), albedo, 0.85h);

                // 大尺度明暗漂移（宏噪声已在顶点色里，频率 0.0045/m ≈ 220m 一拍）
                albedo *= lerp(0.86h, 1.12h, macroN);

                // 顶点色 AO 已改为满量程归一（平地 0.5 / 最凹 0 / 最凸 1），×2 还原"平地=1、只压凹处"
                albedo *= lerp(0.75h, 1.0h, saturate(i.vcol.r * 2.0h));   // 原来 0.35 会在层界造 12–16px 假暗边
                half damp = 1.0h - smoothstep(-0.30h, 0.90h, i.positionWS.y);
                albedo *= lerp(1.0h, 0.78h, damp * 0.85h);

                // 程序化斑驳：两档尺度叠加，压掉"一整片同一个色"
                half mottle = SiNoise2(wp * 0.85h) * 0.6h + SiNoise2(wp * 2.7h) * 0.4h;
                albedo *= lerp(0.80h, 1.22h, mottle);

                // 本分支的 SiliconToonCore.hlsl 是旧版，没有 SiliconSeasonTint；
                // 季节染色等 core 恢复后再接回来（避免整片品红）。
                half3 v = normalize(_WorldSpaceCameraPos.xyz - i.positionWS);
                Light mainLight = GetMainLight(i.shadowCoord);

                half3 lit = SiliconToonPBR(
                    albedo, _Metallic, 1.0h - saturate(_Smoothness + damp * 0.28h),
                    n, v, mainLight.direction, mainLight.color,
                    mainLight.shadowAttenuation,
                    _SiBands, _SiBandSoftness, _SiSpecBands,
                    _SiShadowTint.rgb, _SiMidTint.rgb, _SiLightTint.rgb,
                    _SiLightTint.rgb, _SiAmbientMin);

                #ifdef _ADDITIONAL_LIGHTS
                    uint addCount = GetAdditionalLightsCount();
                    for (uint li = 0u; li < addCount; li++)
                    {
                        Light add = GetAdditionalLight(li, i.positionWS);
                        half ndl = saturate(dot(n, add.direction));
                        lit += albedo * add.color * add.distanceAttenuation * add.shadowAttenuation
                             * SiliconToonStep(ndl, _SiBands, _SiBandSoftness) * 0.5h;
                    }
                #endif

                half snow = saturate(_SW_SnowCover) * saturate(0.45h + i.vcol.a * 0.75h);
                half wet = saturate(_SW_Wetness2);
                lit = lerp(lit, lerp(lit, half3(0.82, 0.88, 0.94), 0.65) * SiliconToonStep(0.6, 3, 0.06), snow * 0.7);
                lit *= lerp(1.0h, 0.72h, wet);

                // ---- 水下：焦散 + 偏蓝（消费 SiUnderwater 写的全局） ----
                half uw = saturate(_SiUnderwaterActive);
                if (uw > 0.001h)
                {
                    float2 cp = i.positionWS.xz * 0.35h + _Time.y * float2(0.05h, 0.03h);
                    half n1 = SiNoise2(cp);
                    half n2 = SiNoise2(cp * 1.7h - _Time.y * 0.04h);
                    half caustic = pow(saturate(1.0h - abs(n1 - n2) * 2.0h), 6.0h) * 2.0h;
                    lit += albedo * caustic * uw;
                    lit = lerp(lit, lit * half3(0.55h, 0.78h, 0.95h), uw * 0.85h);
                }

                lit = MixFog(lit, i.fogFactor);
                return half4(lit, 1);
            }
            ENDHLSL
        }
    }
    FallBack "Universal Render Pipeline/Unlit"
}
