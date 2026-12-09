// 硅基宇宙 · 地形质量自动分档（2026-12-09）
// 为什么需要：shader 准备了 HIGH/MED/LOW 三档（每像素纹理采样 17/13/11），
// 但没人切档 = 低配机照样跑 HIGH。这里按显存/核心数/平台自动选，并在启动时应用。
// 判据可机检：PickTier 是纯函数，闸门用固定输入断言输出（TIER-PICK）。
using UnityEngine;

namespace SiliconEarth.World
{
    public static class SiTerrainQuality
    {
        public const string KW_MED = "_SI_Q_MED";
        public const string KW_LOW = "_SI_Q_LOW";

        /// <summary>0=HIGH 1=MED 2=LOW。输入是纯标量 → 可在闸门里用固定样例断言。</summary>
        public static int PickTier(int vramMB, int cores, bool mobile)
        {
            // 移动端/WebGL 一律不超过 MED（采样预算优先），显存 <2GB 或核数 <4 直接 LOW
            if (mobile) return vramMB >= 4096 && cores >= 8 ? 1 : 2;
            if (vramMB < 2048 || cores < 4) return 2;
            if (vramMB < 6144 || cores < 8) return 1;
            return 0;
        }

        public static int AutoTier()
        {
            bool mobile = Application.platform == RuntimePlatform.Android
                       || Application.platform == RuntimePlatform.IPhonePlayer
                       || Application.platform == RuntimePlatform.WebGLPlayer;
            return PickTier(SystemInfo.graphicsMemorySize, SystemInfo.processorCount, mobile);
        }

        /// <summary>把档位写进材质的 keyword（shader 侧 multi_compile 生效）。</summary>
        public static void Apply(Material mat, int tier)
        {
            if (mat == null) return;
            mat.DisableKeyword(KW_MED);
            mat.DisableKeyword(KW_LOW);
            if (tier == 1) mat.EnableKeyword(KW_MED);
            else if (tier >= 2) mat.EnableKeyword(KW_LOW);
        }

        public static int ApplyAuto(Material mat)
        {
            int t = AutoTier();
            Apply(mat, t);
            return t;
        }

        /// <summary>场景里所有用 SiliconToon/Terrain 的材质统一降档（启动调用一次即可）。</summary>
        public static int ApplyAutoToScene()
        {
            int t = AutoTier();
            var rs = Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None);
            int n = 0;
            for (int i = 0; i < rs.Length; i++)
            {
                var m = rs[i].sharedMaterial;
                if (m != null && m.shader != null && m.shader.name == "SiliconToon/Terrain")
                { Apply(m, t); n++; }
            }
            return t;
        }

        public static string TierName(int t) => t <= 0 ? "HIGH" : (t == 1 ? "MED" : "LOW");
    }
}
