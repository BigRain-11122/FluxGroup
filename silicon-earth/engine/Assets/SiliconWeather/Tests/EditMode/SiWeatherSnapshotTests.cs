// 硅基世界原创测试，2026-12-09。天气快照解析与宿主兜底的回归闸。
// 只测纯逻辑与"不伪造世界状态"的边界，不测画面。
using NUnit.Framework;
using SiliconEarth.Weather;
using UnityEngine;

namespace SiliconEarth.Weather.Tests
{
    public sealed class SiWeatherSnapshotTests
    {
        // 形状与 m-f2-service/src/region_view.py 的真实输出一致（截取 2 区，字段不删不改名）。
        private const string Sample = @"{
  ""schema_version"": 1,
  ""day"": 885,
  ""seq"": 886,
  ""weather"": {
    ""model"": ""silicon-weather-v1"",
    ""seed"": 20261209,
    ""day"": 885,
    ""season"": ""summer"",
    ""season_index"": 1,
    ""day_of_season"": 64,
    ""sunrise"": 4.24,
    ""sunset"": 19.76,
    ""daylight_hours"": 15.52,
    ""temperature_c"": { ""min"": 23.4, ""mean"": 27.3, ""max"": 32.3 },
    ""regions"": [
      { ""region"": ""R01"", ""season"": ""summer"", ""season_index"": 1, ""day_of_season"": 64,
        ""kind"": ""clear"", ""intensity"": 0.4217, ""cloud"": 0.1506, ""rain"": 0.0,
        ""snow"": 0.0, ""fog"": 0.0, ""storm"": 0.0, ""wind"": 0.1577,
        ""temperature_c"": 24.3, ""wetness"": 0.1, ""snow_cover"": 0.0 },
      { ""region"": ""R03"", ""season"": ""summer"", ""season_index"": 1, ""day_of_season"": 64,
        ""kind"": ""rain"", ""intensity"": 0.2422, ""cloud"": 0.7984, ""rain"": 0.4832,
        ""snow"": 0.0, ""fog"": 0.0, ""storm"": 0.0, ""wind"": 0.3196,
        ""temperature_c"": 25.5, ""wetness"": 0.4349, ""snow_cover"": 0.0 }
    ]
  }
}";

        [Test]
        public void ParsesWeatherBlockAndRegionLookup()
        {
            var view = JsonUtility.FromJson<SiSnapshotWeatherView>(Sample);
            Assert.IsNotNull(view);
            Assert.AreEqual(885, view.day);
            Assert.IsNotNull(view.weather);
            Assert.AreEqual("silicon-weather-v1", view.weather.model);
            Assert.AreEqual("summer", view.weather.season);
            Assert.AreEqual(2, view.weather.regions.Length);
            Assert.AreEqual(4.24f, view.weather.sunrise, 0.001f);

            var r03 = view.weather.Find("R03");
            Assert.IsNotNull(r03);
            Assert.AreEqual("rain", r03.kind);
            Assert.Greater(r03.rain, 0.4f);
            Assert.IsTrue(r03.IsPrecipitating);

            var clear = view.weather.Find("R01");
            Assert.IsFalse(clear.IsPrecipitating, "clear 区不该被判成有降水");
        }

        [Test]
        public void UnknownRegionFallsBackToFirstInsteadOfNull()
        {
            var view = JsonUtility.FromJson<SiSnapshotWeatherView>(Sample);
            var fallback = view.weather.Find("R99");
            Assert.IsNotNull(fallback, "找不到区号时返回首区，避免宿主空引用");
            Assert.AreEqual("R01", fallback.region);
        }

        [Test]
        public void SnapshotWithoutWeatherIsRejected()
        {
            var view = JsonUtility.FromJson<SiSnapshotWeatherView>(
                "{\"schema_version\":1,\"day\":5,\"seq\":6}");
            Assert.IsNotNull(view);
            Assert.IsNull(view.weather, "旧快照没有 weather 块时必须是 null，由宿主决定兜底而不是静默编造");
        }

        [Test]
        public void HostFallsBackWithoutInventingWeather()
        {
            var go = new GameObject("si-atmo-test");
            try
            {
                var atmo = go.AddComponent<SiWorldAtmosphere>();
                atmo.publishGlobals = false; // 测试不许污染全局 shader 变量
                atmo.snapshotPath = "Z:/definitely-missing/region-view.json";
                atmo.Reload();

                // 拿不到世界天气时：季节曲线可用（spring/day 1），但不得凭空给出 rain/storm。
                var region = atmo.Region;
                Assert.IsNotNull(region, "兜底也该有可用的区记录，否则下游空引用");
                Assert.AreEqual("cloudy", region.kind);
                Assert.AreEqual(0f, region.rain, 0.0001f);
                Assert.AreEqual(0f, region.storm, 0.0001f);
                Assert.IsFalse(atmo.HasWorldWeather, "兜底记录来自本地，不能自称拿到了世界天气");

                atmo.SetHour(12f);
                Assert.AreEqual(12f, atmo.Hour, 0.001f);
                Assert.Greater(atmo.DaylightFactor, 0.5f, "正午该是白昼");
                atmo.SetHour(0f);
                Assert.Less(atmo.DaylightFactor, 0.2f, "午夜该是深夜");
            }
            finally
            {
                Object.DestroyImmediate(go);
            }
        }

        [Test]
        public void DayMismatchIsRejectedWithoutTouchingWorldSnapshot()
        {
            var view = JsonUtility.FromJson<SiSnapshotWeatherView>(Sample);
            view.day = view.weather.day + 1;
            string error;
            Assert.IsFalse(SiWeatherSnapshot.Validate(view, out error), "weather.day 与顶层 day 不一致必须拒收");
            Assert.IsTrue(error.Contains("不一致"), "错误信息要点明 day 不一致，便于定位导出器版本");
        }

        [Test]
        public void EmptyRegionsIsRejectedWithoutTouchingWorldSnapshot()
        {
            var view = JsonUtility.FromJson<SiSnapshotWeatherView>(Sample);
            view.weather.regions = new SiWeatherRegion[0];
            string error;
            Assert.IsFalse(SiWeatherSnapshot.Validate(view, out error), "空 regions 必须拒收，不能静默给出空白天气");
            Assert.IsTrue(error.Contains("缺 weather"), "错误信息要标出缺 weather 块");
        }

        [Test]
        public void UnknownRegionFallsBackAndEmptyRegionsYieldsNull()
        {
            var view = JsonUtility.FromJson<SiSnapshotWeatherView>(Sample);
            var fallback = view.weather.Find("R_NOT_EXIST");
            Assert.IsNotNull(fallback, "未知区号必须回落首区，避免宿主空引用");
            Assert.AreEqual("R01", fallback.region);

            var empty = new SiWeatherDay { regions = new SiWeatherRegion[0] };
            Assert.IsNull(empty.Find("R01"), "空 regions 时 Find 必须返回 null，不能编造区记录");
        }
    }
}
