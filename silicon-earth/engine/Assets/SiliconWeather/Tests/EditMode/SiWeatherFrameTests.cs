// 硅基宇宙原创 EditMode 测试：帧管线 / 权重 crossfade / FX 权重契约。
// 每条断言都必须能被故意破坏打红；不重抄生产公式当常量断言。
using NUnit.Framework;
using SiliconEarth.Weather;

namespace SiliconEarth.Weather.Tests
{
    public sealed class SiWeatherFrameTests
    {
        private static SiWeatherRegion Region(string kind, float cloud, float rain, float snow)
        {
            return new SiWeatherRegion
            {
                region = "R01", kind = kind, intensity = 0.8f, cloud = cloud,
                rain = rain, snow = snow, fog = 0f, storm = 0f, wind = 0.2f
            };
        }

        [Test]
        public void SnapLandsOnSnapshotWithoutTransition()
        {
            var frame = new SiWeatherFrame();
            frame.Configure(12f);
            frame.Snap(Region("rain", 0.9f, 0.8f, 0f));
            Assert.That(frame.Dominant, Is.EqualTo(SiWeatherKind.Rain));
            Assert.That(frame.Current.rain, Is.GreaterThan(frame.Current.clear));
            Assert.That(frame.Current.rain + frame.Current.cloudy + frame.Current.clear, Is.EqualTo(1f).Within(0.001f));
        }

        [Test]
        public void TickRunsStagesInFixedOrder()
        {
            var frame = new SiWeatherFrame();
            frame.Configure(1f);
            frame.Snap(Region("clear", 0.1f, 0f, 0f));
            frame.Tick(0.016f, Region("rain", 0.9f, 0.8f, 0f));
            Assert.That(frame.Stage, Is.EqualTo(SiFrameStage.Dispatch));
        }

        [Test]
        public void CrossfadeIsMonotonicAndNormalized()
        {
            var frame = new SiWeatherFrame();
            frame.Configure(4f);
            frame.Snap(Region("clear", 0.1f, 0f, 0f));
            SiWeatherRegion rain = Region("rain", 0.9f, 0.8f, 0f);
            float previous = frame.Current.rain;
            for (int i = 0; i < 40; i++)
            {
                frame.Tick(0.1f, rain);
                float current = frame.Current.rain;
                Assert.That(current, Is.GreaterThanOrEqualTo(previous - 0.0001f));
                float sum = frame.Current.clear + frame.Current.cloudy + frame.Current.rain +
                            frame.Current.snow + frame.Current.fog + frame.Current.storm;
                Assert.That(sum, Is.EqualTo(1f).Within(0.001f));
                previous = current;
            }
            Assert.That(frame.Current.rain, Is.GreaterThan(0.7f));
        }

        [Test]
        public void WindCrossfadeIsMonotonicAndNotSnap()
        {
            var frame = new SiWeatherFrame();
            frame.Configure(4f);
            frame.Snap(new SiWeatherRegion { region = "R01", kind = "clear", cloud = 0.1f, wind = 0.1f });
            Assert.That(frame.CurrentWind, Is.EqualTo(0.1f).Within(0.0001f));

            var gusty = new SiWeatherRegion { region = "R01", kind = "rain", cloud = 0.9f, rain = 0.8f, wind = 0.9f };
            float previous = frame.CurrentWind;
            float first = -1f;
            for (int i = 0; i < 40; i++)
            {
                frame.Tick(0.1f, gusty);
                float current = frame.CurrentWind;
                if (i == 0) first = current;
                Assert.That(current, Is.GreaterThanOrEqualTo(previous - 0.0001f));
                previous = current;
            }
            // 负控 1：若风第一帧就瞬切到 0.9，这里必败。
            Assert.That(first, Is.GreaterThan(0.1f));
            Assert.That(first, Is.LessThan(0.9f));
            // 负控 2：若风根本不过渡，这里必败。
            Assert.That(previous, Is.GreaterThan(0.8f));
            Assert.That(previous, Is.LessThanOrEqualTo(0.9f));
        }

        [Test]
        public void DominantChangeFiresOncePerTargetEdge()
        {
            var frame = new SiWeatherFrame();
            frame.Configure(4f);
            frame.Snap(Region("clear", 0.1f, 0f, 0f));
            int changes = 0;
            SiWeatherKind from = SiWeatherKind.Clear, to = SiWeatherKind.Clear;
            frame.DominantChanged += (a, b) => { changes++; from = a; to = b; };

            SiWeatherRegion rain = Region("rain", 0.9f, 0.8f, 0f);
            for (int i = 0; i < 30; i++) frame.Tick(0.1f, rain);
            Assert.That(changes, Is.EqualTo(1));
            Assert.That(from, Is.EqualTo(SiWeatherKind.Clear));
            Assert.That(to, Is.EqualTo(SiWeatherKind.Rain));

            // 同一目标继续推进：不能重复报边沿（负控：若每次 Tick 都发，这里必败）。
            for (int i = 0; i < 10; i++) frame.Tick(0.1f, rain);
            Assert.That(changes, Is.EqualTo(1));
        }

        [Test]
        public void UnknownKindFallsBackToClearNotThrow()
        {
            SiWeatherWeights w = SiWeatherFrame.FromRegion(Region("meteor-shower", 0.4f, 0f, 0f));
            Assert.That(SiWeatherFrame.DominantOf(w), Is.EqualTo(SiWeatherKind.Clear));
        }

        private sealed class CountingEffect : ISiWeatherEffect
        {
            public int Calls;
            public SiWeatherWeights Last;
            public void ApplyWeather(SiWeatherWeights weights) { Calls++; Last = weights; }
        }

        [Test]
        public void FxBusDispatchesSameWeightsToAllEffects()
        {
            var bus = new SiWeatherFxBus();
            var a = new CountingEffect();
            var b = new CountingEffect();
            bus.Register(a);
            bus.Register(b);
            bus.Register(null);

            var weights = new SiWeatherWeights { rain = 0.64f, cloudy = 0.36f };
            bus.Dispatch(weights);

            Assert.That(bus.Count, Is.EqualTo(2));
            Assert.That(a.Calls, Is.EqualTo(1));
            Assert.That(b.Calls, Is.EqualTo(1));
            Assert.That(a.Last.rain, Is.EqualTo(0.64f).Within(0.0001f));
            Assert.That(b.Last.cloudy, Is.EqualTo(0.36f).Within(0.0001f));

            bus.Unregister(a);
            bus.Dispatch(weights);
            Assert.That(a.Calls, Is.EqualTo(1));
            Assert.That(b.Calls, Is.EqualTo(2));
        }
    }
}
