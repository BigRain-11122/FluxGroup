using System;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using UnityEngine;

namespace SiliconEarth.Ugc
{
    /// <summary>一条采用记录（契约 CONTRACTS/adoption.schema.json v1，ugc-adoption/1）。引擎侧镜像：必填/常量/枚举/正则与契约一致；
    /// "多出字段"由世界侧 tools/adoption_check.py 把关（JsonUtility 不报未知字段）。
    /// 采用不是客户端动作：客户端只读本记录，呈现"谁采用了什么、变了什么"。</summary>
    [Serializable]
    public sealed class AdoptionRecord
    {
        public string api;
        public string package_id;
        public string package_version;
        public Adopter adopter;
        public Scope scope;
        public int day;
        public Affects affects;
        public string evidence;
        public string source;
        public string[] derived_from;   // 可选：本次采用的作品派生自哪些包 id（≤8），只用于署名/追溯

        [Serializable] public sealed class Adopter { public string kind; public string id; }
        [Serializable] public sealed class Scope { public string region_id; }
        [Serializable] public sealed class Affects { public float cost; public float lead_days; public float power; }
    }

    /// <summary>采用记录（只读）。输入一份 JSON：记录数组 [{...},{...}]，或单个记录对象 {...}。
    /// 逐条按契约校验：合格的进 records；不合格的跳过并计数（skipReasons 带"records[N]："前缀，N=原数组下标）。
    /// 整份文件结构坏掉（空、不是数组/对象、元素不是合法 JSON、数组未闭合）才算整份坏，返回 false。
    /// 运行时类只接字符串：TextAsset/文件的读取由调用方做。</summary>
    public sealed class AdoptionLog
    {
        public const string ApiConst = "silicon-earth/ugc-adoption/1";
        public static readonly string[] AdopterKinds = { "resident", "player", "org" };
        public static readonly string[] RegionIds = { "R01", "R02", "R03", "R04", "R05", "R06", "R07", "R08", "R09" };

        static readonly Regex IdPattern = new Regex("^[a-z0-9][a-z0-9-]{2,47}$");
        static readonly Regex VersionPattern = new Regex("^[0-9]+\\.[0-9]+\\.[0-9]+$");

        public AdoptionRecord[] records = new AdoptionRecord[0];
        public string[] skipReasons = new string[0];

        public int Count { get { return records.Length; } }
        public int Skipped { get { return skipReasons.Length; } }

        /// <summary>某包某版本是否已在某区被采用。三个参数都要给全（采用是精确事件：谁在哪个区采用了哪个版本）；
        /// 任一为空返回 false。</summary>
        public bool IsAdopted(string packageId, string version, string regionId)
        {
            return Find(packageId, version, regionId) != null;
        }

        /// <summary>第一条匹配的采用记录（取 adopter/day 用）；找不到返回 null。</summary>
        public AdoptionRecord Find(string packageId, string version, string regionId)
        {
            if (string.IsNullOrEmpty(packageId) || string.IsNullOrEmpty(version) || string.IsNullOrEmpty(regionId)) return null;
            for (int i = 0; i < records.Length; i++)
            {
                AdoptionRecord r = records[i];
                if (r.package_id == packageId && r.package_version == version && r.scope.region_id == regionId) return r;
            }
            return null;
        }

        public static bool TryParse(string json, out AdoptionLog log, out string error)
        {
            log = null;
            error = "";
            if (string.IsNullOrWhiteSpace(json)) { error = "采用记录为空"; return false; }
            int i = 0;
            if (json[0] == '\uFEFF') i = 1; // 去 BOM
            i = UgcCatalog.SkipWs(json, i);
            var elements = new List<string>();
            if (i < json.Length && json[i] == '{')
            {
                // 单条记录对象：整份当作一条
                int end = UgcCatalog.SkipValue(json, i);
                if (end < 0) { error = "采用记录不是合法 JSON"; return false; }
                if (UgcCatalog.SkipWs(json, end) != json.Length) { error = "采用记录对象之后还有多余内容"; return false; }
                elements.Add(json.Substring(i).Trim());
            }
            else if (i < json.Length && json[i] == '[')
            {
                string arrErr = UgcCatalog.SplitArray(json, ref i, elements, "records");
                if (arrErr != null) { error = arrErr; return false; }
                if (UgcCatalog.SkipWs(json, i) != json.Length) { error = "records 数组之后还有多余内容"; return false; }
            }
            else
            {
                error = "采用记录须为数组 [{...},{...}] 或单个对象 {...}";
                return false;
            }
            log = Build(elements);
            return true;
        }

        public override string ToString()
        {
            return "AdoptionLog: 有效 " + records.Length + " 条 · 跳过 " + skipReasons.Length + " 条";
        }

        // ───────────── 逐条校验 ─────────────

        static AdoptionLog Build(List<string> elements)
        {
            var log = new AdoptionLog();
            var ok = new List<AdoptionRecord>();
            var bad = new List<string>();
            for (int n = 0; n < elements.Count; n++)
            {
                string raw = elements[n];
                string reason = null;
                AdoptionRecord r = null;
                if (raw.Length == 0 || raw[0] != '{') reason = "不是记录对象";
                else
                {
                    try { r = JsonUtility.FromJson<AdoptionRecord>(raw); }
                    catch (Exception e) { r = null; reason = "JSON 解析失败：" + e.Message; }
                    if (r != null) reason = Validate(r, raw);
                }
                if (reason == null) ok.Add(r);
                else bad.Add("records[" + n + "]：" + reason);
            }
            log.records = ok.ToArray();
            log.skipReasons = bad.ToArray();
            return log;
        }

        static readonly string[] RequiredObjects = { "adopter", "scope", "affects" };

        /// <summary>按契约逐字段检查；合格返回 null，否则返回原因。
        /// raw 是这条记录的原文：嵌套类 adopter/scope/affects "有没有写"只能看原文——JsonUtility 对缺失的嵌套类给零值实例而不是 null
        /// （r.affects == null 永不成立），光看字段分不清"没写这个键"和"写了但内容为空"。键缺失 → "缺 X"；键在但内容不合格 → 字段级原因。</summary>
        static string Validate(AdoptionRecord r, string raw)
        {
            if (r.api != ApiConst) return "api 必须为 " + ApiConst;
            if (string.IsNullOrEmpty(r.package_id) || !IdPattern.IsMatch(r.package_id)) return "package_id 不合格（^[a-z0-9][a-z0-9-]{2,47}$）";
            if (string.IsNullOrEmpty(r.package_version) || !VersionPattern.IsMatch(r.package_version)) return "package_version 须为语义化版本 x.y.z";
            string missing = FirstMissingKey(raw, RequiredObjects);
            if (missing != null) return "缺 " + missing;
            if (r.adopter == null || string.IsNullOrEmpty(r.adopter.kind) || Array.IndexOf(AdopterKinds, r.adopter.kind) < 0) return "adopter.kind 不在枚举内";
            if (string.IsNullOrEmpty(r.adopter.id) || r.adopter.id.Length > 64) return "adopter.id 长度 1–64";
            if (r.scope == null || string.IsNullOrEmpty(r.scope.region_id) || Array.IndexOf(RegionIds, r.scope.region_id) < 0) return "scope.region_id 不在九区 R01–R09 内";
            if (r.day < 1) return "day 须 ≥ 1";
            if (r.affects == null) return "缺 affects";
            if (string.IsNullOrEmpty(r.evidence) || r.evidence.Length > 200) return "evidence 长度 1–200";
            if (string.IsNullOrEmpty(r.source) || r.source.Length > 64) return "source 长度 1–64";
            if (r.derived_from != null)
            {
                if (r.derived_from.Length > 8) return "derived_from 超过 8 项";
                foreach (var d in r.derived_from) if (string.IsNullOrEmpty(d) || !IdPattern.IsMatch(d)) return "derived_from 含不合格 id";
            }
            return null;
        }

        /// <summary>扫一遍记录对象 {...} 的顶层键，返回 keys 里按顺序第一个没出现的；都出现返回 null。
        /// 只看顶层（嵌套对象里同名的键不算）。扫描中途发现结构不对就当"没缺"返回 null，交给字段检查去报——
        /// 走到这里说明 JsonUtility 已经放行过，正常不会触发。</summary>
        static string FirstMissingKey(string raw, string[] keys)
        {
            var present = new HashSet<string>();
            int i = UgcCatalog.SkipWs(raw, 0);
            if (i >= raw.Length || raw[i] != '{') return null;
            i++;
            while (true)
            {
                i = UgcCatalog.SkipWs(raw, i);
                if (i >= raw.Length) return null;
                if (raw[i] == '}') break;
                if (raw[i] != '"') return null;
                string key = UgcCatalog.ReadString(raw, ref i);
                if (key == null) return null;
                i = UgcCatalog.SkipWs(raw, i);
                if (i >= raw.Length || raw[i] != ':') return null;
                i = UgcCatalog.SkipValue(raw, i + 1);
                if (i < 0) return null;
                present.Add(key);
                i = UgcCatalog.SkipWs(raw, i);
                if (i >= raw.Length) return null;
                if (raw[i] == ',') { i++; continue; }
                if (raw[i] != '}') return null;
                break;
            }
            for (int k = 0; k < keys.Length; k++) if (!present.Contains(keys[k])) return keys[k];
            return null;
        }
    }
}
