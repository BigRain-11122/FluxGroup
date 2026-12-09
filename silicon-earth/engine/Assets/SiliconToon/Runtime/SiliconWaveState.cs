// 硅基世界原创水体波浪状态（2026-12-08）。
// 版权：硅基世界原创实现。借鉴“材质参数存取 + 全局同步 + CPU 波高采样”的通用图形学功能思路，
// 不复制任何商业资产的代码、变量名、常量、GUID 或文件结构。命名、算法与字段均为我方自研。
using System;
using UnityEngine;

namespace SiliconEarth.Water
{
    /// <summary>
    /// 水体波浪运行状态：从材质读取我方自定义波浪字段，写全局供其他 shader 使用，
    /// 并在 CPU 端用同一组 Gerstner 参数近似采样波高/法线（浮力与贴水物体用）。
    /// </summary>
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
        public int waveCount = 4;
        public float waveSpan = 32f;
        public float waveSpeed = 1f;
        public float waveHeight = 0.18f;
        [Range(0f, 1f)] public float waveSteepness = 0.6f;
        public Vector4 waveDirections = new Vector4(1f, 0.6f, -0.7f, 0.2f);

        // 我方全局名（与商业资产不同；不引用其任何 PropertyToID）
        private static readonly int G_FlowDir = Shader.PropertyToID("_SiWaterFlowDir");
        private static readonly int G_FlowSpeed = Shader.PropertyToID("_SiWaterFlowSpeed");
        private static readonly int G_WaveSpan = Shader.PropertyToID("_SiWaveSpan");
        private static readonly int G_WaveSpeed = Shader.PropertyToID("_SiWaveSpeed");
        private static readonly int G_WaveHeight = Shader.PropertyToID("_SiWaveHeight");
        private static readonly int G_WaveSteep = Shader.PropertyToID("_SiWaveSteep");
        private static readonly int G_WaveCount = Shader.PropertyToID("_SiWaveCount");
        private static readonly int G_WaveDirs = Shader.PropertyToID("_SiWaveDirs");
        // Cached once: calling Shader.PropertyToID(string) per frame allocates + hashes; at MMO
        // object counts this is a measurable GC source. Keep these static readonly.
        private static readonly int G_RiverFlow = Shader.PropertyToID("_SiRiverFlow");
        private static readonly int G_RiverHeight = Shader.PropertyToID("_SiRiverHeight");

        public void ApplyToGlobal()
        {
            Shader.SetGlobalVector(G_FlowDir, new Vector4(flowDirection.x, flowDirection.y, 0f, 0f));
            Shader.SetGlobalFloat(G_FlowSpeed, flowSpeed);
            Shader.SetGlobalFloat(G_WaveSpan, waveSpan);
            Shader.SetGlobalFloat(G_WaveSpeed, waveSpeed);
            Shader.SetGlobalFloat(G_WaveHeight, waveHeight);
            Shader.SetGlobalFloat(G_WaveSteep, waveSteepness);
            Shader.SetGlobalFloat(G_WaveCount, waveCount);
            Shader.SetGlobalVector(G_WaveDirs, waveDirections);
            // River mode: single-direction flow contract for CPU and GPU.
            Shader.SetGlobalVector(G_RiverFlow,
                new Vector4(riverFlow.x, riverFlow.y, riverFlowSpeed, riverFlow.sqrMagnitude > 0.0001f ? 1f : 0f));
            Shader.SetGlobalFloat(G_RiverHeight, riverWaveHeight);
        }

        /// <summary>我方 CPU 波高采样：返回位移后的高度（相对基准水面），并输出近似法线。</summary>
        public float SampleHeight(Vector3 worldPosition, float time, out Vector3 normal)
        {
            // River mode: one directional traveling wave + small chop, deterministic.
            if (riverFlow.sqrMagnitude > 0.0001f)
            {
                Vector2 dir = riverFlow.normalized;
                float k = 2f * Mathf.PI / Mathf.Max(0.5f, waveSpan);
                float phase = k * Vector2.Dot(dir, new Vector2(worldPosition.x, worldPosition.z)) - riverFlowSpeed * time;
                float h = Mathf.Sin(phase) * riverWaveHeight;
                float slope = Mathf.Cos(phase) * riverWaveHeight * k;
                normal = new Vector3(-dir.x * slope, 1f, -dir.y * slope).normalized;
                return h;
            }

            // STRICT CPU/GPU PARITY with SiliconGerstnerWaves (SiliconWaterCore.hlsl):
            //  - per-wave speed ramp  waveSpeed * (1 + i*0.08)
            //  - Gerstner horizontal displacement via steepness q
            //  - analytic tangent/binormal + 0.15 up-blend (same as GPU)
            // Before: CPU used flat speed, no horizontal displacement, slope-only normal —
            // buoyant objects drifted off the visible wave surface in wind.
            int count = Mathf.Clamp(waveCount, 1, 4);
            Vector3 p = worldPosition;
            Vector3 tangent = new Vector3(1f, 0f, 0f);
            Vector3 binormal = new Vector3(0f, 0f, 1f);
            Vector2 xz0 = new Vector2(worldPosition.x, worldPosition.z);

            for (int i = 0; i < count; i++)
            {
                Vector2 d = new Vector2(ReadDir(i, true), ReadDir(i, false)).normalized;
                float wavelength = Mathf.Max(0.5f, waveSpan * Mathf.Pow(0.6f, i));
                float k = 2f * Mathf.PI / wavelength;
                float a = waveHeight * Mathf.Pow(0.62f, i);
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

        /// <summary>快速粗判：是否在最大波高可达范围内（避免每帧调用完整采样）。</summary>
        public bool CanReach(Vector3 worldPosition, float waterLevel)
        {
            float maxAmplitude = 0f;
            for (int i = 0; i < Mathf.Clamp(waveCount, 1, 4); i++)
                maxAmplitude += waveHeight * Mathf.Pow(0.62f, i);
            return worldPosition.y <= waterLevel + maxAmplitude * 1.05f;
        }

        private float ReadDir(int index, bool x)
        {
            if (index == 0) return x ? waveDirections.x : waveDirections.y;
            if (index == 1) return x ? waveDirections.z : waveDirections.w;
            if (index == 2) return x ? -waveDirections.y : waveDirections.x;
            return x ? waveDirections.w : -waveDirections.z;
        }
    }
}
