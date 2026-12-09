// 硅基世界 E2E 扩展断言（2026-12-09，B6 clean-room）。
// 纯计算 + 全局读回：四时刻、四季、雨/雪/雾；不修改场景，不依赖第三方类型。
using UnityEngine;
using SiliconEarth.Weather;

namespace SiliconEarth.Diagnostics
{
    public static class SiE2EAssertions
    {
        public delegate void Checker(string name, bool ok);

        public static void RunAll(Checker check)
        {
            CheckFourPhases(check);
            CheckSeasons(check);
            CheckWeatherChannels(check);
        }

        private static void CheckFourPhases(Checker check)
        {
            var c = new SiliconChronos();
            c.Configure(180f, SiTimeMode.Virtual, 31.2f, 121.5f);

            float[] hours = { 0f, 6f, 12f, 18f };
            float lastElev = -999f;
            for (int i = 0; i < hours.Length; i++)
            {
                c.SetPhase(hours[i] / 24f, 0.25);
                var s = c.Sample();
                bool finite = !float.IsNaN((float)s.SolarElevationDeg) && !float.IsNaN((float)s.SolarAzimuthDeg);
                check("PHASE_" + hours[i] + "_FINITE", finite);
                if (hours[i] == 12f) check("NOON_ABOVE_HORIZON", s.SolarElevationDeg > 0);
                if (hours[i] == 0f) check("MIDNIGHT_BELOW_HORIZON", s.SolarElevationDeg < 0);
                lastElev = (float)s.SolarElevationDeg;
            }
            // At 18:00 solar elevation is ~0 (sunset), not below horizon.
            check("PHASE_SUN_MOVES", Mathf.Abs(lastElev) < 0.2f);

            // Golden hour only near sunrise/sunset (elevation threshold).
            c.SetPhase(6f / 24f, 0.25);
            check("GOLDEN_AT_SUNRISE", SiliconChronos.GoldenWeight(c.Sample()) > 0f);
            c.SetPhase(12f / 24f, 0.25);
            check("GOLDEN_ZERO_AT_NOON", SiliconChronos.GoldenWeight(c.Sample()) <= 0.001f);
        }

        private static void CheckSeasons(Checker check)
        {
            var c = new SiliconChronos();
            c.Configure(180f, SiTimeMode.Virtual, 60f, 0f);
            // YearPhase: 0.5=summer solstice (+23.44 declination), 0.0=winter solstice (-23.44).
            c.SetPhase(0.5, 0.5);
            float summer = SiliconChronos.DayLengthHours(c.Sample());
            c.SetPhase(0.5, 0.0);
            float winter = SiliconChronos.DayLengthHours(c.Sample());
            check("SUMMER_LONGER_THAN_WINTER", summer > winter);
            check("DAY_LENGTH_IN_RANGE", summer <= 24f && winter >= 0f);

            // Scientific check with REAL astronomy reference values (the 0..24 range above is a
            // tautology: any implementation returning a constant would pass it).
            // Equator at equinox must be ~12h.
            var eq = new SiliconChronos();
            eq.Configure(180f, SiTimeMode.Virtual, 0f, 0f);
            eq.SetPhase(0.5, 0.25); // yearPhase 0.25 => declination ~0 (equinox)
            float equator = SiliconChronos.DayLengthHours(eq.Sample());
            check("DAY_LENGTH_EQUATOR_12H", Mathf.Abs(equator - 12f) < 0.5f);

            // 31.2N at summer solstice (declination +23.44) is ~14.0h by the standard formula.
            var lat = new SiliconChronos();
            lat.Configure(180f, SiTimeMode.Virtual, 31.2f, 0f);
            lat.SetPhase(0.5, 0.5);
            float lat31 = SiliconChronos.DayLengthHours(lat.Sample());
            check("DAY_LENGTH_SUMMER_31N", Mathf.Abs(lat31 - 14.0f) < 0.8f);

            // With cycleSeconds=24, Tick(24f) advances exactly one day per call.
            var sc = new SiliconChronos();
            sc.Configure(24f, SiTimeMode.Virtual, 31.2f, 121.5f);
            sc.SetPhase(0.0, 0.0);
            for (int i = 0; i < 7; i++) sc.Tick(24f);
            check("SEASON_ADVANCES", sc.Season == SiSeason.Summer);
        }

        private static void CheckWeatherChannels(Checker check)
        {
            var a = new SiliconAtmosphere(20261209u);
            a.Snap(SiWeatherKind.Rain);
            for (int i = 0; i < 20; i++) a.Step(1f);
            check("RAIN_WEIGHT", a.Current.rain > 0.99f);
            check("WETNESS_RISES", a.Wetness > 0f);

            a.Snap(SiWeatherKind.Snow);
            a.SetTemperature(-5f);
            for (int i = 0; i < 20; i++) a.Step(1f);
            check("SNOW_WEIGHT", a.Current.snow > 0.99f);
            check("SNOW_COVER_RISES", a.SnowCover > 0f);

            a.Snap(SiWeatherKind.Clear);
            a.Step(1f);
            check("CLEAR_WEIGHT", a.Current.clear > 0.99f);

            // Deterministic forecast: same seed -> same sequence.
            var b = new SiliconAtmosphere(20261209u);
            bool same = true;
            for (int i = 0; i < 10; i++) if (a.ForecastNext() != b.ForecastNext()) same = false;
            check("FORECAST_DETERMINISTIC", same);

            // Negative control: different seeds MUST produce different sequences. Without this,
            // a broken Configure/Reseed that ignores the seed still passes the determinism check.
            var c1 = new SiliconAtmosphere(1u);
            var c2 = new SiliconAtmosphere(2u);
            bool differs = false;
            for (int i = 0; i < 20; i++)
                if (c1.ForecastNext() != c2.ForecastNext()) { differs = true; break; }
            check("FORECAST_SEED_SENSITIVE", differs);
        }
    }
}
