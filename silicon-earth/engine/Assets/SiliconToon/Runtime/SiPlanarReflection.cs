// 硅基世界原创平面反射（2026-12-09，C7 clean-room）。
// 版权：silicon earth 原创。功能对标官网 Planar Reflections；实现为我方自研：
// 镜像相机 + 独立 RT + 全局纹理/矩阵契约；不复制任何商业资产代码。
using UnityEngine;
using UnityEngine.Rendering;

namespace SiliconEarth.Water
{
    [DisallowMultipleComponent]
    public sealed class SiPlanarReflection : MonoBehaviour
    {
        [Tooltip("目标水面高度（世界 Y）")]
        public float waterLevel = 0f;
        [Tooltip("反射纹理尺寸；按画质档调")]
        public Vector2Int textureSize = new Vector2Int(1024, 1024);
        [Range(0f, 1f)] public float reflectionStrength = 0.5f;
        [Tooltip("是否启用；低画质关")]
        public bool enabledReflection = true;

        private Camera _mirrorCamera;
        private Camera _srcCam; // cached Camera.main (tag lookup if fetched every frame)
        private RenderTexture _rt;
        private static readonly int SID_Tex = Shader.PropertyToID("_SiReflectionTex");
        private static readonly int SID_Strength = Shader.PropertyToID("_SiReflectionStrength");

        private void OnEnable()
        {
            Setup();
        }

        private void OnDisable()
        {
            // DestroyImmediate is illegal at runtime; pick the right call per mode and null
            // the references so a later enable recreates cleanly instead of leaking.
            if (_mirrorCamera != null) DestroyObj(_mirrorCamera.gameObject);
            if (_rt != null) { _rt.Release(); DestroyObj(_rt); }
            _mirrorCamera = null;
            _rt = null;
            Shader.SetGlobalTexture(SID_Tex, null);
            Shader.SetGlobalFloat(SID_Strength, 0f);
        }

        private static void DestroyObj(Object o)
        {
            if (o == null) return;
            if (Application.isPlaying) Destroy(o); else DestroyImmediate(o);
        }

        private void Setup()
        {
            if (!enabledReflection) return;
            // Setup used to spawn a NEW mirror camera on every call (OnEnable/SetPhase etc.),
            // leaking cameras and RTs. Bail out when both already exist.
            if (_mirrorCamera != null && _rt != null) return;
            if (_rt == null)
            {
                _rt = new RenderTexture(Mathf.Max(64, textureSize.x), Mathf.Max(64, textureSize.y), 16, RenderTextureFormat.ARGBHalf)
                {
                    name = "SiPlanarReflection_RT",
                    filterMode = FilterMode.Bilinear,
                    wrapMode = TextureWrapMode.Clamp
                };
                _rt.Create();
            }
            if (_mirrorCamera != null) return;
            var go = new GameObject("SiMirrorCamera");
            go.hideFlags = HideFlags.HideAndDontSave;
            _mirrorCamera = go.AddComponent<Camera>();
            _mirrorCamera.enabled = false;
            // Exclude Water/UI so the water surface and HUD are not reflected into themselves.
            _mirrorCamera.cullingMask = ~((1 << 4) | (1 << 5));
            _mirrorCamera.clearFlags = CameraClearFlags.SolidColor;
            _mirrorCamera.backgroundColor = new Color(0.2f, 0.4f, 0.5f, 1f);
        }

        /// <summary>把世界平面转到镜像相机空间（含 0.1m 偏移防自裁）。</summary>
        private static Vector4 CameraSpacePlane(Camera cam, Vector3 pos, Vector3 normal, float sideSign)
        {
            Vector3 offsetPos = pos + normal * 0.1f;
            Matrix4x4 m = cam.worldToCameraMatrix;
            Vector3 cpos = m.MultiplyPoint(offsetPos);
            Vector3 cnormal = m.MultiplyVector(normal).normalized * sideSign;
            return new Vector4(cnormal.x, cnormal.y, cnormal.z, -Vector3.Dot(cpos, cnormal));
        }

        private void LateUpdate()
        {
            // Lazy setup: toggling enabledReflection on at runtime (or enabling while off)
            // used to leave reflection dead forever. Build it on first need.
            if (enabledReflection && (_mirrorCamera == null || _rt == null)) Setup();
            if (!enabledReflection || _mirrorCamera == null || _rt == null) return;
            if (_srcCam == null) _srcCam = Camera.main;
            var src = _srcCam;
            if (src == null) return;

            // CopyFrom first (it overwrites transform), then apply mirrored pose.
            _mirrorCamera.CopyFrom(src);
            Vector3 p = src.transform.position;
            Vector3 mirroredP = new Vector3(p.x, 2f * waterLevel - p.y, p.z);
            Vector3 f = src.transform.forward;
            Vector3 mirroredF = new Vector3(f.x, -f.y, f.z);
            Vector3 u = src.transform.up;
            Vector3 mirroredU = new Vector3(u.x, -u.y, u.z);
            _mirrorCamera.transform.SetPositionAndRotation(mirroredP, Quaternion.LookRotation(mirroredF, mirroredU));
            // ---- oblique 斜裁剪近平面（净室实现，标准推导）： ----
            // 把近平面压到水面，水面以下的几何就不会被镜像进倒影。
            // 没有这一步时，水下物体（河床/桥墩）会以"倒影"形式出现在水面上方。
            Vector4 camPlane = CameraSpacePlane(_mirrorCamera, new Vector3(0f, waterLevel, 0f), Vector3.up, 1f);
            _mirrorCamera.projectionMatrix = _mirrorCamera.CalculateObliqueMatrix(camPlane);

            _mirrorCamera.enabled = false;
            _mirrorCamera.targetTexture = _rt;
            _mirrorCamera.Render();
            _mirrorCamera.targetTexture = null;

            Shader.SetGlobalTexture(SID_Tex, _rt);
            Shader.SetGlobalFloat(SID_Strength, reflectionStrength);
        }
    }
}
