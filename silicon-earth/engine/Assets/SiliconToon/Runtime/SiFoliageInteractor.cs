// 硅基世界原创植被交互源（2026-12-09，B2 clean-room）。
// 把跟随目标（玩家）位置写入 _SiInteractPos 全局，供 SiliconToon/Foliage shader 做踩踏扰动。
using UnityEngine;

namespace SiliconEarth.Water
{
    [DisallowMultipleComponent]
    public sealed class SiFoliageInteractor : MonoBehaviour
    {
        [Tooltip("留空则跟随 Main Camera 水平位置")]
        public Transform follow;
        [Min(0.01f)] public float radius = 1.5f;

        private Camera _cam;
        private static readonly int SID_Interact = Shader.PropertyToID("_SiInteractPos");

        private void OnEnable() { Apply(); }
        private void Update() { Apply(); }
        private void OnDisable() { Shader.SetGlobalVector(SID_Interact, Vector4.zero); }

        private void Apply()
        {
            Vector3 p;
            if (follow != null) p = follow.position;
            else
            {
                // Cache: Camera.main is a tag lookup; calling it every frame is wasteful.
                if (_cam == null) _cam = Camera.main;
                if (_cam == null) return;
                p = _cam.transform.position;
            }
            Shader.SetGlobalVector(SID_Interact, new Vector4(p.x, p.y, p.z, 1f));
        }
    }
}
