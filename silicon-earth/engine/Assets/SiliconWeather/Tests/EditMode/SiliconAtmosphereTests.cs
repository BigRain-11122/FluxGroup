// 硅基世界原创实现，2026-12-09。天气内核 EditMode 单测。
// Silicon Earth original atmosphere EditMode tests (C2 clean-room).
using NUnit.Framework;
using SiliconEarth.Weather;

namespace SiliconEarth.Weather.Tests
{
    public sealed class SiliconAtmosphereTests
    {
        [Test]
        public void SnapSetsSingleWeight()
        {
            var a = new SiliconAtmosphere();
            a.Snap(SiWeatherKind.Rain);
            Assert.That(a.Current.rain, Is.EqualTo(1f).Within(0.001f));
            Assert.That(a.Current.clear, Is.EqualTo(0f).Within(0.001f));
            Assert.That(a.ActiveKind, Is.EqualTo(SiWeatherKind.Rain));
        }

        [Test]
        public void TransitionIsMonotonic()
        {
            var a = new SiliconAtmosphere();
            a.Snap(SiWeatherKind.Clear);
            a.Request(SiWeatherKind.Storm);
            float prev = a.Current.clear;
            for (int i = 0; i < 20; i++)
            {
                a.Step(0.5f);
                Assert.That(a.Current.storm, Is.GreaterThanOrEqualTo(prev - 0.001f).Or.EqualTo(0f));
                prev = a.Current.clear;
            }
            Assert.That(a.Current.storm, Is.EqualTo(1f).Within(0.001f));
        }

        [Test]
        public void WeightsStayInRange()
        {
            var a = new SiliconAtmosphere();
            a.Snap(SiWeatherKind.Clear);
            for (int i = 0; i < 30; i++)
            {
                a.Request((SiWeatherKind)(i % 6));
                a.Step(1f);
                Assert.That(a.Current.clear, Is.InRange(0f, 1f));
                Assert.That(a.Current.storm, Is.InRange(0f, 1f));
            }
        }

        [Test]
        public void DeterministicForecastWithSameSeed()
        {
            var a = new SiliconAtmosphere(12345u);
            var b = new SiliconAtmosphere(12345u);
            for (int i = 0; i < 20; i++)
                Assert.That(a.ForecastNext(), Is.EqualTo(b.ForecastNext()));
        }

        [Test]
        public void WetnessRisesWithRainAndDecays()
        {
            var a = new SiliconAtmosphere();
            a.Snap(SiWeatherKind.Rain);
            for (int i = 0; i < 50; i++) a.Step(1f);
            float wet = a.Wetness;
            Assert.That(wet, Is.GreaterThan(0f));
            a.Snap(SiWeatherKind.Clear);
            for (int i = 0; i < 50; i++) a.Step(1f);
            Assert.That(a.Wetness, Is.LessThan(wet));
        }

        [Test]
        public void SnowCoverAccumulatesAndMelts()
        {
            var a = new SiliconAtmosphere();
            a.SetTemperature(-5f);
            a.Snap(SiWeatherKind.Snow);
            for (int i = 0; i < 50; i++) a.Step(1f);
            float snow = a.SnowCover;
            Assert.That(snow, Is.GreaterThan(0f));
            a.SetTemperature(25f);
            a.Snap(SiWeatherKind.Clear);
            for (int i = 0; i < 100; i++) a.Step(1f);
            Assert.That(a.SnowCover, Is.LessThan(snow));
        }

        [Test]
        public void DeltaTimeZeroNoSideEffect()
        {
            var a = new SiliconAtmosphere();
            a.Snap(SiWeatherKind.Clear);
            a.Request(SiWeatherKind.Rain);
            a.Step(0f);
            Assert.That(a.Current.rain, Is.EqualTo(0f).Within(0.001f));
        }
    }
}
