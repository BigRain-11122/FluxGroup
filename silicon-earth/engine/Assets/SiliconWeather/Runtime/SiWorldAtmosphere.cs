// 硅基世界原创实现，2026-12-09。世界天气权威宿主：把快照里的 day/季节/九区天气
// 翻译成 24h 天光、雾、雪、湿地面与 _SW_* 全局契约。
// 与旧 SiliconAtmosphereHost 的分工：旧宿主自己抽签天气；本宿主只读世界抽签结果，
// 是"世界权威 → 引擎呈现"的唯一桥，避免客户端造天气。
using System;
using UnityEngine;

namespace SiliconEarth.Weather
{
    [DisallowMultipleComponent]
    [DefaultExecutionOrder(-60)]
    public sealed class SiWorldAtmosphere : MonoBehaviour
    {
        [Header("世界快照（只读）")]
        [Tooltip("留空=自动在 exe/工程根找 region-view.json")]
        public string snapshotPath = "";
        [Tooltip("本机呈现哪个区（九区编号 R01..R09）")]
        public string regionId = "R01";
        [Min(1f)] public float snapshotRefreshSeconds = 30f;

        [Header("天气过渡（世界权威，客户端只管好看）")]
        [Tooltip("快照天气切换的 crossfade 秒数；0.1 秒以下按 0.1 处理")]
        [Min(0.1f)] public float weatherTransitionSeconds = 12f;

        [Header("展示时钟（世界 day 不动，只有一天内的相位在走）")]
        [Min(30f)] public float dayLengthSeconds = 600f;
        [Range(0f, 24f)] public float startHour = 8f;
        public bool autoAdvance = true;

        [Header("天光")]
        public Light sunLight;
        [Tooltip("正午太阳色；日出日落由 elevation 自动偏暖")]
        public Color noonSunColor = new Color(1f, 0.97f, 0.90f);
        public Color horizonSunColor = new Color(1f, 0.62f, 0.34f);
        public Color nightSunColor = new Color(0.30f, 0.40f, 0.68f);
        [Min(0f)] public float maxSunIntensity = 1.25f;
        [Min(0f)] public float ambientNight = 0.24f;
        [Min(0f)] public float ambientDay = 0.06f;

        [Header("天空色卡（zenith / horizon / 地面反照，按小时采样）")]
        public Gradient skyZenith = new Gradient();
        public Gradient skyHorizon = new Gradient();
        [Tooltip("是否写 _SW_* / _Si* 全局（测试或贴图烘焙时关掉）")]
        public bool publishGlobals = true;

        private SiliconChronos _chronos;
        private SiWeatherDay _weather;
        private SiWeatherRegion _region;
        private readonly SiWeatherFrame _frame = new SiWeatherFrame();
        private readonly SiWeatherFxBus _fx = new SiWeatherFxBus();
        private float _hour;
        private double _yearPhase;
        private float _nextReload;
        private string _lastError;
        private bool _loggedFallback;
        private float _fogAmount;

        public SiWeatherDay Weather => _weather;
        public SiWeatherRegion Region => _region;
        /// <summary>当前呈现权重（快照目标的平滑结果）。FX 唯一输入，禁止另起一套。</summary>
        public SiWeatherWeights Weights => _frame.Current;
        /// <summary>FX 权重总线；粒子/音频/后处理只在这里注册。</summary>
        public SiWeatherFxBus Fx => _fx;
        public float Hour => SiMathRepeat(_hour, 24f);
        public bool HasWorldWeather => _weather != null;
        public string SeasonName => _weather != null ? _weather.season : SeasonFromIndex(SeasonIndexOfDay(0));
        public int WorldDay => _weather != null ? _weather.day : 0;

        /// <summary>太阳高度角（度）。供灯光/后处理/UI 共用。</summary>
        public float SolarElevation
        {
            get
            {
                EnsureChronos();
                _chronos.SetPhase(_hour / 24.0, _yearPhase);
                return (float)_chronos.Sample().SolarElevationDeg;
            }
        }

        /// <summary>白昼权重 [0,1]，0=深夜、1=正午。</summary>
        public float DaylightFactor
        {
            get { return Mathf.Clamp01((SolarElevation + 6f) / 42f); }
        }

        /// <summary>当前小时的天际线色（供卡通后处理的雾色对齐天空，别让雾是灰的、天是蓝的）。</summary>
        public Color HorizonColor => skyHorizon.Evaluate(Mathf.Repeat(_hour / 24f, 1f));

        /// <summary>天气雾强度 [0,1]：fog/rain/storm/snow 合成，给后处理高度雾用。</summary>
        public float FogAmount => _fogAmount;

        public event Action<SiWeatherDay> WeatherChanged;
        /// <summary>主导天气目标态边沿；过渡中的中间态不重复上报。</summary>
        public event Action<SiWeatherKind, SiWeatherKind> WeatherKindChanged;

        private void Awake()
        {
            InitGradients();
            EnsureChronos();
            _frame.Configure(weatherTransitionSeconds);
            _frame.DominantChanged += OnDominantChanged;
            _hour = Mathf.Repeat(startHour, 24f);
            Reload();
            _frame.Snap(_region);
        }

        private void OnDestroy()
        {
            if (_frame != null) _frame.DominantChanged -= OnDominantChanged;
        }

        private void OnDominantChanged(SiWeatherKind previous, SiWeatherKind next)
        {
            Debug.Log(string.Format("[SI-FRAME] kind {0} -> {1} day={2} region={3}",
                previous, next, WorldDay, regionId));
            WeatherKindChanged?.Invoke(previous, next);
        }

        private void EnsureChronos()
        {
            if (_chronos != null) return;
            _chronos = new SiliconChronos();
            _chronos.Configure(dayLengthSeconds, SiTimeMode.Virtual, 31.2f, 121.5f);
        }

        private void Update()
        {
            if (autoAdvance)
                _hour = SiMathRepeat(_hour + Time.deltaTime * 24f / Mathf.Max(30f, dayLengthSeconds), 24f);

            if (Time.unscaledTime >= _nextReload)
            {
                _nextReload = Time.unscaledTime + Mathf.Max(1f, snapshotRefreshSeconds);
                Reload();
            }

            // 有序帧管线：Reset→Decide→Blend→Propagate 全在 Tick 内完成，
            // 然后统一分发权重，最后由 Apply 独占 _SW_* 全局写入。
            _frame.Tick(Time.deltaTime, _region);
            _fx.Dispatch(_frame.Current);
            Apply();
        }

        /// <summary>重读快照。世界推进一天后调用它即可让画面跟上，不会反向写世界。</summary>
        public void Reload()
        {
            _nextReload = Time.unscaledTime + Mathf.Max(1f, snapshotRefreshSeconds);
            SiWeatherDay weather;
            string path, error;
            if (SiWeatherSnapshot.TryLoad(out weather, out path, out error))
            {
                bool dayChanged = _weather == null || _weather.day != weather.day;
                _weather = weather;
                _region = weather.Find(regionId);
                _yearPhase = YearPhaseOfDay(weather.day);
                if (dayChanged)
                {
                    WeatherChanged?.Invoke(weather);
                    Debug.Log(string.Format(
                        "[SI-WEATHER] day={0} season={1} sunrise={2} sunset={3} region={4} kind={5} temp={6}C",
                        weather.day, weather.season, weather.sunrise, weather.sunset,
                        _region != null ? _region.region : "?", _region != null ? _region.kind : "?",
                        _region != null ? _region.temperature_c : 0f));
                }
                _lastError = null;
                return;
            }

            // 不伪造天气：拿不到世界天气时保持季节曲线 + 阴天中性值，并在日志里说清楚。
            if (error != _lastError)
            {
                _lastError = error;
                Debug.LogWarning("[SI-WEATHER] " + error + "（回退到季节曲线，不生成天气）");
            }
            if (_weather == null)
            {
                _weather = new SiWeatherDay
                {
                    model = "fallback",
                    day = 1,
                    season = "spring",
                    season_index = 0,
                    day_of_season = 1,
                    sunrise = 6f, sunset = 18f, daylight_hours = 12f,
                    temperature_c = new SiTemperatureRange { min = 16f, mean = 18f, max = 20f },
                    regions = new[]
                    {
                        new SiWeatherRegion
                        {
                            region = regionId, season = "spring", season_index = 0, day_of_season = 1,
                            kind = "cloudy", intensity = 0.5f, cloud = 0.6f, wind = 0.2f,
                            temperature_c = 18f
                        }
                    }
                };
                _region = _weather.Find(regionId);
                _yearPhase = 0.0;
            }
        }

        private void Apply()
        {
            EnsureChronos();
            _chronos.SetPhase(_hour / 24.0, _yearPhase);
            var snap = _chronos.Sample();
            Vector3 sun = snap.SunDirection;
            float elevation = (float)snap.SolarElevationDeg;
            float day = DaylightFactor;

            // 快照只决定目标；画面读帧内核的平滑权重。天气切换不再 30 秒硬跳。
            SiWeatherRegion w = _region;
            SiWeatherWeights bw = _frame.Current;
            float cloud = bw.cloudy + bw.clear * 0.1f;
            float fog = bw.fog;
            float rain = bw.rain + bw.storm * 0.6f;
            float storm = bw.storm;
            float snow = bw.snow;
            // 风通道也走 crossfade：只读帧内核平滑值，不瞬切 region.wind。
            float wind = _frame.CurrentWind;

            // 太阳色：正午偏白、低角度偏暖、夜里切月光蓝。
            float warm = Mathf.Clamp01(1f - Mathf.Abs(elevation) / 18f);
            Color sunColor = elevation <= 0f
                ? Color.Lerp(nightSunColor, horizonSunColor, Mathf.Clamp01((elevation + 18f) / 18f))
                : Color.Lerp(horizonSunColor, noonSunColor, Mathf.Clamp01(elevation / 35f));
            sunColor = Color.Lerp(sunColor, Color.Lerp(sunColor, Color.white, 0.35f), warm * 0.25f);

            // 云量压主光与饱和度：阴雨天不许还亮着正午的太阳。
            float dim = Mathf.Lerp(1f, 0.22f, Mathf.Clamp01(cloud * 0.9f + fog * 0.5f));
            float intensity = maxSunIntensity * Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(elevation / 12f)) * dim;

            if (sunLight != null)
            {
                sunLight.transform.rotation = Quaternion.LookRotation(-sun, Vector3.up);
                sunLight.color = sunColor;
                sunLight.intensity = intensity;
                sunLight.shadows = intensity > 0.02f ? LightShadows.Soft : LightShadows.None;
            }

            _fogAmount = Mathf.Clamp01(fog * 0.9f + rain * 0.35f + storm * 0.5f + snow * 0.4f);
            RenderSettings.fog = fog + rain * 0.4f + storm * 0.5f + snow * 0.6f > 0.02f;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.fogDensity = Mathf.Lerp(0.0012f, 0.022f, Mathf.Clamp01(fog * 1.0f + rain * 0.25f + snow * 0.35f));

            if (!publishGlobals) return;

            Shader.SetGlobalVector(SID_SunDir, new Vector4(sun.x, sun.y, sun.z, 1f));
            Shader.SetGlobalColor(SID_LightColor, new Color(sunColor.r * intensity, sunColor.g * intensity, sunColor.b * intensity, 1f));
            Shader.SetGlobalFloat(SID_AmbientMin, Mathf.Lerp(ambientNight, ambientDay, day));
            Shader.SetGlobalFloat(SID_FogDensity, Mathf.Clamp01(fog * 0.9f + rain * 0.35f + storm * 0.5f + snow * 0.4f));
            Shader.SetGlobalColor(SID_FogColor, Color.Lerp(skyHorizon.Evaluate(Mathf.Repeat(_hour / 24f, 1f)), Color.gray, 0.35f));

            float t = Mathf.Repeat(_hour / 24f, 1f);
            Shader.SetGlobalColor(SID_SkyTop, skyZenith.Evaluate(t));
            Shader.SetGlobalColor(SID_SkyHorizon, skyHorizon.Evaluate(t));
            Shader.SetGlobalColor(SID_GroundColor, Color.Lerp(new Color(0.10f, 0.13f, 0.18f), new Color(0.28f, 0.27f, 0.25f), day));
            Shader.SetGlobalVector(SID_SunDirection, new Vector4(sun.x, sun.y, sun.z, 0f));
            Shader.SetGlobalColor(SID_SunColor, sunColor);
            Shader.SetGlobalFloat(SID_SunSize, 0.03f);
            Shader.SetGlobalFloat(SID_StarStrength, Mathf.Clamp01(1f - day * 1.6f) * Mathf.Lerp(1f, 0.15f, cloud));

            // 季节/天气通道：与 SiliconToon 既有契约同名，换宿主不换 shader。
            Shader.SetGlobalFloat(SID_Season, _weather != null ? _weather.season_index : 0f);
            // 雪盖/湿度走同一条过渡：其次级量延后于通道权重，但不再瞬切。
            float snowCover = w != null ? Mathf.Clamp01(w.snow_cover) : 0f;
            float wetness = w != null ? Mathf.Clamp01(w.wetness) : 0f;
            Shader.SetGlobalFloat(SID_SnowCover, Mathf.Lerp(0f, snowCover, Mathf.Clamp01(bw.snow + bw.rain * 0.4f + bw.storm * 0.3f)));
            Shader.SetGlobalFloat(SID_Wetness, Mathf.Lerp(0f, wetness, Mathf.Clamp01(bw.rain + bw.storm * 0.8f)));
            Shader.SetGlobalFloat(SID_CloudCover, Mathf.Clamp01(cloud));
            Shader.SetGlobalFloat(SID_WeatherRain, Mathf.Clamp01(rain));
            Shader.SetGlobalFloat(SID_WeatherWind, Mathf.Clamp01(wind));
            Shader.SetGlobalFloat(SID_WeatherStorm, Mathf.Clamp01(storm));
        }

        public void SetHour(float hour)
        {
            _hour = SiMathRepeat(hour, 24f);
            // 手动设时也走同一帧管线，防止取证/剧情工具把时间改了而权重停在上一帧。
            _frame.Tick(0f, _region);
            _fx.Dispatch(_frame.Current);
            Apply();
        }

        public void SetRegion(string id)
        {
            regionId = id;
            if (_weather != null) _region = _weather.Find(id);
            _frame.Tick(0f, _region);
            _fx.Dispatch(_frame.Current);
            Apply();
        }

        private static float SiMathRepeat(float value, float length)
        {
            float r = value % length;
            return r < 0f ? r + length : r;
        }

        private static int SeasonIndexOfDay(int day)
        {
            int dayOfYear = ((Mathf.Max(1, day) - 1) % 365);
            return Mathf.Min(3, dayOfYear / 91);
        }

        private static string SeasonFromIndex(int index)
        {
            switch (index)
            {
                case 1: return "summer";
                case 2: return "autumn";
                case 3: return "winter";
                default: return "spring";
            }
        }

        /// <summary>世界 day → 年内相位。与 m-w2-clock/weather.py 的 365 天口径一致。</summary>
        private static double YearPhaseOfDay(int day)
        {
            int dayOfYear = ((Mathf.Max(1, day) - 1) % 365);
            return dayOfYear / 365.0;
        }

        private void InitGradients()
        {
            if (skyZenith != null && skyZenith.colorKeys.Length >= 2) return;
            skyZenith = new Gradient();
            skyZenith.SetKeys(new[]
            {
                new GradientColorKey(new Color(0.04f, 0.06f, 0.14f), 0.00f),
                new GradientColorKey(new Color(0.14f, 0.22f, 0.38f), 0.22f),
                new GradientColorKey(new Color(0.24f, 0.47f, 0.74f), 0.50f),
                new GradientColorKey(new Color(0.14f, 0.22f, 0.38f), 0.78f),
                new GradientColorKey(new Color(0.04f, 0.06f, 0.14f), 1.00f)
            }, new[] { new GradientAlphaKey(1f, 0f), new GradientAlphaKey(1f, 1f) });

            skyHorizon = new Gradient();
            skyHorizon.SetKeys(new[]
            {
                new GradientColorKey(new Color(0.07f, 0.10f, 0.20f), 0.00f),
                new GradientColorKey(new Color(0.92f, 0.56f, 0.36f), 0.22f),
                new GradientColorKey(new Color(0.68f, 0.78f, 0.86f), 0.50f),
                new GradientColorKey(new Color(0.94f, 0.52f, 0.30f), 0.78f),
                new GradientColorKey(new Color(0.07f, 0.10f, 0.20f), 1.00f)
            }, new[] { new GradientAlphaKey(1f, 0f), new GradientAlphaKey(1f, 1f) });
        }

        private static readonly int SID_SunDir = Shader.PropertyToID("_SW_SunDir");
        private static readonly int SID_LightColor = Shader.PropertyToID("_SW_LightColor");
        private static readonly int SID_AmbientMin = Shader.PropertyToID("_SW_AmbientMin");
        private static readonly int SID_FogDensity = Shader.PropertyToID("_SW_FogDensity");
        private static readonly int SID_FogColor = Shader.PropertyToID("_SW_FogColor");
        private static readonly int SID_SkyTop = Shader.PropertyToID("_SiSkyTop");
        private static readonly int SID_SkyHorizon = Shader.PropertyToID("_SiSkyHorizon");
        private static readonly int SID_GroundColor = Shader.PropertyToID("_SiGroundColor");
        private static readonly int SID_SunDirection = Shader.PropertyToID("_SiSunDirection");
        private static readonly int SID_SunColor = Shader.PropertyToID("_SiSunColor");
        private static readonly int SID_SunSize = Shader.PropertyToID("_SiSunSize");
        private static readonly int SID_StarStrength = Shader.PropertyToID("_SiStarStrength");
        private static readonly int SID_Season = Shader.PropertyToID("_SW_Season");
        private static readonly int SID_SnowCover = Shader.PropertyToID("_SW_SnowCover");
        private static readonly int SID_Wetness = Shader.PropertyToID("_SW_Wetness2");
        private static readonly int SID_CloudCover = Shader.PropertyToID("_SiCloudCover");
        private static readonly int SID_WeatherRain = Shader.PropertyToID("_SW_WeatherRain");
        private static readonly int SID_WeatherWind = Shader.PropertyToID("_SW_WeatherWind");
        private static readonly int SID_WeatherStorm = Shader.PropertyToID("_SW_WeatherStorm");
    }
}
