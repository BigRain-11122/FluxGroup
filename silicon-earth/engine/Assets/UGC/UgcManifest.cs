using System;
using System.Text.RegularExpressions;
using UnityEngine;

namespace SiliconEarth.Ugc
{
    /// <summary>UGC 包清单（契约 CONTRACTS/ugc-package.schema.json v1.1，D18）。
    /// 引擎侧镜像：必填/常量/枚举/正则与契约一致；"多出字段"由导入前的 tools/ugc_package_check.py 把关（JsonUtility 不报未知字段）。
    /// v1.1 只加可选字段 derived_from（署名/引用链）与 attribution_note；缺省时为 null，v1 包原样可读。
    /// 包里不许有代码——这里只读清单，不加载任何脚本。</summary>
    [Serializable]
    public sealed class UgcManifest
    {
        public string api;
        public string id;
        public string version;
        public string type;
        public string title;
        public string author;
        public string entry;
        public string[] deps;
        public string[] derived_from;      // 可选：派生自哪些包 id（≤8），只用于署名/追溯，不是运行时依赖
        public string attribution_note;    // 可选：署名说明（≤200 字）
        public Affects affects;
        public Sandbox sandbox;
        public Moderation moderation;
        public string license;

        [Serializable] public sealed class Affects { public float cost; public float lead_days; public float power; }
        [Serializable] public sealed class Sandbox { public bool passed; public string evidence; }
        [Serializable] public sealed class Moderation { public string status; public string note; }

        public const string ApiConst = "silicon-earth/world/ugc/1";
        public static readonly string[] Types = { "tool", "prop", "sign", "scene-kit", "character-kit", "institution" };
        public static readonly string[] ModerationStates = { "pending", "approved", "rejected" };
        static readonly Regex IdPattern = new Regex("^[a-z0-9][a-z0-9-]{2,47}$");
        static readonly Regex VersionPattern = new Regex("^[0-9]+\\.[0-9]+\\.[0-9]+$");
        static readonly Regex EntryPattern = new Regex("^Assets/.*\\.(prefab|png|asset|json)$");

        public bool IsAdoptable
        {
            get { return sandbox != null && sandbox.passed && moderation != null && moderation.status == "approved"; }
        }

        public static bool TryParse(string json, out UgcManifest manifest, out string error)
        {
            manifest = null;
            error = "";
            if (string.IsNullOrWhiteSpace(json)) { error = "清单为空"; return false; }
            UgcManifest m;
            try { m = JsonUtility.FromJson<UgcManifest>(json); }
            catch (Exception e) { error = "JSON 解析失败：" + e.Message; return false; }
            if (m == null) { error = "JSON 解析失败"; return false; }
            if (m.api != ApiConst) { error = "api 必须为 " + ApiConst; return false; }
            if (string.IsNullOrEmpty(m.id) || !IdPattern.IsMatch(m.id)) { error = "id 不合格（^[a-z0-9][a-z0-9-]{2,47}$）"; return false; }
            if (string.IsNullOrEmpty(m.version) || !VersionPattern.IsMatch(m.version)) { error = "version 须为语义化版本 x.y.z"; return false; }
            if (Array.IndexOf(Types, m.type) < 0) { error = "type 不在枚举内"; return false; }
            if (string.IsNullOrEmpty(m.title) || m.title.Length > 40) { error = "title 长度 1–40"; return false; }
            if (string.IsNullOrEmpty(m.author) || m.author.Length > 64) { error = "author 长度 1–64"; return false; }
            if (string.IsNullOrEmpty(m.entry) || !EntryPattern.IsMatch(m.entry)) { error = "entry 须为 Assets/ 下的 prefab/png/asset/json"; return false; }
            if (m.deps != null && m.deps.Length > 8) { error = "deps 超过 8 项"; return false; }
            if (m.deps != null) { foreach (var d in m.deps) if (string.IsNullOrEmpty(d) || !IdPattern.IsMatch(d)) { error = "deps 含不合格 id"; return false; } }
            if (m.derived_from != null && m.derived_from.Length > 8) { error = "derived_from 超过 8 项"; return false; }
            if (m.derived_from != null) { foreach (var d in m.derived_from) if (string.IsNullOrEmpty(d) || !IdPattern.IsMatch(d)) { error = "derived_from 含不合格 id"; return false; } }
            if (m.attribution_note != null && m.attribution_note.Length > 200) { error = "attribution_note 超过 200 字"; return false; }
            if (m.sandbox == null) { error = "缺 sandbox（试跑证据）"; return false; }
            if (string.IsNullOrEmpty(m.sandbox.evidence)) { error = "sandbox.evidence 不能为空"; return false; }
            if (m.moderation == null) { error = "缺 moderation"; return false; }
            if (Array.IndexOf(ModerationStates, m.moderation.status) < 0) { error = "moderation.status 不在枚举内"; return false; }
            manifest = m;
            return true;
        }
    }
}
