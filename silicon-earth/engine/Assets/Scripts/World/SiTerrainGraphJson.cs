// 硅基宇宙原创实现，2026-12-09。节点图 JSON 序列化（AI 可读可写的第一契约）。
// 设计：字段顺序固定、无浮点格式化歧义、全整数索引 —— 同一份图在任何机器上 diff 一致。
// AI 接管路径：读 JSON → 改参数/加节点 → 写回 → Evaluate() → 比对 flow/rock 指标。
using System;
using System.Globalization;
using System.Text;

namespace SiliconEarth.World
{
    public static class SiTerrainGraphJson
    {
        public const int SchemaVersion = 1;

        public static string Save(SiTerrainGraph g)
        {
            var sb = new StringBuilder(4096);
            sb.Append("{\n  \"schemaVersion\": ").Append(SchemaVersion);
            sb.Append(",\n  \"seed\": ").Append(g.seed);
            sb.Append(",\n  \"amplitude\": ").Append(F(g.amplitude));
            sb.Append(",\n  \"heightOut\": ").Append(g.heightOut);
            sb.Append(",\n  \"grassOut\": ").Append(g.grassOut);
            sb.Append(",\n  \"soilOut\": ").Append(g.soilOut);
            sb.Append(",\n  \"rockOut\": ").Append(g.rockOut);
            sb.Append(",\n  \"litterOut\": ").Append(g.litterOut);
            sb.Append(",\n  \"nodes\": [");
            for (int i = 0; i < g.nodes.Length; i++)
            {
                var n = g.nodes[i];
                if (i > 0) sb.Append(',');
                sb.Append("\n    {\"id\": ").Append(i)
                  .Append(", \"op\": \"").Append(n.op).Append("\"")
                  .Append(", \"a\": ").Append(n.a).Append(", \"b\": ").Append(n.b).Append(", \"c\": ").Append(n.c)
                  .Append(", \"mask\": ").Append(n.mask)
                  .Append(", \"p\": [").Append(F(n.p0)).Append(", ").Append(F(n.p1)).Append(", ")
                  .Append(F(n.p2)).Append(", ").Append(F(n.p3)).Append(", ")
                  .Append(F(n.p4)).Append(", ").Append(F(n.p5)).Append("]}");
            }
            sb.Append("\n  ]\n}\n");
            return sb.ToString();
        }

        private static string F(float v) => v.ToString("0.######", CultureInfo.InvariantCulture);

        /// <summary>极简解析：只认 Save() 产出的结构，避免引入 JSON 库与浮点/顺序歧义。</summary>
        public static SiTerrainGraph Load(string text)
        {
            var g = new SiTerrainGraph();
            var nodes = new System.Collections.Generic.List<SiNode>();
            int i = 0;
            // seed 是 uint（可达 42 亿），必须用 long 解析再强转，否则回落到默认值
            g.seed = (uint)ReadLong(text, "\"seed\":", ref i, SiWorldSeed.DefaultSeed);
            g.amplitude = ReadFloat(text, "amplitude", ref i, 1.8f);
            g.heightOut = ReadInt(text, "heightOut", ref i, -1);
            g.grassOut = ReadInt(text, "grassOut", ref i, -1);
            g.soilOut = ReadInt(text, "soilOut", ref i, -1);
            g.rockOut = ReadInt(text, "rockOut", ref i, -1);
            g.litterOut = ReadInt(text, "litterOut", ref i, -1);

            int p = text.IndexOf("\"nodes\"", i);
            if (p < 0) return g;
            while (true)
            {
                int s = text.IndexOf("{\"id\"", p);
                if (s < 0) break;
                int e = text.IndexOf('}', s);
                if (e < 0) break;
                string blk = text.Substring(s, e - s + 1);
                var n = new SiNode
                {
                    op = ParseOp(blk),
                    a = IntIn(blk, "\"a\":", -1),
                    b = IntIn(blk, "\"b\":", -1),
                    c = IntIn(blk, "\"c\":", -1),
                    mask = IntIn(blk, "\"mask\":", -1),
                };
                var ps = FloatsIn(blk);
                n.p0 = ps.Length > 0 ? ps[0] : 0f;
                n.p1 = ps.Length > 1 ? ps[1] : 0f;
                n.p2 = ps.Length > 2 ? ps[2] : 0f;
                n.p3 = ps.Length > 3 ? ps[3] : 0f;
                n.p4 = ps.Length > 4 ? ps[4] : 0f;   // 旧图（4 个 p）读进来 p4/p5=0 → 取默认常量，向后兼容
                n.p5 = ps.Length > 5 ? ps[5] : 0f;
                nodes.Add(n);
                p = e + 1;
            }
            g.nodes = nodes.ToArray();
            return g;
        }

        /// <summary>带前置校验的读取：schemaVersion 必须匹配，且读出来的图必须过 IsValid。
        /// 判据：AI/工具改图后写回，版本或拓扑不合法必须在这里拒收，不能静默进生成器。</summary>
        public static bool TryLoad(string text, out SiTerrainGraph g, out string err)
        {
            g = null; err = null;
            if (string.IsNullOrEmpty(text)) { err = "空文本"; return false; }
            int probe = 0;
            int sv = ReadInt(text, "schemaVersion", ref probe, -1);
            if (sv != SchemaVersion) { err = "schemaVersion=" + sv + "（期望 " + SchemaVersion + "）"; return false; }
            g = Load(text);
            if (g.nodes == null || g.nodes.Length == 0) { err = "nodes 为空"; return false; }
            if (!g.IsValid()) { err = "图非法（节点引用越界 / 输出越界 / 未知算子）"; return false; }
            return true;
        }

        private static SiNodeOp ParseOp(string blk)
        {
            int s = blk.IndexOf("\"op\": \"");
            if (s < 0) return SiNodeOp.Const;
            s += 7; int e = blk.IndexOf('"', s);   // "op": " 共 7 字符，多跳一位会把首字母吃掉
            var name = blk.Substring(s, e - s);
            try { return (SiNodeOp)Enum.Parse(typeof(SiNodeOp), name, true); }
            catch { return SiNodeOp.Const; }
        }

        private static int IntIn(string blk, string key, int dflt)
        {
            int s = blk.IndexOf(key);
            if (s < 0) return dflt;
            s += key.Length;
            while (s < blk.Length && (blk[s] == ' ' || blk[s] == '\t')) s++;
            int e = s; while (e < blk.Length && (char.IsDigit(blk[e]) || blk[e] == '-')) e++;
            return e > s && int.TryParse(blk.Substring(s, e - s), out int v) ? v : dflt;
        }

        private static float[] FloatsIn(string blk)
        {
            int s = blk.IndexOf("\"p\": [");
            if (s < 0) return Array.Empty<float>();
            s += 6; int e = blk.IndexOf(']', s);
            var parts = blk.Substring(s, e - s).Split(',');
            var r = new float[parts.Length];
            for (int k = 0; k < parts.Length; k++)
                float.TryParse(parts[k].Trim(), NumberStyles.Float, CultureInfo.InvariantCulture, out r[k]);
            return r;
        }

        private static long ReadLong(string t, string key, ref int i, long dflt)
        {
            int s = t.IndexOf(key, i);
            if (s < 0) return dflt;
            s += key.Length;
            while (s < t.Length && (t[s] == ' ' || t[s] == '\t')) s++;
            int e = s; while (e < t.Length && (char.IsDigit(t[e]) || t[e] == '-')) e++;
            i = e;
            return long.TryParse(t.Substring(s, e - s), NumberStyles.Integer, CultureInfo.InvariantCulture, out long v) ? v : dflt;
        }

        private static int ReadInt(string t, string key, ref int i, int dflt)
        {
            int s = t.IndexOf("\"" + key + "\"", i);
            if (s < 0) return dflt;
            s = t.IndexOf(':', s) + 1;
            while (s < t.Length && (t[s] == ' ' || t[s] == '\t')) s++;   // 必须跳过冒号后的空格
            int e = s; while (e < t.Length && (char.IsDigit(t[e]) || t[e] == '-')) e++;
            i = e;
            return int.TryParse(t.Substring(s, e - s).Trim(), out int v) ? v : dflt;
        }

        private static float ReadFloat(string t, string key, ref int i, float dflt)
        {
            int s = t.IndexOf("\"" + key + "\"", i);
            if (s < 0) return dflt;
            s = t.IndexOf(':', s) + 1;
            int e = s;
            while (e < t.Length && (char.IsDigit(t[e]) || t[e] == '-' || t[e] == '.' || t[e] == 'e' || t[e] == 'E' || t[e] == '+')) e++;
            i = e;
            return float.TryParse(t.Substring(s, e - s).Trim(), NumberStyles.Float, CultureInfo.InvariantCulture, out float v) ? v : dflt;
        }
    }
}
