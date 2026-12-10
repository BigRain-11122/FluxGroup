// SiliconToonCore.hlsl — 硅基世界自研卡通渲染共用库
// 版权：硅基世界原创实现，2026-12-08。参考 URP 官方框架与公开卡通渲染技术思路，不复制第三方代码。
// 依赖：URP 14.2.0-t1 Core.hlsl（调用方已在 HLSLPROGRAM 内 include）。

#ifndef SILICON_TOON_CORE_INCLUDED
#define SILICON_TOON_CORE_INCLUDED

// ---------------------------------------------------------------------------
// 天气系统全局变量契约（SiliconWeather 宿主通过 Shader.SetGlobal* 写入，_SW_ 我方前缀）。
// 未接入天气系统时这些值为 0，下面函数自动回退到材质本地参数，保证 shader 单独可用。
// ---------------------------------------------------------------------------
#ifndef SILICON_WEATHER_GLOBALS
#define SILICON_WEATHER_GLOBALS
float4   _SW_SunDir;        // xyz=方向 w=天气启用旗标(恒1，非太阳高度；太阳高度见 _SW_LightColor 强度)
half4    _SW_LightColor;    // rgb=主光颜色 a=强度
half     _SW_AmbientMin;    // 夜晚环境托底 [0.18,0.25]，白天更低
half     _SW_FogDensity;
half4   _SW_FogColor;
half4   _SiSeasonTint;   // 季节色调（宿主 SetGlobalColor 写入；未接线时为 0 → 函数回退原色）
#endif

// 天气是否启用：宿主把 _SW_SunDir.w 置 1 表示正在驱动；否则用材质/引擎自身光照。
half SiliconWeatherActive()
{
    return step(0.5h, _SW_SunDir.w);
}

// ---------------------------------------------------------------------------
// 色阶量化：把连续的 NdotL 打成硬边色块。
// 用 smoothstep 的窄过渡而非纯 step，抗锯齿下边缘不会锯齿闪烁；
// _Transition 越小越"硬"，0 退化为纯 step。
// ---------------------------------------------------------------------------
half SiliconToonStep(half value, half bands, half transition)
{
    // 修正（2026-12-08 审查席A）：旧实现把"档位归一值"当 smoothstep 阈值去比原始输入，
    // 产生非单调锯齿（0.1->1、0.25->0、0.5->0），绝大多数像素塌到暗档。正解=在输入域量化，
    // 只在本档顶部 transition 宽度内平滑跳到下一档，保证单调、可 AA、档数正确。
    half v = saturate(value);
    half bn = max(1.0h, bands - 1.0h);
    half x = v * bn;
    half base = floor(x);
    half f = x - base;
    half aa = max(1e-4h, fwidth(x) + transition);
    half s = smoothstep(1.0h - aa, 1.0h, f);
    return saturate((base + s) / bn);
}

// ---------------------------------------------------------------------------
// 抗锯齿色阶（借鉴 ChiliMilk 的 StepAntiAliasing 思路，独立实现）：
// 用 fwidth 让色阶边界在远处也不锯齿闪烁。atten=阴影衰减，阴影区自然落暗段。
// ---------------------------------------------------------------------------
half SiliconToonStepAA(half value, half transition)
{
    half w = fwidth(value) + 1e-4h;
    return saturate((value - transition) / w + 0.5h);
}

// ---------------------------------------------------------------------------
// 正交/透视双路描边外扩量（借鉴 ColinLeung 的正交补偿思路，独立实现）：
// 正交相机下距离不影响投影大小，用 unity_OrthoParams.y 得到等宽描边；
// 透视相机下按视深×FOV 补偿，远近描边屏幕宽度一致。
// ---------------------------------------------------------------------------
half SiliconToonOutlineExpand(float3 positionWS)
{
    half3 posVS = TransformWorldToView(positionWS).xyz;
    half depth = abs(posVS.z);
    if (unity_OrthoParams.w > 0.5h)   // 正交：w=1
        return abs(unity_OrthoParams.y) * 0.0005h;
    return depth * 0.0012h;            // 透视：随深度线性补偿
}

// ---------------------------------------------------------------------------
// Ramp 查值：把色阶结果映射到 3 段冷→暖色（暗部不死黑）。
// 刻意不做贴图采样：跨平台（GLES2 的 TEXTURE2D_ARGS 只展开单参数）更安全，
// 且俯视角色块用程序化三段色比 1D LUT 更可控、零贴图带宽。
// ---------------------------------------------------------------------------
half3 SiliconToonRampColor(half t, half3 shadowTint, half3 midTint, half3 lightTint)
{
    half3 lo = lerp(shadowTint, midTint, saturate(t * 2.0h));
    return lerp(lo, lightTint, saturate(t * 2.0h - 1.0h));
}

// ---------------------------------------------------------------------------
// 季节色调：宿主用 Shader.SetGlobalColor("_SiSeasonTint", c) 驱动（春/夏/秋/冬各一色）。
// 未接线时全局值为 0，此时返回原色而不是乘 0 —— 否则植被会整片变黑。
// ---------------------------------------------------------------------------
half3 SiliconSeasonTint(half3 albedo)
{
    half3 t = _SiSeasonTint.rgb;
    half active = step(1e-3h, dot(t, half3(1.0h, 1.0h, 1.0h)));
    return lerp(albedo, albedo * t, active);
}

// ---------------------------------------------------------------------------
// 轮廓检测：屏幕空间导数法（不额外画一遍背面，省一个 pass）。
// 深度二阶导 + 法线一阶导组合，俯视角建筑的转角和顶面边缘都能检出。
// ---------------------------------------------------------------------------
half SiliconToonEdge(half3 normalWS, half depthEye, half normalStrength, half depthStrength)
{
    half3 dn = fwidth(normalWS);
    half nEdge = saturate(dot(dn, dn) * normalStrength);
    half dEdge = saturate(abs(fwidth(depthEye)) * depthStrength);
    return saturate(max(nEdge, dEdge));
}

// ---------------------------------------------------------------------------
// 面投影 UV：墙/地面按世界坐标主轴投影，拼接处纹理不断缝。
// normalWS 的主轴决定用 XZ（地面）还是 XY/ZY（墙面）。
// ---------------------------------------------------------------------------
float2 SiliconToonTriplanarUV(float3 positionWS, half3 normalWS, half scale)
{
    half3 a = abs(normalWS);
    if (a.y >= a.x && a.y >= a.z)
        return positionWS.xz * scale;   // 地面
    if (a.x >= a.z)
        return positionWS.zy * scale;   // 墙面（朝 X）
    return positionWS.xy * scale;       // 墙面（朝 Z）
}

// ===========================================================================
// 卡通 PBR（Stylized PBR / PBR-based NPR）—— 硅基世界的核心光照模型
// 物理内核保留：metallic/roughness、GGX 高光分布、Schlick Fresnel、能量守恒；
// 风格化只在"表现层"：把 NdotL 与高光强度做色阶化 + 冷暖 ramp，得到干净色块而非照片写实。
// 这就是"卡通 PBR 风格化"，区别于纯 toon（无物理基础）与纯 PBR（无风格化）。
// ===========================================================================

// GGX/Trowbridge-Reitz 法线分布（URP 官方 BRDF 的等价实现，独立写出避免依赖内部函数）。
half SiliconGGX(half ndh, half roughness)
{
    half a = roughness * roughness;
    half a2 = a * a;
    half d = ndh * ndh * (a2 - 1.0h) + 1.0h;
    return a2 / max(3.14159265h * d * d, 1e-5h);
}

// Schlick Fresnel：F0 由 metallic 决定（电介质 0.04，金属取 albedo）。
half3 SiliconFresnelSchlick(half cosTheta, half3 f0)
{
    return f0 + (1.0h - f0) * pow(1.0h - cosTheta, 5.0h);
}

// 卡通 PBR 主光着色：PBR 骨架 + 色阶化漫反射 + 色阶化高光。
// albedo 基础色 / metallic 金属度 / roughness 粗糙度 / specularTint 高光色偏（风格化用）。
// bands/transition 控制漫反射色阶；specBands 控制高光色阶（可更少，高光要利落）。
half3 SiliconToonPBR(
    half3 albedo, half metallic, half roughness,
    half3 normalWS, half3 viewDirWS, half3 lightDirWS, half3 lightColor,
    half shadowAtten,
    half bands, half transition, half specBands,
    half3 shadowTint, half3 midTint, half3 lightTint,
    half3 specularTint, half ambientMin)
{
    // 天气接管：昼夜色温与光向覆盖（核心库唯一的天气耦合点）。
    half active = SiliconWeatherActive();
    lightDirWS = lerp(lightDirWS, normalize(_SW_SunDir.xyz), active);
    lightColor = lerp(lightColor, _SW_LightColor.rgb * _SW_LightColor.a, active);
    ambientMin = lerp(ambientMin, _SW_AmbientMin, active);

    half3 n = normalize(normalWS);
    half3 v = normalize(viewDirWS);
    half3 l = normalize(lightDirWS);
    half3 h = normalize(v + l);

    half ndl = dot(n, l);
    half ndh = saturate(dot(n, h));
    half vdh = saturate(dot(v, h));

    // --- 漫反射：Lambert 物理项，但用色阶+ramp 风格化（去照片感） ---
    // 阴影衰减并入色阶输入（借鉴高星实践）：阴影区自然落到 ramp 暗段，不被整体乘黑吞掉。
    half lit = ndl * 0.5h + 0.5h;                     // half-lambert 保暗面可读
    lit *= lerp(1.0h, saturate(shadowAtten * 1.6h), 0.65h);
    half stepped = SiliconToonStep(lit, bands, transition);
    half3 ramp = SiliconToonRampColor(stepped, shadowTint, midTint, lightTint);
    half3 kd = albedo * (1.0h - metallic);             // 金属无漫反射（能量守恒）
    half3 diffuse = kd * ramp * lightColor;

    // --- 高光：GGX * Fresnel，再做色阶化（卡通高光=干净亮块） ---
    half3 f0 = lerp(half3(0.04h, 0.04h, 0.04h), albedo, metallic);
    half3 fresnel = SiliconFresnelSchlick(vdh, f0);
    half D = SiliconGGX(ndh, max(0.08h, roughness));
    half specRaw = saturate(D * saturate(ndl) * specularTint.r);
    half specStepped = SiliconToonStep(specRaw, specBands, transition);
    half3 specular = fresnel * specStepped * lightColor * specularTint.rgb;

    // --- 环境托底：夜晚不死黑，冷暖由 shadowTint 决定 ---
    half3 ambient = kd * lerp(shadowTint, half3(1.0h, 1.0h, 1.0h), ambientMin);

    return diffuse + specular + ambient;
}

// ---------------------------------------------------------------------------
// 旧版纯卡通光照（保留给 Sky/Particle 等非 PBR 分支，或需要极简表现时用）。
// ---------------------------------------------------------------------------
half3 SiliconToonLighting(
    half3 albedo, half3 normalWS, half3 lightDirWS, half3 lightColor,
    half bands, half transition, half3 shadowTint, half3 midTint, half3 lightTint, half ambientMin)
{
    half active = SiliconWeatherActive();
    lightDirWS = lerp(lightDirWS, normalize(_SW_SunDir.xyz), active);
    lightColor = lerp(lightColor, _SW_LightColor.rgb * _SW_LightColor.a, active);
    ambientMin = lerp(ambientMin, _SW_AmbientMin, active);
    half ndl = dot(normalize(normalWS), normalize(lightDirWS));
    half lit = ndl * 0.5h + 0.5h;
    half stepped = SiliconToonStep(lit, bands, transition);
    half3 ramp = SiliconToonRampColor(stepped, shadowTint, midTint, lightTint);
    half3 ambient = lerp(shadowTint, half3(1.0h, 1.0h, 1.0h), ambientMin);
    return albedo * lerp(ambient, ramp, stepped) * lightColor;
}

#endif // SILICON_TOON_CORE_INCLUDED
