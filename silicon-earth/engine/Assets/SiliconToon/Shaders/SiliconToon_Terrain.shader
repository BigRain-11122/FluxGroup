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
        // 24 套 PBR 自带的另外三个通道（2026-12-09 接上；此前只用了 BaseColor+Normal）
        _Layer0Roughness("L0 Roughness", 2D) = "white" {}
        _Layer1Roughness("L1 Roughness", 2D) = "white" {}
        _Layer2Roughness("L2 Roughness", 2D) = "white" {}
        _Layer3Roughness("L3 Roughness", 2D) = "white" {}
        _Layer0AO("L0 AO", 2D) = "white" {}
        _Layer1AO("L1 AO", 2D) = "white" {}
        _Layer2AO("L2 AO", 2D) = "white" {}
        _Layer3AO("L3 AO", 2D) = "white" {}
        _Layer0Height("L0 Height", 2D) = "gray" {}
        _Layer1Height("L1 Height", 2D) = "gray" {}
        _Layer2Height("L2 Height", 2D) = "gray" {}
        _Layer3Height("L3 Height", 2D) = "gray" {}
        _SiHeightBlend("Height Blend", Range(0, 1)) = 0.55
        _SiAOStrength("Layer AO Strength", Range(0, 1)) = 0.45
        // 陡坡侧投影权重：竖壁上 XZ 投影会把纹理拉成长条，按法线主轴改采 ZY/XY（零额外采样）
        _SiSteepUV("Steep UV Weight", Range(0, 1)) = 0.75
        // 打包遮罩：R=AO G=Roughness B=Height（一次采样拿三个通道 → 低配关键优化）
        _Layer0Mask("L0 Mask(AO/R/H)", 2D) = "white" {}
        _Layer1Mask("L1 Mask(AO/R/H)", 2D) = "white" {}
        _Layer2Mask("L2 Mask(AO/R/H)", 2D) = "white" {}
        _Layer3Mask("L3 Mask(AO/R/H)", 2D) = "white" {}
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
            // 质量档：不编译任何 keyword = HIGH（全通道）；MED 关双尺度；LOW 再关 height blend + 复用前两层法线
            #pragma multi_compile _ _SI_Q_MED _SI_Q_LOW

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
                half _SiHeightBlend; half _SiAOStrength; half _SiSteepUV;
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
            TEXTURE2D(_Layer0Roughness); SAMPLER(sampler_Layer0Roughness);
            TEXTURE2D(_Layer1Roughness); SAMPLER(sampler_Layer1Roughness);
            TEXTURE2D(_Layer2Roughness); SAMPLER(sampler_Layer2Roughness);
            TEXTURE2D(_Layer3Roughness); SAMPLER(sampler_Layer3Roughness);
            TEXTURE2D(_Layer0AO); SAMPLER(sampler_Layer0AO);
            TEXTURE2D(_Layer1AO); SAMPLER(sampler_Layer1AO);
            TEXTURE2D(_Layer2AO); SAMPLER(sampler_Layer2AO);
            TEXTURE2D(_Layer3AO); SAMPLER(sampler_Layer3AO);
            TEXTURE2D(_Layer0Height); SAMPLER(sampler_Layer0Height);
            TEXTURE2D(_Layer1Height); SAMPLER(sampler_Layer1Height);
            TEXTURE2D(_Layer2Height); SAMPLER(sampler_Layer2Height);
            TEXTURE2D(_Layer3Height); SAMPLER(sampler_Layer3Height);
            TEXTURE2D(_Layer0Mask); SAMPLER(sampler_Layer0Mask);
            TEXTURE2D(_Layer1Mask); SAMPLER(sampler_Layer1Mask);
            TEXTURE2D(_Layer2Mask); SAMPLER(sampler_Layer2Mask);
            TEXTURE2D(_Layer3Mask); SAMPLER(sampler_Layer3Mask);

            // 采样预算（每像素纹理取样数）：HIGH 17 / MED 13 / LOW 11。
            // 未分档前是 25 —— 低配/WebGL 直接掉帧的主因，而不是"素材不够好"。
            #if defined(_SI_Q_LOW)
                #define SI_DOUBLE_ALBEDO 0
                #define SI_NORMAL_LAYERS 2
                #define SI_HEIGHT_BLEND_ON 0
            #elif defined(_SI_Q_MED)
                #define SI_DOUBLE_ALBEDO 0
                #define SI_NORMAL_LAYERS 4
                #define SI_HEIGHT_BLEND_ON 1
            #else
                #define SI_DOUBLE_ALBEDO 1
                #define SI_NORMAL_LAYERS 4
                #define SI_HEIGHT_BLEND_ON 1
            #endif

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

                // ---- 陡坡侧投影（主轴选择，1 次采样）：竖壁不再被 XZ 平面拉成长条 ----
                // 全三平面混合要 3 次采样/贴图，低配吃不消；选主轴只改 UV，采样数不变。
                half3 an3 = abs(normalize(i.normalWS));
                half2 uvSide = (an3.x > an3.z) ? i.positionWS.zy : i.positionWS.xy;
                half steepW = saturate((1.0h - i.normalWS.y) * 2.0h) * _SiSteepUV;
                wuv = lerp(wuv, uvSide / max(1.0h, _SiTileMeters), steepW);

                // ---- 打包遮罩：R=AO G=Roughness B=Height（4 次采样代替 12 次）----
                half4 m0 = SAMPLE_TEXTURE2D(_Layer0Mask, sampler_Layer0Mask, wuv * _Layer0Tiling);
                half4 m1 = SAMPLE_TEXTURE2D(_Layer1Mask, sampler_Layer1Mask, wuv * _Layer1Tiling);
                half4 m2 = SAMPLE_TEXTURE2D(_Layer2Mask, sampler_Layer2Mask, wuv * _Layer2Tiling);
                half4 m3 = SAMPLE_TEXTURE2D(_Layer3Mask, sampler_Layer3Mask, wuv * _Layer3Tiling);

                half rough = dot(half4(m0.g, m1.g, m2.g, m3.g), splat);
                half layerAO = dot(half4(m0.r, m1.r, m2.r, m3.r), splat);

            #if SI_HEIGHT_BLEND_ON
                // 高度混合：层边界按 Height 咬合，去掉"贴纸边"（低配可关）
                half4 hw = half4(m0.b, m1.b, m2.b, m3.b);
                splat = splat * lerp(1.0h, saturate(hw * 1.5h), _SiHeightBlend);
                splat /= max(1e-4h, splat.r + splat.g + splat.b + splat.a);
                rough = dot(half4(m0.g, m1.g, m2.g, m3.g), splat);
                layerAO = dot(half4(m0.r, m1.r, m2.r, m3.r), splat);
            #endif
                // 美术层次：双尺度抗平铺 / 坡面岩层 / 宏观色斑 / 烘AO / 低洼湿润
                half2 wp = i.positionWS.xz;
                half macroN = i.vcol.a;
                half blend2 = 0.34h + macroN * 0.36h;
                // 双尺度：第二尺度只调制亮度（不做结构叠加），避免重影与"云状污渍"
            #if SI_DOUBLE_ALBEDO
                // HIGH：双尺度抗平铺（4 层 × 2 次 = 8 次采样），远处不出现明显重复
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
            #else
                // MED/LOW：单次采样 + 顶点色宏噪声调制亮度（省 4 次采样，远看几乎无差）
                half3 c0 = SAMPLE_TEXTURE2D(_Layer0Map, sampler_Layer0Map, wuv * _Layer0Tiling).rgb
                         * lerp(0.90h, 1.10h, macroN) * _Layer0Color.rgb;
                half3 c1 = SAMPLE_TEXTURE2D(_Layer1Map, sampler_Layer1Map, wuv * _Layer1Tiling).rgb
                         * lerp(0.90h, 1.10h, macroN) * _Layer1Color.rgb;
                half3 c2 = SAMPLE_TEXTURE2D(_Layer2Map, sampler_Layer2Map, wuv * _Layer2Tiling).rgb * _Layer2Color.rgb;
                half3 c3 = SAMPLE_TEXTURE2D(_Layer3Map, sampler_Layer3Map, wuv * _Layer3Tiling).rgb * _Layer3Color.rgb;
            #endif

                half3 albedo = c0 * splat.r + c1 * splat.g + c2 * splat.b + c3 * splat.a;
                // 贴图自带 AO：只压环境/间接的暗部，不改变明暗方向（避免"脏"）
                albedo *= lerp(1.0h, saturate(layerAO), _SiAOStrength);

                half3 n = normalize(i.normalWS);

                // ---- 风格化 PBR 法线（按 splat 权重混合，地形为水平面：T≈X, B≈Z）----
                half3 n0 = UnpackNormalScale(SAMPLE_TEXTURE2D(_Layer0Normal, sampler_Layer0Normal, wuv * _Layer0Tiling), 1.0h);
                half3 n1 = UnpackNormalScale(SAMPLE_TEXTURE2D(_Layer1Normal, sampler_Layer1Normal, wuv * _Layer1Tiling), 1.0h);
            #if SI_NORMAL_LAYERS >= 4
                half3 n2 = UnpackNormalScale(SAMPLE_TEXTURE2D(_Layer2Normal, sampler_Layer2Normal, wuv * _Layer2Tiling), 1.0h);
                half3 n3 = UnpackNormalScale(SAMPLE_TEXTURE2D(_Layer3Normal, sampler_Layer3Normal, wuv * _Layer3Tiling), 1.0h);
            #else
                // LOW：复用前两层法线（省 2 次采样；法线是高频细节，低档本就该让给帧率）
                half3 n2 = n0;
                half3 n3 = n1;
            #endif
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
                    // 感知粗糙度 = 贴图粗糙度 × 0.8 + 全局兜底；潮湿再压低粗糙度
                    albedo, _Metallic, saturate(lerp(1.0h - _Smoothness, rough, 0.8h) - damp * 0.15h),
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

        // 深度/阴影 pass：地表此前只有 ForwardLit，导致**完全不投影**（山丘不遮街）
        // 且不进深度缓冲（软粒子/SSAO/雨湿/水面深度泡沫拿不到地面）。
        // CBUFFER 与 ForwardLit 逐字一致（SRP Batcher 硬要求）；地表无顶点位移，直接采样位置。
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }
            ZWrite On ZTest LEqual ColorMask 0

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex ShadowVert
            #pragma fragment ShadowFrag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"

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
                half _SiHeightBlend; half _SiAOStrength; half _SiSteepUV;
            CBUFFER_END

            float3 _LightDirection; float3 _LightPosition;

            struct ShadowA { float4 positionOS : POSITION; float3 normalOS : NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct ShadowV { float4 positionCS : SV_POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };

            ShadowV ShadowVert(ShadowA input)
            {
                ShadowV o = (ShadowV)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                float3 positionWS = TransformObjectToWorld(input.positionOS.xyz);
                float3 normalWS = TransformObjectToWorldNormal(input.normalOS);
                float4 c = TransformWorldToHClip(ApplyShadowBias(positionWS, normalWS, _LightDirection));
                #if UNITY_REVERSED_Z
                    c.z = min(c.z, UNITY_NEAR_CLIP_VALUE);
                #else
                    c.z = max(c.z, UNITY_NEAR_CLIP_VALUE);
                #endif
                o.positionCS = c;
                return o;
            }
            half4 ShadowFrag(ShadowV i) : SV_Target { return 0; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ZWrite On ColorMask 0

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex DepthVert
            #pragma fragment DepthFrag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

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
                half _SiHeightBlend; half _SiAOStrength; half _SiSteepUV;
            CBUFFER_END

            struct DepthA { float4 positionOS : POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct DepthV { float4 positionCS : SV_POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };

            DepthV DepthVert(DepthA input)
            {
                DepthV o = (DepthV)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, o);
                o.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                return o;
            }
            half4 DepthFrag(DepthV i) : SV_Target { return 0; }
            ENDHLSL
        }
    }
    FallBack "Universal Render Pipeline/Unlit"
}
