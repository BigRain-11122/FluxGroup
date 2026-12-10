using System.Text;
using NUnit.Framework;
using SiliconEarth.Ugc;
using UnityEditor;
using UnityEngine;

namespace SiliconEarth.Ugc.Tests
{
    /// <summary>目录闸：读样板 catalog.sample.json（TextAsset 路径=客户端接线同一条路）→ 三组计数 / 坏条带原因 / ForRegion / 确定性。
    /// 分组与文档级错误用内联合成 JSON 钉死。</summary>
    public class UgcCatalogTests
    {
        const string SamplePath = "Assets/UGC/Samples/catalog.sample.json";

        static UgcCatalog LoadSample()
        {
            var ta = AssetDatabase.LoadAssetAtPath<TextAsset>(SamplePath);
            Assert.IsNotNull(ta, "样板目录未导入为 TextAsset：" + SamplePath);
            UgcCatalog c;
            string err;
            Assert.IsTrue(UgcCatalog.TryParse(ta.text, out c, out err), err);
            return c;
        }

        // 合成清单：status=pending/approved/rejected，passed=沙箱是否通过，extra=插在 deps 后的附加字段（如 ,"region":"x"）
        static string Manifest(string id, string status, bool passed, string extra)
        {
            return "{\"api\":\"silicon-earth/world/ugc/1\",\"id\":\"" + id + "\",\"version\":\"1.0.0\",\"type\":\"sign\",\"title\":\"t\",\"author\":\"a\","
                   + "\"entry\":\"Assets/x.prefab\",\"deps\":[]" + (extra ?? "") + ","
                   + "\"sandbox\":{\"passed\":" + (passed ? "true" : "false") + ",\"evidence\":\"e\"},"
                   + "\"moderation\":{\"status\":\"" + status + "\"}}";
        }

        static string Catalog(params string[] manifests)
        {
            return "{\"packages\":[" + string.Join(",", manifests) + "]}";
        }

        static string Snapshot(UgcCatalog c)
        {
            var sb = new StringBuilder();
            foreach (var e in c.entries)
            {
                sb.Append(e.index).Append('|').Append(e.id).Append('|').Append(e.region).Append('|').Append(e.status).Append('|').Append(e.reason).Append('|');
                if (e.manifest == null) sb.Append("null"); else sb.Append(e.manifest.id).Append('@').Append(e.manifest.version);
                sb.Append('\n');
            }
            sb.Append("adoptable:");
            foreach (var e in c.adoptable) sb.Append(e.id).Append(',');
            sb.Append(" pending:");
            foreach (var e in c.pending) sb.Append(e.id).Append(',');
            sb.Append(" rejected:");
            foreach (var e in c.rejectedOrInvalid) sb.Append(e.id).Append(',');
            return sb.ToString();
        }

        [Test]
        public void Sample_SplitsInto_Adoptable1_Pending1_Rejected1()
        {
            var c = LoadSample();
            Assert.AreEqual(3, c.Count);
            Assert.AreEqual(1, c.adoptable.Length, c.ToString());
            Assert.AreEqual(1, c.pending.Length, c.ToString());
            Assert.AreEqual(1, c.rejectedOrInvalid.Length, c.ToString());
            Assert.AreEqual("low-power-wrench-001", c.adoptable[0].id);
            Assert.AreEqual("low-power-wrench-night-001", c.pending[0].id);
            Assert.AreEqual("holo-booth-001", c.rejectedOrInvalid[0].id);
            Assert.AreEqual(UgcCatalog.Status.Adoptable, c.adoptable[0].status);
            Assert.AreEqual("", c.adoptable[0].reason, "可采用不带原因");
            Assert.AreEqual("待审", c.pending[0].reason);
            Assert.IsNotNull(c.Find("low-power-wrench-001"));
            Assert.IsNull(c.Find("nope"), "找不到返回 null");
            Assert.IsNull(c.Find("holo-booth-001"), "无效清单不进 Find");
        }

        [Test]
        public void Sample_BadApiEntry_IsRejected_WithReason_AndStillIdentifiable()
        {
            var e = LoadSample().rejectedOrInvalid[0];
            Assert.IsFalse(e.IsValid);
            Assert.IsNull(e.manifest);
            Assert.AreEqual("holo-booth-001", e.id, "坏条目也要能定位是哪一条");
            StringAssert.Contains("api", e.reason);
            Assert.AreEqual(2, e.index);
        }

        [Test]
        public void Sample_Entries_CarryContractV11_OptionalFields()
        {
            var c = LoadSample();
            var ok = c.adoptable[0].manifest;
            Assert.IsTrue(ok.derived_from == null || ok.derived_from.Length == 0, "原作没有派生来源");
            Assert.IsTrue(ok.IsAdoptable);
            var p = c.pending[0].manifest;
            CollectionAssert.AreEqual(new[] { "low-power-wrench-001" }, p.derived_from, "署名链指向原作");
            Assert.IsFalse(string.IsNullOrEmpty(p.attribution_note));
            Assert.IsFalse(p.IsAdoptable);
        }

        [Test]
        public void ForRegion_OnSampleWithoutRegions_ReturnsEverything_AndDoesNotThrow()
        {
            var c = LoadSample();
            var r = c.ForRegion("first-street");
            Assert.AreEqual(3, r.Count, "清单没写 region → 全部返回");
            Assert.AreEqual(1, r.adoptable.Length);
            Assert.AreEqual(1, r.pending.Length);
            Assert.AreEqual(1, r.rejectedOrInvalid.Length);
            Assert.AreSame(c, c.ForRegion(null), "regionId 为空=不过滤");
            Assert.AreSame(c, c.ForRegion("   "));
            Assert.AreEqual(3, c.Count, "原目录不被改写");
        }

        [Test]
        public void ForRegion_KeepsMatchingAndGlobalEntries_PreservesOrderAndIndex()
        {
            UgcCatalog c;
            string err;
            Assert.IsTrue(UgcCatalog.TryParse(Catalog(
                Manifest("sign-a-001", "approved", true, ",\"region\":\"first-street\""),
                Manifest("sign-b-001", "approved", true, ",\"region\":\"north-dock\""),
                Manifest("sign-c-001", "approved", true, null)), out c, out err), err);

            var first = c.ForRegion("first-street");
            Assert.AreEqual(2, first.Count);
            Assert.AreEqual("sign-a-001", first.adoptable[0].id);
            Assert.AreEqual("sign-c-001", first.adoptable[1].id, "无 region 的排后面、顺序不变");
            Assert.AreEqual(0, first.adoptable[0].index);
            Assert.AreEqual(2, first.adoptable[1].index, "index 仍是原数组下标");

            var dock = c.ForRegion("north-dock");
            Assert.AreEqual(2, dock.Count, "本区的 + 无 region 的");
            Assert.AreEqual("sign-b-001", dock.adoptable[0].id);
            Assert.AreEqual("sign-c-001", dock.adoptable[1].id);
            Assert.AreEqual(1, c.ForRegion("nowhere").Count, "只有无 region 的");
            Assert.AreEqual(3, c.Count);
        }

        [Test]
        public void Parse_IsDeterministic()
        {
            var ta = AssetDatabase.LoadAssetAtPath<TextAsset>(SamplePath);
            UgcCatalog a, b;
            string err;
            Assert.IsTrue(UgcCatalog.TryParse(ta.text, out a, out err), err);
            Assert.IsTrue(UgcCatalog.TryParse(ta.text, out b, out err), err);
            Assert.AreEqual(Snapshot(a), Snapshot(b));
            Assert.AreNotSame(a, b, "两次解析是两个独立对象");
        }

        [Test]
        public void MalformedDocument_IsRejected_WithReason()
        {
            UgcCatalog c;
            string err;
            Assert.IsFalse(UgcCatalog.TryParse("", out c, out err)); StringAssert.Contains("为空", err); Assert.IsNull(c);
            Assert.IsFalse(UgcCatalog.TryParse("[]", out c, out err)); StringAssert.Contains("对象", err);
            Assert.IsFalse(UgcCatalog.TryParse("{}", out c, out err)); StringAssert.Contains("packages", err);
            Assert.IsFalse(UgcCatalog.TryParse("{\"packages\":{}}", out c, out err)); StringAssert.Contains("数组", err);
            Assert.IsFalse(UgcCatalog.TryParse("{\"packages\":[{\"api\":}]}", out c, out err)); StringAssert.Contains("packages[0]", err);
            Assert.IsFalse(UgcCatalog.TryParse("{\"packages\":[{}]", out c, out err)); StringAssert.Contains("未闭合", err);
            Assert.IsFalse(UgcCatalog.TryParse("{\"packages\":[{}  {}]}", out c, out err)); StringAssert.Contains("packages[0]", err);
            // 整份结构合法、条目内容不合格 → 不算整份坏，进拒绝组
            Assert.IsTrue(UgcCatalog.TryParse("{\"source\":\"x\",\"packages\":[\"not-a-manifest\", {}]}", out c, out err), err);
            Assert.AreEqual(2, c.Count);
            Assert.AreEqual(2, c.rejectedOrInvalid.Length);
            StringAssert.Contains("不是清单对象", c.rejectedOrInvalid[0].reason);
            StringAssert.Contains("api", c.rejectedOrInvalid[1].reason);
            Assert.AreEqual(0, c.adoptable.Length);
            // 空 packages 合法；BOM 与空白不碍事
            Assert.IsTrue(UgcCatalog.TryParse("\uFEFF { \"packages\" : [ \n] }", out c, out err), err);
            Assert.AreEqual(0, c.Count);
        }

        [Test]
        public void Classification_Invalid_ThenRejected_ThenSandbox_ThenAdoptable_ThenPending()
        {
            UgcCatalog c;
            string err;
            Assert.IsTrue(UgcCatalog.TryParse(Catalog(
                Manifest("s-approved-passed", "approved", true, null),
                Manifest("s-approved-failed", "approved", false, null),
                Manifest("s-rejected-passed", "rejected", true, null),
                Manifest("s-pending-passed", "pending", true, null),
                Manifest("s-pending-failed", "pending", false, null)), out c, out err), err);
            Assert.AreEqual(1, c.adoptable.Length);
            Assert.AreEqual("s-approved-passed", c.adoptable[0].id);
            Assert.AreEqual(1, c.pending.Length);
            Assert.AreEqual("s-pending-passed", c.pending[0].id, "待审组只收沙箱已过的");
            Assert.AreEqual(3, c.rejectedOrInvalid.Length);
            Assert.AreEqual("沙箱未过", c.Find("s-approved-failed").reason);
            Assert.AreEqual("审核被拒", c.Find("s-rejected-passed").reason);
            Assert.AreEqual("沙箱未过", c.Find("s-pending-failed").reason, "沙箱没过就进不了待审组");
        }

        [Test]
        public void RejectedModeration_Note_IsAppendedToReason()
        {
            var json = Catalog("{\"api\":\"silicon-earth/world/ugc/1\",\"id\":\"sign-r-001\",\"version\":\"1.0.0\",\"type\":\"sign\",\"title\":\"t\",\"author\":\"a\","
                               + "\"entry\":\"Assets/x.prefab\",\"deps\":[],\"sandbox\":{\"passed\":true,\"evidence\":\"e\"},"
                               + "\"moderation\":{\"status\":\"rejected\",\"note\":\"标题含他人商标\"}}");
            UgcCatalog c;
            string err;
            Assert.IsTrue(UgcCatalog.TryParse(json, out c, out err), err);
            StringAssert.Contains("审核被拒", c.rejectedOrInvalid[0].reason);
            StringAssert.Contains("标题含他人商标", c.rejectedOrInvalid[0].reason);
        }

        [Test]
        public void Manifest_DerivedFrom_TooMany_Or_BadId_IsRejected()
        {
            UgcManifest m;
            string err;
            string eight = ",\"derived_from\":[\"pkg-001\",\"pkg-002\",\"pkg-003\",\"pkg-004\",\"pkg-005\",\"pkg-006\",\"pkg-007\",\"pkg-008\"]";
            Assert.IsTrue(UgcManifest.TryParse(Manifest("sign-ok-001", "approved", true, eight), out m, out err), err);
            Assert.AreEqual(8, m.derived_from.Length);
            string nine = eight.Substring(0, eight.Length - 1) + ",\"pkg-009\"]";
            Assert.IsFalse(UgcManifest.TryParse(Manifest("sign-ok-001", "approved", true, nine), out m, out err));
            StringAssert.Contains("derived_from", err); StringAssert.Contains("8", err);
            Assert.IsFalse(UgcManifest.TryParse(Manifest("sign-ok-001", "approved", true, ",\"derived_from\":[\"Bad_Id\"]"), out m, out err));
            StringAssert.Contains("derived_from", err);
        }

        [Test]
        public void Manifest_AttributionNote_Over200Chars_IsRejected()
        {
            UgcManifest m;
            string err;
            string ok200 = new string('署', 200);
            Assert.IsTrue(UgcManifest.TryParse(Manifest("sign-ok-001", "approved", true, ",\"attribution_note\":\"" + ok200 + "\""), out m, out err), err);
            Assert.AreEqual(200, m.attribution_note.Length);
            string bad201 = new string('署', 201);
            Assert.IsFalse(UgcManifest.TryParse(Manifest("sign-ok-001", "approved", true, ",\"attribution_note\":\"" + bad201 + "\""), out m, out err));
            StringAssert.Contains("attribution_note", err);
        }
    }
}
