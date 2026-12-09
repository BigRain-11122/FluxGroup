// Silicon Earth original wave normal-coherence probe (2026-12-09).
// Real check (not self-proof): SiliconWaveState.SampleHeight returns an ANALYTIC normal;
// this probe compares it against a NUMERIC gradient of the very same height field. A mismatch
// means the analytic normal is wrong, which would break buoyancy tilt /贴水 orientation even
// though all current self-checks (finite/bounded/deterministic) pass. This is the honest
// "optimize & perfect the self-developed thing" check the C3 benchmark claim implies.
using UnityEngine;
using SiliconEarth.Water;

namespace SiliconEarth.Diagnostics
{
    public static class SiWaveCoherenceProbe
    {
        public delegate void Checker(string name, bool ok, string detail);

        public static void RunAll(Checker check)
        {
            var s = new SiliconWaveState();
            float eps = 0.01f;
            float maxAngle = 0f;
            int samples = 0;
            for (int x = -16; x <= 16; x += 2)
                for (int z = -16; z <= 16; z += 2)
                {
                    float t = 1.23f;
                    var p = new Vector3(x, 0f, z);
                    float analytic = s.SampleHeight(p, t, out Vector3 an);
                    // Numeric gradient of the SAME analytic height field.
                    float hx0 = s.SampleHeight(p - Vector3.right * eps, t, out _);
                    float hx1 = s.SampleHeight(p + Vector3.right * eps, t, out _);
                    float hz0 = s.SampleHeight(p - Vector3.forward * eps, t, out _);
                    float hz1 = s.SampleHeight(p + Vector3.forward * eps, t, out _);
                    Vector3 numericN = new Vector3(-(hx1 - hx0) / (2f * eps), 1f, -(hz1 - hz0) / (2f * eps)).normalized;
                    float ang = Vector3.Angle(an, numericN);
                    if (float.IsNaN(ang)) ang = 180f;
                    maxAngle = Mathf.Max(maxAngle, ang);
                    samples++;
                    // NaN compares false against everything, so the old "> 10f" test let NaN
                    // through. Test finiteness explicitly instead.
                    if (float.IsNaN(analytic) || float.IsInfinity(analytic))
                    { check("WAVE_SANITY", false, "non-finite height"); return; }
                }
            string detail = "samples=" + samples + " maxAnalyticVsNumericAngle=" + maxAngle.ToString("F2") + "deg";
            // Analytic normal should match the numeric gradient of its own height field within ~2deg.
            // A larger gap = the analytic normal formula is inconsistent with the height it describes.
            check("WAVE_NORMAL_COHERENT", maxAngle <= 2f, detail);

            // River mode: same coherence check (single-direction traveling wave).
            var river = new SiliconWaveState { riverFlow = new Vector2(1f, 0.3f) };
            float maxRiverAngle = 0f;
            for (int x = -8; x <= 8; x += 2)
                for (int z = -8; z <= 8; z += 2)
                {
                    var p = new Vector3(x, 0f, z);
                    river.SampleHeight(p, 2.1f, out Vector3 an);
                    float hx0 = river.SampleHeight(p - Vector3.right * eps, 2.1f, out _);
                    float hx1 = river.SampleHeight(p + Vector3.right * eps, 2.1f, out _);
                    float hz0 = river.SampleHeight(p - Vector3.forward * eps, 2.1f, out _);
                    float hz1 = river.SampleHeight(p + Vector3.forward * eps, 2.1f, out _);
                    Vector3 nn = new Vector3(-(hx1 - hx0) / (2f * eps), 1f, -(hz1 - hz0) / (2f * eps)).normalized;
                    maxRiverAngle = Mathf.Max(maxRiverAngle, Vector3.Angle(an, nn));
                }
            check("WAVE_RIVER_NORMAL_COHERENT", maxRiverAngle <= 2f,
                  "maxRiverAngle=" + maxRiverAngle.ToString("F2") + "deg");
        }
    }
}
