// 硅基世界原创水体场（2026-12-08）：波浪状态的场景宿主 + 全局同步。
using UnityEngine;

namespace SiliconEarth.Water
{
    [DisallowMultipleComponent]
    public sealed class SiliconWaveField : MonoBehaviour
    {
        public SiliconWaveState state = new SiliconWaveState();
        public bool applyEveryFrame = true;

        private static SiliconWaveField _active;

        public static SiliconWaveField Active => _active;

        private void OnEnable()
        {
            _active = this;
            state.ApplyToGlobal();
        }

        private void OnDisable()
        {
            if (_active == this) _active = null;
        }

        private void Update()
        {
            if (applyEveryFrame) state.ApplyToGlobal();
        }
    }
}
