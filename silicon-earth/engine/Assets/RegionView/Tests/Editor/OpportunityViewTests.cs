using NUnit.Framework;
using SiliconEarth.RegionView;
using UnityEditor;
using UnityEngine;

namespace SiliconEarth.RegionView.Tests
{
    /// <summary>客户端闸（S5 第一步）：一份导出 → 解析条数 / 按区过滤 / 按 id 查 / 待处理回执 / 坏 JSON 不抛。
    /// 样板走 TextAsset（Assets/RegionView/Samples/opportunities-view.sample.json），与真实客户端的取数路径同一条；
    /// 变体（坏 JSON、未知字段、BOM、重复区）用内联字符串钉死。</summary>
    public class OpportunityViewTests
    {
        const string SamplePath = "Assets/RegionView/Samples/opportunities-view.sample.json";

        const string SampleOppId = "opp-1a2b3c4d5e";
        const string SampleCalled = "守节点";

        static OpportunityView LoadSample()
        {
            var asset = AssetDatabase.LoadAssetAtPath<TextAsset>(SamplePath);
            Assert.IsNotNull(asset, "样板导出未导入为 TextAsset：" + SamplePath);
            OpportunityView view;
            string error;
            Assert.IsTrue(OpportunityView.TryParse(asset.text, out view, out error), "样板解析失败：" + error);
            return view;
        }

        // 最小合法视图：一区一条机会 + 一条回执（用于变体测试）
        static string Minimal(string extraTopLevel = "", string receipts = "[]")
        {
            return "{\"day\":818" + extraTopLevel + ",\"regions\":{\"R01\":{\"opportunities\":[{"
                   + "\"id\":\"opp-aaaaaaaaaa\",\"kind\":\"resident_intent\",\"person_id\":\"P1\",\"called\":\"甲\","
                   + "\"what\":\"去做一件事。\",\"why\":[\"need:陪伴=0.5\"],\"effort\":\"5 分钟\",\"consequence\":\"会被记住。\"}]}},"
                   + "\"receipts\":" + receipts + "}";
        }

        // ───────────── 样板 ─────────────

        [Test]
        public void Sample_Parses_DayStampThreeRegionsSevenOpportunities()
        {
            var view = LoadSample();
            Assert.AreEqual(818, view.Day);
            Assert.AreEqual("2026-12-04 09:00:00", view.GeneratedAt);
            Assert.AreEqual(3, view.RegionCount);
            CollectionAssert.AreEqual(new[] { "R01", "R02", "R04" }, view.RegionIds);
            Assert.AreEqual(7, view.OpportunityCount);
            Assert.AreEqual(3, view.Receipts.Length);
        }

        [Test]
        public void Sample_ForRegion_ReturnsThatRegionsItems()
        {
            var view = LoadSample();
            Assert.AreEqual(3, view.ForRegion("R01").Length);
            Assert.AreEqual(2, view.ForRegion("R02").Length);
            Assert.AreEqual(2, view.ForRegion("R04").Length);
            Assert.AreEqual(SampleOppId, view.ForRegion("R01")[0].id);
            // 街区级机会没有居民：person_id / called 为空，why 仍带理由码
            var street = view.ForRegion("R01")[2];
            Assert.AreEqual("street_need", street.kind);
            Assert.IsNull(street.person_id);
            Assert.IsNull(street.called);
            Assert.IsNotEmpty(street.why);
        }

        [Test]
        public void Sample_ForRegion_UnknownOrEmpty_IsEmptyNotThrowing()
        {
            var view = LoadSample();
            Assert.IsNotNull(view.ForRegion("R09"));
            Assert.AreEqual(0, view.ForRegion("R09").Length);
            Assert.AreEqual(0, view.ForRegion(null).Length);
            Assert.AreEqual(0, view.ForRegion("").Length);
        }

        [Test]
        public void Sample_ByOpportunityId_FindsAcrossRegions_AndNullWhenMissing()
        {
            var view = LoadSample();
            var hit = view.ByOpportunityId(SampleOppId);
            Assert.IsNotNull(hit);
            Assert.AreEqual("return_visit", hit.kind);
            Assert.AreEqual(SampleCalled, hit.called);
            Assert.AreEqual("5 分钟", hit.effort);

            Assert.IsNotNull(view.ByOpportunityId("opp-4d5e6f7081"), "跨区查找应命中 R02 的机会");
            Assert.IsNull(view.ByOpportunityId("opp-zzzzzzzzzz"));
            Assert.IsNull(view.ByOpportunityId(null));
            Assert.IsNull(view.ByOpportunityId(""));
        }

        [Test]
        public void Sample_PendingReceipts_ExcludesAcceptedAndRejected()
        {
            var view = LoadSample();
            var pending = view.PendingReceipts();
            Assert.AreEqual(1, pending.Length);
            Assert.AreEqual("req-0002", pending[0].request_id);
            Assert.AreEqual("dry-run", pending[0].status);
            // 已接受的那条带世界事件 id；待处理这条没有
            Assert.AreEqual("E9001", view.Receipts[0].event_id);
            Assert.IsNull(pending[0].event_id);
        }

        // ───────────── 变体 ─────────────

        [Test]
        public void Parse_ToleratesUnknownFields_AndBom()
        {
            string json = "\uFEFF" + Minimal(",\"future_field\":{\"a\":[1,2,{\"b\":\"c\"}]}");
            OpportunityView view;
            string error;
            Assert.IsTrue(OpportunityView.TryParse(json, out view, out error), error);
            Assert.AreEqual(1, view.OpportunityCount);
            Assert.AreEqual(818, view.Day);
            Assert.AreEqual(0, view.Receipts.Length);
        }

        [Test]
        public void Parse_MergesDuplicateRegionBlocks_InsteadOfDropping()
        {
            const string json = "{\"day\":1,\"regions\":{"
                                + "\"R01\":{\"opportunities\":[{\"id\":\"opp-1111111111\",\"kind\":\"street_need\",\"what\":\"a\"}]},"
                                + "\"R01\":{\"opportunities\":[{\"id\":\"opp-2222222222\",\"kind\":\"partner\",\"what\":\"b\"}]}},"
                                + "\"receipts\":[]}";
            OpportunityView view;
            string error;
            Assert.IsTrue(OpportunityView.TryParse(json, out view, out error), error);
            Assert.AreEqual(1, view.RegionCount);
            Assert.AreEqual(2, view.ForRegion("R01").Length);
        }

        [TestCase("", "机会视图为空")]
        [TestCase("   ", "机会视图为空")]
        [TestCase("null", "机会视图须为对象")]
        [TestCase("[]", "机会视图须为对象")]
        [TestCase("{", "对象未闭合")]
        [TestCase("{\"day\":818", "对象未闭合")]
        [TestCase("{\"day\":\"x\",\"regions\":{},\"receipts\":[]}", "day 不是整数")]
        [TestCase("{\"regions\":{\"R01\":{\"opportunities\":[]}},\"receipts\":[]}", "缺 day")]
        [TestCase("{\"day\":818,\"regions\":[],\"receipts\":[]}", "regions 须为对象")]
        [TestCase("{\"day\":818,\"regions\":{\"R01\":{\"opportunities\":[]}},\"receipts\":{}}", "receipts 须为数组")]
        [TestCase("{\"day\":818,\"regions\":{\"R01\":{\"opportunities\":[{\"kind\":\"partner\",\"what\":\"b\"}]}},\"receipts\":[]}", "缺稳定 id")]
        [TestCase("{\"day\":818,\"regions\":{\"R01\":{\"opportunities\":[{\"id\":\"opp-1\",\"what\":\"b\"}]}},\"receipts\":[]}", "缺 kind")]
        [TestCase("{\"day\":818,\"regions\":{\"R01\":{\"opportunities\":[{\"id\":\"opp-1\",\"kind\":\"partner\"}]}},\"receipts\":[]}", "缺 what")]
        [TestCase("{\"day\":818,\"regions\":{\"R01\":{\"opportunities\":[]}},\"receipts\":[{\"status\":\"accepted\"}]}", "缺 request_id")]
        [TestCase("{\"day\":818,\"regions\":{\"R01\":{\"opportunities\":[]}},\"receipts\":[]} trailing", "多余内容")]
        public void BadJson_ReturnsFalse_WithReason_AndEmptyView_WithoutThrowing(string json, string expected)
        {
            OpportunityView view = null;
            string error = "";
            bool parsed = true;
            try
            {
                parsed = OpportunityView.TryParse(json, out view, out error);
            }
            catch (System.Exception ex)
            {
                Assert.Fail("坏 JSON 不该抛异常：" + ex.Message);
            }
            Assert.IsFalse(parsed);
            StringAssert.Contains(expected, error);
            Assert.IsNotNull(view, "坏 JSON 也须给一个空视图，调用方不必判空");
            Assert.AreEqual(0, view.Day);
            Assert.AreEqual(0, view.RegionCount);
            Assert.AreEqual(0, view.OpportunityCount);
            Assert.AreEqual(0, view.Receipts.Length);
            Assert.AreEqual(0, view.PendingReceipts().Length);
            Assert.AreEqual("", view.GeneratedAt);
        }

        [Test]
        public void TryParse_IsDeterministic_ForSameInput()
        {
            var asset = AssetDatabase.LoadAssetAtPath<TextAsset>(SamplePath);
            Assert.IsNotNull(asset);
            OpportunityView a, b;
            string errorA, errorB;
            Assert.IsTrue(OpportunityView.TryParse(asset.text, out a, out errorA), errorA);
            Assert.IsTrue(OpportunityView.TryParse(asset.text, out b, out errorB), errorB);
            Assert.AreEqual(a.OpportunityCount, b.OpportunityCount);
            Assert.AreEqual(a.Receipts.Length, b.Receipts.Length);
            for (int i = 0; i < a.RegionIds.Length; i++)
            {
                Assert.AreEqual(a.RegionIds[i], b.RegionIds[i]);
                var left = a.ForRegion(a.RegionIds[i]);
                var right = b.ForRegion(b.RegionIds[i]);
                Assert.AreEqual(left.Length, right.Length);
                for (int j = 0; j < left.Length; j++) Assert.AreEqual(left[j].id, right[j].id);
            }
        }

        [Test]
        public void Parse_EmptyReceipts_IsAllowed()
        {
            OpportunityView view;
            string error;
            Assert.IsTrue(OpportunityView.TryParse(Minimal(), out view, out error), error);
            Assert.AreEqual(0, view.Receipts.Length);
            Assert.AreEqual(0, view.PendingReceipts().Length);
        }
    }
}
