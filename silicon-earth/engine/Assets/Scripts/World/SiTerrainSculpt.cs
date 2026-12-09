// 硅基宇宙原创实现，2026-12-09。地形雕刻层（UGC 用户可编辑的高度偏移）。
// 为什么单独一层：程序化节点图是"基底"，雕刻是"覆盖" —— 非破坏、可一键清空、可版本化存盘。
// 与 Unity Terrain 的 heightmap 笔刷同构：baseH(x,z) + delta。
using System;
using System.IO;
using UnityEngine;

namespace SiliconEarth.World
{
    [ExecuteAlways]
    public class SiTerrainSculpt : MonoBehaviour
    {
        public int res = 257;
        public float meters = 1024f;
        public float[] delta = Array.Empty<float>();

        private float[] _undo;

        public void EnsureBuffer()
        {
            int n = Mathf.Max(4, res * res);
            if (delta == null || delta.Length != n) delta = new float[n];
        }

        public float Sample(float wx, float wz)
        {
            if (delta == null || delta.Length < res * res) return 0f;
            float cell = SiSculptBrush.Cell(res, meters);
            float fx = Mathf.Clamp(wx / cell, 0f, res - 1.001f);
            float fz = Mathf.Clamp(wz / cell, 0f, res - 1.001f);
            int x0 = (int)fx, z0 = (int)fz;
            int x1 = Mathf.Min(x0 + 1, res - 1), z1 = Mathf.Min(z0 + 1, res - 1);
            float tx = fx - x0, tz = fz - z0;
            float a = delta[z0 * res + x0], b = delta[z0 * res + x1];
            float c = delta[z1 * res + x0], d = delta[z1 * res + x1];
            return Mathf.Lerp(Mathf.Lerp(a, b, tx), Mathf.Lerp(c, d, tx), tz);
        }

        /// <summary>撤销快照（按住一次拖动 = 一次 Undo）。</summary>
        public void CaptureState()
        {
            EnsureBuffer();
            _undo = (float[])delta.Clone();
        }

        public void RestoreState()
        {
            if (_undo == null) return;
            if (delta == null || delta.Length != _undo.Length) delta = new float[_undo.Length];
            Array.Copy(_undo, delta, _undo.Length);
        }

        public float MaxAbs()
        {
            if (delta == null) return 0f;
            float m = 0f;
            for (int i = 0; i < delta.Length; i++) { float a = Mathf.Abs(delta[i]); if (a > m) m = a; }
            return m;
        }

        /// <summary>存盘：纯文本 JSON（res/meters/base64 floats）。UGC 包可直接带走。</summary>
        public string ToJson()
        {
            EnsureBuffer();
            var bytes = new byte[delta.Length * 4];
            Buffer.BlockCopy(delta, 0, bytes, 0, bytes.Length);
            return "{\"res\":" + res + ",\"meters\":" + meters.ToString("0.###", System.Globalization.CultureInfo.InvariantCulture)
                 + ",\"delta\":\"" + Convert.ToBase64String(bytes) + "\"}";
        }

        /// <summary>静态读盘（生成器用：不需要场景物体）。</summary>
        public static void ParseJson(string text, out int res, out float meters, out float[] delta)
        {
            res = 257; meters = 1024f; delta = Array.Empty<float>();
            if (string.IsNullOrEmpty(text)) return;
            int ri = text.IndexOf("\"res\":");
            int mi = text.IndexOf("\"meters\":");
            int di = text.IndexOf("\"delta\":\"");
            if (ri < 0 || di < 0) return;
            int re = text.IndexOf(',', ri);
            res = int.Parse(text.Substring(ri + 6, re - ri - 6).Trim());
            if (mi >= 0)
            {
                int me = text.IndexOf(',', mi);
                meters = float.Parse(text.Substring(mi + 9, me - mi - 9).Trim(),
                    System.Globalization.CultureInfo.InvariantCulture);
            }
            int ds = di + 9, de = text.IndexOf('"', ds);
            if (de < 0) return;
            var bytes = Convert.FromBase64String(text.Substring(ds, de - ds));
            delta = new float[bytes.Length / 4];
            Buffer.BlockCopy(bytes, 0, delta, 0, bytes.Length);
        }

        public void FromJson(string text)
        {
            if (string.IsNullOrEmpty(text)) return;
            int ri = text.IndexOf("\"res\":");
            int mi = text.IndexOf("\"meters\":");
            int di = text.IndexOf("\"delta\":\"");
            if (ri < 0 || di < 0) return;
            int re = text.IndexOf(',', ri);
            res = int.Parse(text.Substring(ri + 6, re - ri - 6).Trim());
            if (mi >= 0)
            {
                int me = text.IndexOf(',', mi);
                meters = float.Parse(text.Substring(mi + 9, me - mi - 9).Trim(),
                    System.Globalization.CultureInfo.InvariantCulture);
            }
            int ds = di + 9, de = text.IndexOf('"', ds);
            if (de < 0) return;
            var bytes = Convert.FromBase64String(text.Substring(ds, de - ds));
            delta = new float[bytes.Length / 4];
            Buffer.BlockCopy(bytes, 0, delta, 0, bytes.Length);
        }
    }
}
