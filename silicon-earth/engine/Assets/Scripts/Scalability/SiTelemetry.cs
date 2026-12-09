// Silicon Earth original telemetry seam (2026-12-09).
// MMO requirement: crash reporting, session perf sampling and funnel events must exist before
// scale, not after. This is an interface + no-op default so call sites can be added today.
using System;
using System.Collections.Generic;

namespace SiliconEarth.Scalability
{
    public interface ISiTelemetry
    {
        void Event(string name, IReadOnlyDictionary<string, object> props = null);
        void Metric(string name, double value);
        void Crash(Exception ex, string context);
    }

    /// <summary>Default sink: writes to the Unity log. Replace with a real backend later.</summary>
    public sealed class SiLogTelemetry : ISiTelemetry
    {
        public void Event(string name, IReadOnlyDictionary<string, object> props = null)
        { UnityEngine.Debug.Log("[TELEMETRY] event=" + name); }
        public void Metric(string name, double value)
        { UnityEngine.Debug.Log("[TELEMETRY] metric=" + name + "=" + value.ToString("F3")); }
        public void Crash(Exception ex, string context)
        { UnityEngine.Debug.LogError("[TELEMETRY] crash ctx=" + context + " " + ex); }
    }

    public static class SiTelemetry
    {
        public static ISiTelemetry Current = new SiLogTelemetry();
    }
}
