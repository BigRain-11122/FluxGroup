using System;
using System.Collections.Generic;
using UnityEngine;

namespace SiliconEarth.Ugc
{
    /// <summary>模块目录：一份 JSON（{"modules":[...], "packs":[...]}），由 PolygonCatalogueBuilder 生成。
    /// 运行时只接字符串（TextAsset/文件读取由调用方做），与 UgcCatalog 的做法保持一致。</summary>
    [Serializable]
    public sealed class PolygonModuleCatalog
    {
        public const string SchemaConst = "silicon-earth.ugc.polygon-catalog/1";

        public string schema;
        public string generatedAt;
        public string sourceRoot;
        public int fullScanned;      // 全部 48 包 prefab 总数（含未收录）
        public int scannedPrefabs;   // 本次实际尝试测量的数量（城市主线包）
        public int accepted;
        public int filteredOut;      // 因类别/尺寸/附件被挡掉
        public string[] skipped = new string[0];
        public CatalogPack[] packs = new CatalogPack[0];
        public PolygonModule[] modules = new PolygonModule[0];

        public int Count => modules == null ? 0 : modules.Length;

        /// <summary>按 id 找模块；找不到返回 null。</summary>
        public PolygonModule Find(string id)
        {
            if (string.IsNullOrEmpty(id) || modules == null) return null;
            for (int i = 0; i < modules.Length; i++)
                if (modules[i] != null && modules[i].id == id) return modules[i];
            return null;
        }

        /// <summary>过滤：category 为空不限；tier&lt;0 不限；pack 为空不限。</summary>
        public PolygonModule[] Query(string category, int tier, string pack, string search)
        {
            if (modules == null) return new PolygonModule[0];
            var list = new List<PolygonModule>();
            string s = string.IsNullOrEmpty(search) ? null : search.ToLowerInvariant();
            for (int i = 0; i < modules.Length; i++)
            {
                var m = modules[i];
                if (m == null) continue;
                if (!string.IsNullOrEmpty(category) && m.category != category) continue;
                if (tier >= 0 && m.tier != tier) continue;
                if (!string.IsNullOrEmpty(pack) && m.pack != pack) continue;
                if (s != null)
                {
                    bool hit = m.id.ToLowerInvariant().Contains(s)
                               || (m.packName != null && m.packName.ToLowerInvariant().Contains(s))
                               || (m.subcategory != null && m.subcategory.ToLowerInvariant().Contains(s));
                    if (!hit) continue;
                }
                list.Add(m);
            }
            return list.ToArray();
        }

        /// <summary>某一类下的模块；category 为空返回全部。</summary>
        public PolygonModule[] ByCategory(string category)
        {
            if (modules == null) return new PolygonModule[0];
            if (string.IsNullOrEmpty(category)) return modules;
            var list = new List<PolygonModule>();
            for (int i = 0; i < modules.Length; i++)
                if (modules[i] != null && modules[i].category == category) list.Add(modules[i]);
            return list.ToArray();
        }

        /// <summary>目录里出现过的所有类别（稳定排序）。</summary>
        public string[] Categories()
        {
            var set = new List<string>();
            if (modules != null)
                for (int i = 0; i < modules.Length; i++)
                    if (modules[i] != null && !string.IsNullOrEmpty(modules[i].category) && !set.Contains(modules[i].category))
                        set.Add(modules[i].category);
            set.Sort(StringComparer.Ordinal);
            return set.ToArray();
        }

        public static bool TryParse(string json, out PolygonModuleCatalog catalog, out string error)
        {
            catalog = null;
            error = "";
            if (string.IsNullOrWhiteSpace(json)) { error = "目录为空"; return false; }
            PolygonModuleCatalog parsed;
            try { parsed = JsonUtility.FromJson<PolygonModuleCatalog>(json); }
            catch (Exception e) { error = "JSON 解析失败：" + e.Message; return false; }
            if (parsed == null) { error = "JSON 解析失败"; return false; }
            if (parsed.schema != SchemaConst) { error = "schema 必须为 " + SchemaConst; return false; }
            if (parsed.modules == null) parsed.modules = new PolygonModule[0];
            if (parsed.packs == null) parsed.packs = new CatalogPack[0];
            catalog = parsed;
            return true;
        }
    }
}
