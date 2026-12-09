// 硅基世界 PC 画质调试菜单（2026-12-08）。
// 仅 Development Build / 编辑器生效：F1=Low, F2=Medium, F3=High, F4=Ultra。
using UnityEngine;

namespace SiliconEarth.Quality
{
    public sealed class PCQualityMenu : MonoBehaviour
    {
        public bool debugOnly = true;

        private float _toastUntil;
        private string _toast = "";
        private static readonly string[] Names = { "Low", "Medium", "High", "Ultra" };

        private void Update()
        {
            if (debugOnly && !Debug.isDebugBuild) return;
            if (Input.GetKeyDown(KeyCode.F1)) Set(0);
            if (Input.GetKeyDown(KeyCode.F2)) Set(1);
            if (Input.GetKeyDown(KeyCode.F3)) Set(2);
            if (Input.GetKeyDown(KeyCode.F4)) Set(3);
        }

        private void Set(int tier)
        {
            PCQualityAutoSelect.ApplyTier(tier);
            PlayerPrefs.SetInt(PCQualityAutoSelect.OverrideKey, tier);
            PlayerPrefs.Save();
            _toast = "Quality: " + Names[tier];
            _toastUntil = Time.unscaledTime + 3f;
        }

        private void OnGUI()
        {
            if (Time.unscaledTime > _toastUntil || string.IsNullOrEmpty(_toast)) return;
            int size = Mathf.Clamp(Mathf.RoundToInt(Screen.height / 40f), 12, 48);
            GUI.skin.label.fontSize = size;
            GUI.Label(new Rect(size, size, Screen.width, size * 2), _toast);
        }
    }
}
