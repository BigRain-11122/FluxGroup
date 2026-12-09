// 硅基世界原创水下控制（2026-12-09，B1 clean-room）。
// 版权：silicon earth 原创。只借鉴“相机入水→水线/雾/焦散/从水下看水面”的功能目标；
// 实现为我方自研：程序噪声焦散（无贴图）、色阶化深度雾、全局 _SiUnderwater* 契约。
// 不复制任何商业资产代码、变量名、常量、GUID。
using UnityEngine;

namespace SiliconEarth.Water
{
    [DisallowMultipleComponent]
    public sealed class SiUnderwater : MonoBehaviour
    {
        [Tooltip("水面世界高度；相机低于此高度视为水下")]
        public float waterLevel = 0f;
        [Tooltip("水下雾最大深度（米）")]
        [Min(0.1f)] public float fogDepth = 12f;
        [Tooltip("焦散强度（色阶化程序噪声）")]
        [Range(0f, 2f)] public float causticsStrength = 1f;
        [Tooltip("焦散滚动速度")]
        public Vector2 causticsFlow = new Vector2(0.05f, 0.03f);
        [Tooltip("水下冷色调")]
        public Color underwaterTint = new Color(0.18f, 0.42f, 0.52f, 1f);
        [Tooltip("入水/出水过渡秒数")]
        [Min(0.01f)] public float transitionSeconds = 0.3f;

        private static readonly int SID_Active = Shader.PropertyToID("_SiUnderwaterActive");
        private static readonly int SID_Depth = Shader.PropertyToID("_SiUnderwaterDepth");
        private static readonly int SID_Caustics = Shader.PropertyToID("_SiUnderwaterCaustics");
        private static readonly int SID_Flow = Shader.PropertyToID("_SiUnderwaterFlow");
        private static readonly int SID_Tint = Shader.PropertyToID("_SiUnderwaterTint");
        private static readonly int SID_Line = Shader.PropertyToID("_SiWaterLineY");

        private Camera _cam;
        private float _amount;

        public bool IsUnderwater => _amount > 0.5f;

        private void Awake()
        {
            _cam = GetComponent<Camera>();
        }

        private void OnDisable()
        {
            // Clear ALL underwater globals, not just active: leftover depth/caustics values
            // kept tinting the scene after the component was disabled or removed.
            Shader.SetGlobalFloat(SID_Active, 0f);
            Shader.SetGlobalFloat("_SiUnderwaterDepth", 0f);
            Shader.SetGlobalFloat("_SiUnderwaterCaustics", 0f);
        }

        private void Update()
        {
            if (_cam == null) _cam = GetComponent<Camera>();
            if (_cam == null) return;

            float depth = waterLevel - _cam.transform.position.y;
            bool below = depth > 0f;
            float target = below ? 1f : 0f;
            _amount = Mathf.MoveTowards(_amount, target, Time.deltaTime / Mathf.Max(0.01f, transitionSeconds));

            float normalizedDepth = Mathf.Clamp01(depth / Mathf.Max(0.1f, fogDepth));
            float caustics = below ? causticsStrength * (1f - normalizedDepth * 0.6f) : 0f;

            Shader.SetGlobalFloat(SID_Active, _amount);
            Shader.SetGlobalFloat(SID_Depth, Mathf.Max(0f, depth));
            Shader.SetGlobalFloat(SID_Caustics, caustics * _amount);
            Shader.SetGlobalVector(SID_Flow, new Vector4(causticsFlow.x, causticsFlow.y, Time.time, 0f));
            Shader.SetGlobalColor(SID_Tint, underwaterTint);
            Shader.SetGlobalFloat(SID_Line, waterLevel);
        }
    }
}
