// 硅基世界原创实现，2026-12-09。时序内核 EditMode 单测。
// Silicon Earth chronos EditMode tests (2026-12-09).
// Closed-loop criteria: four phases, golden thresholds, season day length, replay determinism, boundaries.
using NUnit.Framework;
using UnityEngine;
using SiliconEarth.Weather;

namespace SiliconEarth.Weather.Tests
{
    public sealed class SiliconChronosTests
    {
        private static SiClockSnapshot At(float hour, float latitude = 31.2f, double yearPhase = 0.0)
        {
            var c = new SiliconChronos();
            c.Configure(180f, SiTimeMode.Virtual, latitude, 121.5f);
            c.SetPhase(hour / 24.0, yearPhase);
            return c.Sample();
        }

        [Test]
        public void MidnightElevationNegative()
        {
            Assert.That(SiliconChronos.SolarElevationDeg(At(0f)), Is.LessThan(0f));
        }

        [Test]
        public void NoonElevationPositive()
        {
            Assert.That(SiliconChronos.SolarElevationDeg(At(12f)), Is.GreaterThan(0f));
        }

        [Test]
        public void DayWeightNightBelowDay()
        {
            var night = At(0f);
            var day = At(12f);
            Assert.That(SiliconChronos.SolarElevationDeg(night), Is.LessThan(SiliconChronos.SolarElevationDeg(day)));
        }

        [Test]
        public void GoldenWeightZeroFarFromThreshold()
        {
            Assert.That(SiliconChronos.GoldenWeight(At(12f)), Is.EqualTo(0f).Within(0.01f));
        }

        [Test]
        public void SunDirectionUnitAndFiniteEveryHour()
        {
            for (int h = 0; h < 24; h++)
            {
                Vector3 d = SiliconChronos.SunDirection(At(h));
                Assert.That(d.magnitude, Is.EqualTo(1f).Within(0.001f));
                Assert.That(float.IsNaN(d.x) || float.IsNaN(d.y) || float.IsNaN(d.z), Is.False);
            }
        }

        [Test]
        public void TickCrossesMidnightAndAdvancesDay()
        {
            var c = new SiliconChronos();
            c.Configure(24f, SiTimeMode.Virtual, 31.2f, 121.5f);
            c.SetPhase(23.5f / 24.0, 0.0);
            bool crossed = c.Tick(2f);
            Assert.That(crossed, Is.True);
            Assert.That(c.DayIndex, Is.EqualTo(1));
        }

        [Test]
        public void SeasonAdvancesAfterSevenDays()
        {
            var c = new SiliconChronos();
            c.Configure(24f, SiTimeMode.Virtual, 31.2f, 121.5f);
            c.SetPhase(0.0, 0.0);
            for (int i = 0; i < 7; i++) c.Tick(24f);
            Assert.That(c.Season, Is.EqualTo(SiSeason.Summer));
        }

        [Test]
        public void ReplaySnapshotIsDeterministic()
        {
            var a = new SiliconChronos();
            var b = new SiliconChronos();
            a.Configure(180f, SiTimeMode.Virtual, 31.2f, 121.5f);
            b.Configure(180f, SiTimeMode.Virtual, 31.2f, 121.5f);
            a.SetPhase(0.3, 0.2);
            var snap = a.Sample();
            b.Restore(in snap);
            var sa = a.Sample();
            var sb = b.Sample();
            Assert.That(sa.DayPhase, Is.EqualTo(sb.DayPhase).Within(1e-9));
            Assert.That(sa.YearPhase, Is.EqualTo(sb.YearPhase).Within(1e-9));
            Assert.That(sa.SolarElevationDeg, Is.EqualTo(sb.SolarElevationDeg).Within(1e-9));
        }

        [Test]
        public void DayLengthVariesWithLatitudeAndSeason()
        {
            var equatorSummer = At(12f, 0f, 0.25);
            var northSummer = At(12f, 60f, 0.25);
            var northWinter = At(12f, 60f, 0.75);
            float es = SiliconChronos.DayLengthHours(equatorSummer);
            float ns = SiliconChronos.DayLengthHours(northSummer);
            float nw = SiliconChronos.DayLengthHours(northWinter);
            Assert.That(es, Is.EqualTo(12f).Within(0.5f));
            Assert.That(ns, Is.GreaterThan(nw));
        }

        [Test]
        public void DeltaTimeZeroHasNoSideEffect()
        {
            var c = new SiliconChronos();
            c.SetPhase(0.4, 0.1);
            double before = c.DayPhase;
            bool crossed = c.Tick(0f);
            Assert.That(crossed, Is.False);
            Assert.That(c.DayPhase, Is.EqualTo(before).Within(1e-9));
        }
    }
}
