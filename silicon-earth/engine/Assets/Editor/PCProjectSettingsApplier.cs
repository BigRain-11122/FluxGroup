// 硅基世界 PC 工程设置应用器（2026-12-08）。
// 编辑器运行时会用内存值回写 ProjectSettings，手改盘上文件会被覆盖；
// 因此用 PlayerSettings API 在编辑器内落盘。
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace SiliconEarth.Quality.EditorTools
{
    public static class PCProjectSettingsApplier
    {
        private const string AutoKey = "SiliconEarth.PCProjectSettings.Auto.v2";

        [MenuItem("subsidiaries/cph4/tools/PC Quality/Apply Project Settings")]
        public static void ApplyAll()
        {
            ApplyCommon();
            PlayerSettings.colorSpace = ColorSpace.Linear;
            AssetDatabase.SaveAssets();
            Debug.Log("[PCQuality] Project settings applied. If color space changed, restart the editor.");
        }

        [InitializeOnLoadMethod]
        private static void AutoApplyOnce()
        {
            if (EditorPrefs.GetBool(AutoKey, false)) return;
            EditorApplication.delayCall += () =>
            {
                if (EditorPrefs.GetBool(AutoKey, false)) return;
                ApplyCommon();
                AssetDatabase.SaveAssets();
                EditorPrefs.SetBool(AutoKey, true);
                Debug.Log("[PCQuality] Auto-applied PC project settings (color space left to menu).");
            };
        }

        private static void ApplyCommon()
        {
            PlayerSettings.companyName = "FluxGroup";
            PlayerSettings.productName = "SiliconEarth";
            PlayerSettings.SetGraphicsAPIs(BuildTarget.StandaloneWindows64, new[] { GraphicsDeviceType.Direct3D11 });
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.StandaloneWindows64, false);
            PlayerSettings.defaultScreenWidth = 1920;
            PlayerSettings.defaultScreenHeight = 1080;
            PlayerSettings.defaultIsNativeResolution = true;
            PlayerSettings.runInBackground = true;
            PlayerSettings.resizableWindow = true;
            PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow;
        }
    }
}
