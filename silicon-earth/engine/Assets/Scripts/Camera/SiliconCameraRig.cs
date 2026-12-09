// 硅基世界原创
// 运行时摄像机策略（CAMERA-STRATEGY-v1）：五模式=大世界俯瞰(正交)/城市(透视跟随)/室内(透视近+遮挡淡化)/近景(透视人像)/建造(正交)。
// 固定北朝上、垂直FOV、超宽保纵向。仅用 Unity 标准库。
using System.Collections.Generic;
using UnityEngine;

namespace SiliconEarth.CameraRig
{
    public enum SiliconCameraMode { Macro = 0, City = 1, Interior = 2, CloseUp = 3, Build = 4 }

    [DisallowMultipleComponent]
    public class SiliconCameraRig : MonoBehaviour
    {
        public SiliconCameraMode mode = SiliconCameraMode.City;
        public Transform followTarget;
        public float yawDegrees = 0f;

        [Header("城市 City（透视跟随·主玩法）")]
        public float cityPitchNear = 46f; public float cityFovNear = 30f;
        public float cityPitchMid = 56f;  public float cityFovMid = 34f;
        public float cityPitchFar = 64f;  public float cityFovFar = 32f;
        public float cityMinDist = 8f; public float cityMaxDist = 90f; public float cityStartDist = 26f;

        [Header("大世界俯瞰 Macro（正交总览）")]
        public float macroPitch = 90f;
        public float macroOrthoMin = 60f; public float macroOrthoMax = 400f;

        [Header("室内 Interior（透视近+遮挡淡化）")]
        public float interiorPitch = 52f; public float interiorFov = 40f; public float interiorDist = 10f;

        [Header("近景 CloseUp（人像·长焦压缩）")]
        public float closePitch = 42f; public float closeFov = 26f; public float closeDist = 4f;

        [Header("建造 Build（正交）")]
        public float buildOrthoSize = 30f;

        [Header("跟随 / 遮挡")]
        public float followLerp = 6f;
        public LayerMask occluderMask;
        public bool fadeOccluders = true;

        Camera cam;
        float cityDist;
        float macroSize;
        Vector3 smoothTarget;
        readonly HashSet<Renderer> hidden = new HashSet<Renderer>();

        void Awake()
        {
            cam = GetComponent<Camera>();
            if (cam == null) cam = gameObject.AddComponent<Camera>();
            cam.nearClipPlane = 0.3f;
            cam.farClipPlane = 2000f;
            cam.fieldOfView = cityFovMid;
            cityDist = Mathf.Clamp(cityStartDist, cityMinDist, cityMaxDist);
            macroSize = Mathf.Clamp(200f, macroOrthoMin, macroOrthoMax);
            smoothTarget = CurrentTarget();
            Apply();
        }

        Vector3 CurrentTarget()
        {
            if (followTarget != null) return followTarget.position;
            return Vector3.zero;
        }

        public void SetMode(SiliconCameraMode m) { mode = m; Apply(); }

        public void SetZoom01(float zoom01)
        {
            float t = Mathf.Clamp01(zoom01);
            cityDist = Mathf.Lerp(cityMaxDist, cityMinDist, t);
            macroSize = Mathf.Lerp(macroOrthoMax, macroOrthoMin, t);
        }

        void LateUpdate()
        {
            smoothTarget = Vector3.Lerp(smoothTarget, CurrentTarget(), Mathf.Clamp01(followLerp * Time.deltaTime));
            Apply();
            UpdateOcclusion();
        }

        void Apply()
        {
            if (cam == null) return;
            Vector3 t = smoothTarget;
            switch (mode)
            {
                case SiliconCameraMode.Macro:
                    PlaceOrtho(t, macroPitch, macroSize);
                    break;
                case SiliconCameraMode.Build:
                    PlaceOrtho(t, 90f, buildOrthoSize);
                    break;
                case SiliconCameraMode.City:
                {
                    float k = Mathf.InverseLerp(cityMaxDist, cityMinDist, cityDist);
                    float pitch;
                    float fov;
                    if (k >= 0.5f) { float a = (k - 0.5f) * 2f; pitch = Mathf.Lerp(cityPitchMid, cityPitchNear, a); fov = Mathf.Lerp(cityFovMid, cityFovNear, a); }
                    else { float a = k * 2f; pitch = Mathf.Lerp(cityPitchFar, cityPitchMid, a); fov = Mathf.Lerp(cityFovFar, cityFovMid, a); }
                    PlacePersp(t + new Vector3(0f, 1.2f, 0f), pitch, fov, cityDist);
                    break;
                }
                case SiliconCameraMode.Interior:
                    PlacePersp(t + new Vector3(0f, 1.2f, 0f), interiorPitch, interiorFov, interiorDist);
                    break;
                case SiliconCameraMode.CloseUp:
                    PlacePersp(t + new Vector3(0f, 1.6f, 0f), closePitch, closeFov, closeDist);
                    break;
            }
        }

        void PlacePersp(Vector3 focus, float pitch, float fov, float dist)
        {
            cam.orthographic = false;
            cam.fieldOfView = fov;
            Quaternion rot = Quaternion.Euler(pitch, yawDegrees, 0f);
            Vector3 fwd = rot * Vector3.forward;
            transform.rotation = rot;
            transform.position = focus - fwd * dist;
        }

        void PlaceOrtho(Vector3 focus, float pitch, float size)
        {
            cam.orthographic = true;
            cam.orthographicSize = size;
            Quaternion rot = Quaternion.Euler(pitch, yawDegrees, 0f);
            Vector3 fwd = rot * Vector3.forward;
            transform.rotation = rot;
            transform.position = focus - fwd * 300f; // 正交下距离不影响大小，拉高避免穿近裁
        }

        void UpdateOcclusion()
        {
            foreach (Renderer r0 in hidden) { if (r0 != null) r0.enabled = true; }
            hidden.Clear();
            if (!fadeOccluders || mode != SiliconCameraMode.Interior || cam == null || cam.orthographic) return;
            Vector3 focus = smoothTarget + new Vector3(0f, 1.2f, 0f);
            Vector3 dir = focus - transform.position;
            float len = dir.magnitude;
            if (len < 0.01f) return;
            RaycastHit[] hits = Physics.RaycastAll(transform.position, dir / len, len, occluderMask);
            for (int i = 0; i < hits.Length; i++)
            {
                Collider col = hits[i].collider;
                if (col == null) continue;
                Renderer r = col.GetComponent<Renderer>();
                if (r != null && !hidden.Contains(r)) { r.enabled = false; hidden.Add(r); }
            }
        }
    }
}
