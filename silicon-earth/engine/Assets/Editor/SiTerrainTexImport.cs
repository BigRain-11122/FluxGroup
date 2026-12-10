// 硅基宇宙 · 地形贴图导入设置（2026-12-09）
// 为什么需要：24 套 PBR 是 1024² PNG 原图。不设压缩时 4 层 × 6 张 ≈ 128MB 显存，
// 低配机/WebGL 直接爆。这里统一：maxSize 1024 + mipmap + CompressedHQ（桌面 BC7、移动 ASTC，
// 由 Unity 按平台自动选），法线用 NormalMap 类型（BC5/ASTC 两通道，省一半）。
// 批处理入口：-executeMethod SiliconEarth.EditorTools.SiTerrainTexImport.Run
#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;

namespace SiliconEarth.EditorTools
{
    public static class SiTerrainTexImport
    {
        private static readonly string[] LAYERS =
        {
            "01_grass_flower", "03_cracked_earth", "04_cobblestone", "12_beige_sandstone"
        };
        private const string PBR = "Assets/Art/StylizedTerrain/PBR";
        private const int MaxSize = 1024;

        [MenuItem("subsidiaries/cph4/tools/Silicon Earth/Terrain Textures: Apply Import Settings")]
        public static void RunFromMenu()
        {
            int exit = 1;
            try { exit = Apply() ? 0 : 1; }
            catch (System.Exception e) { Debug.LogError("[SITEX] EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        public static void Run() => RunFromMenu();

        public static bool Apply()
        {
            int changed = 0, missing = 0, bad = 0;
            foreach (var L in LAYERS)
                foreach (var ch in new[] { "_BaseColor", "_Normal", "_SiMask" })
                {
                    string path = PBR + "/" + L + "/" + L + ch + ".png";
                    var ti = AssetImporter.GetAtPath(path) as TextureImporter;
                    if (ti == null) { missing++; Debug.LogWarning("[SITEX] missing " + path); continue; }

                    bool isNormal = ch == "_Normal";
                    ti.textureType = isNormal ? TextureImporterType.NormalMap : TextureImporterType.Default;
                    ti.sRGBTexture = ch == "_BaseColor";
                    ti.maxTextureSize = MaxSize;
                    ti.mipmapEnabled = true;
                    ti.anisoLevel = 4;
                    ti.textureCompression = TextureImporterCompression.CompressedHQ;
                    ti.wrapMode = TextureWrapMode.Repeat;
                    ti.filterMode = FilterMode.Trilinear;
                    ti.SaveAndReimport();

                    var check = AssetImporter.GetAtPath(path) as TextureImporter;
                    bool ok = check != null && check.maxTextureSize <= MaxSize && check.mipmapEnabled
                              && check.textureCompression == TextureImporterCompression.CompressedHQ
                              && check.textureType == (isNormal ? TextureImporterType.NormalMap : TextureImporterType.Default)
                              && check.sRGBTexture == (ch == "_BaseColor");
                    if (!ok) { bad++; Debug.LogError("[SITEX] setting not applied " + path); }
                    else changed++;
                }
            Debug.Log("[SITEX] applied=" + changed + " missing=" + missing + " bad=" + bad
                      + " maxSize=" + MaxSize + " => " + (bad == 0 && missing == 0 ? "PASS" : "FAIL"));
            return bad == 0 && missing == 0;
        }
    }
}
#endif
