// 硅基世界原创平面反射（2026-12-09，C7 clean-room；2026-12-09 链路修复）。
// 版权：silicon earth 原创。功能对标官网 Planar Reflections；实现为我方自研：
// 镜像相机 + 独立 RT + 全局纹理/矩阵契约；不复制任何商业资产代码。
//
// 2026-12-09 修复：
//  1) CopyFrom 会把源相机的 cullingMask/clearFlags 整体覆盖回来，导致 :71 设的自排除失效、
//     水面倒映自己（镜中镜）。现在 CopyFrom 之后重新落 cullingMask / clearFlags / 背景色。
//  2) 补 UniversalAdditionalCameraData：显式关后处理与阴影，避免与主相机档位不一致 + 双份开销。
//  3) 暴露 RenderForCapture(cam)：编辑器出图（cam.Render）不走 LateUpdate，原实现只在 Play 模式才有反射。
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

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
        [Tooltip("镜像相机剔除的层（默认 Water=4 / UI=5）")]
        public int excludeLayers = (1 << 4) | (1 << 5);

        private Camera _mirrorCamera;
        private Camera _srcCam;
        private RenderTexture _rt;
        private static readonly int SID_Tex = Shader.PropertyToID("_SiReflectionTex");
        private static readonly int SID_Strength = Shader.PropertyToID("_SiReflectionStrength");
        private static readonly int SID_VP = Shader.PropertyToID("_SiReflVP");

        private void OnEnable()
        {
            Setup();
        }

        private void OnDisable()
        {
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
            ApplyMirrorState();
            // URP 需要每相机数据；显式建出来，后处理/阴影按"倒影不需要"配置，避免与主相机档位不一致。
            var data = go.GetComponent<UniversalAdditionalCameraData>();
            if (data == null) data = go.AddComponent<UniversalAdditionalCameraData>();
            data.renderPostProcessing = false;
            data.renderShadows = false;
            data.requiresDepthTexture = false;
            data.requiresColorTexture = false;
        }

        // 镜像相机的渲染状态：必须在 CopyFrom 之后重设，否则被源相机覆盖。
        private void ApplyMirrorState()
        {
            if (_mirrorCamera == null) return;
            // 2026-12-10 审计修复：原来写死排除 4(Water)|5(UI)。水面若不在 4 层，倒影会把水面自己渲进去
            // （镜中镜/黑条）。改为「排除自身所在层 ∩ 具名排除层」，不再依赖场景层级编号约定。
            int selfLayer = gameObject.layer;
            _mirrorCamera.cullingMask = ~(excludeLayers | (1 << selfLayer));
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

        /// <summary>
        /// 用给定源相机渲染一次倒影并写全局。编辑器出图探针也要调这个（cam.Render 不会触发 LateUpdate）。
        /// </summary>
        public void RenderForCapture(Camera src)
        {
            if (!enabledReflection) return;
            if (src == null) return;
            if (_mirrorCamera == null || _rt == null) Setup();
            if (_mirrorCamera == null || _rt == null) return;

            _mirrorCamera.CopyFrom(src);
            ApplyMirrorState();

            Vector3 p = src.transform.position;
            Vector3 mirroredP = new Vector3(p.x, 2f * waterLevel - p.y, p.z);
            Vector3 f = src.transform.forward;
            Vector3 mirroredF = new Vector3(f.x, -f.y, f.z);
            Vector3 u = src.transform.up;
            Vector3 mirroredU = new Vector3(u.x, -u.y, u.z);
            _mirrorCamera.transform.SetPositionAndRotation(mirroredP, Quaternion.LookRotation(mirroredF, mirroredU));

            // 把近平面压到水面（oblique clip），水面以下几何不会被镜像进倒影。
            Vector4 camPlane = CameraSpacePlane(_mirrorCamera, new Vector3(0f, waterLevel, 0f), Vector3.up, 1f);
            _mirrorCamera.projectionMatrix = _mirrorCamera.CalculateObliqueMatrix(camPlane);

            _mirrorCamera.enabled = false;
            _mirrorCamera.targetTexture = _rt;
            // 2026-12-10 对拍修复：RT 尺寸（如 1024×1024）与屏幕比例不同时，Camera.aspect 会跟着 RT 走，
            // 重建投影后画面被拉伸，水面按屏幕 UV 采样就对不上（表现为"有倒影但位置/形状都不对"）。
            _mirrorCamera.aspect = src.aspect;
            _mirrorCamera.ResetProjectionMatrix();
            if (_rt.width != Mathf.RoundToInt(_rt.height * src.aspect))
                Debug.LogWarning("[SiPlanarReflection] RT 比例与相机不符：" + _rt.width + "x" + _rt.height + " vs aspect " + src.aspect.ToString("F3"));
            _mirrorCamera.projectionMatrix = _mirrorCamera.CalculateObliqueMatrix(camPlane);
            _mirrorCamera.Render();
            _mirrorCamera.targetTexture = null;

            Shader.SetGlobalTexture(SID_Tex, _rt);
            Shader.SetGlobalFloat(SID_Strength, reflectionStrength);
            // 斜切近平面（oblique clip）后，投影不是对称的，屏幕 UV 采样必然错位；
            // 交给 shader 用镜面 VP 重投影世界坐标（2026-12-10 实测：原来的 UV 方案倒影永远对不上）。
            Shader.SetGlobalMatrix(SID_VP, _mirrorCamera.projectionMatrix * _mirrorCamera.worldToCameraMatrix);
        }

        private void LateUpdate()
        {
            if (enabledReflection && (_mirrorCamera == null || _rt == null)) Setup();
            if (!enabledReflection || _mirrorCamera == null || _rt == null) return;
            if (_srcCam == null) _srcCam = Camera.main;
            if (_srcCam == null) return;
            RenderForCapture(_srcCam);
        }
    }
}
