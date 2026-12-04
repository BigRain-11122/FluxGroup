// FluxTimeOfDay — 体素贴片街景「时间预设」：清晨 / 黄昏 / 夜晚。
// 一个预设同时驱动：全局光 + 点光、贴片材质(Flux/SpriteRelight)的太阳方向/颜色/环境光/自发光、
// 投影材质(Flux/ShadowProjector)的太阳方位/高度/影长/不透明度、后处理 Volume（调色、Bloom、暗角）。
// 编辑器与运行时都可调用 Apply()；运行时切预设：GetComponent<FluxTimeOfDay>().Apply(FluxTimeOfDayPreset.Dusk)
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Flux
{
    public enum FluxTimeOfDayPreset { Dawn, Dusk, Night }

    [System.Serializable]
    public class FluxTodPreset
    {
        public string name = "preset";

        [Header("太阳 / 材质 (Flux/SpriteRelight)")]
        [Tooltip("太阳方位角(度)：0=北(屏幕上方) 90=东(右) 180=南(下) 270=西(左)")]
        public float sunAzimuth = 240f;
        [Tooltip("太阳高度角(度)")]
        public float sunElevation = 15f;
        [ColorUsage(true, true)] public Color sunColor = new Color(1f, 0.55f, 0.25f, 1f);
        [ColorUsage(true, true)] public Color ambientColor = new Color(0.35f, 0.30f, 0.45f, 1f);
        [ColorUsage(true, true)] public Color emissiveColor = new Color(1.6f, 1.6f, 1.6f, 1f);

        [Header("Light2D")]
        public Color globalColor = Color.white;
        public float globalIntensity = 1f;
        public float lampIntensity = 2f;
        [ColorUsage(false, true)] public Color lampColor = new Color(1f, 0.86f, 0.55f, 1f);
        public float signIntensity = 1.2f;
        [ColorUsage(false, true)] public Color signColor = new Color(0.35f, 1f, 0.9f, 1f);

        [Header("投影 (Flux/ShadowProjector)")]
        [Range(0f, 1f)] public float shadowAlpha = 0.6f;
        [Range(0f, 1f)] public float shadowLength = 0.35f;

        [Header("后处理")]
        public Color colorFilter = Color.white;
        public float saturation = 0f;
        public float contrast = 0f;
        public float bloomIntensity = 0.6f;
        public float bloomThreshold = 1f;
        public float vignette = 0.3f;
    }

    [ExecuteAlways]
    public class FluxTimeOfDay : MonoBehaviour
    {
        public Light2D globalLight;
        public Light2D lampLight;
        public Light2D signLight;
        public Volume volume;
        [Tooltip("使用 Flux/SpriteRelight 材质的贴片（接收太阳方向/颜色/环境光/自发光）")]
        public Renderer[] relitSprites;
        [Tooltip("使用 Flux/ShadowProjector 材质的投影（接收太阳方位/高度/影长/不透明度）")]
        public Renderer[] shadowSprites;

        public FluxTodPreset dawn = new FluxTodPreset { name = "dawn" };
        public FluxTodPreset dusk = new FluxTodPreset { name = "dusk" };
        public FluxTodPreset night = new FluxTodPreset { name = "night" };
        public FluxTimeOfDayPreset preset = FluxTimeOfDayPreset.Dusk;

        static readonly int kSunDir = Shader.PropertyToID("_SunDir");
        static readonly int kSunColor = Shader.PropertyToID("_SunColor");
        static readonly int kAmbientColor = Shader.PropertyToID("_AmbientColor");
        static readonly int kEmissiveColor = Shader.PropertyToID("_EmissiveColor");
        static readonly int kSunAzimuth = Shader.PropertyToID("_SunAzimuth");
        static readonly int kSunElevation = Shader.PropertyToID("_SunElevation");
        static readonly int kShadowLength = Shader.PropertyToID("_ShadowLength");
        static readonly int kShadowColor = Shader.PropertyToID("_ShadowColor");

        public FluxTodPreset GetPreset(FluxTimeOfDayPreset t)
        {
            return t == FluxTimeOfDayPreset.Dawn ? dawn : t == FluxTimeOfDayPreset.Dusk ? dusk : night;
        }

        /// 太阳方向（世界空间，指向太阳）。方位角：0=北(+Z) 90=东(+X) 180=南(-Z) 270=西(-X)，高度角：0=地平线 90=天顶。
        public static Vector3 SunDirection(float azimuthDeg, float elevationDeg)
        {
            var az = azimuthDeg * Mathf.Deg2Rad;
            var el = elevationDeg * Mathf.Deg2Rad;
            return new Vector3(Mathf.Sin(az) * Mathf.Cos(el), Mathf.Sin(el), Mathf.Cos(az) * Mathf.Cos(el));
        }

        public void Apply(FluxTimeOfDayPreset t)
        {
            var p = GetPreset(t);
            preset = t;
            if (p == null) return;

            // --- Light2D
            if (globalLight != null) { globalLight.color = p.globalColor; globalLight.intensity = p.globalIntensity; }
            if (lampLight != null) { lampLight.color = p.lampColor; lampLight.intensity = p.lampIntensity; }
            if (signLight != null) { signLight.color = p.signColor; signLight.intensity = p.signIntensity; }

            // --- 贴片材质
            var sunDir = SunDirection(p.sunAzimuth, p.sunElevation);
            var done = new HashSet<Material>();
            if (relitSprites != null)
                foreach (var r in relitSprites)
                {
                    if (r == null) continue;
                    var m = r.sharedMaterial;
                    if (m == null || !done.Add(m) || !m.HasProperty(kSunDir)) continue;
                    m.SetVector(kSunDir, sunDir);
                    m.SetColor(kSunColor, p.sunColor);
                    m.SetColor(kAmbientColor, p.ambientColor);
                    m.SetColor(kEmissiveColor, p.emissiveColor);
                }
            done.Clear();
            if (shadowSprites != null)
                foreach (var r in shadowSprites)
                {
                    if (r == null) continue;
                    var m = r.sharedMaterial;
                    if (m == null || !done.Add(m) || !m.HasProperty(kSunAzimuth)) continue;
                    m.SetFloat(kSunAzimuth, p.sunAzimuth);
                    m.SetFloat(kSunElevation, p.sunElevation);
                    m.SetFloat(kShadowLength, p.shadowLength);
                    var c = m.GetColor(kShadowColor); c.a = p.shadowAlpha; m.SetColor(kShadowColor, c);
                }

            // --- 后处理
            var profile = volume != null ? volume.sharedProfile : null;
            if (profile != null)
            {
                if (profile.TryGet(out ColorAdjustments ca))
                {
                    ca.colorFilter.overrideState = true; ca.colorFilter.value = p.colorFilter;
                    ca.saturation.overrideState = true; ca.saturation.value = p.saturation;
                    ca.contrast.overrideState = true; ca.contrast.value = p.contrast;
                }
                if (profile.TryGet(out Bloom bloom))
                {
                    bloom.intensity.overrideState = true; bloom.intensity.value = p.bloomIntensity;
                    bloom.threshold.overrideState = true; bloom.threshold.value = p.bloomThreshold;
                }
                if (profile.TryGet(out Vignette vg))
                {
                    vg.intensity.overrideState = true; vg.intensity.value = p.vignette;
                }
            }
        }

        void OnEnable() { Apply(preset); }
        void OnValidate() { if (isActiveAndEnabled) Apply(preset); }

        [ContextMenu("应用：清晨")] public void ApplyDawn() { Apply(FluxTimeOfDayPreset.Dawn); }
        [ContextMenu("应用：黄昏")] public void ApplyDusk() { Apply(FluxTimeOfDayPreset.Dusk); }
        [ContextMenu("应用：夜晚")] public void ApplyNight() { Apply(FluxTimeOfDayPreset.Night); }
    }
}
