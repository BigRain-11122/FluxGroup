// 硅基世界原创实现，2026-12-09。SiliconAtmosphere 内核的运行时宿主。
// Silicon Earth original atmosphere host (2026-12-09).
// SiliconAtmosphere is a pure C# kernel with no MonoBehaviour owner, so nothing ever
// stepped it or fed SiClimateVisualBridge — which is why snow/wet ground never appeared in
// game even though the kernel and its tests were green. This host owns the instance, ticks it
// every frame, injects it into the visual bridge and exposes Request() for weather drivers.
using UnityEngine;

namespace SiliconEarth.Weather
{
    [DisallowMultipleComponent]
    public sealed class SiliconAtmosphereHost : MonoBehaviour
    {
        [Tooltip("Transition length between weather channels (seconds)")]
        [Min(0.5f)] public float transitionSeconds = 8f;
        [Tooltip("Deterministic seed; same seed + same call order = same weather sequence")]
        public uint seed = 20261209u;
        [Tooltip("Seconds per in-game day (180 = 4 real minutes per day)")]
        [Min(10f)] public float dayLengthSeconds = 180f;
        [Tooltip("Starting hour of day, 0-24")]
        [Range(0f, 24f)] public float startHour = 9f;
        [Tooltip("Master gate for legacy global writes. SiWorldAtmosphere (ExecutionOrder -60) " +
                 "is the authoritative writer; leave off unless explicitly re-authorised.")]
        public bool publishGlobals = false;
        [Tooltip("Opt-in for legacy sun direction / light colour / ambient. Ignored unless " +
                 "publishGlobals is on; off by default so this host never races _SW_SunDir / _SW_LightColor.")]
        public bool driveSunlight = false;
        [Tooltip("Leave empty to auto-find / auto-add SiClimateVisualBridge on this object")]
        public SiClimateVisualBridge visualBridge;

        private SiliconAtmosphere _atmosphere;
        private SiliconChronos _chronos;
        private static readonly int SID_Season = Shader.PropertyToID("_SW_Season");
        private static readonly int SID_SunDir = Shader.PropertyToID("_SW_SunDir");
        private static readonly int SID_LightColor = Shader.PropertyToID("_SW_LightColor");
        private static readonly int SID_AmbientMin = Shader.PropertyToID("_SW_AmbientMin");

        /// <summary>The live kernel instance (never null after Awake).</summary>
        public SiliconAtmosphere Atmosphere
        {
            get
            {
                if (_atmosphere == null) Init();
                return _atmosphere;
            }
        }

        private void Awake() { Init(); }

        private void OnEnable()
        {
            Init();
            if (visualBridge != null) visualBridge.SetAtmosphere(_atmosphere);
        }

        private void Init()
        {
            if (_atmosphere != null) return;
            _atmosphere = new SiliconAtmosphere(seed);
            // Configure re-seeds the RNG in the fixed kernel; keep both in sync here.
            _atmosphere.Configure(transitionSeconds, seed);

            // Day/night + season kernel. Without this nothing ever advanced time or set _SW_Season,
            // so the 24h cycle and four seasons had no runtime driver at all.
            _chronos = new SiliconChronos();
            _chronos.Configure(dayLengthSeconds, SiTimeMode.Virtual, 31.2f, 121.5f);
            _chronos.SetPhase(startHour / 24.0, 0.0);
            // Legacy writes are gated; the authoritative host owns the season channel by default.
            if (publishGlobals) Shader.SetGlobalFloat(SID_Season, (float)_chronos.Season);

            if (visualBridge == null) visualBridge = GetComponent<SiClimateVisualBridge>();
            if (visualBridge == null) visualBridge = FindObjectOfType<SiClimateVisualBridge>();
            if (visualBridge == null) visualBridge = gameObject.AddComponent<SiClimateVisualBridge>();
            visualBridge.SetAtmosphere(_atmosphere);
        }

        private void Update()
        {
            if (_atmosphere == null) return;
            _atmosphere.Step(Time.deltaTime);

            if (_chronos != null)
            {
                _chronos.Tick(Time.deltaTime);
                // Season index for SiliconSeasonTint() in the cel shaders.
                if (publishGlobals) Shader.SetGlobalFloat(SID_Season, (float)_chronos.Season);

                // 24h lighting: double-gated so this legacy host cannot overwrite the
                // authoritative _SW_SunDir / _SW_LightColor / _SW_AmbientMin implicitly.
                if (publishGlobals && driveSunlight)
                {
                    var snap = _chronos.Sample();
                    Vector3 d = snap.SunDirection;
                    Shader.SetGlobalVector(SID_SunDir, new Vector4(d.x, d.y, d.z, 1f));
                    float daylight = Mathf.Clamp01(((float)snap.SolarElevationDeg + 6f) / 12f);
                    float intensity = Mathf.Lerp(0.14f, 1.2f, daylight);
                    Color sunCol = Color.Lerp(new Color(0.45f, 0.55f, 0.85f),
                                              new Color(1f, 0.95f, 0.86f), daylight);
                    Shader.SetGlobalColor(SID_LightColor,
                        new Color(sunCol.r, sunCol.g, sunCol.b, intensity));
                    Shader.SetGlobalFloat(SID_AmbientMin, Mathf.Lerp(0.22f, 0.06f, daylight));
                }
            }

            // Drive REAL render fog from the weather kernel. Previously the fog channel only
            // wrote a _SW_FogDensity global that no renderer sampled, so "foggy" weather
            // produced no fog at all.
            var w = _atmosphere.Current;
            float fogWeight = Mathf.Clamp01(w.fog + w.storm * 0.5f);
            RenderSettings.fog = fogWeight > 0.01f;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.fogDensity = Mathf.Lerp(0.0008f, 0.02f, fogWeight);
        }

        /// <summary>Request a weather kind (funnels into the kernel's transition state machine).</summary>
        public void Request(SiWeatherKind kind) { Atmosphere.Request(kind); }
        /// <summary>Snap immediately (loading / debug).</summary>
        public void Snap(SiWeatherKind kind) { Atmosphere.Snap(kind); }
        /// <summary>Set temperature in Celsius (drives snow cover vs rain).</summary>
        public void SetTemperature(float celsius) { Atmosphere.SetTemperature(celsius); }
    }
}
