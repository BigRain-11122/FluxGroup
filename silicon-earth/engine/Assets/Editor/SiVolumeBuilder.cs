// Silicon Earth four-phase volume builder (2026-12-09).
// Creates 4 VolumeProfile assets (Dawn/Day/Dusk/Night) with real components via Unity API.
// Uses ONLY URP built-in volume components; no third-party assets.
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SiliconEarth.EditorTools
{
    public static class SiVolumeBuilder
    {
        private const string OutDir = "Assets/Settings/Volumes";

        [MenuItem("subsidiaries/cph4/tools/Silicon Earth/Build Four Phase Volumes")]
        public static void Build()
        {
            if (!AssetDatabase.IsValidFolder("Assets/Settings")) AssetDatabase.CreateFolder("Assets", "Settings");
            if (!AssetDatabase.IsValidFolder(OutDir)) AssetDatabase.CreateFolder("Assets/Settings", "Volumes");

            BuildOne("Si_Dawn", new Color(0.55f, 0.62f, 0.78f), 0.35f, 1.0f, -0.1f);
            BuildOne("Si_Day", new Color(1.0f, 0.97f, 0.90f), 1.15f, 1.0f, 0f);
            BuildOne("Si_Dusk", new Color(0.95f, 0.62f, 0.42f), 0.5f, 1.05f, -0.05f);
            BuildOne("Si_Night", new Color(0.35f, 0.45f, 0.68f), 0.15f, 0.85f, -0.15f);

            Debug.Log("[SIVOL] built 4 profiles in " + OutDir);
        }

        private static void BuildOne(string name, Color filter, float exposure, float bloomIntensity, float bloomThreshold)
        {
            string path = OutDir + "/" + name + ".asset";
            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
            if (profile == null)
            {
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, path);
            }
            else
            {
                // Clear existing components via serialized objects (rebuild deterministic).
                var so = new SerializedObject(profile);
                var comps = so.FindProperty("components");
                if (comps != null)
                {
                    for (int i = comps.arraySize - 1; i >= 0; i--) comps.DeleteArrayElementAtIndex(i);
                    so.ApplyModifiedPropertiesWithoutUndo();
                }
            }

            var tonemap = profile.Add<Tonemapping>(true);
            tonemap.mode.Override(TonemappingMode.ACES);

            var color = profile.Add<ColorAdjustments>(true);
            color.colorFilter.Override(filter);
            color.postExposure.Override(exposure);

            var bloom = profile.Add<Bloom>(true);
            bloom.intensity.Override(bloomIntensity);
            bloom.threshold.Override(bloomThreshold);
            bloom.scatter.Override(0.5f);

            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssets();
            Debug.Log("[SIVOL] " + name + " components=" + profile.components.Count);
        }

        public static void RunBatch() { Build(); }
    }
}
