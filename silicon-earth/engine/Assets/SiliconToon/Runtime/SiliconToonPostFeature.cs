// 硅基世界原创实现，2026-12-09。
// SiliconToon 卡通后处理 Renderer Feature（URP 14.2 / 团结 2022.3.62t19）。
// 关键口径：
//  1) 本工程 m_EnableRenderGraph=0 → 走经典 Execute(ScriptableRenderContext, ref RenderingData)；
//  2) 全屏 blit 用 cameraColorTargetHandle + Blitter.BlitCameraTexture（RTHandle 路径）；
//  3) 挂载点 AfterRenderingPostProcessing —— 在 URP 内置 Tonemap/Bloom/DoF 之后做卡通收口；
//  4) **自带 fallback 参数**：Volume 组件缺失（打包剥离、配置漏挂、并行改坏）时仍按 fallback 出效果，
//     而不是静默什么都不做。Volume 存在则以其为准（美术可调）。
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SiliconEarth.Rendering
{
    public sealed class SiliconToonPostFeature : ScriptableRendererFeature
    {
        [Tooltip("留空则自动查找 Hidden/SiliconToon/Post。")]
        [SerializeField] private Shader postShader;

        [Header("Fallback（无 Volume 时生效）")]
        [SerializeField] private float fbStrength = 1f;
        [SerializeField] private int fbBands = 5;
        [SerializeField] private float fbBandSoftness = 0.02f;
        [SerializeField] private float fbBandStrength = 0.55f;
        [SerializeField] private float fbTintStrength = 0.5f;
        [SerializeField] private float fbLift = 0.04f;
        [SerializeField] private float fbFogDensity = 0.06f;
        [SerializeField] private float fbFogStart = 60f;
        [SerializeField] private float fbFogFalloff = 0.06f;
        [SerializeField] private float fbCa = 0f;
        [SerializeField] private float fbGrain = 0f;
        [SerializeField] private float fbVignette = 0.12f;

        // 仅供 batchmode 像素对照（SiToonPostProof）与故障排查：true 时完全不 yolo 执行，
        // 用于生成"后处理关"的对照画面。生产流程不设置它。
        public static bool DebugDisableAll = false;

        // 仅供像素对照：true 时忽略 Volume（含 URP 默认 Volume），强制用 fallback 参数，
        // 这样预设之间的差异才可见（默认 Volume 存在时会把 fallback 完全盖住）。
        public static bool DebugForceFallback = false;

        private Material _material;
        private SiliconToonPostPass _pass;

        public override void Create()
        {
            if (postShader == null)
                postShader = Shader.Find("Hidden/SiliconToon/Post");

            _pass = new SiliconToonPostPass
            {
                renderPassEvent = RenderPassEvent.AfterRenderingPostProcessing
            };
        }

        public override void AddRenderPasses(ScriptableRenderer renderer, ref RenderingData renderingData)
        {
            if (DebugDisableAll) return;
            if (postShader == null || !postShader.isSupported) return;

            var cameraType = renderingData.cameraData.cameraType;
            if (cameraType == CameraType.Preview || cameraType == CameraType.Reflection) return;

            var volume = VolumeManager.instance.stack.GetComponent<SiliconToonPostVolume>();
            if (DebugForceFallback) volume = null;
            // Volume 存在但被显式关掉 → 尊重美术的关闭意图。
            if (volume != null && !volume.IsActive()) return;

            if (_material == null)
                _material = CoreUtils.CreateEngineMaterial(postShader);

            _pass.Setup(_material, volume, this);
            renderer.EnqueuePass(_pass);
        }

        // 像素对照用预设（day/dusk/night/ultra）。写进 fallback 字段，Pass 每帧读取。
        public void SetProofPreset(int preset)
        {
            fbStrength = 1f; fbBands = 5; fbBandSoftness = 0.02f; fbBandStrength = 0.55f;
            fbTintStrength = 0.45f; fbLift = 0.03f; fbFogDensity = 0.06f; fbFogStart = 60f;
            fbCa = 0f; fbGrain = 0f; fbVignette = 0.14f;
            if (preset == 1) { fbTintStrength = 0.62f; fbLift = 0.06f; fbFogDensity = 0.12f; fbFogStart = 35f; fbVignette = 0.20f; }
            else if (preset == 2) { fbTintStrength = 0.60f; fbLift = 0.085f; fbFogDensity = 0.14f; fbFogStart = 25f; fbVignette = 0.24f; }
            else if (preset == 3) { fbTintStrength = 0.60f; fbLift = 0.085f; fbFogDensity = 0.30f; fbFogStart = 10f; fbCa = 0.6f; fbGrain = 0.02f; fbVignette = 0.24f; }
        }

        internal void ApplyFallback(Material m)
        {
            if (m == null) return;
            m.SetFloat(IDs.Strength, fbStrength);
            m.SetFloat(IDs.Bands, fbBands);
            m.SetFloat(IDs.BandSoftness, fbBandSoftness);
            m.SetFloat(IDs.BandStrength, fbBandStrength);
            m.SetColor(IDs.ShadowTint, new Color(0.90f, 0.95f, 1.08f, 1f));
            m.SetColor(IDs.HighlightTint, new Color(1.06f, 1.02f, 0.96f, 1f));
            m.SetFloat(IDs.TintStrength, fbTintStrength);
            m.SetFloat(IDs.Contrast, 1f);
            m.SetFloat(IDs.Saturation, 1f);
            m.SetFloat(IDs.Lift, fbLift);
            m.SetFloat(IDs.Ca, fbCa);
            m.SetFloat(IDs.Vignette, fbVignette);
            m.SetFloat(IDs.Grain, fbGrain);
            m.SetColor(IDs.FogColor, new Color(0.80f, 0.86f, 0.95f, 1f));
            m.SetFloat(IDs.FogDensity, fbFogDensity);
            m.SetFloat(IDs.FogHeight, 0f);
            m.SetFloat(IDs.FogFalloff, fbFogFalloff);
            m.SetFloat(IDs.FogStart, fbFogStart);
        }

        private static class IDs
        {
            public static readonly int Strength = Shader.PropertyToID("_SiStrength");
            public static readonly int Bands = Shader.PropertyToID("_SiBands");
            public static readonly int BandSoftness = Shader.PropertyToID("_SiBandSoftness");
            public static readonly int BandStrength = Shader.PropertyToID("_SiBandStrength");
            public static readonly int ShadowTint = Shader.PropertyToID("_SiShadowTint");
            public static readonly int HighlightTint = Shader.PropertyToID("_SiHighlightTint");
            public static readonly int TintStrength = Shader.PropertyToID("_SiTintStrength");
            public static readonly int Contrast = Shader.PropertyToID("_SiContrast");
            public static readonly int Saturation = Shader.PropertyToID("_SiSaturation");
            public static readonly int Lift = Shader.PropertyToID("_SiLift");
            public static readonly int Ca = Shader.PropertyToID("_SiCa");
            public static readonly int Vignette = Shader.PropertyToID("_SiVignette");
            public static readonly int Grain = Shader.PropertyToID("_SiGrain");
            public static readonly int FogColor = Shader.PropertyToID("_SiFogColor");
            public static readonly int FogDensity = Shader.PropertyToID("_SiFogDensity");
            public static readonly int FogHeight = Shader.PropertyToID("_SiFogHeight");
            public static readonly int FogFalloff = Shader.PropertyToID("_SiFogFalloff");
            public static readonly int FogStart = Shader.PropertyToID("_SiFogStart");
        }

        protected override void Dispose(bool disposing)
        {
            _pass?.Dispose();
            if (_material != null)
            {
                CoreUtils.Destroy(_material);
                _material = null;
            }
        }
    }

    internal sealed class SiliconToonPostPass : ScriptableRenderPass
    {
        private const string Tag = "SiToonPost";
        private Material _material;
        private SiliconToonPostVolume _volume;
        private SiliconToonPostFeature _feature;
        private RTHandle _tmpColor;
        private static readonly int BlitTextureId = Shader.PropertyToID("_BlitTexture");

        public void Setup(Material material, SiliconToonPostVolume volume, SiliconToonPostFeature feature)
        {
            _material = material;
            _volume = volume;
            _feature = feature;
        }

        public override void OnCameraSetup(CommandBuffer cmd, ref RenderingData renderingData)
        {
            ConfigureInput(ScriptableRenderPassInput.Color | ScriptableRenderPassInput.Depth);
        }

        public override void Execute(ScriptableRenderContext context, ref RenderingData renderingData)
        {
            if (_material == null) return;

            ref var cameraData = ref renderingData.cameraData;
            var source = cameraData.renderer.cameraColorTargetHandle;
            if (source == null || !source.rt) return;

            var desc = cameraData.cameraTargetDescriptor;
            desc.depthBufferBits = 0;
            desc.msaaSamples = 1;
            desc.useMipMap = false;
            desc.autoGenerateMips = false;

            RenderingUtils.ReAllocateIfNeeded(ref _tmpColor, desc, FilterMode.Bilinear,
                TextureWrapMode.Clamp, name: "_SiToonPostColor");

            if (_volume != null) _volume.Apply(_material);
            else _feature?.ApplyFallback(_material);

            var cmd = CommandBufferPool.Get(Tag);
            cmd.SetGlobalTexture(BlitTextureId, source);
            Blitter.BlitCameraTexture(cmd, source, _tmpColor, _material, 0);
            Blitter.BlitCameraTexture(cmd, _tmpColor, source);
            context.ExecuteCommandBuffer(cmd);
            cmd.Clear();
            CommandBufferPool.Release(cmd);
        }

        public void Dispose()
        {
            _tmpColor?.Release();
            _tmpColor = null;
        }
    }
}
