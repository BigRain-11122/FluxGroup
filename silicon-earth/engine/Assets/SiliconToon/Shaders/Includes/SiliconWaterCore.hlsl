// SiliconWaterCore.hlsl — 硅基世界自研风格化水体共用库
// 版权：硅基世界原创实现，2026-12-08。算法为公开 Gerstner 波/菲涅尔/深度差泡沫的独立实现，
// 仅参考公开数学原理，不复制任何商业水体资产的代码、变量名、常量或贴图（详见 NOTICE.md）。
// 依赖：调用方在 HLSLPROGRAM 内先 include SiliconToonCore.hlsl（拿到 _SW_* 与 SiliconToonStep/RampColor）。

#ifndef SILICON_WATER_CORE_INCLUDED
#define SILICON_WATER_CORE_INCLUDED

// ---------------------------------------------------------------------------
// Gerstner 波：竖直+水平位移的合成波，波峰尖锐、波谷平缓，比正弦波更像真实水面。
// 单波参数打包：dir.xy=传播方向（归一化）, dir.z=陡峭度Q, dir.w=波长L；
//                amp=振幅A, speed=相速。
// 参考公开 Gerstner 数学式独立写出，参数语义与命名均为我方自研。
// ---------------------------------------------------------------------------
struct SiWave
{
    float2 dir;      // 归一化传播方向
    float  steep;    // 陡峭度 [0,1]，控制波峰尖锐
    float  wavelength;
    float  amplitude;
    float  speed;
};

// 累加一组 Gerstner 波对某世界坐标的位移，并解析累加切线/副切线用于法线。
// 返回位移后世界坐标；tangent/binormal 供法线叉乘。波数 k=2π/L，角频率 ω=sqrt(g*k)（深水色散）。
void SiliconGerstnerWaves(float3 positionWS, float time,
                          SiWave w0, SiWave w1, SiWave w2, SiWave w3,
                          out float3 displacedWS, out float3 tangentWS, out float3 binormalWS)
{
    float3 p = positionWS;
    float3 tangent = float3(1, 0, 0);
    float3 binormal = float3(0, 0, 1);

    // 用数组逐个累加（固定 4 波，避免动态循环，移动端可编译期裁剪）。
    SiWave waves[4] = { w0, w1, w2, w3 };
    for (int i = 0; i < 4; i++)
    {
        SiWave w = waves[i];
        float2 d = normalize(w.dir + float2(1e-5, 0.0));
        float k = 6.2831853 / max(0.05, w.wavelength);
        float omega = sqrt(9.81 * k) * w.speed;       // 深水色散，speed 为美术调速
        float a = w.amplitude;
        float q = w.steep / max(1.0, k * a * 4.0);    // 防自交：Q 随 k*A 归一
        float phase = k * dot(d, positionWS.xz) - omega * time;
        float s = sin(phase);
        float c = cos(phase);

        p.x += q * a * d.x * c;
        p.z += q * a * d.y * c;
        p.y += a * s;

        // 解析导数（Gerstner 标准式）
        tangent += float3(-q * a * d.x * d.x * k * s, d.x * a * k * c, -q * a * d.x * d.y * k * s);
        binormal += float3(-q * a * d.x * d.y * k * s, d.y * a * k * c, -q * a * d.y * d.y * k * s);
    }
    displacedWS = p;
    tangentWS = tangent;
    binormalWS = binormal;
}

// 由切线/副切线叉乘得世界法线（加一点向上偏置，保证波谷法线不翻面）。
half3 SiliconWaterNormal(float3 tangentWS, float3 binormalWS)
{
    half3 n = normalize(cross(binormalWS, tangentWS));
    return normalize(lerp(n, half3(0, 1, 0), 0.15h));
}

// ---------------------------------------------------------------------------
// 卡通深浅 ramp：用视线深度（浅→深）与三色调色板得到色阶化水色。
// depth01: 0=岸边浅水, 1=深水。复用 SiliconToonRampColor 保证与地表/天空一家色调。
// ---------------------------------------------------------------------------
half3 SiliconWaterDepthRamp(half depth01, half bands,
                            half3 shallow, half3 mid, half3 deep)
{
    half stepped = SiliconToonStep(saturate(depth01), bands, 0.04h);
    return SiliconToonRampColor(stepped, shallow, mid, deep);
}

// ---------------------------------------------------------------------------
// 泡沫带：基于场景深度差（水底距水面越近越浅）+ 噪声扰动 + 色阶阈值，得到硬边泡沫线。
// sceneDepthDiff: 水面深度 - 水底深度（世界单位，>0）；越小越靠岸。
// ---------------------------------------------------------------------------
half SiliconWaterFoam(half sceneDepthDiff, half noise, half foamWidth, half bands)
{
    half shore = saturate(1.0h - sceneDepthDiff / max(0.05h, foamWidth));
    shore = saturate(shore + (noise - 0.5h) * 0.35h);       // 噪声打散泡沫边
    return SiliconToonStep(shore, bands, 0.05h);            // 色阶化=硬边泡沫，不是柔和过渡
}

// ---------------------------------------------------------------------------
// 卡通菲涅尔边缘光：视线越掠射越亮，但做色阶化（干净亮块，非连续渐变）。
// ---------------------------------------------------------------------------
half SiliconWaterFresnel(half3 normalWS, half3 viewDirWS, half power, half bands)
{
    half f = pow(1.0h - saturate(dot(normalize(normalWS), normalize(viewDirWS))), max(0.1h, power));
    return SiliconToonStep(f, bands, 0.03h);
}

// ---------------------------------------------------------------------------
// 太阳高光色块：GGX 分布 + 色阶化，得到原神式"干净高光块"而非碎点。
// ---------------------------------------------------------------------------
half SiliconWaterSunGlint(half3 normalWS, half3 viewDirWS, half3 lightDirWS,
                          half smoothness, half bands)
{
    half3 h = normalize(normalize(viewDirWS) + normalize(lightDirWS));
    half ndh = saturate(dot(normalize(normalWS), h));
    half rough = saturate(1.0h - smoothness);
    half d = SiliconGGX(ndh, max(0.08h, rough));
    return SiliconToonStep(saturate(d * 0.25h), bands, 0.03h);
}

// ---------------------------------------------------------------------------
// 昼夜联动：_SW_SunDir.w 是"天气启用旗标"（恒 1），不是太阳高度；
// 昼夜强弱由 _SW_LightColor 的强度（夜 0.14 / 昼 1.2）判定，避免误用旗标。
// ---------------------------------------------------------------------------
half SiliconWaterNightFactor()
{
    half active = SiliconWeatherActive();
    half intensity = dot(_SW_LightColor.rgb, half3(0.299h, 0.587h, 0.114h)) * _SW_LightColor.a;
    // 夜间强度低 → night 高；用 smoothstep 让晨昏平滑过渡。
    return active * (1.0h - smoothstep(0.15h, 0.75h, intensity));
}

half3 SiliconWaterDayNightTint(half3 baseColor)
{
    half night = SiliconWaterNightFactor();
    half3 nightCol = lerp(baseColor * 0.42h, half3(0.10h, 0.18h, 0.30h), 0.45h); // 夜水暗冷蓝
    return lerp(baseColor, nightCol, night);
}

#endif // SILICON_WATER_CORE_INCLUDED
