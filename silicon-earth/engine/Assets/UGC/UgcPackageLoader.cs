using System;
using System.Collections.Generic;
using System.IO;
using System.Text.RegularExpressions;
using UnityEngine;

namespace SiliconEarth.Ugc
{
    /// <summary>一次加载的结果。失败不抛异常：ok=false、instance=null、error=可展示的原因。
    /// 成功时 instance 已挂在父节点下，bundle/prefab 持有引用直到 Unload；Unload 之后 instance/bundle/prefab 清空。</summary>
    public sealed class UgcLoadResult
    {
        public bool ok;
        public GameObject instance;
        public string error = "";
        public AssetBundle bundle { get; internal set; }
        public GameObject prefab { get; internal set; }
        internal bool released;

        internal static UgcLoadResult Fail(string reason)
        {
            return new UgcLoadResult { error = string.IsNullOrEmpty(reason) ? "未知错误" : reason };
        }

        internal static UgcLoadResult Ok(GameObject instance, GameObject prefab, AssetBundle bundle)
        {
            return new UgcLoadResult { ok = true, instance = instance, prefab = prefab, bundle = bundle };
        }

        public override string ToString()
        {
            if (!ok) return "UGC 加载失败：" + error;
            return "UGC 已加载：" + (instance != null ? instance.name : "(已卸载)");
        }
    }

    /// <summary>UGC 包运行时加载（B27 第一步，无 Addressables）：本地 AssetBundle 文件 → 核对内嵌 manifest → 取入口 → 实例化。
    /// 磁盘布局（包 id / 版本各占一层，bundle 文件名 = 包 id）：
    ///   &lt;StreamingAssets&gt;/ugc/&lt;id&gt;/&lt;version&gt;/&lt;id&gt;
    /// 包内约定：①一个名为 manifest 的 TextAsset（源文件 manifest.json），内容须含 id/version，且与清单完全一致——版本不符拒载；
    ///          ②清单 entry 所指的 prefab（按文件名取，去扩展名）。包里不许有代码：这里只取 GameObject，不加载任何脚本。
    /// 样板：Samples/Packages/test-pkg-001（源）与 Samples/Bundles/ugc/test-pkg-001/1.0.0（打好的包；编辑器内按显式路径加载）。
    /// 所有失败路径都返回 ok=false，不抛异常。同一个 bundle 文件请都走本 Loader：内部按规范化全路径去重 + 引用计数，最后一个持有者 Unload 时才真正 Unload(true)。
    /// 为什么要自己去重——团结 2022.3.62t19 实测：AssetBundle.LoadFromFile 不复用已加载的包。同一路径第二次 LoadFromFile 不会拿回同一个对象，
    /// 而是返回 null 并报 "another AssetBundle with the same files is already loaded"（内容相同的另一份拷贝同时加载也一样）。引擎按包内容认包、不按路径，
    /// 所以本 Loader 按路径登记已加载的包：命中就复用（引用 +1），未命中才 LoadFromFile 并登记；最后一个持有者释放时 Unload(true) 并移出登记表。
    /// 局限：登记表只认路径——同一份文件的两个拷贝（路径不同、字节相同）同时加载仍会撞上引擎的这条限制，调用方别这么部署。</summary>
    public static class UgcPackageLoader
    {
        public const string BundleRoot = "ugc";                 // StreamingAssets 下的根目录
        public const string EmbeddedManifestName = "manifest";  // 包内嵌清单的资产名（源文件 manifest.json）

        static readonly Regex IdPattern = new Regex("^[a-z0-9][a-z0-9-]{2,47}$");
        static readonly Regex VersionPattern = new Regex("^[0-9]+\\.[0-9]+\\.[0-9]+$");

        /// <summary>一个已加载的 bundle 及其持有者数（同包多实例 / 多区采用）：refs 减到 0 才真正 Unload(true)。</summary>
        sealed class BundleEntry
        {
            public string key;       // 在登记表里的键（CacheKey）
            public AssetBundle bundle;
            public int refs;
        }

        // 已加载 bundle 的登记表：规范化全路径 → 条目。只在主线程访问（AssetBundle API 本身就只能在主线程用）。
        static readonly Dictionary<string, BundleEntry> Loaded = new Dictionary<string, BundleEntry>();

        [Serializable] sealed class EmbeddedManifest { public string id; public string version; }

        /// <summary>运行时约定的 bundle 路径：Application.streamingAssetsPath + "/ugc/&lt;id&gt;/&lt;version&gt;/&lt;id&gt;"。
        /// 清单 id/version 不合格（含路径分隔符等）返回 null，不拼路径。</summary>
        public static string DefaultBundlePath(UgcManifest manifest)
        {
            if (manifest == null || string.IsNullOrEmpty(manifest.id) || !IdPattern.IsMatch(manifest.id)) return null;
            if (string.IsNullOrEmpty(manifest.version) || !VersionPattern.IsMatch(manifest.version)) return null;
            return Application.streamingAssetsPath + "/" + BundleRoot + "/" + manifest.id + "/" + manifest.version + "/" + manifest.id;
        }

        /// <summary>按运行时约定路径加载（见 DefaultBundlePath）。</summary>
        public static UgcLoadResult Load(UgcManifest manifest, Transform parent = null)
        {
            string path = DefaultBundlePath(manifest);
            if (path == null) return UgcLoadResult.Fail(CheckManifest(manifest) ?? "清单 id/version 不合格");
            return Load(manifest, path, parent);
        }

        /// <summary>从 bundlePath 加载并实例化到 parent 下（parent 可为 null）。失败返回 ok=false，不抛异常：
        /// 清单不合格 / 文件不存在 / bundle 坏 / 未内嵌 manifest 或版本不符 / 入口资产缺失 / 实例化异常。
        /// 同一个文件（规范化全路径相同）已在登记表里就直接复用那份 bundle，不再 LoadFromFile（引擎不支持重复加载，见类注释）。
        /// 失败时本次占用的引用会归还，不留半截状态。</summary>
        public static UgcLoadResult Load(UgcManifest manifest, string bundlePath, Transform parent = null)
        {
            AssetBundle bundle = null;
            bool handedOver = false;
            try
            {
                string problem = CheckManifest(manifest);
                if (problem != null) return UgcLoadResult.Fail(problem);
                if (string.IsNullOrWhiteSpace(bundlePath)) return UgcLoadResult.Fail("bundle 路径为空");
                if (!File.Exists(bundlePath)) return UgcLoadResult.Fail("bundle 文件不存在：" + bundlePath);

                string key = CacheKey(bundlePath);
                BundleEntry entry;
                if (Loaded.TryGetValue(key, out entry))
                {
                    if (entry.bundle != null) bundle = entry.bundle;   // 命中：复用已加载的包
                    else Loaded.Remove(key);                           // 包已被外部卸掉：当作没加载过，重新读盘
                }
                if (bundle == null)
                {
                    bundle = AssetBundle.LoadFromFile(bundlePath);
                    if (bundle == null) return UgcLoadResult.Fail("bundle 加载失败（文件损坏或不是 AssetBundle）：" + bundlePath);
                    entry = new BundleEntry { key = key, bundle = bundle };
                    Loaded.Add(key, entry);
                }
                entry.refs++;

                string fail = VerifyEmbeddedManifest(bundle, manifest);
                if (fail != null) return UgcLoadResult.Fail(fail);

                string entryName = Path.GetFileNameWithoutExtension(manifest.entry);
                GameObject prefab = bundle.LoadAsset<GameObject>(entryName);
                if (prefab == null) prefab = bundle.LoadAsset<GameObject>(EntryAssetPath(manifest.entry));
                if (prefab == null) return UgcLoadResult.Fail("入口资产缺失：" + entryName + "（清单 entry=" + manifest.entry + "）");

                GameObject instance = UnityEngine.Object.Instantiate(prefab, parent, false);
                handedOver = true;
                return UgcLoadResult.Ok(instance, prefab, bundle);
            }
            catch (Exception e)
            {
                return UgcLoadResult.Fail("加载异常：" + e.Message);
            }
            finally
            {
                if (bundle != null && !handedOver) Release(bundle); // 失败路径：归还本次占用的引用
            }
        }

        /// <summary>卸载：销毁 instance，再对 bundle Unload(true)。引用计数未减到 0（同包还有别的实例）时只销毁实例、不卸 bundle。
        /// 重复调用、传 null、传失败结果都安全。</summary>
        public static void Unload(UgcLoadResult result)
        {
            if (result == null || !result.ok || result.released) return;
            result.released = true;
            GameObject go = result.instance;
            AssetBundle bundle = result.bundle;
            result.instance = null;
            result.prefab = null;
            result.bundle = null;
            if (go != null)
            {
                if (Application.isPlaying) UnityEngine.Object.Destroy(go);
                else UnityEngine.Object.DestroyImmediate(go);
            }
            Release(bundle);
        }

        // ───────────── 内部 ─────────────

        static string CheckManifest(UgcManifest manifest)
        {
            if (manifest == null) return "清单为空";
            if (string.IsNullOrEmpty(manifest.id) || !IdPattern.IsMatch(manifest.id)) return "清单 id 不合格";
            if (string.IsNullOrEmpty(manifest.version) || !VersionPattern.IsMatch(manifest.version)) return "清单 version 不合格";
            if (string.IsNullOrEmpty(manifest.entry)) return "清单 entry 为空";
            return null;
        }

        /// <summary>bundle 内嵌的 manifest 必须能读出 id/version，且与清单完全一致；不一致返回原因（含两边的值）。</summary>
        static string VerifyEmbeddedManifest(AssetBundle bundle, UgcManifest manifest)
        {
            TextAsset ta = bundle.LoadAsset<TextAsset>(EmbeddedManifestName);
            if (ta == null) return "bundle 未内嵌 manifest，无法核对版本";
            EmbeddedManifest em;
            try { em = JsonUtility.FromJson<EmbeddedManifest>(ta.text); }
            catch (Exception e) { return "bundle 内嵌 manifest 不是合法 JSON：" + e.Message; }
            if (em == null || string.IsNullOrEmpty(em.id) || string.IsNullOrEmpty(em.version)) return "bundle 内嵌 manifest 缺 id/version";
            if (em.id != manifest.id) return "包 id 不符：bundle=" + em.id + "，清单=" + manifest.id;
            if (em.version != manifest.version) return "版本不符：bundle=" + em.version + "，清单=" + manifest.version;
            return null;
        }

        /// <summary>入口在 bundle 里的全名（去扩展名、小写），文件名取不到时兜底。</summary>
        static string EntryAssetPath(string entry)
        {
            string p = entry.ToLowerInvariant();
            int dot = p.LastIndexOf('.');
            int slash = p.LastIndexOf('/');
            return (dot > slash) ? p.Substring(0, dot) : p;
        }

        /// <summary>登记表的键：规范化全路径。Path.GetFullPath 消掉 ./、../ 和分隔符混写；
        /// Windows 文件系统不分大小写，统一转大写，免得同一路径两种写法被当成两个包又去 LoadFromFile。</summary>
        static string CacheKey(string bundlePath)
        {
            string full = Path.GetFullPath(bundlePath);
            return Path.DirectorySeparatorChar == '\\' ? full.ToUpperInvariant() : full;
        }

        /// <summary>按 bundle 对象找回它的登记条目（Release 只拿得到对象）；没登记返回 null。</summary>
        static BundleEntry FindEntry(AssetBundle bundle)
        {
            foreach (BundleEntry e in Loaded.Values)
                if (ReferenceEquals(e.bundle, bundle)) return e;
            return null;
        }

        /// <summary>归还一个引用：还有别的持有者就只减计数；减到 0 就移出登记表并 Unload(true)。
        /// 没登记过的 bundle（理论上有：登记表被外部 Unload 清掉过的旧对象）直接走卸载分支——已销毁的只清账，不抛。</summary>
        static void Release(AssetBundle bundle)
        {
            if (ReferenceEquals(bundle, null)) return;
            BundleEntry entry = FindEntry(bundle);
            if (entry != null)
            {
                if (entry.refs > 1) { entry.refs--; return; }
                Loaded.Remove(entry.key);
            }
            if (bundle == null) return; // 已被外部销毁：只清账
            try { bundle.Unload(true); }
            catch (Exception e) { Debug.LogWarning("UGC bundle 卸载失败：" + e.Message); }
        }
    }
}
