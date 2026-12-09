// 硅基世界原创实现，2026-12-08。无头探针：直接调用时钟/状态机断言并打印，绕开 -runTests 的 licensing 问题。
using UnityEngine;

namespace SiliconEarth.Weather.Tests
{
    public static class SiliconWeatherProbe
    {
        public static void Run()
        {
            int pass = 0, fail = 0;
            Check("午夜高度角≈-1", new SiliconClock(0f, 120f).SunElevation, -1f, 0.02f, ref pass, ref fail);
            Check("正午高度角≈1", new SiliconClock(12f, 120f).SunElevation, 1f, 0.02f, ref pass, ref fail);
            Check("日出高度角≈0", new SiliconClock(6f, 120f).SunElevation, 0f, 0.02f, ref pass, ref fail);
            Check("日落高度角≈0", new SiliconClock(18f, 120f).SunElevation, 0f, 0.02f, ref pass, ref fail);
            Check("正午白昼权重=1", new SiliconClock(12f, 120f).DayFactor, 1f, 0.01f, ref pass, ref fail);
            Check("午夜白昼权重=0", new SiliconClock(0f, 120f).DayFactor, 0f, 0.01f, ref pass, ref fail);
            Check("日出黄金时刻=1", new SiliconClock(6f, 120f).GoldenHourFactor, 1f, 0.02f, ref pass, ref fail);
            Check("正午黄金时刻=0", new SiliconClock(12f, 120f).GoldenHourFactor, 0f, 0.02f, ref pass, ref fail);

            // 时钟绕回
            var c = new SiliconClock(23f, 24f);
            c.Tick(2f);
            Check("绕回 23+2=1", c.Hour, 1f, 0.01f, ref pass, ref fail);

            // 夜晚托底 > 0.2
            var night = new SiliconClock(0f, 120f);
            float amb = Mathf.Lerp(0.22f, 0.06f, night.DayFactor);
            Check("夜晚环境托底>0.2", amb, 0.22f, 0.02f, ref pass, ref fail);

            // 太阳方向单位化
            Check("太阳方向单位长", new SiliconClock(9f, 120f).SunDirection().magnitude, 1f, 0.001f, ref pass, ref fail);

            // 状态机过渡：目标雨权重 1，tick 后当前值应上升
            var sm = new SiliconWeatherStateMachine(8f);
            sm.TransitionTo(new WeatherWeights { rain = 1f });
            sm.Tick(1f);
            Check("状态机雨权重上升", sm.Current.rain, 0.125f, 0.02f, ref pass, ref fail);

            Debug.Log("[SIWEATHER-PROBE] PASS=" + pass + " FAIL=" + fail +
                      " VERDICT=" + (fail == 0 ? "PASS" : "FAIL"));
        }

        private static void Check(string name, float actual, float expect, float tol, ref int pass, ref int fail)
        {
            bool ok = Mathf.Abs(actual - expect) <= tol;
            if (ok) pass++; else fail++;
            Debug.Log("[SIWEATHER-PROBE] " + (ok ? "OK  " : "FAIL") + " " + name +
                      " actual=" + actual.ToString("F3") + " expect=" + expect.ToString("F3"));
        }
    }
}
