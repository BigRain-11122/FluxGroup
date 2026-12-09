// 硅基世界原创实现，2026-12-08。24 小时昼夜时钟：把一天的时间换算成
// 太阳方位/高度、昼夜权重、黄金时刻权重。仅参考公开天文几何思路，不复制任何第三方代码。
using UnityEngine;

namespace SiliconEarth.Weather
{
    /// <summary>
    /// 昼夜时钟。纯数据计算，可被天气系统的天空/光照/粒子各模块共享。
    /// 设计取"卡通可读性优先"：太阳高度用单正弦，日出 6 点、正午 12 点最高、日落 18 点；
    /// 夜间高度落在地平线下，由 dayFactor 压暗但不归零（避免俯视角城市死黑）。
    /// </summary>
    public sealed class SiliconClock
    {
        public const float HoursPerDay = 24f;

        private float _hour;
        private float _cycleSeconds = 120f; // 一个昼夜的真实秒数；由数据配置覆盖
        private bool _paused;

        /// <summary>当前小时 [0,24)。</summary>
        public float Hour => _hour;
        public float CycleSeconds => _cycleSeconds;
        public bool Paused => _paused;

        /// <summary>太阳高度 [-1,1]：6 点=0，12 点=1，18 点=0，午夜=-1。</summary>
        public float SunElevation => Mathf.Sin((_hour - 6f) / 12f * Mathf.PI);

        /// <summary>太阳方位角（度）：6 点=-90（东），12 点=0（南），18 点=90（西）。</summary>
        public float SunAzimuth => (_hour - 12f) / 12f * 180f;

        /// <summary>昼夜权重 [0,1]：1=白昼，0=深夜。用平滑过渡避免正午/午夜突变。</summary>
        public float DayFactor
        {
            get
            {
                float e = SunElevation;
                return Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(e * 2.5f + 0.18f));
            }
        }

        /// <summary>黄金时刻权重 [0,1]：日出日落前后 1.5 小时内的暖光强度。</summary>
        public float GoldenHourFactor
        {
            get
            {
                float d = Mathf.Min(Mathf.Abs(_hour - 6f), Mathf.Abs(_hour - 18f));
                return Mathf.Clamp01(1f - d / 1.5f);
            }
        }

        /// <summary>是否白昼（供天气状态机与 UI 读取）。</summary>
        public bool IsDaylight => SunElevation > 0f;

        public SiliconClock(float startHour = 8f, float cycleSeconds = 120f)
        {
            _hour = Mathf.Repeat(startHour, HoursPerDay);
            _cycleSeconds = Mathf.Max(1f, cycleSeconds);
        }

        public void Configure(float cycleSeconds)
        {
            _cycleSeconds = Mathf.Max(1f, cycleSeconds);
        }

        public void SetPaused(bool paused)
        {
            _paused = paused;
        }

        /// <summary>直接设定小时（编辑器拖动/剧情跳转用）。</summary>
        public void SetHour(float hour)
        {
            _hour = Mathf.Repeat(hour, HoursPerDay);
        }

        /// <summary>推进时钟。deltaTime 为真实秒；按 cycleSeconds 折算成一天的比例。</summary>
        public void Tick(float deltaTime)
        {
            if (_paused) return;
            float hours = deltaTime / _cycleSeconds * HoursPerDay;
            _hour = Mathf.Repeat(_hour + hours, HoursPerDay);
        }

        /// <summary>太阳方向单位向量（世界空间，Y 向上，方位角绕 Y 轴）。</summary>
        public Vector3 SunDirection()
        {
            float elev = SunElevation * Mathf.Deg2Rad * 90f;
            float azi = SunAzimuth * Mathf.Deg2Rad;
            float y = Mathf.Sin(elev);
            float r = Mathf.Cos(elev);
            return new Vector3(Mathf.Sin(azi) * r, y, Mathf.Cos(azi) * r).normalized;
        }
    }
}
