// 硅基世界原创实现，2026-12-08。天气系统宿主：唯一的时钟 + 状态机 + 全局 shader 变量出口。
// 版权：硅基世界原创，仅参考公开昼夜/天气状态机原理，不复制任何第三方代码、变量 ID 或资源。
// 架构：单中心有序帧循环（时钟推进 → 权重决策 → 采样昼夜色 → 写全局 → 广播事件）。
using UnityEngine;

namespace SiliconEarth.Weather
{
    /// <summary>
    /// 天气系统宿主。挂一个 GameObject 即驱动 24h 昼夜 + 天气权重，
    /// 并把 _SW_* 全局变量 flush 给 SiliconToon 系列 shader。
    /// 不依赖任何第三方天气资产；所有字段/方法/变量 ID 为自研。
    /// </summary>
    public sealed class SiliconWeatherSystem : MonoBehaviour
    {
        [Header("时钟")]
        [Tooltip("一个昼夜的真实秒数")]
        [Min(1f)] public float cycleSeconds = 180f;
        [Tooltip("起始小时 [0,24)")]
        [Range(0f, 24f)] public float startHour = 8f;
        public bool autoAdvance = true;

        [Header("昼夜色卡（自研 AtmosphereProfile 的运行时值）")]
        public Gradient skyZenith = new Gradient();
        public Gradient skyHorizon = new Gradient();
        public Gradient sunlightColor = new Gradient();
        [Min(0f)] public float sunlightIntensity = 1.2f;

        [Header("天气过渡")]
        [Min(0.1f)] public float weatherTransitionSeconds = 8f;

        // 自研运行时对象
        private SiliconClock _clock;
        private SiliconWeatherStateMachine _states;

        // 缓存 PropertyToID（避免每帧字符串查找）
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
        private static readonly int SID_Exposure = Shader.PropertyToID("_SiExposure");

        // 供 UI/其它模块只读访问
        public SiliconClock Clock => _clock;
        public SiliconWeatherStateMachine States => _states;

        private void Awake()
        {
            EnsureInitialized();
        }

        /// <summary>
        /// 幂等初始化。EditMode/无头探针里 AddComponent 可能不触发 Awake，
        /// 故对外暴露，SetHour/ApplyAll 也自保调用，避免 _clock 为 null 时全局写 0。
        /// </summary>
        public void EnsureInitialized()
        {
            if (_clock != null && _states != null) return;
            _clock = new SiliconClock(startHour, cycleSeconds);
            _states = new SiliconWeatherStateMachine(weatherTransitionSeconds);
            InitDefaultGradients();
        }

        private void OnEnable()
        {
            ApplyAll(); // 进场景立即写一次，避免首帧 shader 读到 0 值
        }

        private void Update()
        {
            if (autoAdvance)
                _clock.Tick(Time.deltaTime);
            _states.Tick(Time.deltaTime);
            ApplyAll();
        }

        /// <summary>无 Gradient 配置时给一套卡通昼夜默认色（冷蓝夜 → 暖白昼）。</summary>
        private void InitDefaultGradients()
        {
            if (skyZenith == null) skyZenith = new Gradient();
            if (skyZenith.colorKeys.Length < 2)
            {
                skyZenith.SetKeys(
                    new[] {
                        new GradientColorKey(new Color(0.06f, 0.09f, 0.20f), 0.00f), // 午夜冷蓝
                        new GradientColorKey(new Color(0.16f, 0.26f, 0.38f), 0.25f), // 日出
                        new GradientColorKey(new Color(0.22f, 0.45f, 0.72f), 0.50f), // 正午
                        new GradientColorKey(new Color(0.16f, 0.26f, 0.38f), 0.75f), // 日落
                        new GradientColorKey(new Color(0.06f, 0.09f, 0.20f), 1.00f)
                    },
                    new[] { new GradientAlphaKey(1f, 0f), new GradientAlphaKey(1f, 1f) });
            }
            if (skyHorizon == null) skyHorizon = new Gradient();
            if (skyHorizon.colorKeys.Length < 2)
            {
                skyHorizon.SetKeys(
                    new[] {
                        new GradientColorKey(new Color(0.10f, 0.14f, 0.24f), 0.00f),
                        new GradientColorKey(new Color(0.85f, 0.55f, 0.38f), 0.25f), // 日出暖
                        new GradientColorKey(new Color(0.63f, 0.72f, 0.78f), 0.50f),
                        new GradientColorKey(new Color(0.90f, 0.52f, 0.32f), 0.75f), // 日落暖
                        new GradientColorKey(new Color(0.10f, 0.14f, 0.24f), 1.00f)
                    },
                    new[] { new GradientAlphaKey(1f, 0f), new GradientAlphaKey(1f, 1f) });
            }
            if (sunlightColor == null) sunlightColor = new Gradient();
            if (sunlightColor.colorKeys.Length < 2)
            {
                sunlightColor.SetKeys(
                    new[] {
                        new GradientColorKey(new Color(0.45f, 0.55f, 0.85f), 0.00f), // 夜冷
                        new GradientColorKey(new Color(1.00f, 0.76f, 0.52f), 0.25f), // 日出橙
                        new GradientColorKey(new Color(1.00f, 0.97f, 0.90f), 0.50f), // 正午白
                        new GradientColorKey(new Color(1.00f, 0.72f, 0.45f), 0.75f), // 日落橙
                        new GradientColorKey(new Color(0.45f, 0.55f, 0.85f), 1.00f)
                    },
                    new[] { new GradientAlphaKey(1f, 0f), new GradientAlphaKey(1f, 1f) });
            }
        }

        private float NormalizedTime => Mathf.Repeat(_clock.Hour / SiliconClock.HoursPerDay, 1f);

        /// <summary>统一写全局。w 分量=1 告知 shader 天气系统已接管。</summary>
        private void ApplyAll()
        {
            EnsureInitialized();
            if (_clock == null) return;
            float t = NormalizedTime;
            float day = _clock.DayFactor;
            Vector3 sun = _clock.SunDirection();

            Color sunCol = sunlightColor.Evaluate(t);
            float intensity = sunlightIntensity * Mathf.Lerp(0.12f, 1f, day);

            // 核心库消费的 _SW_ 契约
            Shader.SetGlobalVector(SID_SunDir, new Vector4(sun.x, sun.y, sun.z, 1f));
            Shader.SetGlobalColor(SID_LightColor, new Color(sunCol.r * intensity, sunCol.g * intensity, sunCol.b * intensity, 1f));
            // 夜晚托底 0.22、白天 0.06：核心库据此在 shade=lerp(ambientMin,ramp,stepped) 里保暗部可见。
            float ambientMin = Mathf.Lerp(0.22f, 0.06f, day);
            Shader.SetGlobalFloat(SID_AmbientMin, ambientMin);

            // 天气权重 → 雾（后续 FogController 可覆盖，这里给基础值）
            var w = _states.Current;
            float fog = Mathf.Clamp01(w.fog * 0.9f + w.rain * 0.35f + w.storm * 0.5f);
            Shader.SetGlobalFloat(SID_FogDensity, fog);
            Shader.SetGlobalColor(SID_FogColor, Color.Lerp(skyHorizon.Evaluate(t), Color.gray, 0.35f));

            // 天空穹顶（SiliconToon_Sky 消费）
            Shader.SetGlobalColor(SID_SkyTop, skyZenith.Evaluate(t));
            Shader.SetGlobalColor(SID_SkyHorizon, skyHorizon.Evaluate(t));
            // 地面反照：夜里偏冷灰、白天偏沙色，随昼夜插值，避免天空 shader 读到未初始化值。
            Color ground = Color.Lerp(new Color(0.10f, 0.13f, 0.18f), new Color(0.28f, 0.27f, 0.25f), day);
            Shader.SetGlobalColor(SID_GroundColor, ground);
            Shader.SetGlobalVector(SID_SunDirection, new Vector4(sun.x, sun.y, sun.z, 0f));
            Shader.SetGlobalColor(SID_SunColor, sunCol);
            Shader.SetGlobalFloat(SID_SunSize, 0.03f);
            // 星点夜间显现：白天强度 0，午夜 0.9。
            Shader.SetGlobalFloat(SID_StarStrength, Mathf.Clamp01(1f - day * 1.6f) * 0.9f);
            Shader.SetGlobalFloat(SID_Exposure, 1f);

            // 主光同步（场景 Light）
            ApplyMainLight(sun, sunCol, intensity);
        }

        [Tooltip("可选：把方向光同步为太阳；不指定则由 shader 全局变量驱动")]
        public Light targetSunLight;

        private void ApplyMainLight(Vector3 sun, Color col, float intensity)
        {
            if (targetSunLight == null) return;
            targetSunLight.transform.rotation = Quaternion.LookRotation(-sun, Vector3.up);
            targetSunLight.color = col;
            targetSunLight.intensity = intensity;
        }

        /// <summary>编辑器/剧情跳转：直接设定小时。</summary>
        public void SetHour(float hour)
        {
            EnsureInitialized();
            _clock.SetHour(hour);
            ApplyAll();
        }

        /// <summary>请求天气转移。</summary>
        public void RequestWeather(WeatherWeights target)
        {
            if (_states != null) _states.TransitionTo(target);
        }
    }
}
