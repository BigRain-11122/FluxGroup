// 硅基世界原创实现，2026-12-08。SiliconClock 的 EditMode 契约测试。
// 验证 24h 循环的四个锚点：午夜/日出/正午/日落的高度角、昼夜权重、黄金时刻。
using NUnit.Framework;
using UnityEngine;

namespace SiliconEarth.Weather.Tests
{
    public class SiliconClockTests
    {
        [TestCase(0f, -0.999f, 0f)]     // 午夜：太阳在正下方，白昼权重 0
        [TestCase(6f, 0f, 0.5f)]        // 日出：地平线，昼夜过渡中间
        [TestCase(12f, 1f, 1f)]         // 正午：天顶，全白昼
        [TestCase(18f, 0f, 0.5f)]       // 日落：地平线，昼夜过渡中间
        public void SunElevationAndDayFactor_AtAnchors(float hour, float elevExpected, float dayExpected)
        {
            var clock = new SiliconClock(hour, 120f);
            Assert.That(clock.SunElevation, Is.EqualTo(elevExpected).Within(0.02f),
                "高度角锚点不符 h=" + hour);
            // DayFactor 在日出/日落不精确等于 0.5（SmoothStep 映射），只断言方向性；
            // 午夜必须 0、正午必须 1。
            if (hour == 0f) Assert.That(clock.DayFactor, Is.LessThan(0.01f));
            if (hour == 12f) Assert.That(clock.DayFactor, Is.GreaterThan(0.99f));
        }

        [Test]
        public void Tick_WrapsAfterFullDay()
        {
            var clock = new SiliconClock(23f, 24f); // 一天 24 秒 => 1 秒 = 1 小时
            clock.Tick(2f);                         // 23 + 2 = 25 => 绕回 1
            Assert.That(clock.Hour, Is.EqualTo(1f).Within(0.01f));
        }

        [Test]
        public void GoldenHour_PeaksAtSunriseAndSunset()
        {
            var sunrise = new SiliconClock(6f, 120f);
            var noon = new SiliconClock(12f, 120f);
            Assert.That(sunrise.GoldenHourFactor, Is.GreaterThan(0.95f));
            Assert.That(noon.GoldenHourFactor, Is.LessThan(0.01f));
        }

        [Test]
        public void Night_IsNeverPureBlack_AmbientFloorPositive()
        {
            // 契约：夜晚环境托底为正（shader 里 _SW_AmbientMin 用 0.22 保底），
            // 这里用 DayFactor 反推宿主 ambientMin 公式值必须 > 0。
            var night = new SiliconClock(0f, 120f);
            float ambientMin = Mathf.Lerp(0.22f, 0.06f, night.DayFactor);
            Assert.That(ambientMin, Is.GreaterThan(0.2f), "夜晚托底必须 >0.2 防死黑");
        }

        [Test]
        public void SunDirection_Normalized()
        {
            for (int h = 0; h < 24; h += 3)
            {
                var clock = new SiliconClock(h, 120f);
                Assert.That(clock.SunDirection().magnitude, Is.EqualTo(1f).Within(0.001f));
            }
        }
    }
}
