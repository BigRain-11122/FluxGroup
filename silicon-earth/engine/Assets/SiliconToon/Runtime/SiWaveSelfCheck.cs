// 硅基世界原创实现，2026-12-09。波浪状态层自检（无 NUnit 依赖，移出 Tests 目录）。
// Silicon Earth original wave-state self-check.
using UnityEngine;
using SiliconEarth.Water;

namespace SiliconEarth.Water.Diagnostics
{
    public static class SiWaveSelfCheck
    {
        public delegate void Checker(string name, bool ok);

        public static void RunAll(Checker check)
        {
            var s = new SiliconWaveState();
            bool finite = true;
            for (int x = -20; x <= 20; x += 5)
                for (int z = -20; z <= 20; z += 5)
                {
                    float h = s.SampleHeight(new Vector3(x, 0, z), 1.23f, out Vector3 n);
                    if (float.IsNaN(h) || float.IsInfinity(h) || Mathf.Abs(n.magnitude - 1f) > 0.001f) finite = false;
                }
            check("WAVE_FINITE", finite);

            float max = 0f;
            for (int i = 0; i < 200; i++)
                max = Mathf.Max(max, Mathf.Abs(s.SampleHeight(new Vector3(i * 0.37f, 0, i * 0.21f), i * 0.016f, out _)));
            // Independent DESIGN bound: the old bound was recomputed from the implementation
            // constants, so changing the implementation also changed the bound (tautology).
            // Defaults: waveHeight 0.18 / 4 waves / geometric 0.62 -> envelope ~0.404 m.
            const float kDesignEnvelope = 0.45f;
            check("WAVE_AMPLITUDE_BOUNDED", max <= kDesignEnvelope);

            check("WAVE_CANREACH_IN", s.CanReach(new Vector3(0, 0.35f, 0), 0f));
            check("WAVE_CANREACH_OUT", !s.CanReach(new Vector3(0, 0.60f, 0), 0f));

            var river = new SiliconWaveState { riverFlow = new Vector2(1f, 0f) };
            float a = river.SampleHeight(new Vector3(3f, 0, 4f), 2.5f, out Vector3 na);
            float b = river.SampleHeight(new Vector3(3f, 0, 4f), 2.5f, out Vector3 nb);
            check("RIVER_DETERMINISTIC", Mathf.Abs(a - b) < 1e-6f && na == nb);
        }
    }
}
