#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace SiliconEarth.Ugc.Editor
{
    /// <summary>扫描 _Reference/POLYGON 下的 prefab，生出模块目录。
    /// 这是重构后的"资产登记"：不再手工写 block.json，尺寸一律从 prefab 实测包围盒来。
    ///
    /// 收口（2026-12-09 实测 48 包 = 26,074 个 prefab，全量 22.6MB 不可用）：
    ///   · 只开放**城市主线包**（CityPacks），其余 36 包只记计数、标 reserve；
    ///   · 挡掉 other/fx、附件件（attach）、超过 64m 地块、占地 <0.25m² 的碎片；
    ///   · 建筑主件标 tier 0（建造面板首屏），其余城市件标 tier 1。
    /// 无头入口：PolygonCatalogueBuilder.RunBatch。</summary>
    public static class PolygonCatalogueBuilder
    {
        public const string RefRoot = "Assets/_External/Reference/_Reference/POLYGON";
        public const string OutPath = "Assets/UGC/Catalog/polygon-catalog.json";
        const int GridMeters = 2;
        const int MaxSkippedNotes = 80;

        /// <summary>城市主线包：与硅基城市街区直接相关。新增时同时改 tier 语义，别默默扩表。</summary>
        static readonly string[] CityPacks =
        {
            "AD-002", // PolygonShops 店铺
            "AD-007", // PolygonStreetRacer 街道/载具
            "AD-008", // PolygonNightclubs 夜店/夜景
            "AD-015", // PolygonNature 植被/地形
            "AD-018", // PolygonSciFiCity 科幻城市
            "AD-021", // PolygonTown 小镇
            "AD-022", // PolygonCity 城市核心
            "AD-025", // PolygonPrototype 原型模块
            "AD-027", // PolygonConstruction 施工
            "AD-029", // PolygonGangWarfare 街区/帮派
            "AD-035", // PolygonOffice 办公
            "AD-037"  // PolygonHeist 银行/掩体
        };

        [MenuItem("Silicon Earth/UGC/1. Rebuild POLYGON Catalog")]
        public static void RebuildMenu()
        {
            if (Rebuild(out string report)) Debug.Log("[UGC-CATALOG] " + report);
            else Debug.LogError("[UGC-CATALOG] " + report);
        }

        /// <summary>无头入口：扫完写目录并退出。退出码 0=有模块且已落盘。</summary>
        public static void RunBatch()
        {
            bool ok;
            string report;
            try { ok = Rebuild(out report); }
            catch (Exception e) { ok = false; report = "EXCEPTION " + e; }
            Debug.Log("[UGC-CATALOG] " + report);
            EditorApplication.Exit(ok ? 0 : 1);
        }

        public static bool Rebuild(out string report)
        {
            var sw = System.Diagnostics.Stopwatch.StartNew();
            if (!AssetDatabase.IsValidFolder(RefRoot))
            {
                report = "找不到参考库：" + RefRoot;
                return false;
            }

            // 48 包全量计数（只数，不实例化）
            int fullScanned = 0;
            string[] allPackDirs = AssetDatabase.GetSubFolders(RefRoot);
            var packDirs = new List<string>();
            for (int i = 0; i < allPackDirs.Length; i++)
            {
                string dir = allPackDirs[i].Replace('\\', '/');
                fullScanned += AssetDatabase.FindAssets("t:Prefab", new[] { dir }).Length;
                string name = Path.GetFileName(dir);
                if (Array.IndexOf(CityPacks, name) >= 0) packDirs.Add(dir);
            }

            var modules = new List<PolygonModule>(8192);
            var skipped = new List<string>();
            var packs = new List<CatalogPack>();
            int scanned = 0;
            int filteredOut = 0;

            for (int p = 0; p < packDirs.Count; p++)
            {
                string dir = packDirs[p];
                string pack = Path.GetFileName(dir);
                string packName = "";
                string[] guids = AssetDatabase.FindAssets("t:Prefab", new[] { dir });
                int packCount = 0;

                for (int i = 0; i < guids.Length; i++)
                {
                    string path = AssetDatabase.GUIDToAssetPath(guids[i]);
                    if (string.IsNullOrEmpty(path)) continue;
                    scanned++;
                    if (scanned % 200 == 0)
                        Debug.Log("[UGC-CATALOG] progress scanned=" + scanned + " accepted=" + modules.Count + " filtered=" + filteredOut);

                    string lower = path.ToLowerInvariant();
                    string name = Path.GetFileNameWithoutExtension(path);
                    if (name.IndexOf("_LOD", StringComparison.OrdinalIgnoreCase) >= 0 || lower.Contains("/lod"))
                    { Note(skipped, path + " → LOD"); filteredOut++; continue; }
                    if (lower.Contains("/_demo") || lower.Contains("/demo/"))
                    { Note(skipped, path + " → demo"); filteredOut++; continue; }

                    var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                    if (prefab == null) { Note(skipped, path + " → prefab 载入失败"); filteredOut++; continue; }

                    Bounds bounds;
                    int verts;
                    if (!Measure(prefab, out bounds, out verts))
                    { Note(skipped, path + " → 无渲染体"); filteredOut++; continue; }

                    Vector3 size = bounds.size;
                    if (size.x < 0.01f && size.y < 0.01f && size.z < 0.01f)
                    { Note(skipped, path + " → 包围盒为零"); filteredOut++; continue; }

                    string packOut;
                    string packNameOut;
                    string sub;
                    SplitPath(path, out packOut, out packNameOut, out sub);
                    packName = packNameOut;

                    var m = new PolygonModule
                    {
                        id = packOut.ToLowerInvariant() + "/" + Kebab(name),
                        guid = guids[i],
                        pack = packOut,
                        packName = packNameOut,
                        category = CategoryOf(path, name, sub),
                        subcategory = sub,
                        prefabPath = path,
                        size = size,
                        center = bounds.center,
                        cellsX = Cells(size.x),
                        cellsZ = Cells(size.z),
                        vertexHint = verts,
                        tags = TagsOf(name)
                    };

                    string reason;
                    if (!Accept(m, out reason)) { Note(skipped, path + " → " + reason); filteredOut++; continue; }
                    m.tier = TierOf(m);
                    modules.Add(m);
                    packCount++;
                }

                packs.Add(new CatalogPack
                {
                    pack = pack,
                    packName = packName,
                    tier = 0,
                    scanned = guids.Length,
                    count = packCount
                });
            }

            // 储备包：只记计数（窗口可显示"未开放"）
            for (int i = 0; i < allPackDirs.Length; i++)
            {
                string dir = allPackDirs[i].Replace('\\', '/');
                string pack = Path.GetFileName(dir);
                if (Array.IndexOf(CityPacks, pack) >= 0) continue;
                int n = AssetDatabase.FindAssets("t:Prefab", new[] { dir }).Length;
                string pn = "";
                var probe = AssetDatabase.FindAssets("t:Prefab", new[] { dir });
                if (probe.Length > 0)
                {
                    string first = AssetDatabase.GUIDToAssetPath(probe[0]);
                    string a, b, c;
                    SplitPath(first, out a, out b, out c);
                    pn = b;
                }
                packs.Add(new CatalogPack { pack = pack, packName = pn, tier = 1, scanned = n, count = 0 });
            }

            // 同名 prefab 在不同子目录会撞 id（首扫实测 20 处）——用子目录消歧，保证 Find(id) 不张冠李戴。
            int identityFixups = Disambiguate(modules);

            // 确定性：按 id 排序；包按 pack 排序。
            modules.Sort((a, b) => string.CompareOrdinal(a.id, b.id));
            packs.Sort((a, b) => string.CompareOrdinal(a.pack, b.pack));

            var catalog = new PolygonModuleCatalog
            {
                schema = PolygonModuleCatalog.SchemaConst,
                generatedAt = DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ"),
                sourceRoot = RefRoot,
                fullScanned = fullScanned,
                scannedPrefabs = scanned,
                accepted = modules.Count,
                filteredOut = filteredOut,
                skipped = skipped.ToArray(),
                packs = packs.ToArray(),
                modules = modules.ToArray()
            };

            Directory.CreateDirectory(Path.GetDirectoryName(OutPath));
            File.WriteAllText(OutPath, JsonUtility.ToJson(catalog, true), new UTF8Encoding(false));
            AssetDatabase.ImportAsset(OutPath, ImportAssetOptions.ForceUpdate);
            AssetDatabase.SaveAssets();

            sw.Stop();
            report = "fullScanned=" + fullScanned + " scanned=" + scanned + " accepted=" + modules.Count +
                     " filtered=" + filteredOut + " identityFixups=" + identityFixups + " packs=" + packDirs.Count +
                     " elapsed=" + sw.ElapsedMilliseconds + "ms";
            return modules.Count > 0;
        }

        // ── 收口 ────────────────────────────────────────────────────
        static bool Accept(PolygonModule m, out string reason)
        {
            reason = null;
            if (m.category == "other" || m.category == "fx") { reason = "类别不收"; return false; }
            if (m.id.IndexOf("attach", StringComparison.Ordinal) >= 0) { reason = "附件件"; return false; }
            if (Mathf.Max(m.size.x, m.size.z) > 64f) { reason = "超过地块 64m"; return false; }
            if (m.size.x * m.size.z < 0.25f) { reason = "占地 <0.25m²"; return false; }
            return true;
        }

        /// <summary>首屏「街道主件」= 整栋建筑，不是门窗/雨棚/招牌这类零件。</summary>
        static readonly string[] Tier0Exclude =
        {
            "sign", "poster", "decal", "awning", "door", "window", "roof", "stairs", "fence",
            "cover", "stack", "base", "floor", "fireescape", "planter", "ladder", "railing",
            "aircon", "ac-", "pipe", "vent", "balcony", "trim"
        };

        static int TierOf(PolygonModule m)
        {
            if (m.category != "building") return 1;
            float mx = Mathf.Max(m.size.x, m.size.z);
            if (mx < 3f || mx > 40f) return 1;
            string id = m.id;
            for (int i = 0; i < Tier0Exclude.Length; i++)
                if (id.IndexOf(Tier0Exclude[i], StringComparison.Ordinal) >= 0) return 1;
            return 0;
        }

        /// <summary>id 冲突消歧：同名项按 prefab 路径排序后加子目录段；仍冲突再追加序号。
        /// 返回被改写条数，写进回执，防止"悄悄改名"。</summary>
        static int Disambiguate(List<PolygonModule> modules)
        {
            var groups = new Dictionary<string, List<PolygonModule>>();
            for (int i = 0; i < modules.Count; i++)
            {
                var m = modules[i];
                List<PolygonModule> g;
                if (!groups.TryGetValue(m.id, out g)) { g = new List<PolygonModule>(); groups[m.id] = g; }
                g.Add(m);
            }

            int fixedCount = 0;
            foreach (var kv in groups)
            {
                if (kv.Value.Count < 2) continue;
                var list = kv.Value;
                list.Sort((a, b) => string.CompareOrdinal(a.prefabPath, b.prefabPath));
                var used = new HashSet<string>();
                for (int i = 0; i < list.Count; i++)
                {
                    var m = list[i];
                    string leaf = m.id.Substring(m.id.IndexOf('/') + 1);
                    string sub = Kebab((m.subcategory ?? "").Replace('/', '-'));
                    string candidate = string.IsNullOrEmpty(sub)
                        ? m.pack.ToLowerInvariant() + "/" + leaf
                        : m.pack.ToLowerInvariant() + "/" + sub + "/" + leaf;
                    if (used.Contains(candidate)) candidate = candidate + "-" + (i + 1);
                    used.Add(candidate);
                    m.id = candidate;
                    fixedCount++;
                }
            }
            return fixedCount;
        }

        // ── 实测包围盒 ──────────────────────────────────────────────
        static bool Measure(GameObject prefab, out Bounds bounds, out int verts)
        {
            bounds = default;
            verts = 0;
            GameObject go = null;
            try
            {
                go = UnityEngine.Object.Instantiate(prefab);
                go.transform.position = Vector3.zero;
                go.transform.rotation = Quaternion.identity;
                go.transform.localScale = Vector3.one;

                bool has = false;
                var renderers = go.GetComponentsInChildren<Renderer>(true);
                for (int i = 0; i < renderers.Length; i++)
                {
                    var r = renderers[i];
                    if (r == null) continue;
                    if (r is ParticleSystemRenderer || r is TrailRenderer || r is LineRenderer) continue;
                    if (!has) { bounds = r.bounds; has = true; }
                    else bounds.Encapsulate(r.bounds);
                }

                var filters = go.GetComponentsInChildren<MeshFilter>(true);
                for (int i = 0; i < filters.Length; i++)
                {
                    var mf = filters[i];
                    if (mf != null && mf.sharedMesh != null) verts += mf.sharedMesh.vertexCount;
                }
                return has;
            }
            finally
            {
                if (go != null) UnityEngine.Object.DestroyImmediate(go);
            }
        }

        static int Cells(float meters)
        {
            if (meters <= 0f) return 1;
            return Mathf.Max(1, Mathf.CeilToInt(meters / GridMeters - 0.001f));
        }

        // ── 路径/命名解析 ───────────────────────────────────────────
        static void SplitPath(string path, out string pack, out string packName, out string sub)
        {
            // Assets/_External/Reference/_Reference/POLYGON/AD-022/PolygonCity/Prefabs/Buildings/SM_X.prefab
            string rest = path.Substring(RefRoot.Length).TrimStart('/');
            string[] parts = rest.Split('/');
            pack = parts.Length > 0 ? parts[0] : "unknown";
            packName = parts.Length > 1 ? parts[1] : pack;
            sub = "";
            int pIdx = Array.IndexOf(parts, "Prefabs");
            if (pIdx >= 0 && pIdx + 2 < parts.Length)
            {
                var sb = new StringBuilder();
                for (int i = pIdx + 1; i < parts.Length - 1; i++)
                {
                    if (sb.Length > 0) sb.Append('/');
                    sb.Append(parts[i]);
                }
                sub = sb.ToString();
            }
        }

        static string Kebab(string name)
        {
            var sb = new StringBuilder(name.Length + 4);
            for (int i = 0; i < name.Length; i++)
            {
                char c = char.ToLowerInvariant(name[i]);
                if (char.IsLetterOrDigit(c)) sb.Append(c);
                else if (sb.Length > 0 && sb[sb.Length - 1] != '-') sb.Append('-');
            }
            return sb.ToString().Trim('-');
        }

        static string CategoryOf(string path, string name, string sub)
        {
            string lower = path.ToLowerInvariant();
            string s = (sub ?? "").ToLowerInvariant();
            if (s.StartsWith("trees") || s.StartsWith("plants") || s.StartsWith("rocks") || s.StartsWith("terrain"))
                return "environment";
            if (s.StartsWith("icons")) return "other";

            if (lower.Contains("/buildings/")) return "building";
            if (lower.Contains("/props/")) return "prop";
            if (lower.Contains("/vehicles/")) return "vehicle";
            if (lower.Contains("/environments/")) return "environment";
            if (lower.Contains("/characters/")) return "character";
            if (lower.Contains("/fx/")) return "fx";

            if (name.StartsWith("SM_Bld", StringComparison.OrdinalIgnoreCase)) return "building";
            if (name.StartsWith("SM_Prop", StringComparison.OrdinalIgnoreCase)) return "prop";
            if (name.StartsWith("SM_Veh", StringComparison.OrdinalIgnoreCase)) return "vehicle";
            if (name.StartsWith("SM_Env", StringComparison.OrdinalIgnoreCase)) return "environment";
            if (name.StartsWith("SM_Chr", StringComparison.OrdinalIgnoreCase)) return "character";
            if (name.StartsWith("FX_", StringComparison.OrdinalIgnoreCase)) return "fx";
            return "other";
        }

        static string[] TagsOf(string name)
        {
            string[] raw = name.Split('_');
            var list = new List<string>();
            for (int i = 0; i < raw.Length; i++)
            {
                string t = raw[i].Trim().ToLowerInvariant();
                if (t.Length < 3) continue;
                if (t == "sm" || t == "prop" || t == "veh" || t == "env" || t == "chr") continue;
                if (!list.Contains(t)) list.Add(t);
            }
            return list.ToArray();
        }

        static void Note(List<string> list, string note)
        {
            if (list.Count < MaxSkippedNotes) list.Add(note);
        }
    }
}
#endif
