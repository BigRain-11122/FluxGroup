// ============================================================================
// Silicon Earth - deterministic render-layer environment controller.
// Scope: 24h sun/moon cycle, four seasons, four weather states.
// Authority: silicon-earth/REVISION-20261205/SCALE/P2-DYNAMIC-ENV-SPEC.md
// Boundaries: render-layer only. Never writes time.json / events.jsonl /
// memory.json / state.json. Never touches the pinned camera or cameraDigest.
// Engine: Tuanjie 2022.3.62t15 built-in render pipeline.
// ============================================================================

using UnityEngine;
using UnityEngine.Rendering;

namespace Flux.Engine
{
    public enum SiliconSeason
    {
        Spring,
        Summer,
        Autumn,
        Winter
    }

    public enum SiliconWeather
    {
        Clear,
        Rain,
        Fog,
        Snow
    }

    [DisallowMultipleComponent]
    public sealed class SiliconEnvironmentController : MonoBehaviour
    {
        [SerializeField] private Light sunLight;
        [SerializeField] private Camera sceneCamera;
        [SerializeField] private ParticleSystem rainParticles;
        [SerializeField] private ParticleSystem snowParticles;
        [SerializeField] private Renderer[] seasonTintRenderers;

        [SerializeField] private bool useTestRig = true;
        [SerializeField, Range(0f, 24f)] private float startHour = 12f;
        [SerializeField, Range(0f, 1f)] private float hoursPerRealSecond = 0.02f;
        [SerializeField, Range(0f, 24f)] private float testHour = 12f;

        [SerializeField] private SiliconSeason season = SiliconSeason.Spring;
        [SerializeField] private SiliconWeather weather = SiliconWeather.Clear;
        [SerializeField] private float ambientGain = 1f;
        [SerializeField] private float rainEmissionRate = 900f;
        [SerializeField] private float snowEmissionRate = 180f;
        [SerializeField] private float rainFogDensity = 0.006f;
        [SerializeField] private float fogFogDensity = 0.018f;
        [SerializeField] private float snowFogDensity = 0.010f;

        private float elapsedHours;
        private Color[] baseColors;
        private MaterialPropertyBlock propertyBlock;

        public float CurrentHour { get; private set; }
        public SiliconSeason CurrentSeason { get { return season; } }
        public SiliconWeather CurrentWeather { get { return weather; } }
        public Vector3 BodyDirection { get; private set; }
        public Color BodyColor { get; private set; }
        public float BodyGain { get; private set; }
        public bool SunVisible { get; private set; }
        public float AppliedFogDensity { get; private set; }
        public Color AppliedAmbient { get; private set; }
        public Color AppliedSky { get; private set; }

        private void Awake()
        {
            propertyBlock = new MaterialPropertyBlock();
            CaptureBaseColors();
            CurrentHour = useTestRig ? testHour : startHour;
            Apply();
        }

        private void Update()
        {
            if (useTestRig) return;
            elapsedHours += Time.deltaTime * hoursPerRealSecond;
            CurrentHour = Mathf.Repeat(startHour + elapsedHours, 24f);
            Apply();
        }

        private void OnValidate()
        {
            if (sunLight != null && propertyBlock != null)
            {
                CurrentHour = useTestRig ? testHour : CurrentHour;
                Apply();
            }
        }

        /// <summary>Editor wiring entry point; avoids reflection into private serialized fields.</summary>
        public void ConfigureForEditor(Light sun, Camera cam, ParticleSystem rain,
            ParticleSystem snow, Renderer[] tintRenderers)
        {
            sunLight = sun;
            sceneCamera = cam;
            rainParticles = rain;
            snowParticles = snow;
            seasonTintRenderers = tintRenderers;
            if (propertyBlock == null) propertyBlock = new MaterialPropertyBlock();
            CaptureBaseColors();
            Apply();
        }

        /// <summary>Call after materials are final. Base colours are the seasonal invariant.</summary>
        public void CaptureBaseColors()
        {
            if (seasonTintRenderers == null || seasonTintRenderers.Length == 0)
            {
                baseColors = new Color[0];
                return;
            }
            baseColors = new Color[seasonTintRenderers.Length];
            for (int i = 0; i < seasonTintRenderers.Length; i++)
            {
                Renderer renderer = seasonTintRenderers[i];
                baseColors[i] = renderer != null && renderer.sharedMaterial != null
                    ? renderer.sharedMaterial.GetColor("_Color")
                    : Color.white;
            }
        }

        /// <summary>Deterministic test entry point. hour is wrapped into [0,24).</summary>
        public void ApplyEnvironment(float hour, SiliconSeason nextSeason, SiliconWeather nextWeather)
        {
            useTestRig = true;
            testHour = Mathf.Repeat(hour, 24f);
            season = nextSeason;
            weather = nextWeather;
            CurrentHour = testHour;
            Apply();
        }

        public void ApplyContinuous(float hour, SiliconSeason nextSeason, SiliconWeather nextWeather)
        {
            useTestRig = false;
            startHour = Mathf.Repeat(hour, 24f);
            elapsedHours = 0f;
            season = nextSeason;
            weather = nextWeather;
            CurrentHour = startHour;
            Apply();
        }

        private void Apply()
        {
            if (sunLight == null) return;
            if (propertyBlock == null) propertyBlock = new MaterialPropertyBlock();

            float sunrise, sunset, maxElevation;
            Color seasonTint;
            GetSeasonProfile(season, out sunrise, out sunset, out maxElevation, out seasonTint);

            float azimuth = Mathf.Repeat(CurrentHour * 15f, 360f);
            float elevation = maxElevation * Mathf.Sin(Mathf.PI *
                ((CurrentHour - sunrise) / Mathf.Max(0.01f, sunset - sunrise)));

            SunVisible = elevation > 0f;
            float bodyAzimuth = SunVisible ? azimuth : Mathf.Repeat(azimuth + 180f, 360f);
            float bodyElevation = Mathf.Abs(elevation);
            float normalizedHeight = Mathf.Clamp01(bodyElevation / Mathf.Max(1f, maxElevation));
            BodyDirection = Direction(bodyAzimuth, bodyElevation);
            BodyColor = ColorFromCct(SunVisible ? Mathf.Lerp(2900f, 6300f, normalizedHeight) : 7200f);
            BodyGain = SunVisible ? Mathf.Lerp(0.28f, 1.05f, normalizedHeight) : 0.18f;

            float weatherLightGain = GetWeatherLightGain(weather);
            sunLight.type = LightType.Directional;
            sunLight.color = BodyColor;
            sunLight.intensity = BodyGain * weatherLightGain;
            sunLight.shadows = LightShadows.Soft;
            sunLight.transform.rotation = Quaternion.LookRotation(-BodyDirection, Vector3.up);

            float dayFactor = SunVisible ? normalizedHeight : 0f;
            Color dayAmbient = new Color(0.43f, 0.47f, 0.50f, 1f);
            Color nightAmbient = new Color(0.075f, 0.095f, 0.15f, 1f);
            Color ambient = Color.Lerp(nightAmbient, dayAmbient, dayFactor);
            ambient = Color.Lerp(ambient, new Color(ambient.r, ambient.g * 0.96f, ambient.b * 0.86f, 1f),
                season == SiliconSeason.Autumn ? 0.35f : 0f);
            if (weather == SiliconWeather.Fog)
                ambient = Color.Lerp(ambient, new Color(0.62f, 0.65f, 0.64f, 1f), 0.42f);
            AppliedAmbient = ambient * ambientGain;
            RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = AppliedAmbient;

            AppliedFogDensity = GetFogDensity(weather);
            RenderSettings.fog = weather != SiliconWeather.Clear;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.fogColor = weather == SiliconWeather.Snow
                ? new Color(0.78f, 0.82f, 0.86f, 1f)
                : Color.Lerp(new Color(0.20f, 0.24f, 0.29f, 1f),
                    new Color(0.66f, 0.68f, 0.65f, 1f), dayFactor);
            RenderSettings.fogDensity = AppliedFogDensity;

            Color daySky = new Color(0.52f, 0.66f, 0.76f, 1f);
            Color nightSky = new Color(0.045f, 0.06f, 0.11f, 1f);
            AppliedSky = Color.Lerp(nightSky, daySky, dayFactor);
            if (sceneCamera != null && sceneCamera.clearFlags == CameraClearFlags.SolidColor)
                sceneCamera.backgroundColor = AppliedSky;

            SetEmission(rainParticles, weather == SiliconWeather.Rain ? rainEmissionRate : 0f);
            SetEmission(snowParticles, weather == SiliconWeather.Snow ? snowEmissionRate : 0f);
            ApplySeasonTint(seasonTint);
        }

        private void ApplySeasonTint(Color tint)
        {
            if (baseColors == null || seasonTintRenderers == null) return;
            int count = Mathf.Min(baseColors.Length, seasonTintRenderers.Length);
            for (int i = 0; i < count; i++)
            {
                Renderer renderer = seasonTintRenderers[i];
                if (renderer == null) continue;
                propertyBlock.SetColor("_Color", baseColors[i] * tint);
                renderer.SetPropertyBlock(propertyBlock);
            }
        }

        private static void SetEmission(ParticleSystem particles, float rate)
        {
            if (particles == null) return;
            ParticleSystem.EmissionModule emission = particles.emission;
            emission.rateOverTime = rate;
        }

        private float GetFogDensity(SiliconWeather mode)
        {
            if (mode == SiliconWeather.Rain) return rainFogDensity;
            if (mode == SiliconWeather.Fog) return fogFogDensity;
            if (mode == SiliconWeather.Snow) return snowFogDensity;
            return 0f;
        }

        private static float GetWeatherLightGain(SiliconWeather mode)
        {
            if (mode == SiliconWeather.Rain) return 0.58f;
            if (mode == SiliconWeather.Fog) return 0.70f;
            if (mode == SiliconWeather.Snow) return 0.82f;
            return 1f;
        }

        private static void GetSeasonProfile(SiliconSeason value, out float sunrise,
            out float sunset, out float maxElevation, out Color tint)
        {
            switch (value)
            {
                case SiliconSeason.Summer:
                    sunrise = 5f; sunset = 19f; maxElevation = 80f;
                    tint = new Color(0.94f, 1.02f, 0.90f, 1f);
                    break;
                case SiliconSeason.Autumn:
                    sunrise = 6f; sunset = 18f; maxElevation = 60f;
                    tint = new Color(1.02f, 0.91f, 0.76f, 1f);
                    break;
                case SiliconSeason.Winter:
                    sunrise = 7f; sunset = 17f; maxElevation = 45f;
                    tint = new Color(0.88f, 0.94f, 1.02f, 1f);
                    break;
                default:
                    sunrise = 6f; sunset = 18f; maxElevation = 70f;
                    tint = new Color(0.97f, 1.01f, 0.96f, 1f);
                    break;
            }
        }

        private static Vector3 Direction(float azimuthDeg, float elevationDeg)
        {
            float az = azimuthDeg * Mathf.Deg2Rad;
            float el = elevationDeg * Mathf.Deg2Rad;
            return new Vector3(
                Mathf.Sin(az) * Mathf.Cos(el),
                Mathf.Sin(el),
                Mathf.Cos(az) * Mathf.Cos(el)).normalized;
        }

        // Correlated colour temperature -> linear-ish RGB approximation. This is a
        // deterministic art-direction mapping, not a photometric calibration claim.
        private static Color ColorFromCct(float kelvin)
        {
            float temp = Mathf.Clamp(kelvin, 1000f, 12000f) / 100f;
            float red;
            float green;
            float blue;
            if (temp <= 66f)
            {
                red = 255f;
                green = 99.4708025861f * Mathf.Log(temp) - 161.1195681661f;
            }
            else
            {
                red = 329.698727446f * Mathf.Pow(temp - 60f, -0.1332047592f);
                green = 288.1221695283f * Mathf.Pow(temp - 60f, -0.0755148492f);
            }
            if (temp >= 66f) blue = 255f;
            else if (temp <= 19f) blue = 0f;
            else blue = 138.5177312231f * Mathf.Log(temp - 10f) - 305.0447927307f;
            return new Color(
                Mathf.Clamp01(red / 255f),
                Mathf.Clamp01(green / 255f),
                Mathf.Clamp01(blue / 255f), 1f);
        }
    }
}
