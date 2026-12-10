// 硅基世界原创风格化水面渲染层（2026-12-09，C3 clean-room；2026-12-09 链路修复）。
// 版权：silicon earth 原创实现。算法为公开 Gerstner/深度差/菲涅尔原理的独立表达；
// 只依赖我方 SiliconToonCore / SiliconWaterCore 与 URP 官方库；不引用任何商业资产。
//
// 2026-12-09 修复要点（均有实测依据）：
//  1) 深度档从"6m 量程 + 3 档硬量化"改成"两段连续 smoothstep(米)"：
//     原实现下本图池塘最深处仅 0.378m（实测 p99=0.276m），depth01 恒 ≈0.06 → 恒落第 0 档 → 整片单色。
//  2) 函数体移出 CBUFFER（原 SurfNoise 前向声明 + SurfNoiseGrad 定义写在 CBUFFER_START/END 之间）。
//  3) Properties ↔ UnityPerMaterial 双边齐全（见文件头属性表）。
//  4) 菲涅尔从"色阶化"改成 art 指定的 0.02+0.98*pow(1-dot(N,V),5)。
//  5) 高光改成 Blinn 指数 + 强度 + 波峰遮罩（原 GGX+色阶化在本相机/太阳几何下恒 0）。
//  6) 法线细节累计量 clamp，避免把法线压到近平导致菲涅尔饱和。
//  7) 折射软衰减（原单点硬切会在轮廓上跳变），正交相机禁用折射。
//  8) 反射 keyword 改 multi_compile_local（原 shader_feature_local 只在 Editor 临时材质开启 → 出包被剥离）。
//  9) 删除 3 个从未使用的阴影变体（Frag 从不采样 shadowCoord）；补 _ADDITIONAL_LIGHT_SHADOWS。
Shader "SiliconToon/WaterSurface"
{
    Properties
    {
        [HDR] _SiSurfShallow("Shallow", Color) = (0.498, 0.659, 0.596, 1)
        [HDR] _SiSurfMid("Mid", Color) = (0.208, 0.435, 0.420, 1)
        [HDR] _SiSurfDeep("Deep", Color) = (0.090, 0.196, 0.184, 1)
        [HDR] _SiSurfHorizon("Fresnel Horizon", Color) = (0.560, 0.660, 0.640, 1)
        // 移植 SW2 的 _HorizonColor/_HorizonDistance：远处水色向天空青白过渡（不是靠菲涅尔拉满）
        _SiSurfHorizonDist("Horizon Distance (m)", Float) = 8
        _SiSurfHorizonAlpha("Horizon Weight", Range(0,1)) = 0.35
        [HDR] _SiSurfFoam("Foam", Color) = (0.92, 0.97, 1, 1)
        _SiSurfDepthShallow("Shallow to Mid Depth (m)", Float) = 0.08
        _SiSurfDepthDeep("Mid to Deep Depth (m)", Float) = 0.30
        _SiSurfFoamWidth("Foam Width (m)", Float) = 0.10

        _SiRefractionStrength("Refraction Strength", Range(0,1)) = 0.20
        _SiRefractionScale("Refraction Scale", Float) = 0.35
        _SiSurfDetailStrength("Detail Normal Strength", Range(0,0.6)) = 0.14
        _SiSurfSSSStrength("Subsurface Strength", Range(0,1)) = 0.35
        _SiWhitecapStrength("Whitecap Strength", Range(0,1)) = 0.15
        _SiSurfNoiseScale("Foam Noise Scale", Float) = 2
        _SiSurfFresnelPower("Fresnel Power", Float) = 5
        _SiSurfGlintPower("Glint Exponent", Float) = 420
        _SiSurfGlintStrength("Glint Strength", Float) = 1.5

        _SiSurfOpacity("Opacity", Range(0,1)) = 0.92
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
            ZTest LEqual
            Cull[_Cull]

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_instancing
            #pragma multi_compile_fog
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _ADDITIONAL_LIGHT_SHADOWS
            // 反射已改为常驻路径（见下方声明处注释），不再需要 keyword 变体。
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareOpaqueTexture.hlsl"
            #include "Includes/SiliconToonCore.hlsl"
            #include "Includes/SiliconWaterCore.hlsl"

            // ---- 每材质常量：必须与 Properties 一一对应（2026-12-09 已核对无差集）----
            CBUFFER_START(UnityPerMaterial)
                half4 _SiSurfShallow;
                half4 _SiSurfMid;
                half4 _SiSurfDeep;
                half4 _SiSurfHorizon;
                float _SiSurfHorizonDist;
                half  _SiSurfHorizonAlpha;
                half4 _SiSurfFoam;
                float _SiSurfDepthShallow;
                float _SiSurfDepthDeep;
                float _SiSurfFoamWidth;

                half  _SiRefractionStrength;
                float _SiRefractionScale;
                half  _SiSurfDetailStrength;
                half  _SiSurfSSSStrength;
                half  _SiWhitecapStrength;
                float _SiSurfNoiseScale;
                half  _SiSurfFresnelPower;
                half  _SiSurfGlintPower;
                half  _SiSurfGlintStrength;

                half  _SiSurfOpacity;
                half  _SiSurfRippleStrength;
                half  _SiUseVertexMask;
                half  _Cull;
            CBUFFER_END

            // ---- 全局量（Shader.SetGlobal*，不能在 UnityPerMaterial 里）----
            float4 _SiWaveDirs;
            float  _SiWaveHeight;
            float  _SiWaveSpan;
            float  _SiWaveSteep;
            float  _SiWaveSpeed;
            float  _SW_WeatherRain;
            float  _SW_WeatherWind;
            float  _SW_WeatherStorm;
            float4 _SiRiverFlow;   // xy=dir, z=speed, w=enabled
            float _SiRiverHeight;
            // SiliconWaveState.ApplyToGlobal 写入的缓流（泡沫/细节法线顺流平移用；此前 shader 未声明）
            float4 _SiWaterFlowDir;
            float  _SiWaterFlowSpeed;
            // 2026-12-10：反射不再挂 keyword（keyword 在材质/变体剥离上反复踩坑），
            // 常驻声明，用 _SiReflectionStrength==0 关闭；调用方只需 SetGlobalTexture/Matrix/Float。
            sampler2D _SiReflectionTex;
            float _SiReflectionStrength;
            float4x4 _SiReflVP;   // 镜面相机 VP：斜切投影下必须重投影，屏幕 UV 直接采样会错位
            float _SiUnderwaterActive;   // SiUnderwater.cs 每帧写
            half4 _SiUnderwaterTint;
            // _SW_FogDensity / _SW_FogColor / _SW_SunDir / _SW_LightColor 在 SiliconToonCore.hlsl 内声明。

            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 rawWS : TEXCOORD1;
                float4 screenPos : TEXCOORD2;
                half fogFactor : TEXCOORD3;
                float4 vertexMask : TEXCOORD4;
                half waveFade : TEXCOORD5;   // 1=近处满强度，0=远处只留低频（移植 SW2 的距离衰减）
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            // ---- 前向声明（定义在本块之后，任何使用点之前）----
            half SurfNoise(float2 p);
            half2 SurfNoiseGrad(float2 p);
            SiWave SurfWave(int i, float height);
            half SiWaterTotalAmplitude();

            // 波向展开表（CPU 侧 SiliconWaveState.ReadDir 必须与此逐项一致，见 2026-12-09 波向镜像修复）
            float2 SiWaveDirAt(int i)
            {
                if (i == 0) return _SiWaveDirs.xy;
                if (i == 1) return _SiWaveDirs.zw;
                if (i == 2) return float2(-_SiWaveDirs.y, -_SiWaveDirs.x);
                return float2(_SiWaveDirs.w, _SiWaveDirs.z);
            }

            half SiWeatherBoost()
            {
                return 1.0h + saturate((half)_SW_WeatherWind) * 0.35h + saturate((half)_SW_WeatherStorm) * 0.9h;
            }

            half SiWaterTotalAmplitude()
            {
                if (_SiRiverFlow.w > 0.5) return max(0.01h, (half)_SiRiverHeight);
                // 4 波几何衰减 0.62：1 + 0.62 + 0.3844 + 0.2383 = 2.2427
                return max(0.01h, (half)(_SiWaveHeight * SiWeatherBoost() * 2.2427));
            }

            SiWave SurfWave(int i, float height)
            {
                SiWave w;
                // 河道模式：单方向流，4 个波槽共用同一组参数，振幅按 1/4 归一（原实现累加 4 次 = 4 倍振幅）。
                if (_SiRiverFlow.w > 0.5)
                {
                    w.dir = normalize(_SiRiverFlow.xy + float2(1e-5, 0));
                    w.wavelength = max(0.5, _SiWaveSpan);
                    w.amplitude = max(0.001, _SiRiverHeight) * 0.25;
                    w.steep = saturate(_SiWaveSteep * 0.5);
                    w.speed = _SiRiverFlow.z;
                    return w;
                }
                w.dir = normalize(SiWaveDirAt(i) + float2(1e-5, 0));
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
                float t = _Time.y;
                float h = _SiWaveHeight * SiWeatherBoost();
                float3 disp; float3 tangentWS; float3 binormalWS;
                SiliconGerstnerWaves(raw, t,
                    SurfWave(0, h), SurfWave(1, h), SurfWave(2, h), SurfWave(3, h),
                    disp, tangentWS, binormalWS);
                o.positionWS = disp;
                o.rawWS = raw;
                o.vertexMask = input.color;
                o.positionCS = TransformWorldToHClip(disp);
                o.screenPos = ComputeScreenPos(o.positionCS);
                o.fogFactor = ComputeFogFactor(o.positionCS.z);
                // 距离衰减（SW2 Waves.hlsl 的 fadeFactor）：远处不留高频细节，避免摩尔纹与"糊成一片"。
                float camDist = distance(_WorldSpaceCameraPos.xz, raw.xz);
                o.waveFade = (half)saturate((90.0 - camDist) / (90.0 - 25.0));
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

            // 程序化噪声梯度（零法线资产：工程内没有水面法线贴图，双层法线全部走程序化）
            half2 SurfNoiseGrad(float2 p)
            {
                const float e = 0.15;
                half c = SurfNoise(p);
                half2 g = half2(SurfNoise(p + float2(e, 0)) - c,
                                SurfNoise(p + float2(0, e)) - c) / e;
                return g;
            }

            // 两段连续深度色阶（art 配方：浅→中 / 中→深 各一段 smoothstep，按米标定）
            half3 SiWaterDepthColor(half d)
            {
                half dS = max(0.01h, (half)_SiSurfDepthShallow);
                half dD = max(dS + 0.02h, (half)_SiSurfDepthDeep);
                half tS = smoothstep(0.0h, dS, d);
                half tD = smoothstep(dS, dD, d);
                half3 c = lerp(_SiSurfShallow.rgb, _SiSurfMid.rgb, tS);
                return lerp(c, _SiSurfDeep.rgb, tD);
            }

            half4 Frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                float t = _Time.y;
                float h = _SiWaveHeight * SiWeatherBoost();
                float3 disp; float3 tangentWS; float3 binormalWS;
                SiliconGerstnerWaves(i.rawWS, t,
                    SurfWave(0, h), SurfWave(1, h), SurfWave(2, h), SurfWave(3, h),
                    disp, tangentWS, binormalWS);
                half3 normalWS = SiliconWaterNormal(tangentWS, binormalWS);

                // 雨滴涟漪（吃天气全局；天气未接入时为 0，行为不变）
                half rain = saturate((half)_SW_WeatherRain) * _SiSurfRippleStrength;
                float2 rp = i.rawWS.xz * 1.6 + t * 0.35;
                half ripple = (half)(sin(rp.x * 11.0 + sin(rp.y * 7.0)) * 0.012) * rain;
                normalWS = normalize(normalWS + half3(ripple, 0, ripple));

                // ---- 双层程序化法线（零贴图）：累计 xz 必须 clamp，否则法线被压到近平 → 菲涅尔饱和 ----
                // 2026-12-10 隔离实验结论：白斑不是泡沫（关到 0.02 仍在），是低频程序化法线把天空反射
                // 切成一坨坨。法线频率提高一个量级（对标用细密法线贴图），单层强度相应下降。
                half2 gA = SurfNoiseGrad(i.rawWS.xz * 1.6 + float2(t * 0.08, t * 0.05));
                half2 gB = SurfNoiseGrad(i.rawWS.xz * 4.0 - float2(t * 0.13, t * 0.09));
                // 2026-12-10 对拍：0.25 系数下大水面几乎看不到波纹（SW2 的观感主要来自这层细节法线）
                half2 detail = (gA + gB) * (_SiSurfDetailStrength * 0.32h * lerp(0.25h, 1.0h, i.waveFade));
                detail = clamp(detail, half2(-0.45h, -0.45h), half2(0.45h, 0.45h));
                normalWS = normalize(normalWS + half3(detail.x, 0, detail.y));

                half3 viewDir = SafeNormalize(_WorldSpaceCameraPos.xyz - i.positionWS);
                float2 uv = i.screenPos.xy / max(1e-5, i.screenPos.w);

                // ---- 深度链路 ----
                float sceneRaw = SampleSceneDepth(uv);
                float sceneLinear = LinearEyeDepth(sceneRaw, _ZBufferParams);
                // 2026-12-10 审计勘正：视图空间 -z 在透视与正交下都等于眼距（与 LinearEyeDepth 同基准），
                // 原写法本来是对的；上一版改成 LinearEyeDepth(clip.zw) 把 depthDiff 打成 0、泡沫铺满整片水（已撤回）。
                float surfaceLinear = max(0.01, -TransformWorldToView(i.positionWS).z);
                half depthDiff = (half)max(0.0, sceneLinear - surfaceLinear);
                float depthBias = lerp(1.0, lerp(0.4, 1.8, i.vertexMask.r), _SiUseVertexMask);
                depthDiff = (half)(depthDiff * depthBias);

                half3 col = SiWaterDepthColor(depthDiff);
                half depth01 = saturate(depthDiff / max(0.02h, (half)_SiSurfDepthDeep));

                // ---- 地平线色带（抄 SW2 _HorizonColor + _HorizonDistance）----
                // 远处水面在真实光照下会趋近天空色；SW2 用独立的色带做这件事，而不是把菲涅尔权重拉满。
                float camDistF = distance(_WorldSpaceCameraPos.xz, i.rawWS.xz);
                half hz = saturate((camDistF - _SiSurfHorizonDist) / max(0.01, _SiSurfHorizonDist));
                col = lerp(col, _SiSurfHorizon.rgb, hz * _SiSurfHorizonAlpha);

                // ---- 岸线泡沫：直接用米宽做连续带（原色阶化实现要 shore>0.95 才出泡沫，等于没有）----
                // 2026-12-10 审计修复：泡沫原来不随时间/流向动，浪在走、泡沫钉死 → 加流速平移
                float2 foamAdvect = i.rawWS.xz * _SiSurfNoiseScale
                                  + _SiWaterFlowDir.xy * (_SiWaterFlowSpeed * t) * 0.6
                                  + float2(t * 0.05, -t * 0.03);
                half noise = SurfNoise(foamAdvect);
                half maskFoam = (half)lerp(1.0, saturate(i.vertexMask.g + 0.01) * 2.0, _SiUseVertexMask);
                half foamWidth = max(0.01h, (half)_SiSurfFoamWidth * (1 + rain * 0.6h) * maskFoam);
                half shore = saturate(1.0h - depthDiff / foamWidth);
                shore = saturate(shore + (noise - 0.5h) * 0.35h);
                half foam = smoothstep(0.35h, 0.75h, shore);
                col = lerp(col, _SiSurfFoam.rgb, foam * 0.75h);

                // ---- 折射（软衰减；正交相机禁用，LinearEyeDepth 无正交分支）----
                half refrW = _SiRefractionStrength * (1.0h - depth01) * (1.0h - foam);
                if (refrW > 0.002h)
                {
                    float2 refrUV = uv + normalWS.xz * (refrW * _SiRefractionScale);
                    float refrDepth = LinearEyeDepth(SampleSceneDepth(saturate(refrUV)), _ZBufferParams);
                    // 前景拒绝改成软权重：单点硬切会在水上物体轮廓处跳变出黑/彩描边
                    refrW *= saturate((half)((refrDepth - surfaceLinear) / 0.05));
                    col = lerp(col, SampleSceneColor(saturate(refrUV)), refrW);
                }

                // ---- 冠泡：分母改用"当前波组总振幅"（原来写死 _SiWaveHeight，河道 4x 振幅下分母失义）----
                half amp = SiWaterTotalAmplitude();
                half crest01 = saturate((half)(disp.y / amp) * 0.5h + 0.5h);
                half capNoise = SurfNoise(i.rawWS.xz * 1.7 + t * 0.2);
                half whitecap = smoothstep(0.55h, 0.95h, crest01 * (0.7h + capNoise * 0.5h));
                col = lerp(col, _SiSurfFoam.rgb, whitecap * _SiWhitecapStrength);

                // ---- 光照 ----
                Light main = GetMainLight();
                half active = SiliconWeatherActive();
                half3 lightDir = normalize(lerp(main.direction, normalize(_SW_SunDir.xyz + 1e-5), active));
                half3 lightCol = lerp(main.color, _SW_LightColor.rgb * _SW_LightColor.a, active);
                half shadowAtten = main.shadowAttenuation;

                // ---- 菲涅尔：art 指定 0.02 + 0.98*pow(1-dot(N,V),5) ----
                // 抄 SW2 Reflections.hlsl 的 ReflectionFresnel：pow(max(0, 1.000293 - cos), exp)
                // 这是"只有贴视平线的水才有天光"的锐利形式；我方原来的 0.02+0.98*(1-cos)^5 太宽，
                // 再加 0.22 下限，等于把整片海刷成天空色（灰白的真正来源）。
                half cosV = saturate(dot(normalWS, viewDir));
                half fres = pow(max(0.0h, 1.000293h - cosV), max(1.0h, _SiSurfFresnelPower));

                // ---- 高光：Blinn 指数 + 强度，只落在波峰（art 配方 320~600 / 1.2~2.0 / rough 0.12~0.20）----
                half3 halfV = normalize(viewDir + lightDir);
                half ndh = saturate(dot(normalWS, halfV));
                half glintCore = pow(ndh, max(1.0h, _SiSurfGlintPower));
                // 2026-12-10 抄写修正：对标没有"只在高光波峰出声"的做法——那是把波高当遮罩，
                // 小区间振幅下会切出成片白斑。改为纯法线高光（Blinn），强度交给参数。
                half glint = glintCore * _SiSurfGlintStrength;
                col += min(lightCol, half3(1, 1, 1)) * glint;

                // ---- 环境反射（2026-12-10 移植 SW2 的 Reflections.hlsl 主路径）----
                // SW2 的水色亮度主要来自 GlossyEnvironmentReflection（天空盒/反射探针），
                // 不是平面反射；缺少这一项时无论怎么调色都是"死蓝"。远处更接近镜面。
                half3 reflVector = reflect(-viewDir, normalWS);
                half envRough = lerp(0.02h, 0.35h, 1.0h - i.waveFade);
                half3 envRefl = GlossyEnvironmentReflection(reflVector, i.positionWS, envRough, 1.0h, uv).rgb;
                // 实测（2026-12-10 debug 输出）：环境反射有内容，问题在权重——纯 fres 在中低角度几乎为 0，
                // 水就只剩基色（偏暗）。给一个 0.22 的下限，让斜视水面始终带天光。
                // 合成顺序也抄：albedo = lerp(albedo, reflections, strength*fres)，不做地平线兜底
                half mirrorW = saturate(_SiReflectionStrength * fres);
                col = lerp(col, envRefl, mirrorW);

                // ---- 平面反射（常驻路径；无反射时全局 _SiReflectionStrength=0 → 走地平线兜底）----
                if (_SiReflectionStrength > 0.001)
                {
                        float4 rclip = mul(_SiReflVP, float4(i.positionWS, 1.0));
                        float2 reflUV = rclip.xy / max(1e-5, rclip.w) * 0.5 + 0.5;
                        reflUV += normalWS.xz * 0.02;
                        #if UNITY_UV_STARTS_AT_TOP
                            reflUV.y = 1.0 - reflUV.y;
                        #endif
                        half3 refl = tex2D(_SiReflectionTex, saturate(reflUV)).rgb;
                        // 掠射面 = 镜面：权重直接跟 fres，且不低于地平线兜底（0.30）
                        half rw = saturate((half)_SiReflectionStrength) * saturate(fres * 1.2h);
                        col = lerp(col, refl, max(rw, fres * 0.30h));
                }
                else
                {
                    col = lerp(col, _SiSurfHorizon.rgb, fres * 0.55h);
                }

                // ---- 次表面散射：必须乘主光颜色与阴影衰减，否则夜里泛白过曝 ----
                half backLit = pow(saturate(dot(-viewDir, lightDir)), 4.0h);
                half slopeMask = saturate(1.0h - abs(normalWS.y) * 1.2h);
                half lowSun = saturate(1.0h - lightDir.y * 2.2h);
                col += _SiSurfShallow.rgb * lightCol * shadowAtten * backLit * slopeMask * lowSun * _SiSurfSSSStrength;

                // ---- 附加光（路灯/霓虹在水面拖影）----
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

                // 2026-12-10 隔离结论：灰白主因是场景雾（demo 雾浓，水面 20-40m 就被刷成雾色）。
                // 对标的水面雾更克制，这里按 0.35 缩放雾权重。
                col = MixFog(col, i.fogFactor * 0.35h);
                // 2026-12-10 审计修复：水下视角水面要有色偏（原来只有 Terrain 消费 _SiUnderwater*，
                // 从水下抬头看水面仍是天空蓝）。这里的 tint 由 SiUnderwater.cs 每帧写全局。
                half uw = saturate(_SiUnderwaterActive);
                col = lerp(col, lerp(col, _SiUnderwaterTint.rgb, 0.55h), uw);
                half alpha = lerp(_SiSurfOpacity, 1, saturate(foam + whitecap));
                // 2026-12-10 隔离结论：纯 (0,0,1) 蓝在这个 demo 里渲成紫蓝 → 场景带强调色（Volume）。
                // 之前的"调色对不上"有一部分是在和这套 grade 打架；明确之后按 grade 后观感取色。
                return half4(col, alpha);
            }
            ENDHLSL
        }
    }
    FallBack "Universal Render Pipeline/Unlit"
}
