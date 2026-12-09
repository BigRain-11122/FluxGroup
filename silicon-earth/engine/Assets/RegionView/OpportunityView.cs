using System;
using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace SiliconEarth.RegionView
{
    /// <summary>一条机会（只读）。字段与 m-f2-service 导出的 opportunities-view.json 一一对应。</summary>
    [Serializable]
    public sealed class Opportunity
    {
        public string id;           // 稳定 id（opp-xxxxxxxxxx）：同一天同一份，回执按它关联
        public string kind;         // resident_intent / street_need / blackout_help / mediate / return_visit / partner
        public string person_id;    // 指向的真实居民；街区级机会为 null
        public string called;       // 居民的称呼；街区级机会为 null
        public string what;         // 具体做什么
        public string[] why = new string[0]; // 理由码
        public string effort;       // 预估耗时（如 "5 分钟"）
        public string consequence;  // 后果预览
    }

    /// <summary>一条回执（只读）。玩家已提交、世界给过答复的那一笔。</summary>
    [Serializable]
    public sealed class OpportunityReceipt
    {
        public string request_id;
        public string opportunity_id;
        public string status;       // accepted / rejected / dry-run …
        public string person_id;
        public string event_id;     // 世界事件 id；没落事件（拒绝/干跑）为 null
    }

    /// <summary>一个区的机会块。</summary>
    public sealed class RegionOpportunities
    {
        public string regionId;
        public Opportunity[] opportunities = new Opportunity[0];
    }

    /// <summary>机会与回执的只读视图（S5 呈现层第一步）。
    /// 运行时类只接字符串（JSON 原文）：文件/StreamingAssets 的读取由调用方做，本类不加载任何资产、不写世界。
    /// 解析约定：整份坏掉返回 false + 错误原因，view 是一个空视图（Day=0、无机会、无回执），**从不抛异常**；
    /// 单条机会缺 id/kind/what 视为整份坏（导出侧本来是闸，客户端不替它兜底，坏就明说）。
    /// 与 UGC 程序集无关：自带最小 JSON 扫描 + JsonUtility 解单条记录。</summary>
    public sealed class OpportunityView
    {
        readonly List<RegionOpportunities> regions = new List<RegionOpportunities>();

        public int Day { get; private set; }
        public string GeneratedAt { get; private set; } = "";
        public OpportunityReceipt[] Receipts { get; private set; } = new OpportunityReceipt[0];

        public int RegionCount { get { return regions.Count; } }

        public int OpportunityCount
        {
            get
            {
                int total = 0;
                for (int i = 0; i < regions.Count; i++) total += regions[i].opportunities.Length;
                return total;
            }
        }

        /// <summary>导出里出现的区编号（导出顺序，升序）。</summary>
        public string[] RegionIds
        {
            get
            {
                var ids = new string[regions.Count];
                for (int i = 0; i < regions.Count; i++) ids[i] = regions[i].regionId;
                return ids;
            }
        }

        /// <summary>该区的机会；区不存在或编号为空返回空数组（不是 null）。</summary>
        public Opportunity[] ForRegion(string regionId)
        {
            if (string.IsNullOrEmpty(regionId)) return new Opportunity[0];
            for (int i = 0; i < regions.Count; i++)
                if (regions[i].regionId == regionId) return regions[i].opportunities;
            return new Opportunity[0];
        }

        /// <summary>按稳定 id 找机会（跨区）；找不到返回 null。相同时取第一个。</summary>
        public Opportunity ByOpportunityId(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            for (int i = 0; i < regions.Count; i++)
            {
                Opportunity[] items = regions[i].opportunities;
                for (int j = 0; j < items.Length; j++)
                    if (items[j].id == id) return items[j];
            }
            return null;
        }

        /// <summary>世界还没回话的回执：status 既不是 accepted 也不是 rejected 的那些（dry-run、未知状态）。
        /// accepted 已有事件、rejected 已明确拒绝，两者都不算待处理。</summary>
        public OpportunityReceipt[] PendingReceipts()
        {
            var pending = new List<OpportunityReceipt>();
            for (int i = 0; i < Receipts.Length; i++)
            {
                string status = Receipts[i] == null ? null : Receipts[i].status;
                if (status == "accepted" || status == "rejected") continue;
                pending.Add(Receipts[i]);
            }
            return pending.ToArray();
        }

        /// <summary>解析一份导出。返回 false 时 view 为空视图、error 为原因。</summary>
        public static bool TryParse(string json, out OpportunityView view, out string error)
        {
            view = new OpportunityView();
            error = "";
            if (string.IsNullOrWhiteSpace(json)) { error = "机会视图为空"; return false; }

            int i = 0;
            if (json[0] == '\uFEFF') i = 1; // 去 BOM
            i = SkipWs(json, i);
            if (i >= json.Length || json[i] != '{') { error = "机会视图须为对象 {\"day\":…,\"regions\":{…}}"; return false; }

            var keys = new List<string>();
            var values = new List<string>();
            string scanError = SplitObject(json, ref i, keys, values, "视图");
            if (scanError != null) { error = scanError; return false; }
            i = SkipWs(json, i);
            if (i != json.Length) { error = "视图对象之后还有多余内容"; return false; }

            int day = 0;
            bool sawDay = false;
            string generatedAt = "";
            var regionBlocks = new List<RegionOpportunities>();
            var receipts = new List<OpportunityReceipt>();

            for (int k = 0; k < keys.Count; k++)
            {
                string raw = values[k];
                switch (keys[k])
                {
                    case "day":
                        if (!int.TryParse(raw.Trim(), out day)) { error = "day 不是整数：" + raw.Trim(); return false; }
                        sawDay = true;
                        break;
                    case "generated_at":
                        string stamp = AsString(raw);
                        if (stamp == null) { error = "generated_at 须为字符串"; return false; }
                        generatedAt = stamp;
                        break;
                    case "regions":
                        string regionsError = ParseRegions(raw, regionBlocks);
                        if (regionsError != null) { error = regionsError; return false; }
                        break;
                    case "receipts":
                        string receiptsError = ParseReceipts(raw, receipts);
                        if (receiptsError != null) { error = receiptsError; return false; }
                        break;
                    default:
                        break; // 未知字段忽略（导出侧将来加字段不该把客户端打挂）
                }
            }

            if (!sawDay) { error = "缺 day"; return false; }
            if (day < 0) { error = "日期无效：" + day; return false; }

            view.Day = day;
            view.GeneratedAt = generatedAt;
            view.regions.AddRange(regionBlocks);
            view.Receipts = receipts.ToArray();
            return true;
        }

        // ───────────── 分段解析 ─────────────

        static string ParseRegions(string raw, List<RegionOpportunities> into)
        {
            int j = SkipWs(raw, 0);
            if (j >= raw.Length || raw[j] != '{') return "regions 须为对象（区编号 → 机会块）";
            var ids = new List<string>();
            var blocks = new List<string>();
            string err = SplitObject(raw, ref j, ids, blocks, "regions");
            if (err != null) return err;

            for (int k = 0; k < ids.Count; k++)
            {
                string regionId = ids[k];
                if (string.IsNullOrEmpty(regionId)) return "regions 里有空区编号";
                var items = new List<Opportunity>();
                string itemsError = ParseOpportunities(blocks[k], regionId, items);
                if (itemsError != null) return itemsError;

                RegionOpportunities existing = null;
                for (int m = 0; m < into.Count; m++) if (into[m].regionId == regionId) { existing = into[m]; break; }
                if (existing == null)
                {
                    into.Add(new RegionOpportunities { regionId = regionId, opportunities = items.ToArray() });
                }
                else
                {
                    // 同区重复出现：合并而不是丢数据
                    var merged = new List<Opportunity>(existing.opportunities);
                    merged.AddRange(items);
                    existing.opportunities = merged.ToArray();
                }
            }
            return null;
        }

        static string ParseOpportunities(string raw, string regionId, List<Opportunity> into)
        {
            int j = SkipWs(raw, 0);
            if (j >= raw.Length || raw[j] != '{') return regionId + " 的机会块须为对象 {\"opportunities\":[…] }";

            var keys = new List<string>();
            var values = new List<string>();
            string err = SplitObject(raw, ref j, keys, values, regionId);
            if (err != null) return err;

            bool sawList = false;
            for (int k = 0; k < keys.Count; k++)
            {
                if (keys[k] != "opportunities") continue;
                sawList = true;
                int start = SkipWs(values[k], 0);
                if (start >= values[k].Length || values[k][start] != '[') return regionId + ".opportunities 须为数组";
                var elements = new List<string>();
                string arrayError = SplitArray(values[k], ref start, elements, regionId + ".opportunities");
                if (arrayError != null) return arrayError;

                for (int n = 0; n < elements.Count; n++)
                {
                    Opportunity item;
                    try
                    {
                        item = JsonUtility.FromJson<Opportunity>(elements[n]);
                    }
                    catch (Exception)
                    {
                        return string.Format("{0}.opportunities[{1}] 不是合法机会对象", regionId, n);
                    }
                    if (item == null || string.IsNullOrEmpty(item.id))
                        return string.Format("{0}.opportunities[{1}] 缺稳定 id", regionId, n);
                    if (string.IsNullOrEmpty(item.kind))
                        return string.Format("{0}.opportunities[{1}]（{2}）缺 kind", regionId, n, item.id);
                    if (string.IsNullOrEmpty(item.what))
                        return string.Format("{0}.opportunities[{1}]（{2}）缺 what", regionId, n, item.id);
                    if (item.why == null) item.why = new string[0];
                    // JsonUtility 把 JSON 的 null 读成 ""；这里还原成 null，和字段注释同一口径
                    item.person_id = NullIfEmpty(item.person_id);
                    item.called = NullIfEmpty(item.called);
                    into.Add(item);
                }
            }
            if (!sawList) return regionId + " 缺 opportunities 数组";
            return null;
        }

        static string ParseReceipts(string raw, List<OpportunityReceipt> into)
        {
            int j = SkipWs(raw, 0);
            if (j >= raw.Length || raw[j] != '[') return "receipts 须为数组";
            var elements = new List<string>();
            string err = SplitArray(raw, ref j, elements, "receipts");
            if (err != null) return err;
            for (int n = 0; n < elements.Count; n++)
            {
                OpportunityReceipt receipt;
                try
                {
                    receipt = JsonUtility.FromJson<OpportunityReceipt>(elements[n]);
                }
                catch (Exception)
                {
                    return string.Format("receipts[{0}] 不是合法回执对象", n);
                }
                if (receipt == null || string.IsNullOrEmpty(receipt.request_id))
                    return string.Format("receipts[{0}] 缺 request_id", n);
                // 同上：JSON 的 null 在 JsonUtility 里变成 ""，这里还原
                receipt.person_id = NullIfEmpty(receipt.person_id);
                receipt.event_id = NullIfEmpty(receipt.event_id);
                into.Add(receipt);
            }
            return null;
        }

        // ───────────── 最小 JSON 扫描（只做切分；单条记录交给 JsonUtility 解码）─────────────

        static int SkipWs(string s, int i)
        {
            while (i < s.Length && char.IsWhiteSpace(s[i])) i++;
            return i;
        }

        /// <summary>读 s[i] 处的字符串字面量（s[i] 须为 '"'），返回解码内容并把 i 推到闭引号之后；未闭合返回 null。</summary>
        static string ReadString(string s, ref int i)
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
        static int SkipValue(string s, int i)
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

        /// <summary>把 s[i] 处开始的数组（前导空白允许）拆成各元素原文；结构坏掉返回原因（null=成功）。</summary>
        static string SplitArray(string s, ref int i, List<string> elements, string label)
        {
            i = SkipWs(s, i);
            if (i >= s.Length || s[i] != '[') return label + " 须为数组";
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

        /// <summary>把 s[i] 处开始的对象（前导空白允许）拆成键与值原文；结构坏掉返回原因（null=成功）。</summary>
        static string SplitObject(string s, ref int i, List<string> keys, List<string> values, string label)
        {
            i = SkipWs(s, i);
            if (i >= s.Length || s[i] != '{') return label + " 须为对象";
            i++;
            while (true)
            {
                i = SkipWs(s, i);
                if (i >= s.Length) return label + " 对象未闭合";
                if (s[i] == '}') { i++; return null; }
                if (s[i] != '"') return label + " 的键须为字符串";
                string key = ReadString(s, ref i);
                if (key == null) return label + " 的键字符串未闭合";
                i = SkipWs(s, i);
                if (i >= s.Length || s[i] != ':') return label + " 缺冒号（键 " + key + "）";
                i = SkipWs(s, i + 1);
                int start = i;
                int end = SkipValue(s, i);
                if (end < 0) return label + " 的字段 " + key + " 不是合法 JSON";
                keys.Add(key);
                values.Add(s.Substring(start, end - start).Trim());
                i = SkipWs(s, end);
                if (i >= s.Length) return label + " 对象未闭合";
                if (s[i] == ',') { i++; continue; }
                if (s[i] == '}') { i++; return null; }
                return label + " 缺逗号或 }（键 " + key + " 之后）";
            }
        }

        /// <summary>把一段 JSON 字符串原文解成 C# 字符串；不是字符串返回 null。</summary>
        static string AsString(string raw)
        {
            int i = 0;
            return ReadString(raw, ref i);
        }

        /// <summary>空串视为"没有"（JsonUtility 不给 null 区分）。</summary>
        static string NullIfEmpty(string value)
        {
            return string.IsNullOrEmpty(value) ? null : value;
        }
    }
}
