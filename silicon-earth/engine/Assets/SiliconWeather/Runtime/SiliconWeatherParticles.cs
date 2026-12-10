// 硅基世界原创实现，2026-12-08。天气粒子：程序化雨/雪，随天气权重启停，跟随相机。
using UnityEngine;

namespace SiliconEarth.Weather
{
    [RequireComponent(typeof(SiliconWeatherSystem))]
    public sealed class SiliconWeatherParticles : MonoBehaviour, ISiWeatherEffect
    {
        public float followHeight = 18f;
        public int maxRainParticles = 6000;
        public int maxSnowParticles = 4000;

        private SiliconWeatherSystem _system;
        private ParticleSystem _rain;
        private ParticleSystem _snow;

        private SiliconAtmosphereHost _atmoHost;
        private SiWorldAtmosphere _world;
        private bool _busBound;
        private Camera _cam;

        private void Awake()
        {
            _system = GetComponent<SiliconWeatherSystem>();
            _atmoHost = FindObjectOfType<SiliconAtmosphereHost>();
            _rain = CreateRain();
            _snow = CreateSnow();
        }

        // Start runs after every Awake, so the atmosphere host is guaranteed to exist by now
        // even if component add order put the particles first.
        private void Start()
        {
            if (_atmoHost == null) _atmoHost = FindObjectOfType<SiliconAtmosphereHost>();
            BindWorldBus();
        }

        private void OnDisable()
        {
            if (_world != null && _busBound) _world.Fx.Unregister(this);
            _busBound = false;
        }

        private void BindWorldBus()
        {
            if (_busBound) return;
            if (_world == null) _world = FindObjectOfType<SiWorldAtmosphere>();
            if (_world == null) return;
            _world.Fx.Register(this);
            _busBound = true;
        }

        /// <summary>统一 FX 权重契约：总线给什么就表现什么，不自己读另一套天气源。</summary>
        public void ApplyWeather(SiWeatherWeights weights)
        {
            SetRate(_rain, Mathf.RoundToInt((weights.rain + weights.storm * 0.8f) * 2200f));
            SetRate(_snow, Mathf.RoundToInt(weights.snow * 900f));
        }

        private void Update()
        {
            // 世界权威路径已由总线驱动；未接到权威时才回退旧宿主，避免两个源互相盖。
            if (!_busBound) BindWorldBus();
            FollowCamera();
            if (_busBound) return;
            // Prefer the new SiliconAtmosphere kernel (what the main scene actually runs);
            // fall back to the legacy SiliconWeatherSystem for old scenes. Before this, the
            // particles only ever read the legacy system, which the main scene never had —
            // so rain/snow particles never appeared in game.
            float rain = 0f, snow = 0f, storm = 0f;
            var host = _atmoHost;
            if (host != null && host.Atmosphere != null)
            {
                var w = host.Atmosphere.Current;
                rain = w.rain; snow = w.snow; storm = w.storm;
            }
            else if (_system != null)
            {
                var w = _system.States.Current;
                rain = w.rain; snow = w.snow; storm = w.storm;
            }
            else return;

            SetRate(_rain, Mathf.RoundToInt(rain * 2200f + storm * 1800f));
            SetRate(_snow, Mathf.RoundToInt(snow * 900f));
        }

        // Cache Camera.main: it is a tag lookup under the hood and was called every frame.
        private void FollowCamera()
        {
            if (_cam == null) _cam = Camera.main;
            if (_cam != null)
                transform.position = _cam.transform.position + Vector3.up * followHeight;
        }

        private ParticleSystem CreateRain()
        {
            var ps = CreateSystem("Rain", new Color(0.62f, 0.72f, 0.9f, 0.55f), 26f, 1.1f, 0.018f, new Vector3(48f, 1f, 48f), maxRainParticles);
            var main = ps.main;
            main.startRotation = 0f;
            var shape = ps.shape;
            shape.rotation = new Vector3(90f, 0f, 0f);
            return ps;
        }

        private ParticleSystem CreateSnow()
        {
            var ps = CreateSystem("Snow", new Color(0.95f, 0.97f, 1f, 0.8f), 2.2f, 8f, 0.055f, new Vector3(64f, 1f, 64f), maxSnowParticles);
            ps.GetComponent<ParticleSystemRenderer>().renderMode = ParticleSystemRenderMode.Billboard;
            var noise = ps.noise;
            noise.enabled = true;
            noise.strength = 0.35f;
            noise.frequency = 0.4f;
            return ps;
        }

        private ParticleSystem CreateSystem(string name, Color color, float speed, float life, float size, Vector3 box, int max)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            var ps = go.AddComponent<ParticleSystem>();
            var main = ps.main;
            main.startColor = color;
            main.startSpeed = speed;
            main.startLifetime = life;
            main.startSize = size;
            main.maxParticles = max;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.gravityModifier = 0f;

            var emission = ps.emission;
            emission.rateOverTime = 0f;

            var shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Box;
            shape.scale = box;

            var renderer = go.GetComponent<ParticleSystemRenderer>();
            renderer.material = MakeMaterial(color);
            renderer.renderMode = ParticleSystemRenderMode.Stretch;
            renderer.velocityScale = 0.02f;
            ps.Play();
            return ps;
        }

        private static Material MakeMaterial(Color color)
        {
            var shader = Shader.Find("Universal Render Pipeline/Particles/Unlit");
            if (shader == null) shader = Shader.Find("Particles/Standard Unlit");
            var m = new Material(shader);
            m.color = color;
            if (m.HasProperty("_BaseColor")) m.SetColor("_BaseColor", color);
            return m;
        }

        private static void SetRate(ParticleSystem ps, int rate)
        {
            if (ps == null) return;
            var emission = ps.emission;
            emission.rateOverTime = rate;
            if (rate > 0 && !ps.isPlaying) ps.Play();
            if (rate == 0 && ps.isPlaying) ps.Stop(true, ParticleSystemStopBehavior.StopEmitting);
        }
    }
}
