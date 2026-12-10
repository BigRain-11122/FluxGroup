// 硅基世界原创水体波浪状态（2026-12-08；2026-12-09 CPU/GPU 一致性修复）。
// 版权：硅基世界原创实现。借鉴"材质参数存取 + 全局同步 + CPU 波高采样"的通用图形学功能思路，
// 不复制任何商业资产的代码、变量名、常量、GUID 或文件结构。命名、算法与字段均为我方自研。
//
// 2026-12-09 修复（对齐 SiliconWaterSurface.shader / SiliconWaterCore.hlsl）：
//  1) 波向镜像：i=2/i=3 的展开式两侧原来关于 X 轴互为镜像（GPU (-y,-x)/(w,z) vs CPU (-y,+x)/(w,-z)），
//     半组波永远对不上，浮力贴不上可见波面。现在 CPU 与 GPU 共用同一张展开表。
//  2) 河道：GPU 4 个波槽共用同一参数并把振幅按 1/4 归一（合起来 = _SiRiverHeight），
//     相速走深水色散 ω=√(gk)·speed；CPU 原来单波线性相位 + 未归一，高度与速度双错。
//  3) 天气 boost：GPU 用 _SiWaveHeight*(1+wind*0.35+storm*0.9)，CPU 不加 → 风暴天物体沉进水里。
//     现在 CPU 读同一组全局并乘同一个 boost，CanReach 也用同一个上界。
//  4) 说明：_SiWaveCount 仍然写出但 shader 固定 4 波（编译期展开），改波数会让两侧失配 → 已在下面夹到 4。
using System;
using UnityEngine;

namespace SiliconEarth.Water
{
    [Serializable]
    public sealed class SiliconWaveState
    {
        [Header("动画")]
        public Vector2 flowDirection = new Vector2(0f, -1f);
        public float flowSpeed = 1f;

        [Header("河流模式（单向流）")]
        [Tooltip("河流流向（世界 XZ）；长度>0 启用，覆盖 Gerstner 多向波")]
        public Vector2 riverFlow = Vector2.zero;
        public float riverFlowSpeed = 1.5f;
        public float riverWaveHeight = 0.08f;

        [Header("波组")]
        [Tooltip("shader 侧固定 4 波（编译期展开），此值仅写全局 _SiWaveCount 供诊断用")]
        public int waveCount = 4;
        public float waveSpan = 32f;
        public float waveSpeed = 1f;
        public float waveHeight = 0.18f;
        [Range(0f, 1f)] public float waveSteepness = 0.6f;
        public Vector4 waveDirections = new Vector4(1f, 0.6f, -0.7f, 0.2f);

        private static readonly int G_FlowDir = Shader.PropertyToID("_SiWaterFlowDir");
        private static readonly int G_FlowSpeed = Shader.PropertyToID("_SiWaterFlowSpeed");
        private static readonly int G_WaveSpan = Shader.PropertyToID("_SiWaveSpan");
        private static readonly int G_WaveSpeed = Shader.PropertyToID("_SiWaveSpeed");
        private static readonly int G_WaveHeight = Shader.PropertyToID("_SiWaveHeight");
        private static readonly int G_WaveSteep = Shader.PropertyToID("_SiWaveSteep");
        private static readonly int G_WaveCount = Shader.PropertyToID("_SiWaveCount");
        private static readonly int G_WaveDirs = Shader.PropertyToID("_SiWaveDirs");
        private static readonly int G_RiverFlow = Shader.PropertyToID("_SiRiverFlow");
        private static readonly int G_RiverHeight = Shader.PropertyToID("_SiRiverHeight");

        // 与 shader 的 SiWeatherBoost() 完全同式
        private static readonly int G_WeatherWind = Shader.PropertyToID("_SW_WeatherWind");
        private static readonly int G_WeatherStorm = Shader.PropertyToID("_SW_WeatherStorm");

        private float _windBoost = 1f;

        public void ApplyToGlobal()
        {
            Shader.SetGlobalVector(G_FlowDir, new Vector4(flowDirection.x, flowDirection.y, 0f, 0f));
            Shader.SetGlobalFloat(G_FlowSpeed, flowSpeed);
            Shader.SetGlobalFloat(G_WaveSpan, waveSpan);
            Shader.SetGlobalFloat(G_WaveSpeed, waveSpeed);
            Shader.SetGlobalFloat(G_WaveHeight, waveHeight);
            Shader.SetGlobalFloat(G_WaveSteep, waveSteepness);
            Shader.SetGlobalFloat(G_WaveCount, Mathf.Clamp(waveCount, 1, 4));
            Shader.SetGlobalVector(G_WaveDirs, waveDirections);
            Shader.SetGlobalVector(G_RiverFlow,
                new Vector4(riverFlow.x, riverFlow.y, riverFlowSpeed, riverFlow.sqrMagnitude > 0.0001f ? 1f : 0f));
            Shader.SetGlobalFloat(G_RiverHeight, riverWaveHeight);

            float wind = Shader.GetGlobalFloat(G_WeatherWind);
            float storm = Shader.GetGlobalFloat(G_WeatherStorm);
            _windBoost = 1f + Mathf.Clamp01(wind) * 0.35f + Mathf.Clamp01(storm) * 0.9f;
        }

        /// <summary>CPU 侧当前有效波高（含天气 boost，与 GPU 的 _SiWaveHeight*boost 同式）。</summary>
        public float EffectiveWaveHeight => waveHeight * _windBoost;

        /// <summary>我方 CPU 波高采样：返回位移后的高度（相对基准水面），并输出近似法线。</summary>
        public float SampleHeight(Vector3 worldPosition, float time, out Vector3 normal)
        {
            int count = 4;   // shader 固定 4 波
            Vector3 p = worldPosition;
            Vector3 tangent = new Vector3(1f, 0f, 0f);
            Vector3 binormal = new Vector3(0f, 0f, 1f);
            Vector2 xz0 = new Vector2(worldPosition.x, worldPosition.z);

            if (riverFlow.sqrMagnitude > 0.0001f)
            {
                // 河道：GPU 侧 4 个波槽同参数、振幅各自 riverHeight/4，
                // 合成后 = 单波 amplitude=riverHeight、q 仍按 riverHeight/4 归一、ω=√(gk)·speed。
                float wavelength = Mathf.Max(0.5f, waveSpan);
                float k = 2f * Mathf.PI / wavelength;
                float aSlot = Mathf.Max(0.001f, riverWaveHeight) * 0.25f;
                float aTotal = aSlot * 4f;
                float omega = Mathf.Sqrt(9.81f * k) * riverFlowSpeed;
                float q = waveSteepness * 0.5f / Mathf.Max(1f, k * aSlot * 4f);
                Vector2 d = riverFlow.normalized;
                float phase = k * Vector2.Dot(d, xz0) - omega * time;
                float s = Mathf.Sin(phase);
                float c = Mathf.Cos(phase);

                p.x += q * aTotal * d.x * c;
                p.z += q * aTotal * d.y * c;
                p.y += aTotal * s;

                tangent += new Vector3(-q * aTotal * d.x * d.x * k * s, d.x * aTotal * k * c, -q * aTotal * d.x * d.y * k * s);
                binormal += new Vector3(-q * aTotal * d.x * d.y * k * s, d.y * aTotal * k * c, -q * aTotal * d.y * d.y * k * s);

                Vector3 nr = Vector3.Cross(binormal, tangent);
                nr = nr.sqrMagnitude > 1e-8f ? nr.normalized : Vector3.up;
                normal = Vector3.Lerp(nr, Vector3.up, 0.15f).normalized;
                return p.y - worldPosition.y;
            }

            float h = EffectiveWaveHeight;   // 含天气 boost，与 GPU 一致
            for (int i = 0; i < count; i++)
            {
                Vector2 d = new Vector2(ReadDir(i, true), ReadDir(i, false)).normalized;
                float wavelength = Mathf.Max(0.5f, waveSpan * Mathf.Pow(0.6f, i));
                float k = 2f * Mathf.PI / wavelength;
                float a = h * Mathf.Pow(0.62f, i);
                float omega = Mathf.Sqrt(9.81f * k) * (waveSpeed * (1f + i * 0.08f));
                float q = waveSteepness / Mathf.Max(1f, k * a * 4f);
                float phase = k * Vector2.Dot(d, xz0) - omega * time;
                float s = Mathf.Sin(phase);
                float c = Mathf.Cos(phase);

                p.x += q * a * d.x * c;
                p.z += q * a * d.y * c;
                p.y += a * s;

                tangent += new Vector3(-q * a * d.x * d.x * k * s, d.x * a * k * c, -q * a * d.x * d.y * k * s);
                binormal += new Vector3(-q * a * d.x * d.y * k * s, d.y * a * k * c, -q * a * d.y * d.y * k * s);
            }

            Vector3 n = Vector3.Cross(binormal, tangent);
            n = n.sqrMagnitude > 1e-8f ? n.normalized : Vector3.up;
            normal = Vector3.Lerp(n, Vector3.up, 0.15f).normalized;
            return p.y - worldPosition.y;
        }

        /// <summary>快速粗判：是否在最大波高可达范围内（与 GPU 总振幅同式，含 boost）。</summary>
        public bool CanReach(Vector3 worldPosition, float waterLevel)
        {
            if (riverFlow.sqrMagnitude > 0.0001f)
                return worldPosition.y <= waterLevel + Mathf.Max(0.001f, riverWaveHeight) * 1.05f;
            float maxAmplitude = 0f;
            float h = EffectiveWaveHeight;
            for (int i = 0; i < 4; i++) maxAmplitude += h * Mathf.Pow(0.62f, i);
            return worldPosition.y <= waterLevel + maxAmplitude * 1.05f;
        }

        // 波向展开表：必须与 SiliconWaterSurface.shader 的 SiWaveDirAt() 逐项一致
        //   0 -> (x, y)   1 -> (z, w)   2 -> (-y, -x)   3 -> (w, z)
        private float ReadDir(int index, bool x)
        {
            if (index == 0) return x ? waveDirections.x : waveDirections.y;
            if (index == 1) return x ? waveDirections.z : waveDirections.w;
            if (index == 2) return x ? -waveDirections.y : -waveDirections.x;
            return x ? waveDirections.w : waveDirections.z;
        }
    }
}
