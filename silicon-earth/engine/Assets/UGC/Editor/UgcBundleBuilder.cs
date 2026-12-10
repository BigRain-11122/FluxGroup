#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace SiliconEarth.Ugc.Editor
{
    /// <summary>UGC 源包 → AssetBundle 批处理（P0-4 产线第二步）。
    ///
    /// 入口（无头）：
    ///   Tuanjie.exe -batchmode -quit -projectPath &lt;engine&gt; \
    ///     -executeMethod SiliconEarth.Ugc.Editor.UgcBundleBuilder.BuildFromArgs \
    ///     -ugcManifest &lt;ugc-manifest.json&gt; [-ugcOut &lt;dir&gt;] -logFile &lt;log&gt;
    /// 输入 = tools/ugc_manifest.py 产出的清单（world/build/ugc-manifest.json）；
    /// 输出 = &lt;out&gt;/&lt;id&gt;/&lt;version&gt;/&lt;id&gt;（运行时约定，见 UgcPackageLoader.DefaultBundlePath）+ 同目录 receipt.json。
    ///
    /// 为什么先暂存：包源在引擎工程外（world/ugc/...），AssetBundleBuild 只认 Assets/ 下的工程相对路径；
    /// 所以按清单把包内文件原样拷到 Assets/UGC/Staging/&lt;id&gt;/&lt;version&gt;/ 再打，打完清掉暂存区，只留 bundle 与回执。
    /// 运行时还要一份名为 manifest 的 TextAsset（UgcPackageLoader.EmbeddedManifestName），这里把包的 package.json 复制成 manifest.json 一并打进包。
    ///
    /// 判据：回执 rc=0 才允许进包；任何异常都会先写 rc!=0 的回执再抛，不许静默失败。</summary>
    public static class UgcBundleBuilder
    {
        public const string DefaultOut = "Assets/StreamingAssets/ugc";
        public const string StagingRoot = "Assets/UGC/Staging";
        public const string ReceiptName = "receipt.json";
        public const string EmbeddedManifestName = "manifest";

        const string ManifestArg = "-ugcManifest";
        const string OutArg = "-ugcOut";
        const char Nl = (char)10;

        // ── 清单模型（world/build/ugc-manifest.json，api=ugc-manifest/v1）──
        [Serializable] sealed class ManifestDoc
        {
            public string api;
            public string generated_at;
            public string root;
            public ManifestPackage[] packages;
        }

        [Serializable] sealed class ManifestPackage
        {
            public string id;
            public string version;
            public string region;
            public string source_dir;      // 仓库相对（--root 起算）
            public ManifestFileEntry[] files;
            public string content_hash;
        }

        [Serializable] sealed class ManifestFileEntry
        {
            public string path;            // 包目录内相对路径
            public string sha256;
            public long bytes;
        }

        /// <summary>无头入口：打完全部包后按结果退出（0=全成功）。异常一律退出码 1。</summary>
        public static void BuildFromArgs()
        {
            int rc;
            string report;
            try
            {
                rc = Build(out report);
            }
            catch (Exception e)
            {
                Debug.LogError("[UGC-BUILD] EXCEPTION " + e);
                EditorApplication.Exit(1);
                return;
            }
            if (rc == 0) Debug.Log("[UGC-BUILD] " + report);
            else Debug.LogError("[UGC-BUILD] " + report);
            EditorApplication.Exit(rc);
        }

        /// <summary>真正的构建流程。成功返回 0 并给出逐包报告；失败抛异常（回执已写）。</summary>
        public static int Build(out string report)
        {
            var log = new StringBuilder();

            string manifestPath = ArgValue(ManifestArg);
            if (string.IsNullOrEmpty(manifestPath)) throw new ArgumentException("缺少 " + ManifestArg + " <ugc-manifest.json>");
            manifestPath = Path.GetFullPath(manifestPath);
            if (!File.Exists(manifestPath)) throw new FileNotFoundException("清单不存在", manifestPath);

            string outArg = ArgValue(OutArg);
            if (string.IsNullOrEmpty(outArg)) outArg = DefaultOut;

            string engineRoot = Path.GetDirectoryName(Application.dataPath);          // .../silicon-earth/engine
            string repoRoot = Path.GetDirectoryName(engineRoot);                      // .../silicon-earth
            string outFull = Path.GetFullPath(Path.Combine(engineRoot, outArg));
            string outDirName = new DirectoryInfo(outFull).Name;
            string stagingAbs = Path.Combine(engineRoot, StagingRoot.Replace('/', Path.DirectorySeparatorChar));

            ManifestDoc doc = ParseManifest(manifestPath);
            if (doc.packages == null || doc.packages.Length == 0)
                throw new InvalidDataException("清单里没有包：" + manifestPath);

            var seen = new HashSet<string>(StringComparer.Ordinal);
            foreach (ManifestPackage p in doc.packages)
            {
                CheckPackage(p);
                // BuildAssetBundles 会在输出根留一份以目录名命名的总清单，和同名包目录互盖
                if (string.Equals(p.id, outDirName, StringComparison.Ordinal))
                    throw new InvalidDataException("包 id 与输出目录同名，会盖掉 BuildAssetBundles 的总清单：" + p.id);
                string key = p.id + "@" + p.version;
                if (!seen.Add(key)) throw new InvalidDataException("清单里有重复包：" + key);
            }

            CleanDirectory(stagingAbs);
            Directory.CreateDirectory(stagingAbs);

            try
            {
                var builds = new List<AssetBundleBuild>(doc.packages.Length);
                foreach (ManifestPackage p in doc.packages) builds.Add(Stage(p, repoRoot, engineRoot, stagingAbs, log));
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

                // 统一一次构建：所有包的 AssetBundleBuild 一起交给 BuildAssetBundles，避免多次构建互相覆盖总清单
                BuildAll(builds, outFull);
                WriteSuccessReceipts(doc, outFull, log);
            }
            catch (Exception e)
            {
                // 任何异常：先给每个包写 rc!=0 的回执，再抛
                WriteFailureReceipts(doc, outFull, e.Message);
                report = log.ToString() + "FAIL " + e.Message;
                throw;
            }
            finally
            {
                CleanDirectory(stagingAbs);
            }

            report = log.ToString();
            return 0;
        }

        // ── 暂存：把包源拷进工程 ─────────────────────────────────────
        static AssetBundleBuild Stage(ManifestPackage pkg, string repoRoot, string engineRoot, string stagingAbs, StringBuilder log)
        {
            string pkgStaging = Path.Combine(stagingAbs, pkg.id, pkg.version);
            Directory.CreateDirectory(pkgStaging);

            string srcDir = ResolveSourceDir(pkg.source_dir, repoRoot);
            if (!Directory.Exists(srcDir)) throw new DirectoryNotFoundException(pkg.id + " 的 source_dir 不存在：" + srcDir);

            string packageJsonDst = null;
            foreach (ManifestFileEntry f in pkg.files)
            {
                if (string.IsNullOrEmpty(f.path)) throw new InvalidDataException(pkg.id + " 的 files 含空 path");
                string rel = f.path.Replace((char)92, '/');
                if (rel.StartsWith("/") || rel.Contains(".."))
                    throw new InvalidDataException(pkg.id + " 的 files 路径越界：" + rel);

                string src = Path.Combine(srcDir, rel.Replace('/', Path.DirectorySeparatorChar));
                if (!File.Exists(src)) throw new FileNotFoundException(pkg.id + " 清单声明的文件不存在（先跑 tools/ugc_manifest.py 重生成清单）", src);

                long size = new FileInfo(src).Length;
                if (f.bytes >= 0 && size != f.bytes)
                    throw new InvalidDataException(string.Format(CultureInfo.InvariantCulture,
                        "{0}/{1} 大小与清单不符：磁盘 {2} B ≠ 清单 {3} B", pkg.id, rel, size, f.bytes));
                if (!string.IsNullOrEmpty(f.sha256))
                {
                    string digest = Sha256File(src);
                    if (!string.Equals(digest, f.sha256, StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException(pkg.id + "/" + rel + " sha256 与清单不符：磁盘 " + digest + " ≠ 清单 " + f.sha256);
                }

                string dst = Path.Combine(pkgStaging, rel.Replace('/', Path.DirectorySeparatorChar));
                Directory.CreateDirectory(Path.GetDirectoryName(dst));
                File.Copy(src, dst, true);

                if (rel == "package.json" || rel.EndsWith("/package.json", StringComparison.Ordinal)) packageJsonDst = dst;
            }

            if (packageJsonDst == null) throw new FileNotFoundException(pkg.id + " 包里没有 package.json（清单 files 里找不到）");

            // 运行时按固定资产名 manifest 读内嵌清单（UgcPackageLoader.EmbeddedManifestName）
            File.Copy(packageJsonDst, Path.Combine(pkgStaging, EmbeddedManifestName + ".json"), true);

            var names = new List<string>();
            string absRoot = Path.GetFullPath(engineRoot).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
            foreach (string file in Directory.GetFiles(pkgStaging, "*", SearchOption.AllDirectories))
            {
                string name = Path.GetFileName(file);
                if (name.StartsWith(".", StringComparison.Ordinal)) continue;
                if (name.EndsWith(".meta", StringComparison.OrdinalIgnoreCase)) continue;
                string full = Path.GetFullPath(file);
                if (!full.StartsWith(absRoot + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("暂存文件不在工程内（打不进 Bundle）：" + full);
                names.Add(full.Substring(absRoot.Length + 1).Replace((char)92, '/'));
            }
            if (names.Count == 0) throw new InvalidDataException(pkg.id + " 暂存后没有可打包资产");

            log.Append(Nl).Append("STAGE    ").Append(pkg.id).Append(' ').Append(pkg.version)
               .Append(" · ").Append(names.Count).Append(" 个资产");

            return new AssetBundleBuild
            {
                assetBundleName = pkg.id + "/" + pkg.version + "/" + pkg.id,
                assetNames = names.ToArray(),
            };
        }

        // ── 构建 ────────────────────────────────────────────────────
        static void BuildAll(List<AssetBundleBuild> builds, string outFull)
        {
            Directory.CreateDirectory(outFull);
            AssetBundleManifest built = BuildPipeline.BuildAssetBundles(outFull, builds.ToArray(),
                BuildAssetBundleOptions.ChunkBasedCompression, EditorUserBuildSettings.activeBuildTarget);
            if (built == null) throw new InvalidOperationException("BuildAssetBundles 返回 null（看日志里的具体错误）：" + outFull);

            // 总清单以输出目录名命名，与包目录平级；不是包内容，删掉，免得被当成包
            string outDirName = new DirectoryInfo(outFull).Name;
            string total = Path.Combine(outFull, outDirName);
            if (File.Exists(total)) File.Delete(total);
            if (File.Exists(total + ".manifest")) File.Delete(total + ".manifest");

            foreach (AssetBundleBuild b in builds)
            {
                string file = Path.Combine(outFull, b.assetBundleName.Replace('/', Path.DirectorySeparatorChar));
                if (!File.Exists(file)) throw new InvalidOperationException("构建后找不到 bundle：" + file);
            }
        }

        // ── 回执 ────────────────────────────────────────────────────
        static void WriteSuccessReceipts(ManifestDoc doc, string outFull, StringBuilder log)
        {
            foreach (ManifestPackage pkg in doc.packages)
            {
                string dir = Path.Combine(outFull, pkg.id, pkg.version);
                string bundle = Path.Combine(dir, pkg.id);
                var info = new FileInfo(bundle);
                string json = ReceiptJson(pkg.id, pkg.version, pkg.content_hash, info.Length, Sha256File(bundle), 0, null);
                File.WriteAllText(Path.Combine(dir, ReceiptName), json, new UTF8Encoding(false));
                log.Append(Nl).Append("OK       ").Append(pkg.id).Append(' ').Append(pkg.version)
                   .Append(" · ").Append(info.Length.ToString(CultureInfo.InvariantCulture)).Append(" B · ")
                   .Append(pkg.content_hash);
            }
        }

        static void WriteFailureReceipts(ManifestDoc doc, string outFull, string error)
        {
            if (doc == null || doc.packages == null) return;
            foreach (ManifestPackage pkg in doc.packages)
            {
                if (pkg == null) continue;
                try
                {
                    string dir = Path.Combine(outFull, pkg.id ?? "", pkg.version ?? "");
                    Directory.CreateDirectory(dir);
                    string json = ReceiptJson(pkg.id, pkg.version, pkg.content_hash, 0, null, 1, error);
                    File.WriteAllText(Path.Combine(dir, ReceiptName), json, new UTF8Encoding(false));
                }
                catch (Exception e)
                {
                    Debug.LogError("[UGC-BUILD] 写失败回执出错 " + pkg.id + "：" + e.Message);
                }
            }
        }

        /// <summary>回执 JSON（手写：字段顺序固定、成功时不出现 error、UTF-8 无 BOM）。</summary>
        static string ReceiptJson(string id, string version, string contentHash, long bytes, string sha, int rc, string error)
        {
            var lines = new List<string>();
            lines.Add("{");
            lines.Add("  " + Quote("package_id") + ": " + Quote(id) + ",");
            lines.Add("  " + Quote("version") + ": " + Quote(version) + ",");
            lines.Add("  " + Quote("content_hash") + ": " + Quote(contentHash) + ",");
            lines.Add("  " + Quote("unity_version") + ": " + Quote(Application.unityVersion) + ",");
            lines.Add("  " + Quote("built_at_utc") + ": " + Quote(DateTime.UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", CultureInfo.InvariantCulture)) + ",");
            lines.Add("  " + Quote("bundles") + ": [");
            if (rc == 0 && !string.IsNullOrEmpty(sha))
                lines.Add("    { " + Quote("file") + ": " + Quote(id) + ", " + Quote("bytes") + ": "
                          + bytes.ToString(CultureInfo.InvariantCulture) + ", " + Quote("sha256") + ": " + Quote(sha) + " }");
            bool hasError = !string.IsNullOrEmpty(error);
            lines.Add("  ],");
            lines.Add("  " + Quote("rc") + ": " + rc.ToString(CultureInfo.InvariantCulture) + (hasError ? "," : ""));
            if (hasError) lines.Add("  " + Quote("error") + ": " + Quote(error));
            lines.Add("}");
            return string.Join(Nl.ToString(), lines) + Nl;
        }

        // ── 工具 ────────────────────────────────────────────────────
        static ManifestDoc ParseManifest(string path)
        {
            string text = File.ReadAllText(path, Encoding.UTF8);
            ManifestDoc doc;
            try { doc = JsonUtility.FromJson<ManifestDoc>(text); }
            catch (Exception e) { throw new InvalidDataException("清单不是合法 JSON：" + e.Message, e); }
            if (doc == null) throw new InvalidDataException("清单为空：" + path);
            return doc;
        }

        static void CheckPackage(ManifestPackage p)
        {
            if (p == null) throw new InvalidDataException("清单含空条目");
            if (string.IsNullOrEmpty(p.id) || string.IsNullOrEmpty(p.version))
                throw new InvalidDataException("清单条目缺 id/version");
            if (string.IsNullOrEmpty(p.source_dir)) throw new InvalidDataException(p.id + " 缺 source_dir");
            if (string.IsNullOrEmpty(p.content_hash)) throw new InvalidDataException(p.id + " 缺 content_hash");
            if (p.files == null || p.files.Length == 0) throw new InvalidDataException(p.id + " 缺 files");
        }

        static string ResolveSourceDir(string sourceDir, string repoRoot)
        {
            string p = sourceDir.Replace('/', Path.DirectorySeparatorChar);
            return Path.IsPathRooted(p) ? Path.GetFullPath(p) : Path.GetFullPath(Path.Combine(repoRoot, p));
        }

        static string ArgValue(string name)
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length - 1; i++)
                if (string.Equals(args[i], name, StringComparison.OrdinalIgnoreCase)) return args[i + 1];
            return null;
        }

        static void CleanDirectory(string dir)
        {
            try
            {
                if (Directory.Exists(dir)) Directory.Delete(dir, true);
                if (File.Exists(dir + ".meta")) File.Delete(dir + ".meta");
            }
            catch (Exception e)
            {
                Debug.LogWarning("[UGC-BUILD] 清暂存区失败（不影响产物）：" + e.Message);
            }
        }

        static string Sha256File(string path)
        {
            using (SHA256 sha = SHA256.Create())
            using (FileStream fs = File.OpenRead(path))
            {
                byte[] hash = sha.ComputeHash(fs);
                var sb = new StringBuilder(hash.Length * 2);
                foreach (byte b in hash) sb.Append(b.ToString("x2", CultureInfo.InvariantCulture));
                return sb.ToString();
            }
        }

        /// <summary>JSON 字符串转义（不依赖 JsonUtility 的字段行为，保证回执字段与顺序固定）。</summary>
        static string Quote(string s)
        {
            if (s == null) s = "";
            var sb = new StringBuilder(s.Length + 2);
            sb.Append((char)34);
            foreach (char c in s)
            {
                if (c == (char)34) sb.Append((char)92).Append((char)34);
                else if (c == (char)92) sb.Append((char)92).Append((char)92);
                else if (c == (char)10) sb.Append((char)92).Append('n');
                else if (c == (char)13) sb.Append((char)92).Append('r');
                else if (c == (char)9) sb.Append((char)92).Append('t');
                else if (c < (char)32) sb.Append((char)92).Append('u').Append(((int)c).ToString("x4", CultureInfo.InvariantCulture));
                else sb.Append(c);
            }
            sb.Append((char)34);
            return sb.ToString();
        }
    }
}
#endif
