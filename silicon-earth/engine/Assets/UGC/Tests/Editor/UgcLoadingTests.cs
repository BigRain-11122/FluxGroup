using System;
using System.Collections.Generic;
using System.IO;
using NUnit.Framework;
using SiliconEarth.Ugc;
using UnityEditor;
using UnityEngine;
using UnityEngine.TestTools;

namespace SiliconEarth.Ugc.Tests
{
    /// <summary>加载链路闸（B27 第一步）：测试里现打一个包 → UgcPackageLoader 从本地 bundle 加载 → 实例挂到父节点；
    /// 版本不符 / 缺文件 / bundle 坏 / 缺入口 / 缺内嵌 manifest 一律拒载、不抛异常；AdoptionLog 判采用/未采用。
    /// 产物（都留在 Assets/UGC/ 内）：
    ///   Samples/Packages/test-pkg-001/payload.prefab + manifest.json —— 源（首次运行由代码生成）
    ///   Samples/Bundles/ugc/test-pkg-001/1.0.0/test-pkg-001      —— 打好的包，客户端接线样板
    /// 测试期间 bundle 先打到真实部署路径 Assets/StreamingAssets/ugc/&lt;id&gt;/&lt;version&gt;/（走 Application.streamingAssetsPath），
    /// 跑完拷一份进 Samples/Bundles、把 StreamingAssets 下的临时件删掉——StreamingAssets 不属于本模块的写集。</summary>
    public class UgcLoadingTests
    {
        const string SampleId = "test-pkg-001";
        const string SampleVersion = "1.0.0";
        const string SourceDir = "Assets/UGC/Samples/Packages/test-pkg-001";
        const string PrefabPath = SourceDir + "/payload.prefab";
        const string ManifestPath = SourceDir + "/manifest.json";
        const string SampleEvidence = "silicon-earth/world/ugc/samples/ugc-tool-wrench-001/sandbox.txt";
        const string SampleBundleDir = "Assets/UGC/Samples/Bundles/ugc/" + SampleId + "/" + SampleVersion;
        const string SampleBundlePath = SampleBundleDir + "/" + SampleId;
        const string StreamingRoot = "Assets/StreamingAssets";
        const string TransientDir = StreamingRoot + "/ugc/" + SampleId + "/" + SampleVersion;
        const string TransientBundlePath = TransientDir + "/" + SampleId;

        static readonly List<UgcLoadResult> Loaded = new List<UgcLoadResult>();
        static GameObject parent;
        static string tempDir;      // 变体 bundle 的输出（Assets 外，不进库）
        static UgcManifest manifest;

        // ───────────── 夹具：打样板包 ─────────────

        [OneTimeSetUp]
        public void BuildSamplePackages()
        {
            tempDir = Path.Combine(Path.GetTempPath(), "silicon-earth-ugc-loading-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(tempDir);

            EnsureSources();
            DeleteTransient();                      // 上一次中途崩掉会留下临时件
            AssetDatabase.Refresh();
            Assert.IsNotNull(AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath), "样板 prefab 未导入：" + PrefabPath);
            Assert.IsNotNull(AssetDatabase.LoadAssetAtPath<TextAsset>(ManifestPath), "样板 manifest 未导入为 TextAsset：" + ManifestPath);

            // 真实部署路径：<StreamingAssets>/ugc/<id>/<version>/<id>
            Build(Abs(TransientDir), SampleId, true, true);
            Assert.IsTrue(File.Exists(Abs(TransientBundlePath)), "bundle 没打到 " + TransientBundlePath);
            PublishSample();

            // 变体（Assets 外）：缺入口 / 缺内嵌 manifest。输出目录名（var-*）与 bundle 名不同，免得总清单盖掉 bundle
            Build(Path.Combine(tempDir, "var-no-entry"), "no-entry", false, true);
            Build(Path.Combine(tempDir, "var-no-manifest"), "no-manifest", true, false);
        }

        [OneTimeTearDown]
        public void Cleanup()
        {
            try
            {
                DeleteTransient();
                if (Directory.Exists(tempDir)) Directory.Delete(tempDir, true);
            }
            finally
            {
                AssetDatabase.Refresh(); // 样板 bundle 进 Samples/Bundles 需要 .meta；临时件删净后再让编辑器看到
            }
        }

        [SetUp]
        public void SetUp()
        {
            parent = new GameObject("ugc-test-parent");
            parent.transform.SetPositionAndRotation(new Vector3(5f, 0f, 0f), Quaternion.Euler(0f, 90f, 0f));
            manifest = Parse(File.ReadAllText(Abs(ManifestPath)));
        }

        [TearDown]
        public void TearDown()
        {
            LogAssert.ignoreFailingMessages = false;
            for (int i = 0; i < Loaded.Count; i++) UgcPackageLoader.Unload(Loaded[i]);
            Loaded.Clear();
            if (parent != null) UnityEngine.Object.DestroyImmediate(parent);
            parent = null;
        }

        // ───────────── 加载成功 / 实例化 ─────────────

        [Test]
        public void DefaultBundlePath_FollowsRuntimeLayout_AndRefusesBadSegments()
        {
            Assert.AreEqual(Application.streamingAssetsPath + "/ugc/test-pkg-001/1.0.0/test-pkg-001", UgcPackageLoader.DefaultBundlePath(manifest));
            Assert.IsNull(UgcPackageLoader.DefaultBundlePath(null));
            Assert.IsNull(UgcPackageLoader.DefaultBundlePath(new UgcManifest { id = "test-pkg-001/../x", version = SampleVersion }), "id 带路径分隔符：不拼路径");
            Assert.IsNull(UgcPackageLoader.DefaultBundlePath(new UgcManifest { id = SampleId, version = "latest" }));
        }

        [Test]
        public void Load_FromDefaultPath_Ok_AndInstancesUnderParent()
        {
            var r = Track(UgcPackageLoader.Load(manifest, parent.transform));
            Assert.IsTrue(r.ok, r.error);
            Assert.AreEqual("", r.error);
            Assert.IsNotNull(r.instance);
            Assert.IsNotNull(r.bundle);
            Assert.IsNotNull(r.prefab);
            Assert.IsTrue(r.instance.transform.parent == parent.transform, "实例挂在指定父节点下");
            // Unity 存 prefab 时把根名同步成文件名（payload）；实例名 = 入口 prefab 根名 + (Clone)
            Assert.AreEqual(Path.GetFileNameWithoutExtension(manifest.entry) + "(Clone)", r.instance.name, "实例名 = 入口 prefab 的根名 + (Clone)");
            Assert.AreEqual(new Vector3(0f, 0.5f, 0f), r.instance.transform.localPosition, "保留 prefab 自带的局部位姿");
            Assert.AreEqual(1, parent.transform.childCount);

            // 显式路径 + 无父节点：落在场景根
            var root = Track(UgcPackageLoader.Load(manifest, UgcPackageLoader.DefaultBundlePath(manifest), null));
            Assert.IsTrue(root.ok, root.error);
            Assert.IsTrue(root.instance.transform.parent == null, "parent 为 null → 场景根");
            Assert.IsTrue(root.bundle == r.bundle, "同一个 bundle 文件复用已加载的 bundle");
        }

        [Test]
        public void PublishedSample_InSamplesDir_LoadsByExplicitPath()
        {
            string path = Abs(SampleBundlePath);
            Assert.IsTrue(File.Exists(path), "样板 bundle 未保留：" + SampleBundlePath);
            var r = Track(UgcPackageLoader.Load(manifest, path, parent.transform));
            Assert.IsTrue(r.ok, r.error);
            Assert.IsTrue(r.instance.transform.parent == parent.transform);
        }

        // ───────────── 拒载路径 ─────────────

        [Test]
        public void VersionMismatch_IsRefused_NoInstance()
        {
            // 清单说 1.1.0，目录里那个包其实是 1.0.0：模拟"版本目录放错包"的部署事故
            UgcManifest newer = Parse(ManifestJson(SampleId, "1.1.0"));
            string misdeployed = Path.Combine(tempDir, "ugc", SampleId, "1.1.0", SampleId);
            Directory.CreateDirectory(Path.GetDirectoryName(misdeployed));
            File.Copy(Abs(TransientBundlePath), misdeployed, true);
            var r = Track(UgcPackageLoader.Load(newer, misdeployed, parent.transform));
            Assert.IsFalse(r.ok, "版本不符必须拒载");
            Assert.IsNull(r.instance);
            StringAssert.Contains("版本不符", r.error);
            StringAssert.Contains("bundle=1.0.0", r.error);
            StringAssert.Contains("清单=1.1.0", r.error);

            // 包 id 不同：清单写 test-pkg-999，包内嵌的是 test-pkg-001
            var r2 = Track(UgcPackageLoader.Load(Parse(ManifestJson("test-pkg-999", SampleVersion)), misdeployed, parent.transform));
            Assert.IsFalse(r2.ok, "包 id 不符必须拒载");
            StringAssert.Contains("包 id 不符", r2.error);
            Assert.AreEqual(0, parent.transform.childCount, "拒载不留实例");
        }

        [Test]
        public void MissingFile_IsRefused_WithPathInError()
        {
            var ghost = new UgcManifest { id = "ghost-pkg-001", version = SampleVersion, entry = PrefabPath };
            string path = UgcPackageLoader.DefaultBundlePath(ghost);
            StringAssert.EndsWith("/ugc/ghost-pkg-001/1.0.0/ghost-pkg-001", path);
            var r = UgcPackageLoader.Load(ghost, parent.transform);
            Assert.IsFalse(r.ok, "缺文件必须拒载");
            Assert.IsNull(r.instance);
            StringAssert.Contains("不存在", r.error);
            StringAssert.Contains(path, r.error, "原因里带路径，方便排查部署");
            Assert.AreEqual(0, parent.transform.childCount);
        }

        [Test]
        public void CorruptBundle_IsRefused_WithoutThrowing()
        {
            LogAssert.ignoreFailingMessages = true; // 引擎对坏 bundle 会打一条 error 日志，属预期
            byte[] good = File.ReadAllBytes(Abs(TransientBundlePath));
            string truncated = Path.Combine(tempDir, "truncated");
            var half = new byte[good.Length / 2];
            Array.Copy(good, half, half.Length);
            File.WriteAllBytes(truncated, half);
            string garbage = Path.Combine(tempDir, "garbage");
            var bytes = new byte[2048];
            for (int i = 0; i < bytes.Length; i++) bytes[i] = (byte)(i * 7);
            File.WriteAllBytes(garbage, bytes);
            foreach (var p in new[] { truncated, garbage })
            {
                var r = Track(UgcPackageLoader.Load(manifest, p, parent.transform));
                Assert.IsFalse(r.ok, "坏 bundle 必须拒载：" + p);
                Assert.IsNull(r.instance);
                StringAssert.Contains("加载失败", r.error);
            }
            Assert.AreEqual(0, parent.transform.childCount);
        }

        [Test]
        public void MissingEntry_OrMissingEmbeddedManifest_IsRefused()
        {
            var r = Track(UgcPackageLoader.Load(manifest, Path.Combine(tempDir, "var-no-entry", "no-entry"), parent.transform));
            Assert.IsFalse(r.ok, "没有入口 prefab 必须拒载");
            Assert.IsNull(r.instance);
            StringAssert.Contains("入口资产缺失", r.error);
            StringAssert.Contains("payload", r.error);

            r = Track(UgcPackageLoader.Load(manifest, Path.Combine(tempDir, "var-no-manifest", "no-manifest"), parent.transform));
            Assert.IsFalse(r.ok, "没内嵌 manifest、核对不了版本：拒载");
            Assert.IsNull(r.instance);
            StringAssert.Contains("未内嵌 manifest", r.error);
            Assert.AreEqual(0, parent.transform.childCount);
        }

        [Test]
        public void BadInputs_AreRefused_WithoutThrowing()
        {
            var r = UgcPackageLoader.Load(null, parent.transform);
            Assert.IsFalse(r.ok); StringAssert.Contains("清单为空", r.error);

            r = UgcPackageLoader.Load(null, Abs(TransientBundlePath), parent.transform);
            Assert.IsFalse(r.ok);

            r = UgcPackageLoader.Load(new UgcManifest { id = SampleId, version = SampleVersion }, Abs(TransientBundlePath), parent.transform);
            Assert.IsFalse(r.ok); StringAssert.Contains("entry", r.error);

            r = UgcPackageLoader.Load(manifest, "   ", parent.transform);
            Assert.IsFalse(r.ok); StringAssert.Contains("路径为空", r.error);

            r = UgcPackageLoader.Load(new UgcManifest { id = "BAD ID", version = SampleVersion, entry = PrefabPath }, Abs(TransientBundlePath), parent.transform);
            Assert.IsFalse(r.ok); StringAssert.Contains("id", r.error);
            Assert.IsNull(r.instance);
            Assert.AreEqual(0, parent.transform.childCount);
        }

        // ───────────── 卸载 ─────────────

        [Test]
        public void Unload_DestroysInstance_AndUnloadsBundleWhenLastHolderReleases()
        {
            string path = UgcPackageLoader.DefaultBundlePath(manifest);
            var a = Track(UgcPackageLoader.Load(manifest, path, parent.transform));
            var b = Track(UgcPackageLoader.Load(manifest, path, parent.transform));
            Assert.IsTrue(a.ok, a.error);
            Assert.IsTrue(b.ok, b.error);
            GameObject prefabB = b.prefab;
            Assert.AreEqual(2, parent.transform.childCount);
            Assert.AreEqual(1, LoadedBundlesNamed(SampleId), "同一文件两次 Load 只有一份 bundle");

            UgcPackageLoader.Unload(a);
            Assert.IsNull(a.instance, "Unload 销毁实例");
            Assert.IsNull(a.bundle);
            Assert.IsNull(a.prefab);
            Assert.AreEqual(1, parent.transform.childCount);
            Assert.IsNotNull(b.instance);
            Assert.IsTrue(prefabB != null, "同包还有持有者：不卸 bundle，包内资产还在");
            Assert.AreEqual(1, LoadedBundlesNamed(SampleId));

            UgcPackageLoader.Unload(a);   // 重复调用安全
            UgcPackageLoader.Unload(null);
            Assert.AreEqual(1, LoadedBundlesNamed(SampleId));

            UgcPackageLoader.Unload(b);
            Assert.IsNull(b.instance);
            Assert.IsTrue(prefabB == null, "最后一个持有者释放：Unload(true) 卸掉包内资产");
            Assert.AreEqual(0, parent.transform.childCount);
            Assert.AreEqual(0, LoadedBundlesNamed(SampleId));

            var c = Track(UgcPackageLoader.Load(manifest, path, parent.transform)); // 卸掉后能重新加载
            Assert.IsTrue(c.ok, c.error);
            Assert.IsNotNull(c.prefab);
            Assert.AreEqual(1, LoadedBundlesNamed(SampleId));
        }

        // ───────────── AdoptionLog ─────────────

        [Test]
        public void AdoptionLog_IsAdopted_MatchesIdVersionRegionExactly()
        {
            AdoptionLog log;
            string err;
            string json = "[" + Adoption("low-power-wrench-001", "1.0.0", "R02") + ","
                          + Adoption("low-power-wrench-001", "0.3.0", "R03") + ","
                          + Adoption("holo-booth-001", "1.0.0", "R02") + ","
                          + Adoption("low-power-wrench-night-001", "0.3.0", "R02").Replace("\"source\":\"test-authority\"", "\"source\":\"test-authority\",\"derived_from\":[\"low-power-wrench-001\"]") + "]";
            Assert.IsTrue(AdoptionLog.TryParse(json, out log, out err), err);
            Assert.AreEqual(4, log.Count);
            Assert.AreEqual(0, log.Skipped);
            Assert.IsTrue(log.IsAdopted("low-power-wrench-001", "1.0.0", "R02"), "已采用");
            Assert.IsFalse(log.IsAdopted("low-power-wrench-001", "1.0.0", "R03"), "别的区没采用");
            Assert.IsFalse(log.IsAdopted("low-power-wrench-001", "0.3.0", "R02"), "版本不同不算");
            Assert.IsFalse(log.IsAdopted("holo-booth-001", "1.0.0", "R03"));
            Assert.IsFalse(log.IsAdopted("nope-001", "1.0.0", "R02"), "没采用过");
            Assert.IsFalse(log.IsAdopted(null, "1.0.0", "R02"), "参数不全不算采用");
            Assert.IsFalse(log.IsAdopted("low-power-wrench-001", "", "R02"));
            Assert.IsFalse(log.IsAdopted("low-power-wrench-001", "1.0.0", null));

            AdoptionRecord r = log.Find("low-power-wrench-001", "1.0.0", "R02");
            Assert.IsNotNull(r);
            Assert.AreEqual("resident", r.adopter.kind);
            Assert.AreEqual("P0202", r.adopter.id);
            Assert.AreEqual("R02", r.scope.region_id);
            Assert.AreEqual(1, r.day);
            Assert.That(r.affects.cost, Is.EqualTo(-0.12f).Within(1e-6f));
            Assert.AreEqual("test-authority", r.source);
            Assert.IsNull(log.Find("low-power-wrench-001", "1.0.0", "R03"));
            CollectionAssert.AreEqual(new[] { "low-power-wrench-001" }, log.Find("low-power-wrench-night-001", "0.3.0", "R02").derived_from, "可选 derived_from 读得出");
        }

        [Test]
        public void AdoptionLog_InvalidEntries_AreSkippedAndCounted()
        {
            string good = Adoption("low-power-wrench-001", "1.0.0", "R02");
            string[] parts =
            {
                good,
                good.Replace("ugc-adoption/1", "ugc-adoption/0"),                       // 1 api
                Adoption("Bad_Id", "1.0.0", "R02"),                                       // 2 package_id
                Adoption("low-power-wrench-001", "1.0", "R02"),                          // 3 package_version
                good.Replace("\"kind\":\"resident\"", "\"kind\":\"robot\""),              // 4 adopter.kind
                Adoption("low-power-wrench-001", "1.0.0", "R99"),                        // 5 region
                good.Replace("\"day\":1", "\"day\":0"),                                   // 6 day
                good.Replace("\"evidence\":\"" + SampleEvidence + "\"", "\"evidence\":\"\""), // 7 evidence 空
                "{\"api\":\"silicon-earth/ugc-adoption/1\",\"package_id\":\"low-power-wrench-001\",\"package_version\":\"1.0.0\"}", // 8 缺 adopter/scope/...
                "{}",                                                                     // 9 空对象
                good.Replace("\"adopter\":{\"kind\":\"resident\",\"id\":\"P0202\"},", ""), // 10 缺 adopter
                good.Replace("\"scope\":{\"region_id\":\"R02\"},", ""),                   // 11 缺 scope
                good.Replace("\"affects\":{\"cost\":-0.12,\"lead_days\":-0.5,\"power\":-0.3},", ""), // 12 缺 affects
                good.Replace("\"source\":\"test-authority\"", "\"source\":\"" + new string('s', 65) + "\""), // 13 source 超长
                good.Replace("\"source\":\"test-authority\"", "\"source\":\"test-authority\",\"derived_from\":[\"Bad_Id\"]"), // 14 derived_from 不合格
                "42",                                                                     // 15 不是对象
            };
            AdoptionLog log;
            string err;
            Assert.IsTrue(AdoptionLog.TryParse("[" + string.Join(",", parts) + "]", out log, out err), err);
            Assert.AreEqual(1, log.Count, "只有第一条合格；跳过原因：" + string.Join(" | ", log.skipReasons));
            Assert.AreEqual(parts.Length - 1, log.Skipped, "非法条目逐条跳过并计数");
            Assert.AreEqual(parts.Length - 1, log.skipReasons.Length);
            Assert.AreEqual("low-power-wrench-001", log.records[0].package_id);
            string[] expectWord = { null, "api", "package_id", "version", "adopter", "region", "day", "evidence", "adopter", "api", "adopter", "scope", "affects", "source", "derived_from", "不是记录对象" };
            for (int n = 1; n < parts.Length; n++)
            {
                StringAssert.StartsWith("records[" + n + "]：", log.skipReasons[n - 1], "原因带原数组下标");
                StringAssert.Contains(expectWord[n], log.skipReasons[n - 1]);
            }
            Assert.IsTrue(log.IsAdopted("low-power-wrench-001", "1.0.0", "R02"), "非法条目不影响合法条目的判定");
        }

        [Test]
        public void AdoptionLog_MalformedDocument_IsRejected_WithReason()
        {
            AdoptionLog log;
            string err;
            Assert.IsFalse(AdoptionLog.TryParse("", out log, out err)); StringAssert.Contains("为空", err); Assert.IsNull(log);
            Assert.IsFalse(AdoptionLog.TryParse("42", out log, out err)); StringAssert.Contains("数组", err);
            Assert.IsFalse(AdoptionLog.TryParse("\"text\"", out log, out err)); StringAssert.Contains("数组", err);
            Assert.IsFalse(AdoptionLog.TryParse("[{\"api\":}]", out log, out err)); StringAssert.Contains("records[0]", err);
            Assert.IsFalse(AdoptionLog.TryParse("[{},", out log, out err)); StringAssert.Contains("未闭合", err);
            Assert.IsFalse(AdoptionLog.TryParse("[{} {}]", out log, out err)); StringAssert.Contains("records[0]", err);
            Assert.IsFalse(AdoptionLog.TryParse("[{}] x", out log, out err)); StringAssert.Contains("多余内容", err);
            Assert.IsFalse(AdoptionLog.TryParse("{} {}", out log, out err)); StringAssert.Contains("多余内容", err);
            // 结构合法、内容不合格：不算整份坏，进 skipped
            Assert.IsTrue(AdoptionLog.TryParse("[]", out log, out err), err);
            Assert.AreEqual(0, log.Count);
            Assert.AreEqual(0, log.Skipped);
            Assert.IsTrue(AdoptionLog.TryParse("[{}]", out log, out err), err);
            Assert.AreEqual(0, log.Count);
            Assert.AreEqual(1, log.Skipped);
            Assert.IsTrue(AdoptionLog.TryParse("\uFEFF [ \n ]", out log, out err), "BOM 与空白不碍事：" + err);
            Assert.AreEqual(0, log.Count);
        }

        [Test]
        public void AdoptionLog_ReadsReferenceSample_SingleObject()
        {
            string p = Path.Combine(Application.dataPath, "..", "..", "ugc-samples", "adoption.sample.json");
            Assert.IsTrue(File.Exists(p), "样例不存在：" + p);
            AdoptionLog log;
            string err;
            Assert.IsTrue(AdoptionLog.TryParse(File.ReadAllText(p), out log, out err), err);
            Assert.AreEqual(1, log.Count, log.ToString());
            Assert.AreEqual(0, log.Skipped, log.skipReasons.Length > 0 ? log.skipReasons[0] : "");
            Assert.IsTrue(log.IsAdopted("low-power-wrench-001", "1.0.0", "R02"));
            Assert.IsFalse(log.IsAdopted("low-power-wrench-001", "1.0.0", "R01"));
            Assert.AreEqual("sample-authority", log.records[0].source);
        }

        [Test]
        public void AdoptedPackage_Loads_UnadoptedRegion_IsNotLoaded()
        {
            AdoptionLog log;
            string err;
            Assert.IsTrue(AdoptionLog.TryParse("[" + Adoption(SampleId, SampleVersion, "R02") + "]", out log, out err), err);
            Assert.IsTrue(log.IsAdopted(manifest.id, manifest.version, "R02"));
            Assert.IsFalse(log.IsAdopted(manifest.id, manifest.version, "R03"), "R03 没采用");
            Assert.IsFalse(log.IsAdopted(manifest.id, "1.1.0", "R02"), "别的版本没采用");

            // 客户端接线：只装"本区已采用且版本一致"的包
            UgcLoadResult r = null;
            if (log.IsAdopted(manifest.id, manifest.version, "R02")) r = Track(UgcPackageLoader.Load(manifest, parent.transform));
            Assert.IsTrue(r != null && r.ok, r == null ? "没走加载" : r.error);
            Assert.AreEqual(1, parent.transform.childCount);
        }

        // ───────────── 工具 ─────────────

        /// <summary>登记成功的结果，TearDown 统一卸载。断言中途失败也走 TearDown：不留已加载的 bundle 给后面的测试
        /// （引擎不许同一份包重复加载，漏一个就会让后面加载同内容的测试连环报 "same files already loaded"）。Unload 可重复调用，测试里先手动卸过的在这里是空操作。</summary>
        static UgcLoadResult Track(UgcLoadResult r)
        {
            if (r != null && r.ok) Loaded.Add(r);
            return r;
        }

        static UgcManifest Parse(string json)
        {
            UgcManifest m;
            string err;
            Assert.IsTrue(UgcManifest.TryParse(json, out m, out err), err);
            return m;
        }

        static string Abs(string assetPath)
        {
            return Path.GetFullPath(Path.Combine(Application.dataPath, assetPath.Substring("Assets/".Length)));
        }

        /// <summary>样板包的清单（也是打进包里的内嵌 manifest）。单行字段、\n 换行，内容确定。</summary>
        static string ManifestJson(string id, string version)
        {
            return "{\n"
                   + "  \"api\": \"silicon-earth/world/ugc/1\",\n"
                   + "  \"id\": \"" + id + "\",\n"
                   + "  \"version\": \"" + version + "\",\n"
                   + "  \"type\": \"prop\",\n"
                   + "  \"title\": \"Loader test cube\",\n"
                   + "  \"author\": \"engine-tests\",\n"
                   + "  \"entry\": \"" + PrefabPath + "\",\n"
                   + "  \"deps\": [],\n"
                   + "  \"affects\": { \"cost\": 0, \"lead_days\": 0, \"power\": 0 },\n"
                   + "  \"sandbox\": { \"passed\": true, \"evidence\": \"engine/Assets/UGC/Tests/Editor/UgcLoadingTests.cs\" },\n"
                   + "  \"moderation\": { \"status\": \"approved\", \"note\": \"built and verified by UgcLoadingTests\" },\n"
                   + "  \"license\": \"internal\"\n"
                   + "}\n";
        }

        static string Adoption(string id, string version, string region)
        {
            return "{\"api\":\"silicon-earth/ugc-adoption/1\",\"package_id\":\"" + id + "\",\"package_version\":\"" + version + "\","
                   + "\"adopter\":{\"kind\":\"resident\",\"id\":\"P0202\"},\"scope\":{\"region_id\":\"" + region + "\"},\"day\":1,"
                   + "\"affects\":{\"cost\":-0.12,\"lead_days\":-0.5,\"power\":-0.3},"
                   + "\"evidence\":\"" + SampleEvidence + "\",\"source\":\"test-authority\"}";
        }

        /// <summary>源资产不在（或清单文本变了）就补：prefab 由代码生成一个 Cube；清单写成 TextAsset。已有且一致则不动，保证样板入库后不抖。</summary>
        static void EnsureSources()
        {
            Directory.CreateDirectory(Abs(SourceDir));
            string json = ManifestJson(SampleId, SampleVersion);
            string mf = Abs(ManifestPath);
            if (!File.Exists(mf) || File.ReadAllText(mf).Replace("\r\n", "\n") != json)
            {
                File.WriteAllText(mf, json);
                AssetDatabase.ImportAsset(ManifestPath, ImportAssetOptions.ForceSynchronousImport);
            }
            if (!File.Exists(Abs(PrefabPath)))
            {
                var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
                go.name = SampleId;
                go.transform.position = new Vector3(0f, 0.5f, 0f);
                PrefabUtility.SaveAsPrefabAsset(go, PrefabPath);
                UnityEngine.Object.DestroyImmediate(go);
            }
        }

        /// <summary>打一个 bundle 到 outDir（Assets 内外都行），文件名 = bundleName；包内资产：入口 prefab + 内嵌 manifest。</summary>
        static void Build(string outDir, string bundleName, bool withPrefab, bool withManifest)
        {
            Directory.CreateDirectory(outDir);
            var names = new List<string>();
            if (withPrefab) names.Add(PrefabPath);
            if (withManifest) names.Add(ManifestPath);
            var builds = new[] { new AssetBundleBuild { assetBundleName = bundleName, assetNames = names.ToArray() } };
            AssetBundleManifest built = BuildPipeline.BuildAssetBundles(outDir, builds, BuildAssetBundleOptions.ChunkBasedCompression, EditorUserBuildSettings.activeBuildTarget);
            Assert.IsNotNull(built, "BuildAssetBundles 失败：" + outDir);
            // BuildAssetBundles 还会在输出目录留一份总清单（文件名 = 输出目录名，会盖掉同名 bundle）：输出目录名不许与 bundle 名相同
            string[] builtNames = built.GetAllAssetBundles();
            Assert.IsTrue(builtNames != null && Array.IndexOf(builtNames, bundleName) >= 0, "产物里没有 bundle：" + bundleName);
        }

        /// <summary>把打好的包留一份进 Samples/Bundles（客户端接线样板）：字节一致就不动，避免每次跑测试都改入库文件。</summary>
        static void PublishSample()
        {
            string src = Abs(TransientBundlePath);
            string dst = Abs(SampleBundlePath);
            if (!File.Exists(src)) return;
            if (File.Exists(dst) && SameBytes(src, dst)) return;
            Directory.CreateDirectory(Path.GetDirectoryName(dst));
            File.Copy(src, dst, true);
        }

        static bool SameBytes(string a, string b)
        {
            if (new FileInfo(a).Length != new FileInfo(b).Length) return false;
            byte[] ba = File.ReadAllBytes(a), bb = File.ReadAllBytes(b);
            for (int i = 0; i < ba.Length; i++) if (ba[i] != bb[i]) return false;
            return true;
        }

        /// <summary>删掉测试期间落在 Assets/StreamingAssets 下的临时件（含 .meta 与空掉的父目录）；里面若有别的东西则保留目录。</summary>
        static void DeleteTransient()
        {
            string ugc = Abs(StreamingRoot + "/ugc");
            if (Directory.Exists(ugc)) Directory.Delete(ugc, true);
            if (File.Exists(ugc + ".meta")) File.Delete(ugc + ".meta");
            string root = Abs(StreamingRoot);
            if (Directory.Exists(root) && Directory.GetFileSystemEntries(root).Length == 0)
            {
                Directory.Delete(root);
                if (File.Exists(root + ".meta")) File.Delete(root + ".meta");
            }
        }

        static int LoadedBundlesNamed(string name)
        {
            int n = 0;
            foreach (var ab in Resources.FindObjectsOfTypeAll<AssetBundle>()) if (ab != null && ab.name == name) n++;
            return n;
        }
    }
}
