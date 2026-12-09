using System;
using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace SiliconEarth.Ugc
{
    /// <summary>UGC 目录（只读）。输入一份目录 JSON：{"packages":[&lt;manifest&gt;,...]}，
    /// 逐条走 UgcManifest.TryParse，再分三组：
    /// adoptable（沙箱过+已审）/ pending（沙箱已过、等审核）/ rejectedOrInvalid（清单无效、审核被拒或沙箱未过，附原因）。
    /// 分组优先级：无效 → 被拒 → 沙箱未过 → 已审即可采用 → 其余待审。
    /// 运行时类只接字符串：TextAsset/文件的读取由调用方（Editor 测试、客户端接线）做。不加载任何资产，不含代码。</summary>
    [Serializable]
    public sealed class UgcCatalog
    {
        public enum Status { Adoptable = 0, Pending = 1, Rejected = 2 }

        /// <summary>目录里的一条。manifest 为 null ⇒ 清单无效（看 reason）。</summary>
        [Serializable]
        public sealed class Entry
        {
            public int index;            // 在 packages 数组里的下标（定位用）
            public string id;            // 尽力而为：有效清单取 manifest.id；无效条目从原文抓，抓不到为空串
            public string region;        // 目录级可选提示（清单里的 region 键；空=全区域可用）。不属于包契约 v1.1
            public Status status;
            public string reason;        // 非可采用时的原因；可采用为空串
            public UgcManifest manifest; // 无效时为 null
            public bool IsValid { get { return manifest != null; } }
        }

        public Entry[] entries = new Entry[0];
        public Entry[] adoptable = new Entry[0];
        public Entry[] pending = new Entry[0];
        public Entry[] rejectedOrInvalid = new Entry[0];

        public int Count { get { return entries.Length; } }

        /// <summary>按包 id 找有效清单的条目；找不到返回 null。</summary>
        public Entry Find(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            for (int i = 0; i < entries.Length; i++)
                if (entries[i].manifest != null && entries[i].id == id) return entries[i];
            return null;
        }

        /// <summary>只保留 region 等于 regionId 的条目；清单没写 region 的视为全区域可用、全部保留。
        /// regionId 为空/null ⇒ 不过滤（返回自身）。返回新目录，不改本对象；条目顺序与 index 不变。</summary>
        public UgcCatalog ForRegion(string regionId)
        {
            if (string.IsNullOrWhiteSpace(regionId)) return this;
            var kept = new List<Entry>();
            for (int i = 0; i < entries.Length; i++)
                if (string.IsNullOrEmpty(entries[i].region) || entries[i].region == regionId) kept.Add(entries[i]);
            return FromEntries(kept);
        }

        /// <summary>解析目录 JSON。整份文件坏掉（空、不是对象、缺 packages、某条不是合法 JSON）返回 false 并给原因；
        /// 单条清单内容不合格不算整份坏——进 rejectedOrInvalid 并带原因。</summary>
        public static bool TryParse(string json, out UgcCatalog catalog, out string error)
        {
            catalog = null;
            error = "";
            if (string.IsNullOrWhiteSpace(json)) { error = "目录为空"; return false; }
            int i = 0;
            if (json[0] == '\uFEFF') i = 1; // 去 BOM
            i = SkipWs(json, i);
            if (i >= json.Length || json[i] != '{') { error = "目录须为对象 {\"packages\":[...]}"; return false; }
            i++;
            bool sawPackages = false;
            var elements = new List<string>();
            while (true)
            {
                i = SkipWs(json, i);
                if (i >= json.Length) { error = "目录对象未闭合"; return false; }
                if (json[i] == '}') { i++; break; }
                if (json[i] != '"') { error = "目录对象的键须为字符串"; return false; }
                string key = ReadString(json, ref i);
                if (key == null) { error = "目录对象的键字符串未闭合"; return false; }
                i = SkipWs(json, i);
                if (i >= json.Length || json[i] != ':') { error = "目录对象缺冒号（键 " + key + "）"; return false; }
                i = SkipWs(json, i + 1);
                if (key == "packages")
                {
                    if (i >= json.Length || json[i] != '[') { error = "packages 须为数组"; return false; }
                    sawPackages = true;
                    string arrErr = SplitArray(json, ref i, elements);
                    if (arrErr != null) { error = arrErr; return false; }
                }
                else
                {
                    int end = SkipValue(json, i);
                    if (end < 0) { error = "目录字段 " + key + " 不是合法 JSON"; return false; }
                    i = end;
                }
                i = SkipWs(json, i);
                if (i >= json.Length) { error = "目录对象未闭合"; return false; }
                if (json[i] == ',') { i++; continue; }
                if (json[i] == '}') { i++; break; }
                error = "目录对象缺逗号或 }（键 " + key + " 之后）";
                return false;
            }
            if (!sawPackages) { error = "缺 packages 数组"; return false; }
            catalog = Build(elements);
            return true;
        }

        public override string ToString()
        {
            return "UgcCatalog: " + entries.Length + " 条 · 可采用 " + adoptable.Length + " · 待审 " + pending.Length
                   + " · 拒绝/无效 " + rejectedOrInvalid.Length;
        }

        // ───────────── 分组 ─────────────

        static UgcCatalog Build(List<string> elements)
        {
            var list = new List<Entry>(elements.Count);
            for (int n = 0; n < elements.Count; n++) list.Add(Classify(n, elements[n]));
            return FromEntries(list);
        }

        static Entry Classify(int index, string raw)
        {
            var e = new Entry { index = index, id = "", region = "", reason = "" };
            if (raw.Length == 0 || raw[0] != '{')
            {
                e.status = Status.Rejected;
                e.reason = "packages[" + index + "] 不是清单对象";
                return e;
            }
            ProbeMeta(raw, e);
            UgcManifest m;
            string err;
            if (!UgcManifest.TryParse(raw, out m, out err))
            {
                e.status = Status.Rejected;
                e.reason = err;
                return e;
            }
            e.manifest = m;
            e.id = m.id;
            if (m.moderation.status == "rejected")
            {
                e.status = Status.Rejected;
                e.reason = string.IsNullOrEmpty(m.moderation.note) ? "审核被拒" : "审核被拒：" + m.moderation.note;
            }
            else if (!m.sandbox.passed)
            {
                e.status = Status.Rejected;
                e.reason = "沙箱未过";
            }
            else if (m.moderation.status == "approved")
            {
                e.status = Status.Adoptable;   // 与 UgcManifest.IsAdoptable 等价
            }
            else
            {
                e.status = Status.Pending;
                e.reason = "待审";
            }
            return e;
        }

        [Serializable] sealed class MetaProbe { public string id; public string region; }

        /// <summary>尽力抓 id/region：清单其它字段坏掉时也能定位是哪一条。结构坏到 JsonUtility 都读不了就留空，原因交给 TryParse。</summary>
        static void ProbeMeta(string raw, Entry e)
        {
            try
            {
                var p = JsonUtility.FromJson<MetaProbe>(raw);
                if (p == null) return;
                if (!string.IsNullOrEmpty(p.id)) e.id = p.id;
                if (!string.IsNullOrEmpty(p.region)) e.region = p.region;
            }
            catch { }
        }

        static UgcCatalog FromEntries(List<Entry> kept)
        {
            var c = new UgcCatalog();
            c.entries = kept.ToArray();
            c.adoptable = Where(kept, Status.Adoptable);
            c.pending = Where(kept, Status.Pending);
            c.rejectedOrInvalid = Where(kept, Status.Rejected);
            return c;
        }

        static Entry[] Where(List<Entry> all, Status s)
        {
            var r = new List<Entry>();
            for (int i = 0; i < all.Count; i++) if (all[i].status == s) r.Add(all[i]);
            return r.ToArray();
        }

        // ───────────── 最小 JSON 扫描（把 packages 数组拆成逐条原文；不依赖第三方库。AdoptionLog 复用）─────────────

        // 以下四个扫描函数是 internal：AdoptionLog 解析采用记录数组时复用同一把尺。

        internal static int SkipWs(string s, int i)
        {
            while (i < s.Length && char.IsWhiteSpace(s[i])) i++;
            return i;
        }

        /// <summary>读 s[i] 处的字符串字面量（s[i] 须为 '"'），返回解码内容并把 i 推到闭引号之后；未闭合返回 null。</summary>
        internal static string ReadString(string s, ref int i)
        {
            if (i >= s.Length || s[i] != '"') return null;
            i++;
            var sb = new StringBuilder();
            while (i < s.Length)
            {
                char c = s[i++];
                if (c == '"') return sb.ToString();
                if (c != '\\' || i >= s.Length) { sb.Append(c); continue; }
                char esc = s[i++];
                switch (esc)
                {
                    case '"': sb.Append('"'); break;
                    case '\\': sb.Append('\\'); break;
                    case '/': sb.Append('/'); break;
                    case 'b': sb.Append('\b'); break;
                    case 'f': sb.Append('\f'); break;
                    case 'n': sb.Append('\n'); break;
                    case 'r': sb.Append('\r'); break;
                    case 't': sb.Append('\t'); break;
                    case 'u':
                        if (i + 4 <= s.Length)
                        {
                            int code;
                            if (int.TryParse(s.Substring(i, 4), System.Globalization.NumberStyles.HexNumber, null, out code)) sb.Append((char)code);
                            i += 4;
                        }
                        break;
                    default: sb.Append(esc); break;
                }
            }
            return null;
        }

        /// <summary>跳过 s[i] 处开始的一个 JSON 值，返回其后的下标；结构坏掉返回 -1。</summary>
        internal static int SkipValue(string s, int i)
        {
            i = SkipWs(s, i);
            if (i >= s.Length) return -1;
            char c = s[i];
            if (c == '"') { int j = i; return ReadString(s, ref j) == null ? -1 : j; }
            if (c == '{' || c == '[')
            {
                char close = c == '{' ? '}' : ']';
                bool obj = c == '{';
                i++;
                while (true)
                {
                    i = SkipWs(s, i);
                    if (i >= s.Length) return -1;
                    if (s[i] == close) return i + 1;
                    if (s[i] == ',') { i++; continue; }
                    if (obj)
                    {
                        if (s[i] != '"') return -1;
                        int j = i;
                        if (ReadString(s, ref j) == null) return -1;
                        i = SkipWs(s, j);
                        if (i >= s.Length || s[i] != ':') return -1;
                        i = SkipValue(s, i + 1);
                    }
                    else
                    {
                        i = SkipValue(s, i);
                    }
                    if (i < 0) return -1;
                }
            }
            int k = i; // 数字 / true / false / null：读到下一个结构符或空白
            while (k < s.Length && ",]} \t\r\n".IndexOf(s[k]) < 0) k++;
            return k > i ? k : -1;
        }

        /// <summary>把 s[i] 处的数组（s[i] 须为 '['）拆成各元素的原文（去首尾空白），i 推到 ']' 之后。
        /// 结构坏掉返回原因（null=成功）：元素 N 不是合法 JSON / 数组未闭合 / 元素之后缺逗号或 ]。
        /// label 只用于拼错误原因（目录用 packages，采用记录用 records）。</summary>
        internal static string SplitArray(string s, ref int i, List<string> elements, string label = "packages")
        {
            i++;
            while (true)
            {
                i = SkipWs(s, i);
                if (i >= s.Length) return label + " 数组未闭合";
                if (s[i] == ']') { i++; return null; }
                int start = i;
                int end = SkipValue(s, i);
                if (end < 0) return label + "[" + elements.Count + "] 不是合法 JSON";
                elements.Add(s.Substring(start, end - start).Trim());
                i = SkipWs(s, end);
                if (i >= s.Length) return label + " 数组未闭合";
                if (s[i] == ',') { i++; continue; }
                if (s[i] == ']') { i++; return null; }
                return label + "[" + (elements.Count - 1) + "] 之后缺逗号或 ]";
            }
        }
    }
}
