// 硅基世界 UI 4K/超宽比例适配（2026-12-08）。
// 16:9 基准；21:9/32:9 保高度；16:10 保宽度。
using UnityEngine;
using UnityEngine.UI;

namespace SiliconEarth.UI
{
    [RequireComponent(typeof(CanvasScaler))]
    [DisallowMultipleComponent]
    public sealed class UIScaleAdapter : MonoBehaviour
    {
        public Vector2 referenceResolution = new Vector2(1920f, 1080f);
        public float wideThreshold = 2.1f;
        public float tallThreshold = 1.6f;
        public float wideMatch = 1f;
        public float tallMatch = 0f;
        public float normalMatch = 0.5f;

        private CanvasScaler _scaler;
        private int _width;
        private int _height;

        private void Awake() { _scaler = GetComponent<CanvasScaler>(); Apply(); }
        private void OnEnable() { Apply(); }

        private void Update()
        {
            if (Screen.width == _width && Screen.height == _height) return;
            Apply();
        }

        public void Apply()
        {
            if (_scaler == null) _scaler = GetComponent<CanvasScaler>();
            if (_scaler == null) return;
            _width = Screen.width;
            _height = Screen.height;
            _scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            _scaler.referenceResolution = referenceResolution;
            float aspect = (float)_width / Mathf.Max(1, _height);
            if (aspect > wideThreshold) _scaler.matchWidthOrHeight = wideMatch;
            else if (aspect < tallThreshold) _scaler.matchWidthOrHeight = tallMatch;
            else _scaler.matchWidthOrHeight = normalMatch;
        }
    }
}
