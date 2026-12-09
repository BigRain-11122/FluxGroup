// 硅基世界原创气候视觉桥（2026-12-09，B4 clean-room）。
// 把 SiliconAtmosphere 的 snowCover/wetness 气候链数据写到 _SW_SnowCover/_SW_Wetness2 全局，
// 供 SiliconToon/Ground 做雪覆盖与湿地面视觉。不持有第三方类型；不改旧 SiliconWeatherSystem。
using UnityEngine;

namespace SiliconEarth.Weather
{
    [DisallowMultipleComponent]
    public sealed class SiClimateVisualBridge : MonoBehaviour
    {
        [Tooltip("直接引用 SiliconAtmosphere 宿主；留空则运行时查找场景中的组件")]
        public SiliconAtmosphere atmosphere;
        public bool autoUpdate = true;

        private static readonly int SID_SnowCover = Shader.PropertyToID("_SW_SnowCover");
        private static readonly int SID_Wetness = Shader.PropertyToID("_SW_Wetness2");

        private void Awake() { Apply(); }
        private void Update() { if (autoUpdate) Apply(); }

        // SiliconAtmosphere is a pure C# object; host must inject it explicitly.
        public void SetAtmosphere(SiliconAtmosphere source) { atmosphere = source; Apply(); }

        public void Apply()
        {
            if (atmosphere == null) return;
            Shader.SetGlobalFloat(SID_SnowCover, Mathf.Clamp01(atmosphere.SnowCover));
            Shader.SetGlobalFloat(SID_Wetness, Mathf.Clamp01(atmosphere.Wetness));
        }
    }
}
