// 硅基世界原创适配件，2026-12-09。COZY 3.6.23 驱动层。
// 分工：COZY 负责它擅长的（天空/云/雾/大气散射着色器），我们负责权威口径（世界 day、季节、天气）。
// 本文件是唯一持有第三方类型的程序集（SiliconEarth.Weather.Cozy），核心运行时仍然零第三方依赖。
using DistantLands.Cozy;
using DistantLands.Cozy.Data;
using UnityEngine;

namespace SiliconEarth.Weather.Cozy
{
    [DisallowMultipleComponent]
    [DefaultExecutionOrder(80)]
    public sealed class SiCozyDriver : MonoBehaviour
    {
        [Tooltip("世界天气源；留空则运行时查找")]
        public SiWorldAtmosphere atmosphere;
        public bool driveTime = true;
        public bool driveWeather = true;
        public bool driveClimate = true;
        [Min(0.1f)] public float weatherTransitionSeconds = 12f;
        [Tooltip("COZY 天气档案在 Resources 下的路径前缀")]
        public string profileRoot = "Profiles/Weather Profiles/";

        private CozyWeather _cozy;
        private CozyTimeModule _time;
        private CozyWeatherModule _weather;
        private CozyClimateModule _climate;
        private WeatherProfile _target;
        private string _lastKind;
        private float _lastSnow = -1f;
        private bool _bound;

        private void Start()
        {
            Bind();
        }

        private void Bind()
        {
            if (_bound) return;
            _cozy = FindObjectOfType<CozyWeather>();
            if (_cozy == null)
            {
                Debug.LogWarning("[SI-COZY] 场景里没有 CozyWeather，跳过 COZY 驱动（改用 SiliconToon 天空）");
                enabled = false;
                return;
            }
            if (atmosphere == null) atmosphere = FindObjectOfType<SiWorldAtmosphere>();
            _time = _cozy.timeModule;
            _weather = _cozy.weatherModule;
            _climate = _cozy.climateModule;
            if (_weather != null && _weather.ecosystem != null)
                _weather.ecosystem.weatherSelectionMode = CozyEcosystem.EcosystemStyle.manual;
            _bound = true;
            Debug.Log(string.Format("[SI-COZY] bound time={0} weather={1} climate={2}",
                _time != null, _weather != null, _climate != null));
        }

        private void LateUpdate()
        {
            if (!_bound) { Bind(); if (!_bound) return; }
            if (atmosphere == null) return;

            // COZY 自己 Update 里会推进时间；我们在它之后把时间按世界时钟摆回去。
            // 这样既不改进程外资产（pauseTime 会写盘），又保证画面时间永远等于世界时间。
            if (driveTime && _time != null)
            {
                int hour = Mathf.FloorToInt(atmosphere.Hour);
                int minute = Mathf.FloorToInt((atmosphere.Hour - hour) * 60f);
                _time.SetHour(hour);
                _time.SetMinute(minute);
                if (atmosphere.HasWorldWeather) _time.currentDay = Mathf.Max(0, atmosphere.WorldDay - 1);
            }

            SiWeatherRegion w = atmosphere.Region;
            if (w == null) return;

            if (driveWeather && _weather != null && _weather.ecosystem != null)
            {
                WeatherProfile wanted = ResolveProfile(w);
                if (wanted != null && wanted != _target)
                {
                    _target = wanted;
                    _weather.ecosystem.SetWeather(wanted, weatherTransitionSeconds);
                    Debug.Log("[SI-COZY] weather -> " + wanted.name + " (kind=" + w.kind + ")");
                }
                _weather.ecosystem.weatherSelectionMode = CozyEcosystem.EcosystemStyle.manual;
            }

            if (driveClimate && _climate != null)
            {
                // 温度用偏置注入（localTemperatureFilter 会被 COZY 的 climateProfile 叠加上去），
                // 不直接改 currentTemperature，否则下一帧就被 COZY 的 Update 覆盖。
                float target = w.temperature_c;
                float current = _climate.GetTemperature();
                _climate.localTemperatureFilter = Mathf.Clamp(target - current + _climate.localTemperatureFilter, -30f, 30f);
                _climate.snowAmount = Mathf.Clamp01(w.snow_cover);
            }

            _lastKind = w.kind;
            _lastSnow = w.snow_cover;
        }

        private WeatherProfile ResolveProfile(SiWeatherRegion w)
        {
            string name;
            switch (w.kind)
            {
                case "rain":
                    name = w.intensity > 0.72f ? "Heavy Precipitation" : "Light Precipitation";
                    break;
                case "snow":
                    // COZY 的降水档案没有独立的雪档：雪由低温 + 降水档案表现，
                    // 地表积雪走 CZY_SnowAmount（上面 snowAmount 注入）。
                    name = w.intensity > 0.72f ? "Heavy Precipitation" : "Light Precipitation";
                    break;
                case "fog":
                    name = "Dense Fog";
                    break;
                case "storm":
                    name = "Thunder Storm";
                    break;
                case "cloudy":
                    name = w.cloud > 0.85f ? "Overcast" : "Mostly Cloudy";
                    break;
                default:
                    name = "Clear";
                    break;
            }

            var profile = Resources.Load<WeatherProfile>(profileRoot + name);
            if (profile == null)
            {
                if (_lastKind != w.kind)
                    Debug.LogWarning("[SI-COZY] 找不到天气档案 " + profileRoot + name);
                return null;
            }
            return profile;
        }
    }
}
