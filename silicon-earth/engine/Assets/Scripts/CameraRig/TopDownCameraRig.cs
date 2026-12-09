// 硅基世界俯视角相机（2026-12-08）。
// 三档：总览 50°/320m、区景 55°/110m、实体 60°/24m；FOV 45°，默认锁北向。
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SiliconEarth.CameraRig
{
    [RequireComponent(typeof(Camera))]
    [DisallowMultipleComponent]
    public sealed class TopDownCameraRig : MonoBehaviour
    {
        public enum Framing { Overview = 0, District = 1, Entity = 2 }

        [Header("取景档")]
        public Framing framing = Framing.District;
        public Vector3 target = Vector3.zero;
        public bool lockNorth = true;

        [Header("透视")]
        public float fov = 45f;
        [Tooltip("默认关：超宽屏保纵向、多看到两侧；开启后才会压缩垂直 FOV 以限制横向视野")]
        public bool clampHorizontal = false;
        public float maxHorizontalFov = 90f;

        [Header("正交备选")]
        public bool orthographic = false;

        [Header("阴影随取景档（L0 远景覆盖不足时用烘焙 AO 补）")]
        public bool applyShadowDistance = true;
        public float[] shadowDistanceByFraming = { 250f, 150f, 60f };
        public bool overviewBakedAO = true;

        private Camera _camera;
        private static readonly float[] Pitch = { 50f, 55f, 60f };
        private static readonly float[] Height = { 320f, 110f, 24f };
        private static readonly float[] OrthoSize = { 160f, 55f, 12f };

        private void Awake() { _camera = GetComponent<Camera>(); Apply(); }
        private void OnValidate() { if (_camera == null) _camera = GetComponent<Camera>(); Apply(); }

        public void SetFraming(Framing value) { framing = value; Apply(); }

        public void Apply()
        {
            if (_camera == null) _camera = GetComponent<Camera>();
            if (_camera == null) return;
            int i = Mathf.Clamp((int)framing, 0, 2);
            float pitch = Pitch[i];
            float height = Height[i];
            float yaw = lockNorth ? 0f : transform.eulerAngles.y;
            _camera.orthographic = orthographic;
            if (orthographic)
            {
                _camera.orthographicSize = OrthoSize[i];
            }
            else
            {
                ApplyWideFov(_camera);
            }
            if (applyShadowDistance && shadowDistanceByFraming != null && shadowDistanceByFraming.Length > 0)
            {
                float d = shadowDistanceByFraming[Mathf.Clamp(i, 0, shadowDistanceByFraming.Length - 1)];
                QualitySettings.shadowDistance = d;
                var urp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
                if (urp == null) urp = QualitySettings.renderPipeline as UniversalRenderPipelineAsset;
                if (urp != null) urp.shadowDistance = d;
            }

            float distance = height / Mathf.Max(0.01f, Mathf.Sin(pitch * Mathf.Deg2Rad));
            Quaternion rotation = Quaternion.Euler(pitch, yaw, 0f);
            transform.SetPositionAndRotation(target - rotation * Vector3.forward * distance, rotation);
        }

        private void ApplyWideFov(Camera cam)
        {
            cam.fieldOfView = fov;
            if (!clampHorizontal) return;
            float aspect = cam.aspect;
            float horizontal = 2f * Mathf.Atan(Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad) * aspect) * Mathf.Rad2Deg;
            if (horizontal <= maxHorizontalFov) return;
            float maxHalf = maxHorizontalFov * 0.5f * Mathf.Deg2Rad;
            float vertical = 2f * Mathf.Atan(Mathf.Tan(maxHalf) / Mathf.Max(0.01f, aspect)) * Mathf.Rad2Deg;
            cam.fieldOfView = Mathf.Clamp(vertical, 20f, fov);
        }
    }
}
