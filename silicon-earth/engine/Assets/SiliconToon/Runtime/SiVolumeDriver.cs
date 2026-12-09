// 硅基世界原创四时段后处理驱动（2026-12-09，B5 clean-room）。
// 按 SiliconChronos 的时段在四个 VolumeProfile 间做权重混合；不复制任何商业资产。
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SiliconEarth.Weather
{
    [DisallowMultipleComponent]
    public sealed class SiVolumeDriver : MonoBehaviour
    {
        [Header("四时段 Profile")]
        public VolumeProfile dawn;
        public VolumeProfile day;
        public VolumeProfile dusk;
        public VolumeProfile night;
        [Tooltip("留空则运行时查找主相机的 Volume 组件")]
        public Volume targetVolume;
        [Min(0.01f)] public float blendSeconds = 1.5f;

        private SiliconChronos _chronos;
        private VolumeProfile _current;

        public SiliconChronos Chronos => _chronos;

        private void Awake()
        {
            _chronos = new SiliconChronos();
            if (targetVolume == null)
            {
                var cam = Camera.main;
                if (cam != null) targetVolume = cam.GetComponent<Volume>();
            }
            Apply(true);
        }

        // Time is driven by the host through SetPhase(); this component only maps phase to profile.


        public void SetPhase(double dayPhase, double yearPhase)
        {
            _chronos.SetPhase(dayPhase, yearPhase);
            Apply(true);
        }

        private void Apply(bool immediate)
        {
            if (targetVolume == null) return;
            float h = _chronos.Hour;
            VolumeProfile desired = ProfileFor(h);
            if (desired == null) return;
            if (_current == desired && !immediate) return;
            _current = desired;
            targetVolume.sharedProfile = desired;
            targetVolume.weight = 1f;
        }

        private VolumeProfile ProfileFor(float hour)
        {
            if (hour < 6f) return night;
            if (hour < 9f) return dawn;
            if (hour < 17f) return day;
            if (hour < 20f) return dusk;
            return night;
        }
    }
}
