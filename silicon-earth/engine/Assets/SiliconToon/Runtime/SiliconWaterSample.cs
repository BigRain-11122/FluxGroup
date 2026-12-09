// 硅基世界原创贴水/浮力组件（2026-12-08）。
// 版权：硅基世界原创实现。功能=从 SiliconWaveState 采样波高与法线，驱动漂浮物；
// API 与算法为我方自研，不引用任何商业资产类型或变量名。
using UnityEngine;

namespace SiliconEarth.Water
{
    [DisallowMultipleComponent]
    public sealed class SiliconWaterSample : MonoBehaviour
    {
        [Tooltip("我方波浪状态；不填则运行时查找场景中第一个 SiliconWaveField")]
        public SiliconWaveField waveField;
        [Tooltip("基准水面高度")]
        public float waterLevel = 0f;
        [Tooltip("跟随波面起伏的强度 [0,1]")]
        [Range(0f, 1f)] public float followStrength = 1f;
        [Tooltip("跟随波面法线倾斜的强度 [0,1]")]
        [Range(0f, 1f)] public float tiltStrength = 0.5f;
        [Tooltip("动态材质：每次采样前刷新全局")]
        public bool refreshGlobals = true;

        private float _nextFieldLookup;
        private Vector3 _basePosition;
        private Quaternion _baseRotation;

        private void Awake()
        {
            _basePosition = transform.position;
            _baseRotation = transform.rotation;
        }

        private void Update()
        {
            // Retry at most every 2s instead of scanning the scene every frame forever when
            // there is no wave field present.
            if (waveField == null)
            {
                if (Time.unscaledTime < _nextFieldLookup) return;
                _nextFieldLookup = Time.unscaledTime + 2f;
                waveField = FindObjectOfType<SiliconWaveField>();
                if (waveField == null) return;
            }

            if (refreshGlobals) waveField.state.ApplyToGlobal();

            Vector3 p = transform.position;
            if (!waveField.state.CanReach(p, waterLevel)) return;

            float h = waveField.state.SampleHeight(p, Time.time, out Vector3 normal);
            // Follow the object's CURRENT XZ, not its spawn point. Using _basePosition here
            // snapped any moving floating object back to where it was created.
            Vector3 targetPos = transform.position;
            targetPos.y = waterLevel + h * followStrength;
            transform.position = Vector3.Lerp(transform.position, targetPos, 0.35f);

            if (tiltStrength > 0f)
            {
                Quaternion tilt = Quaternion.FromToRotation(Vector3.up, Vector3.Lerp(Vector3.up, normal, tiltStrength));
                transform.rotation = Quaternion.Slerp(transform.rotation, tilt * _baseRotation, 0.2f);
            }
        }
    }
}
