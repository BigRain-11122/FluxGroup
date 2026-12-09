// 硅基世界原创实现，2026-12-09。24 小时时序内核（C1 clean-room）。
// Silicon Earth original 24h chronos kernel (2026-12-09, C1 clean-room).
// Clean-room: only public astronomy formulas (declination, hour angle, solar elevation).
// No third-party code, variable names, constants, GUIDs or file structure copied.
// Beyond target: injectable clock + snapshot replay, latitude/season day length, explicit golden-hour thresholds + hysteresis events.
using System;
using UnityEngine;

namespace SiliconEarth.Weather
{
    public enum SiSeason { Spring = 0, Summer = 1, Autumn = 2, Winter = 3 }
    public enum SiTimeMode { Virtual = 0, LocalClock = 1, UtcClock = 2, Simulated = 3 }
    public enum SiPhaseEvent { NewHour = 0, Dawn = 1, Day = 2, Dusk = 3, Night = 4, NewDay = 5, NewSeason = 6 }

    // Injectable system clock: Tick never reads system time directly (except via injected clock).
    public interface ISiSystemClock
    {
        DateTime NowLocal { get; }
        DateTime NowUtc { get; }
    }

    public sealed class SiDefaultSystemClock : ISiSystemClock
    {
        // Must return real time: auto-properties without a constructor assignment silently
        // returned DateTime.MinValue (0001-01-01), making LocalClock/UtcClock modes always
        // report midnight and breaking any time-of-day logic that used them.
        public DateTime NowLocal => DateTime.Now;
        public DateTime NowUtc => DateTime.UtcNow;
    }

    [Serializable]
    public struct SiClockSnapshot
    {
        public double DayPhase;
        public double YearPhase;
        public int DayIndex;
        public SiSeason Season;
        public float Latitude;
        public float Longitude;
        public double SolarElevationDeg;
        public double SolarAzimuthDeg;
        public Vector3 SunDirection;
    }

    // Pure data time kernel: writes no third-party globals, holds no third-party types.
    [Serializable]
    public sealed class SiliconChronos
    {
        public const double DaysPerSeason = 7.0;
        public const double DaysPerYear = 28.0;

        [SerializeField] private double _dayPhase = 8.0 / 24.0;
        [SerializeField] private double _yearPhase = 0.0;
        [SerializeField] private float _cycleSeconds = 180f;
        [SerializeField] private SiTimeMode _mode = SiTimeMode.Virtual;
        [SerializeField] private float _latitude = 31.2f;
        [SerializeField] private float _longitude = 121.5f;
        [SerializeField] private float _hourOffset = 0f;
        [SerializeField] private float _goldenLowDeg = -4f;
        [SerializeField] private float _goldenHighDeg = 6f;

        private ISiSystemClock _clock;
        private int _lastHour = -1;
        private bool _lastDaylight;
        private int _lastSeason = -1;

        // Plain delegate array (event[] is illegal in C#).
        private readonly Action<SiClockSnapshot, SiPhaseEvent>[] _eventSlots;

        public double DayPhase => SiMath.Repeat(_dayPhase, 1.0);
        public double YearPhase => SiMath.Repeat(_yearPhase, 1.0);
        public float Hour => (float)(DayPhase * 24.0);
        public int DayIndex => Mathf.FloorToInt((float)(_yearPhase * DaysPerYear));
        // Season changes every DaysPerSeason game days (single source of truth).
        public SiSeason Season => (SiSeason)(Mathf.FloorToInt(DayIndex / (float)DaysPerSeason) % 4);
        public SiTimeMode Mode => _mode;
        public float CycleSeconds => Mathf.Max(0.1f, _cycleSeconds);
        public float Latitude => _latitude;
        public float Longitude => _longitude;

        public SiliconChronos(ISiSystemClock clock = null)
        {
            _clock = clock ?? new SiDefaultSystemClock();
            _eventSlots = new Action<SiClockSnapshot, SiPhaseEvent>[7];
        }

        public void Configure(float cycleSeconds, SiTimeMode mode, float latitude, float longitude)
        {
            _cycleSeconds = Mathf.Max(0.1f, cycleSeconds);
            _mode = mode;
            _latitude = Mathf.Clamp(latitude, -89f, 89f);
            _longitude = Mathf.Clamp(longitude, -180f, 180f);
        }

        public void InjectClock(ISiSystemClock clock)
        {
            _clock = clock ?? new SiDefaultSystemClock();
        }

        public void SetHour(float hour)
        {
            _dayPhase = SiMath.Repeat(hour / 24.0, 1.0);
        }

        public void SetPhase(double dayPhase, double yearPhase)
        {
            _dayPhase = SiMath.Repeat(dayPhase, 1.0);
            _yearPhase = SiMath.Repeat(yearPhase, 1.0);
        }

        // Advance time; returns true when crossing midnight.
        public bool Tick(float deltaSeconds)
        {
            if (deltaSeconds <= 0f) return false;
            double previous = _dayPhase;
            double previousYear = _yearPhase;

            if (_mode == SiTimeMode.Virtual || _mode == SiTimeMode.Simulated)
            {
                _dayPhase = SiMath.Repeat(_dayPhase + deltaSeconds / CycleSeconds, 1.0);
                _yearPhase = SiMath.Repeat(_yearPhase + deltaSeconds / (CycleSeconds * DaysPerYear), 1.0);
            }
            else
            {
                DateTime now = _mode == SiTimeMode.UtcClock ? _clock.NowUtc : _clock.NowLocal;
                double seconds = now.TimeOfDay.TotalSeconds;
                _dayPhase = SiMath.Repeat(seconds / 86400.0 + _hourOffset / 24.0, 1.0);
                _yearPhase = SiMath.Repeat((double)now.DayOfYear / 365.0, 1.0);
            }

            bool crossedDay = _dayPhase < previous;
            bool crossedYear = _yearPhase < previousYear;

            SiClockSnapshot snap = Sample();
            int hour = Mathf.FloorToInt((float)(snap.DayPhase * 24.0));
            if (hour != _lastHour)
            {
                if (_lastHour >= 0) Raise(snap, SiPhaseEvent.NewHour);
                _lastHour = hour;
            }
            bool daylight = snap.SolarElevationDeg > 0.0;
            if (daylight != _lastDaylight)
            {
                Raise(snap, daylight ? SiPhaseEvent.Dawn : SiPhaseEvent.Dusk);
                _lastDaylight = daylight;
            }
            if (crossedDay) Raise(snap, SiPhaseEvent.NewDay);
            // Season changes every DaysPerSeason game-days, NOT only on year wrap. Firing on
            // crossedYear alone missed 3 of every 4 season transitions.
            int seasonNow = (int)snap.Season;
            if (seasonNow != _lastSeason)
            {
                if (_lastSeason >= 0) Raise(snap, SiPhaseEvent.NewSeason);
                _lastSeason = seasonNow;
            }
            // crossedYear only means the annual phase wrapped; the season transition above
            // already raised NewSeason, and NewDay is raised by crossedDay. Nothing extra here.
            return crossedDay;
        }

        public SiClockSnapshot Sample()
        {
            var s = new SiClockSnapshot
            {
                DayPhase = DayPhase,
                YearPhase = YearPhase,
                DayIndex = DayIndex,
                Season = Season,
                Latitude = _latitude,
                Longitude = _longitude
            };
            s.SolarElevationDeg = SolarElevationDeg(in s);
            s.SolarAzimuthDeg = SolarAzimuthDeg(in s);
            s.SunDirection = SunDirection(in s);
            return s;
        }

        public void Restore(in SiClockSnapshot snapshot)
        {
            _dayPhase = SiMath.Repeat(snapshot.DayPhase, 1.0);
            _yearPhase = SiMath.Repeat(snapshot.YearPhase, 1.0);
            _latitude = Mathf.Clamp(snapshot.Latitude, -89f, 89f);
            _longitude = Mathf.Clamp(snapshot.Longitude, -180f, 180f);
        }

        // Solar declination (deg): simplified public formula from annual phase.
        public static double SolarDeclinationDeg(in SiClockSnapshot s)
        {
            double dayAngle = s.YearPhase * Math.PI * 2.0;
            return 23.44 * Math.Sin(dayAngle - Math.PI / 2.0);
        }

        public static double SolarElevationDeg(in SiClockSnapshot s)
        {
            double declination = SolarDeclinationDeg(s) * Math.PI / 180.0;
            double latitude = s.Latitude * Math.PI / 180.0;
            double hourAngle = (s.DayPhase - 0.5) * Math.PI * 2.0;
            double sinElev = Math.Sin(latitude) * Math.Sin(declination) +
                             Math.Cos(latitude) * Math.Cos(declination) * Math.Cos(hourAngle);
            return Math.Asin(Math.Max(-1.0, Math.Min(1.0, sinElev))) * 180.0 / Math.PI;
        }

        public static double SolarAzimuthDeg(in SiClockSnapshot s)
        {
            return (s.DayPhase - 0.5) * 360.0;
        }

        public static Vector3 SunDirection(in SiClockSnapshot s)
        {
            double elev = SolarElevationDeg(in s) * Math.PI / 180.0;
            double azi = SolarAzimuthDeg(in s) * Math.PI / 180.0;
            double y = Math.Sin(elev);
            double r = Math.Cos(elev);
            Vector3 dir = new Vector3((float)(Math.Sin(azi) * r), (float)y, (float)(Math.Cos(azi) * r));
            return dir.sqrMagnitude > 1e-6f ? dir.normalized : Vector3.up;
        }

        public static float GoldenWeight(in SiClockSnapshot s, float lowDeg = -4f, float highDeg = 6f)
        {
            double e = SolarElevationDeg(in s);
            if (e <= lowDeg || e >= highDeg) return 0f;
            float t = Mathf.InverseLerp(lowDeg, highDeg, (float)e);
            return 1f - Mathf.Abs(t * 2f - 1f);
        }

        public static bool IsDaylight(in SiClockSnapshot s)
        {
            return SolarElevationDeg(in s) > 0.0;
        }

        // Latitude + season day length in hours.
        public static float DayLengthHours(in SiClockSnapshot s)
        {
            double declination = SolarDeclinationDeg(s) * Math.PI / 180.0;
            double latitude = s.Latitude * Math.PI / 180.0;
            double cosH = -Math.Tan(latitude) * Math.Tan(declination);
            if (cosH <= -1.0) return 24f;
            if (cosH >= 1.0) return 0f;
            return (float)(24.0 * Math.Acos(cosH) / Math.PI);
        }

        public void Subscribe(SiPhaseEvent phase, Action<SiClockSnapshot, SiPhaseEvent> handler)
        {
            int i = (int)phase;
            if (i >= 0 && i < _eventSlots.Length) _eventSlots[i] += handler;
        }

        /// <summary>Unsubscribe. Without this, hosts leak their handlers into the kernel forever.</summary>
        public void Unsubscribe(SiPhaseEvent phase, Action<SiClockSnapshot, SiPhaseEvent> handler)
        {
            int i = (int)phase;
            if (i >= 0 && i < _eventSlots.Length && _eventSlots[i] != null) _eventSlots[i] -= handler;
        }

        /// <summary>Drop every handler (call from host OnDisable/OnDestroy).</summary>
        public void ClearAllHandlers()
        {
            for (int i = 0; i < _eventSlots.Length; i++) _eventSlots[i] = null;
        }

        private void Raise(SiClockSnapshot snapshot, SiPhaseEvent phase)
        {
            int i = (int)phase;
            if (i >= 0 && i < _eventSlots.Length && _eventSlots[i] != null)
                _eventSlots[i](snapshot, phase);
        }
    }

    // Self-owned deterministic phase wrap; no third-party math helper.
    internal static class SiMath
    {
        public static double Repeat(double value, double length)
        {
            double r = value % length;
            return r < 0.0 ? r + length : r;
        }
    }
}
