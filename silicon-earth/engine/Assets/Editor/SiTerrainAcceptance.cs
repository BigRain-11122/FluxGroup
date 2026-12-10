// 硅基宇宙原创实现，2026-12-09。地形验收收口门（Editor·闸门层）。
// 纪律来源：.codely-cli/memory/topics/terrain-acceptance-and-plugin-choice-20261209.md
//   ① 不再报「完成」，只报两类：验不过的（写清差哪条）/ 验过了的（给命令 + 原始数字，可复跑）。
//   ② 验收必须写成可执行的合成场自测，不能靠眼看。
//   ③ 闸门必须设退出码 —— 上一版 Build() 恒返回 true、ROCK/FLOW 只打印不拦 = 假绿。
// 闸门四律：
//   1. 每条判据同时落【实测值】与【判据区间】，缺一不可（只写 PASS 不写数字 = 不可复验）。
//   2. 末行固定 [TERRAIN] VERDICT=PASS/FAIL，退出码 = 判据结果（0/1）。
//   3. 带负控：闸门必须能失败（错 schemaVersion、非法拓扑、越界外插都要被检出）。
//   4. 合成场用解析函数构造，不碰被测噪声/种子（避免「自己验自己」的循环论证）。
// 用法（batchmode）：
//   Tuanjie.exe -batchmode -force-d3d11 -quit -projectPath <engine> \
//     -executeMethod SiliconEarth.EditorTools.SiTerrainAcceptance.Run -logFile <log>
// 判据：exit=0 且末行 [TERRAIN] VERDICT=PASS 且 error CS 计数 = 0。
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using UnityEditor;
using UnityEngine;
using SiliconEarth.World;
using Debug = UnityEngine.Debug;

namespace SiliconEarth.EditorTools
{
    public static class SiTerrainAcceptance
    {
        public const string ReceiptRel = "subsidiaries/cph4/tools/closure-reports/terrain-acceptance.json";
        private const string Tag = "[TERRAIN]";
        private const string GraphAssetPath = "Assets/Art/StylizedTerrain/Graphs/map01.graph.json";
        private const int FullRes = 257;      // 与 Build() 一致：257² 覆盖 1km
        private const int ProbeRes = 129;     // 合成场自测分辨率（够判不变量，又不拖闸门）
        private const float ProbeMeters = 512f;

        [StructLayout(LayoutKind.Explicit)]
        private struct FloatBits
        {
            [FieldOffset(0)] public float f;
            [FieldOffset(0)] public uint u;
        }

        private struct Item
        {
            public string Id, Name, Criterion, Measured;
            public bool Pass;
        }

        private struct ChannelShares
        {
            public float Veg, Soil, Road, Curb, SoilOnRoad, CurbOnRoad;
        }

        private static readonly List<Item> Items = new List<Item>();
        private static readonly StringBuilder Log = new StringBuilder();

        [MenuItem("subsidiaries/cph4/tools/Silicon Earth/Terrain Acceptance (Gate)")]
        public static void RunFromMenu()
        {
            bool ok = CheckAll(null, out string report, true);
            Debug.Log(report);
            Debug.Log(Tag + " MENU VERDICT=" + (ok ? "PASS" : "FAIL")
                      + "（菜单触发不设退出码；闸门请用 -executeMethod SiTerrainAcceptance.Run）");
        }

        /// <summary>批处理入口。退出码 = 判据结果，绝不恒 0。</summary>
        public static void Run()
        {
            int exit = 1;
            try { exit = CheckAll(null, out _, true) ? 0 : 1; }
            catch (Exception e) { Debug.LogError(Tag + " EXCEPTION " + e); }
            finally { if (Application.isBatchMode) EditorApplication.Exit(exit); }
        }

        /// <summary>全判据集。graph=null → 取盘上 JSON 图（没有则默认图）。
        /// Build() 与 Run() 共用同一套判据 —— 生成器不许绕过闸门。</summary>
        public static bool CheckAll(SiTerrainGraph graph, out string report, bool writeReceipt)
        {
            Items.Clear(); Log.Length = 0;
            string graphSource = "caller";
            if (graph == null) graph = LoadGraphOnDiskOrDefault(out graphSource);

            CheckG1();
            CheckJson(graph);
            CheckErode();
            CheckWarpClamp();
            CheckBlur();

            // 整图求值一次（并行），⑥⑦ 与 ⑧ 共用
            SiParallel.Enabled = true;
            var fields = graph.Evaluate(FullRes, SiMapLayout.MapMeters);
            CheckFlow(graph);
            CheckErodeReal(graph, fields);
            CheckChannels(graph, fields);
            CheckVertexColors(graph, fields);
            CheckDeterminism(graph);
            CheckTiled(graph, fields);
            CheckAdvanced(graph, fields);
            CheckMaterialPBR();
            CheckSculptUx();

            int pass = 0, fail = 0;
            foreach (var it in Items) { if (it.Pass) pass++; else fail++; }
            bool ok = Items.Count > 0 && fail == 0;

            Debug.Log(Tag + " ITEMS n=" + Items.Count + " pass=" + pass + " fail=" + fail
                      + " graph=" + graphSource + " nodes=" + graph.nodes.Length);
            Debug.Log(Tag + " VERDICT=" + (ok ? "PASS" : "FAIL"));
            report = Log.ToString();
            if (writeReceipt) WriteReceipt(graph, graphSource, ok, pass, fail);
            return ok;
        }

        // ---------------------------------------------------------------- 判据

        /// <summary>① G1：45° 斜面读 45.0±0.3°，平面曲率 0.5（走真实算子，合成场输入）。</summary>
        private static void CheckG1()
        {
            string r = SiTerrainGraph.SelfTest();
            Add("G1", "斜面/曲率数学", "slope 45±0.3° 且 平面曲率 0.5", r, r.EndsWith("PASS"));
        }

        /// <summary>② JSON 往返语义相等 + schemaVersion + IsValid，外加两条负控。</summary>
        private static void CheckJson(SiTerrainGraph g)
        {
            string a1 = SiTerrainGraphJson.Save(g);
            bool loaded = SiTerrainGraphJson.TryLoad(a1, out SiTerrainGraph g1, out string err);
            bool sem = loaded && g1.seed == g.seed && Mathf.Abs(g1.amplitude - g.amplitude) < 1e-5f
                       && g1.heightOut == g.heightOut && g1.grassOut == g.grassOut
                       && g1.soilOut == g.soilOut && g1.rockOut == g.rockOut && g1.litterOut == g.litterOut
                       && g1.nodes.Length == g.nodes.Length;
            int diffNode = -1;
            if (sem)
                for (int k = 0; k < g.nodes.Length; k++)
                {
                    var x = g.nodes[k]; var y = g1.nodes[k];
                    if (x.op != y.op || x.a != y.a || x.b != y.b || x.c != y.c || x.mask != y.mask
                        || Mathf.Abs(x.p0 - y.p0) > 1e-5f || Mathf.Abs(x.p1 - y.p1) > 1e-5f
                        || Mathf.Abs(x.p2 - y.p2) > 1e-5f || Mathf.Abs(x.p3 - y.p3) > 1e-5f
                        || Mathf.Abs(x.p4 - y.p4) > 1e-5f || Mathf.Abs(x.p5 - y.p5) > 1e-5f)
                    { sem = false; diffNode = k; break; }
                }
            string a2 = loaded ? SiTerrainGraphJson.Save(g1) : "";
            Add("JSON", "图 JSON 往返语义相等", "Save→TryLoad 成功 且 逐节点相等(1e-5)",
                "loaded=" + loaded + " nodes=" + (loaded ? g1.nodes.Length : 0) + "/" + g.nodes.Length
                + " semDiffNode=" + diffNode + " byteDiffAt=" + FirstDiff(a1, a2)
                + (loaded ? "" : " err=" + err), sem);

            // 负控 A：错 schemaVersion 必须拒收（否则 AI 改图写错版本会静默进生成器）
            string key = "\"schemaVersion\": " + SiTerrainGraphJson.SchemaVersion;
            bool patched = a1.Contains(key);
            string badVer = patched ? a1.Replace(key, "\"schemaVersion\": 999") : a1;
            bool tryBad = SiTerrainGraphJson.TryLoad(badVer, out _, out string errBad);
            Add("JSON-NEG-VER", "负控：错 schemaVersion 必须拒收", "TryLoad=false",
                "patched=" + patched + " rejected=" + (!tryBad) + " err=" + errBad, patched && !tryBad);

            // 负控 B：前向引用（节点引用了比自己晚的索引）必须被 IsValid 拦下
            var bad = Clone(g);
            bad.nodes[0].a = bad.nodes.Length;
            bool tryFwd = SiTerrainGraphJson.TryLoad(SiTerrainGraphJson.Save(bad), out _, out string errFwd);
            Add("JSON-NEG-TOPO", "负控：拓扑非法必须拒收", "TryLoad=false",
                "node0.a=" + bad.nodes[0].a + " rejected=" + (!tryFwd) + " err=" + errFwd, !tryFwd);
        }

        /// <summary>③ 侵蚀：记账守恒（Δh = Σ沉积 − Σ侵蚀）+ 不磨平 + 不净抬高。</summary>
        private static void CheckErode()
        {
            var h0 = Synthetic(ProbeRes, ProbeMeters);
            var h = new SiField(ProbeRes, ProbeMeters);
            Array.Copy(h0.Data, h.Data, h.Data.Length);
            var flow = new SiField(ProbeRes, ProbeMeters);
            var wear = new SiField(ProbeRes, ProbeMeters);
            var dep = new SiField(ProbeRes, ProbeMeters);
            // 参数取生产默认常量（不写魔法数）：闸门测的就是生产跑的那一组。
            SiTerrainGraph.Erode(h, flow, wear, dep,
                                 SiTerrainGraph.DefaultDroplets, SiTerrainGraph.DefaultErodeSteps,
                                 SiTerrainGraph.DefaultErodeRadius, SiTerrainGraph.DefaultDepositRate,
                                 SiTerrainGraph.DefaultErodeRate, SiTerrainGraph.DefaultChannelAreaFrac,
                                 SiWorldSeed.DefaultSeed);

            double s0 = Sum(h0), s1 = Sum(h), sw = Sum(wear), sd = Sum(dep);
            double moved = sw + sd;
            double resid = (s1 - s0) - (sd - sw);
            bool cons = Math.Abs(resid) <= 1e-3 * (moved + 1e-6);

            double std0 = Std(h0), std1 = Std(h);
            float ratio = std0 > 1e-9 ? (float)(std1 / std0) : 0f;
            // 负控：侵蚀率调 0 时 std 比恒为 1、搬运量为 0 —— 只判比值就会假绿，必须同时要求真的搬动了物质。
            bool keep = ratio >= 0.9f && moved > 1e-6;

            // 历史 bug：沉积按 3·rad² 归一（Σw≈1.047rad²）→ 每步多造 65% 沉积 → 地形被抬高/抹平。
            // 正确实现里 Δh 必 ≤ 0（出界水滴带走的泥沙是唯一净损失），一旦为正就是凭空造质量。
            bool noInflate = (s1 - s0) <= 1e-3 * (moved + 1e-6);

            Add("ERODE-CONS", "侵蚀记账守恒", "Δh = Σ沉积 − Σ侵蚀，|残差| ≤ 1e-3·搬运量",
                "Δh=" + E(s1 - s0) + " Σdep=" + E(sd) + " Σwear=" + E(sw) + " resid=" + E(resid)
                + " rel=" + E(Math.Abs(resid) / (moved + 1e-6)), cons);
            Add("ERODE-KEEP", "侵蚀不磨平", "侵蚀前后高度标准差比 ≥ 0.9 且 搬运量 > 0（侵蚀率调 0 必须红）",
                "std0=" + F(std0) + " std1=" + F(std1) + " ratio=" + ratio.ToString("0.000", CultureInfo.InvariantCulture)
                + " moved=" + E(moved), keep);
            Add("ERODE-MASS", "侵蚀不净抬高", "Δh ≤ 1e-3·搬运量（凭空造质量＝旧归一化 bug 的指纹）",
                "Δh=" + E(s1 - s0) + " moved=" + E(moved) + " rel=" + E((s1 - s0) / (moved + 1e-6)), noInflate);
        }

        /// <summary>③b 侵蚀（真实图）：拿图上真实高度 + 真实侵蚀节点参数跑一遍，量 std 比与搬运量。
        /// 为什么必须有这条：ERODE-KEEP 量的是 129² 合成场，生产跑的是 257² 真实图 —— 两者不是一回事，
        /// 只在合成场上绿过等于没验过生产。判据同合成场：std 比 ≥ 0.9 且 搬运量 > 0。</summary>
        private static void CheckErodeReal(SiTerrainGraph g, SiField[] fields)
        {
            int en = -1;
            for (int i = 0; i < g.nodes.Length; i++) if (g.nodes[i].op == SiNodeOp.Erosion) { en = i; break; }
            int srcIdx = en >= 0 ? (g.nodes[en].a >= 0 ? g.nodes[en].a : 0) : -1;
            if (en < 0 || srcIdx < 0 || srcIdx >= fields.Length)
            {
                Add("ERODE-REAL", "侵蚀不磨平（真实图）", "std 比 ≥ 0.9 且 搬运量 > 0",
                    "图里没有 Erosion 节点或其输入越界", false);
                return;
            }
            var n = g.nodes[en];
            float p1 = n.p1 <= 0f ? SiTerrainGraph.DefaultDroplets : n.p1;
            float p2 = n.p2 <= 0f ? SiTerrainGraph.DefaultErodeRadius : n.p2;
            float p3 = n.p3 <= 0f ? SiTerrainGraph.DefaultDepositRate : n.p3;
            float p4 = n.p4 <= 0f ? SiTerrainGraph.DefaultErodeRate : n.p4;
            float p5 = n.p5 <= 0f ? SiTerrainGraph.DefaultChannelAreaFrac : n.p5;
            var src = fields[srcIdx];
            var h = new SiField(src.Res, src.Meters);
            Array.Copy(src.Data, h.Data, h.Data.Length);
            var flow = new SiField(src.Res, src.Meters);
            var wear = new SiField(src.Res, src.Meters);
            var dep = new SiField(src.Res, src.Meters);
            SiTerrainGraph.Erode(h, flow, wear, dep, Mathf.Max(1000, (int)p1), SiTerrainGraph.DefaultErodeSteps,
                                 p2, p3, p4, p5, g.seed);
            double std0 = Std(src), std1 = Std(h);
            float ratio = std0 > 1e-9 ? (float)(std1 / std0) : 0f;
            double moved = Sum(wear) + Sum(dep);
            bool ok = ratio >= 0.9f && moved > 1e-6;
            Add("ERODE-REAL", "侵蚀不磨平（真实图）", "std 比 ≥ 0.9 且 搬运量 > 0",
                "node#" + en + " src=#" + srcIdx + " p1=" + F(p1) + " p2=" + F(p2) + " p3=" + F(p3)
                + " p4=" + F(p4) + " p5=" + F(p5)
                + " std0=" + F(std0) + " std1=" + F(std1)
                + " ratio=" + ratio.ToString("0.000", CultureInfo.InvariantCulture) + " moved=" + E(moved), ok);
        }

        /// <summary>④ Warp 越界：越界采样必须 clamp 到边缘值，不得外插、不得 NaN。</summary>
        private static void CheckWarpClamp()
        {
            var f = Synthetic(ProbeRes, ProbeMeters);
            float eL = f.Sample(0f, 100f), eR = f.Sample(ProbeMeters, 100f);
            float oL = f.Sample(-50f, 100f), oR = f.Sample(ProbeMeters + 50f, 100f);
            float eC = f.Sample(0f, 0f), oC = f.Sample(-50f, -50f);
            bool clamp = Mathf.Approximately(oL, eL) && Mathf.Approximately(oR, eR) && Mathf.Approximately(oC, eC);

            var g = new SiTerrainGraph { Externs = new[] { f } };
            g.nodes = new[]
            {
                new SiNode { op = SiNodeOp.Input, p0 = 0f, a = -1, b = -1, c = -1, mask = -1 },
                new SiNode { op = SiNodeOp.Fbm, p0 = 0.011f, p1 = 2, a = -1, b = -1, c = -1, mask = -1 },
                new SiNode { op = SiNodeOp.Warp, a = 0, b = 1, c = -1, mask = -1, p0 = 26f },
            };
            var w = g.Evaluate(ProbeRes, ProbeMeters)[2];
            float mn = float.MaxValue, mx = float.MinValue;
            bool finite = true;
            for (int i = 0; i < w.Data.Length; i++)
            {
                float v = w.Data[i];
                if (float.IsNaN(v) || float.IsInfinity(v)) { finite = false; break; }
                if (v < mn) mn = v;
                if (v > mx) mx = v;
            }
            float fmin = Min(f), fmax = Max(f);
            bool inRange = finite && mn >= fmin - 1e-4f && mx <= fmax + 1e-4f;

            Add("WARP-CLAMP", "越界采样必须 clamp", "越界值 == 边缘值，且 Warp 输出不超出输入值域、无 NaN",
                "oL=" + F(oL) + " eL=" + F(eL) + " oR=" + F(oR) + " eR=" + F(eR) + " oC=" + F(oC) + " eC=" + F(eC)
                + " | warp=[" + F(mn) + "," + F(mx) + "] input=[" + F(fmin) + "," + F(fmax) + "] finite=" + finite,
                clamp && inRange);
        }

        /// <summary>⑤ Blur：delta 场均值守恒 + 峰值下降 + 均匀场不变。</summary>
        private static void CheckBlur()
        {
            var d = new SiField(ProbeRes, ProbeMeters);
            int c = ProbeRes / 2;
            d.Data[c * ProbeRes + c] = 1f;
            double before = Sum(d);
            SiTerrainGraph.BlurField(d, 3);
            double after = Sum(d);
            float peak = Max(d);
            bool mean = Math.Abs(after - before) <= 1e-3;
            bool peakOk = peak < 0.5f && peak > 1e-4f;

            var u = new SiField(ProbeRes, ProbeMeters);
            for (int i = 0; i < u.Data.Length; i++) u.Data[i] = 3f;
            SiTerrainGraph.BlurField(u, 3);
            bool uniform = Mathf.Abs(Min(u) - 3f) < 1e-4f && Mathf.Abs(Max(u) - 3f) < 1e-4f;

            Add("BLUR", "Blur 算子不变量", "delta 场均值守恒(|Δ|≤1e-3) 且 峰值下降(<0.5) 且 均匀场不变",
                "sum " + F(before) + "→" + F(after) + " peak=" + F(peak)
                + " uniform=[" + F(Min(u)) + "," + F(Max(u)) + "]", mean && peakOk && uniform);
        }

        /// <summary>⑥ 河网：coverage 1%–15%（太少=没河，太多=遍地水）且 topShare ≥ 0.5（长尾=有主干）。</summary>
        private static void CheckFlow(SiTerrainGraph g)
        {
            float fc = g.FlowCoverage, ft = g.FlowTopShare;
            Add("FLOW", "河网（Flow 通道）", "coverage 1%–15% 且 topShare ≥ 0.5",
                "coverage=" + fc.ToString("0.0000", CultureInfo.InvariantCulture)
                + " topShare=" + ft.ToString("0.0000", CultureInfo.InvariantCulture),
                fc >= 0.01f && fc <= 0.15f && ft >= 0.5f);
        }

        /// <summary>⑦ 四通道占比（按图集同一公式归一）+ 通道语义归属 + 互斥 + 灵敏度。</summary>
        private static void CheckChannels(SiTerrainGraph g, SiField[] fields)
        {
            var s = Measure(g, fields);
            bool roadSrc = DerivesFrom(g, g.rockOut, SiNodeOp.RoadGrid);
            bool curbSrc = DerivesFrom(g, g.litterOut, SiNodeOp.RoadGrid);

            Add("CH-VEG", "植被通道占比", "≥ 40%（= 1 − 土 − 路面 − 路缘，与图集同公式）",
                P(s.Veg), s.Veg >= 0.40f);
            Add("CH-SOIL", "土通道占比", "3%–30%", P(s.Soil), s.Soil >= 0.03f && s.Soil <= 0.30f);
            Add("CH-ROAD", "路面通道占比", "8%–30%（64m 街距 / 7m 路宽解析值 ≈ 20.7%）且 必须派生自 RoadGrid",
                P(s.Road) + " src=" + NodeDesc(g, g.rockOut) + " fromRoadGrid=" + roadSrc,
                s.Road >= 0.08f && s.Road <= 0.30f && roadSrc);
            Add("CH-CURB", "路缘通道占比", "0.5%–10%（13m/7m 双路网环带解析值 ≈ 1.2%）且 必须派生自 RoadGrid（不得用自然噪声撒点）",
                P(s.Curb) + " src=" + NodeDesc(g, g.litterOut) + " fromRoadGrid=" + curbSrc,
                s.Curb >= 0.005f && s.Curb <= 0.10f && curbSrc);
            Add("CH-OVERLAP", "通道互斥", "土×路面 均值 < 0.005 且 路缘×路面 均值 < 0.005（硬质不得互相压盖）",
                "soilOnRoad=" + P(s.SoilOnRoad) + " curbOnRoad=" + P(s.CurbOnRoad),
                s.SoilOnRoad < 0.005f && s.CurbOnRoad < 0.005f);

            // 灵敏度（验收清单第 1 条）：调低土通道阈值窗口 → 土占比必须上升。
            // 证明 splat 真由图驱动，而不是"图是摆设、splat 另算一套"。
            int t = FindThresholdAncestor(g, g.soilOut);
            if (t < 0)
            {
                Add("CH-SENS", "splat 由节点图驱动（灵敏度）", "阈值窗口 −0.1 → 土占比上升 > 1%",
                    "soilOut=" + g.soilOut + " 找不到可调阈值的祖先节点（SelectHeight/HeightMask）", false);
                return;
            }
            var g2 = Clone(g);
            var n0 = g2.nodes[t];
            g2.nodes[t].p0 -= 0.1f; g2.nodes[t].p1 -= 0.1f;
            // 同分辨率基线：避免把"分辨率变了"误当成"阈值生效"
            var baseShares = Measure(g, g.Evaluate(ProbeRes, SiMapLayout.MapMeters));
            var movedShares = Measure(g2, g2.Evaluate(ProbeRes, SiMapLayout.MapMeters));
            float delta = movedShares.Soil - baseShares.Soil;
            Add("CH-SENS", "splat 由节点图驱动（灵敏度）", "同一分辨率下阈值窗口 −0.1 → 土占比上升 > 1%",
                "node#" + t + " " + n0.op + " p0=" + F(n0.p0) + "→" + F(g2.nodes[t].p0)
                + " soil=" + P(baseShares.Soil) + "→" + P(movedShares.Soil) + " Δ=" + P(delta),
                delta > 0.01f);
        }

        /// <summary>⑨ 顶点色归一：跨图取 16 块（bx,bz ∈ {0,5,10,15}，覆盖四角与内部），
        /// 量 h01 / AO / 曲率 的 p1–p99 跨度与 AO 饱和占比。
        /// 跨度太窄 = 着色器拿到的顶点色没有信息（通道被压成一条带）。</summary>
        private static void CheckVertexColors(SiTerrainGraph g, SiField[] fields)
        {
            var keepH = SiTerrainBlockData.HeightSource;
            var keepG = SiTerrainBlockData.GraphSource;
            var keepF = SiTerrainBlockData.GraphFields;
            float keepA = SiTerrainBlockData.HeightAmplitude;
            var ao = new List<float>(); var h01 = new List<float>(); var cv = new List<float>();
            try
            {
                SiTerrainBlockData.HeightSource = fields[g.heightOut];
                SiTerrainBlockData.GraphSource = g;
                SiTerrainBlockData.GraphFields = fields;
                SiTerrainBlockData.HeightAmplitude = g.amplitude;
                var hf = SiHeightField.Create(SiWorldSeed.DefaultSeed, 1.8f, 0.035f);
                int[] picks = { 0, 5, 10, 15 };
                foreach (int bz in picks)
                    foreach (int bx in picks)
                    {
                        var d = SiTerrainBlockData.Compute(bx, bz, hf);
                        for (int i = 0; i < d.colors.Length; i++)
                        {
                            ao.Add(d.colors[i].r / 255f);
                            h01.Add(d.colors[i].g / 255f);
                            cv.Add(d.colors[i].b / 255f);
                        }
                    }
            }
            finally
            {
                SiTerrainBlockData.HeightSource = keepH;
                SiTerrainBlockData.GraphSource = keepG;
                SiTerrainBlockData.GraphFields = keepF;
                SiTerrainBlockData.HeightAmplitude = keepA;
            }

            float hSpan = Span(h01, out float hLo, out float hHi);
            float aSpan = Span(ao, out float aLo, out float aHi);
            float cSpan = Span(cv, out float cLo, out float cHi);
            int sat = 0;
            for (int i = 0; i < ao.Count; i++) if (ao[i] <= 0.004f || ao[i] >= 0.996f) sat++;
            float satFrac = ao.Count > 0 ? (float)sat / ao.Count : 1f;

            string stats = "range=[" + F(SiTerrainBlockData.HeightMin) + "," + F(SiTerrainBlockData.HeightMax)
                         + "] lapScale=" + F(SiTerrainBlockData.LapScale) + " n=" + ao.Count;
            Add("VC-H01", "顶点色高度通道 h01", "p1–p99 跨度 ≥ 0.60（占满量程才有混合信息）",
                "p1=" + F(hLo) + " p99=" + F(hHi) + " span=" + F(hSpan) + " | " + stats, hSpan >= 0.60f);
            Add("VC-AO", "顶点色 AO", "饱和像素(0 或 1) ≤ 20% 且 p1–p99 跨度 ≥ 0.40",
                "p1=" + F(aLo) + " p99=" + F(aHi) + " span=" + F(aSpan) + " saturated=" + P(satFrac),
                satFrac <= 0.20f && aSpan >= 0.40f);
            Add("VC-CURV", "顶点色曲率", "p1–p99 跨度 ≥ 0.60",
                "p1=" + F(cLo) + " p99=" + F(cHi) + " span=" + F(cSpan), cSpan >= 0.60f);
        }

        /// <summary>⑧ 确定性：图求值与块生成的并行哈希必须与串行逐位相同。</summary>
        private static void CheckDeterminism(SiTerrainGraph g)
        {
            SiParallel.Enabled = true;
            var fp = g.Evaluate(FullRes, SiMapLayout.MapMeters);
            ulong hp = HashFields(fp);
            SiParallel.Enabled = false;
            ulong hs = HashFields(g.Evaluate(FullRes, SiMapLayout.MapMeters));
            SiParallel.Enabled = true;
            Add("DET-GRAPH", "图求值确定性", "并行全字段哈希 == 串行全字段哈希",
                "par=" + hp.ToString("X16") + " ser=" + hs.ToString("X16"), hp == hs);

            // 块级走生产路径（图驱动），并行/串行各算一遍 3×3
            var keepH = SiTerrainBlockData.HeightSource;
            var keepG = SiTerrainBlockData.GraphSource;
            var keepF = SiTerrainBlockData.GraphFields;
            float keepA = SiTerrainBlockData.HeightAmplitude;
            try
            {
                SiTerrainBlockData.HeightSource = fp[g.heightOut];
                SiTerrainBlockData.GraphSource = g;
                SiTerrainBlockData.GraphFields = fp;
                SiTerrainBlockData.HeightAmplitude = g.amplitude;
                var hf = SiHeightField.Create(SiWorldSeed.DefaultSeed, 1.8f, 0.035f);
                SiParallel.Enabled = true; ulong bp = BlockHash(hf, 1);
                SiParallel.Enabled = false; ulong bs = BlockHash(hf, 1);
                Add("DET-BLOCK", "块生成确定性", "3×3 块并行内容哈希 == 串行内容哈希",
                    "par=" + bp.ToString("X16") + " ser=" + bs.ToString("X16"), bp == bs);
            }
            finally
            {
                SiParallel.Enabled = true;
                SiTerrainBlockData.HeightSource = keepH;
                SiTerrainBlockData.GraphSource = keepG;
                SiTerrainBlockData.GraphFields = keepF;
                SiTerrainBlockData.HeightAmplitude = keepA;
            }
        }

        /// <summary>⑩ 分块 + halo（job 39）。四条：
        /// ① TILE-SEAM：生产配置（2048² 切 4×4）相邻块重叠带必须一致（halo 足够时应逐位相同）；
        /// ② TILE-EQ：513² 下分块结果与整场结果哈希一致 —— 证明分块不是"另一套算法"；
        /// ③ TILE-DET：分块并行/串行哈希一致；
        /// ④ TILE-SEAM-NEG：负控 —— halo 故意给不足，重叠带必须出现差异（证明 ① 真能红）。</summary>
        private static void CheckTiled(SiTerrainGraph g, SiField[] coarse)
        {
            const float meters = SiMapLayout.MapMeters;
            int[] splat = { g.soilOut, g.rockOut, g.litterOut };

            // ---- ① 生产配置：2048²（= 图集分辨率）切 4×4 ----
            int res = SiTerrainBlockData.AtlasSize;
            int halo = g.RequiredHaloCells(res, meters, splat);
            var sw = System.Diagnostics.Stopwatch.StartNew();
            var tiles = EvalTiles(g, res, meters, 4, halo, coarse, splat);
            long seamMs = sw.ElapsedMilliseconds;
            float ratio = MaxOverlapRatio(tiles, 4, splat, out float absDiff, out string where);
            Add("TILE-SEAM", "分块接缝（2048² 生产配置）",
                "相邻块重叠带 |Δ|max < 1e-4·range（halo 足够时应为 0）",
                "res=" + res + " tiles=4x4 halo=" + halo
                + " maxRatio=" + ratio.ToString("0.000E+00", CultureInfo.InvariantCulture)
                + " maxDiff=" + E(absDiff) + " at=" + where + " ms=" + seamMs,
                ratio < 1e-4f);

            // ---- ⑤ 生产接线：块 splat 必须真取自 2048² 分块场（不是 257²）----
            // 判据独立重算图集公式逐像素比对（不复用被测代码），并要求与 257² 版本存在差异 ——
            // 只判"重算一致"会连"忘了接线"一起绿过去。
            var hi = g.EvaluateTiled(res, meters, 4, halo, coarse, splat);
            var mixed = (SiField[])coarse.Clone();
            foreach (int i in splat) if (i >= 0 && hi[i] != null) mixed[i] = hi[i];
            int bad = 0; double diffVsLo = 0;
            var keepH = SiTerrainBlockData.HeightSource;
            var keepG = SiTerrainBlockData.GraphSource;
            var keepF = SiTerrainBlockData.GraphFields;
            float keepA = SiTerrainBlockData.HeightAmplitude;
            int sr = SiTerrainBlockData.SplatRes;
            try
            {
                SiTerrainBlockData.HeightSource = coarse[g.heightOut];
                SiTerrainBlockData.GraphSource = g;
                SiTerrainBlockData.GraphFields = mixed;
                SiTerrainBlockData.HeightAmplitude = g.amplitude;
                var hf = SiHeightField.Create(SiWorldSeed.DefaultSeed, 1.8f, 0.035f);
                const int bx = 5, bz = 5;
                var d = SiTerrainBlockData.Compute(bx, bz, hf);
                for (int z = 0; z < sr; z++)
                    for (int x = 0; x < sr; x++)
                    {
                        float wx = bx * SiTerrainBlockData.TileMeters + (float)x / sr * SiTerrainBlockData.TileMeters;
                        float wz = bz * SiTerrainBlockData.TileMeters + (float)z / sr * SiTerrainBlockData.TileMeters;
                        var exp = SplatBytes(g, mixed, wx, wz);
                        var got = d.splat[z * sr + x];
                        if (got.r != exp[0] || got.g != exp[1] || got.b != exp[2] || got.a != exp[3]) bad++;
                        var lo = SplatBytes(g, coarse, wx, wz);
                        diffVsLo += Mathf.Abs(exp[0] - lo[0]) + Mathf.Abs(exp[1] - lo[1])
                                  + Mathf.Abs(exp[2] - lo[2]) + Mathf.Abs(exp[3] - lo[3]);
                    }
            }
            finally
            {
                SiTerrainBlockData.HeightSource = keepH;
                SiTerrainBlockData.GraphSource = keepG;
                SiTerrainBlockData.GraphFields = keepF;
                SiTerrainBlockData.HeightAmplitude = keepA;
            }
            Add("SPLAT-HIRES", "块 splat 取自 2048² 分块场",
                "逐像素重算与 Compute 产出字节一致，且与 257² 版本存在差异（证明真换了源）",
                "block=(" + 5 + "," + 5 + ") px=" + (sr * sr) + " mismatch=" + bad
                + " diffVsLo=" + E(diffVsLo) + " halo=" + halo,
                bad == 0 && diffVsLo > 0);

            // ---- ② 分块 == 整场（逐位）：513²，含 heightOut（Warp 链，halo 需求最大） ----
            const int resEq = 513;
            int[] outs = { g.heightOut, g.soilOut, g.rockOut, g.litterOut };
            int haloEq = g.RequiredHaloCells(resEq, meters, outs);
            var sw2 = System.Diagnostics.Stopwatch.StartNew();
            var whole = g.Evaluate(resEq, meters);
            long wholeMs = sw2.ElapsedMilliseconds;
            sw2.Restart();
            var tiled = g.EvaluateTiled(resEq, meters, 4, haloEq, null, outs);
            long tiledMs = sw2.ElapsedMilliseconds;
            ulong hw = HashNodes(whole, outs), ht = HashNodes(tiled, outs);
            float eqDiff = 0f; string eqWhere = "-";
            for (int k = 0; k < outs.Length; k++)
            {
                int idx = outs[k];
                if (idx < 0 || idx >= whole.Length || tiled[idx] == null) continue;
                var a = whole[idx].Data; var b = tiled[idx].Data;
                for (int i = 0; i < a.Length; i++)
                {
                    float d = Mathf.Abs(a[i] - b[i]);
                    if (d > eqDiff) { eqDiff = d; eqWhere = "node#" + idx + "@(" + (i % resEq) + "," + (i / resEq) + ")"; }
                }
            }
            Add("TILE-EQ", "分块 == 整场（逐位）", "分块结果与整场同分辨率结果哈希一致（|Δ|max = 0）",
                "res=" + resEq + " tiles=4x4 halo=" + haloEq
                + " whole=" + hw.ToString("X16") + " tiled=" + ht.ToString("X16")
                + " maxDiff=" + E(eqDiff) + " at=" + eqWhere
                + " wholeMs=" + wholeMs + " tiledMs=" + tiledMs,
                hw == ht && eqDiff == 0f);

            // ---- ③ 分块确定性：并行 == 串行 ----
            SiParallel.Enabled = false;
            var tiledSer = g.EvaluateTiled(resEq, meters, 4, haloEq, null, outs);
            SiParallel.Enabled = true;
            ulong hs = HashNodes(tiledSer, outs);
            Add("TILE-DET", "分块确定性", "分块并行哈希 == 分块串行哈希",
                "par=" + ht.ToString("X16") + " ser=" + hs.ToString("X16"), ht == hs);

            // ---- ④ 负控：halo 不足必须出现接缝（否则 ① 永远不会红 = 假绿） ----
            int[] hOnly = { g.heightOut };
            int needHalo = g.RequiredHaloCells(resEq, meters, hOnly);
            var negTiles = EvalTiles(g, resEq, meters, 4, 1, null, hOnly);
            float negRatio = MaxOverlapRatio(negTiles, 4, hOnly, out float negAbs, out string negWhere);
            Add("TILE-SEAM-NEG", "负控：halo 不足必须出现接缝",
                "halo=1（远小于所需）时重叠带 |Δ|max > 1e-4·range",
                "res=" + resEq + " halo=1 need=" + needHalo
                + " maxRatio=" + negRatio.ToString("0.000E+00", CultureInfo.InvariantCulture)
                + " maxDiff=" + E(negAbs) + " at=" + negWhere,
                negRatio > 1e-4f);
        }

        private static SiTerrainGraph.SiTileResult[] EvalTiles(SiTerrainGraph g, int res, float meters, int tiles,
                                                              int halo, SiField[] coarse, int[] wanted)
        {
            int w = Mathf.Max(1, (res - 1) / tiles);
            var arr = new SiTerrainGraph.SiTileResult[tiles * tiles];
            for (int tz = 0; tz < tiles; tz++)
                for (int tx = 0; tx < tiles; tx++)
                {
                    int x0 = tx * w, z0 = tz * w;
                    if (x0 >= res || z0 >= res) continue;
                    // 最后一块吃到 res-1（与 EvaluateTiled 同一口径）
                    int ww = tx == tiles - 1 ? res - x0 : w;
                    int hh = tz == tiles - 1 ? res - z0 : w;
                    arr[tz * tiles + tx] = g.EvaluateTile(res, meters, x0, z0, ww, hh, halo, coarse, wanted);
                }
            return arr;
        }

        /// <summary>相邻块重叠带的最大 |Δ|/range。range = 该节点在所有块上的极差（与尺度无关的判据）。</summary>
        private static float MaxOverlapRatio(SiTerrainGraph.SiTileResult[] arr, int tiles, int[] wanted,
                                             out float absDiff, out string where)
        {
            absDiff = 0f; where = "-";
            var range = new float[wanted.Length];
            for (int k = 0; k < wanted.Length; k++)
            {
                float mn = float.MaxValue, mx = float.MinValue;
                for (int t = 0; t < arr.Length; t++)
                {
                    var f = arr[t] != null && wanted[k] >= 0 ? arr[t].Fields[wanted[k]] : null;
                    if (f == null) continue;
                    for (int i = 0; i < f.Data.Length; i++)
                    { float v = f.Data[i]; if (v < mn) mn = v; if (v > mx) mx = v; }
                }
                range[k] = Mathf.Max(1e-6f, mx - mn);
            }
            float worst = 0f;
            for (int tz = 0; tz < tiles; tz++)
                for (int tx = 0; tx < tiles; tx++)
                {
                    var a = arr[tz * tiles + tx];
                    if (a == null) continue;
                    if (tx + 1 < tiles) Accum(a, arr[tz * tiles + tx + 1], wanted, range, ref worst, ref absDiff, ref where);
                    if (tz + 1 < tiles) Accum(a, arr[(tz + 1) * tiles + tx], wanted, range, ref worst, ref absDiff, ref where);
                }
            return worst;
        }

        private static void Accum(SiTerrainGraph.SiTileResult a, SiTerrainGraph.SiTileResult b, int[] wanted,
                                  float[] range, ref float worst, ref float absDiff, ref string where)
        {
            if (a == null || b == null) return;
            int ox0 = Mathf.Max(a.SX0, b.SX0), ox1 = Mathf.Min(a.SX0 + a.S - 1, b.SX0 + b.S - 1);
            int oz0 = Mathf.Max(a.SZ0, b.SZ0), oz1 = Mathf.Min(a.SZ0 + a.S - 1, b.SZ0 + b.S - 1);
            for (int k = 0; k < wanted.Length; k++)
            {
                int idx = wanted[k];
                if (idx < 0) continue;
                var fa = a.Fields[idx]; var fb = b.Fields[idx];
                if (fa == null || fb == null) continue;
                for (int gz = oz0; gz <= oz1; gz++)
                    for (int gx = ox0; gx <= ox1; gx++)
                    {
                        float va = fa.Data[(gz - a.SZ0) * a.S + (gx - a.SX0)];
                        float vb = fb.Data[(gz - b.SZ0) * b.S + (gx - b.SX0)];
                        float d = Mathf.Abs(va - vb);
                        if (d > absDiff) { absDiff = d; where = "node#" + idx + "@(" + gx + "," + gz + ")"; }
                        float r = d / range[k];
                        if (r > worst) worst = r;
                    }
            }
        }

        // ---------------------------------------------------------------- 工具

        /// <summary>⑪ 生产地基（2026-12-09）：噪声轮子 / 热力侵蚀 / 河网下切。十条判据。
        /// 为什么单列：这三项是地形生产的地基，坏了只能靠肉眼发现；而肉眼看不出的恰恰是
        /// 噪声条带、崖壁不塌、河道不进高度。</summary>
        private static void CheckAdvanced(SiTerrainGraph g, SiField[] fields)
        {
            const int res = 257; const float meters = 1024f;
            float cell = meters / (res - 1);

            // ---------- A. 噪声地基（FastNoiseLite / OpenSimplex2，走真实节点路径）----------
            var gn = new SiTerrainGraph
            {
                seed = 1337u,
                nodes = new[]
                {
                    new SiNode { op = SiNodeOp.Simplex, p0 = 0.012f, p1 = 4f, p2 = 0f, a = -1, b = -1, c = -1, mask = -1 },
                },
                heightOut = 0, grassOut = -1, soilOut = -1, rockOut = -1, litterOut = -1,
            };
            SiParallel.Enabled = true;
            var n1 = gn.Evaluate(res, meters);
            SiParallel.Enabled = false;
            var n2 = gn.Evaluate(res, meters);
            SiParallel.Enabled = true;

            float mn = 1f, mx = 0f; bool finite = true;
            double gx = 0, gz = 0, gd = 0; int cnt = 0;
            var nd = n1[0].Data;
            for (int z = 1; z < res - 1; z++)
                for (int x = 1; x < res - 1; x++)
                {
                    int i = z * res + x;
                    float v = nd[i];
                    if (float.IsNaN(v) || float.IsInfinity(v)) finite = false;
                    if (v < mn) mn = v;
                    if (v > mx) mx = v;
                    gx += Mathf.Abs(nd[i + 1] - nd[i - 1]);
                    gz += Mathf.Abs(nd[i + res] - nd[i - res]);
                    gd += Mathf.Abs(nd[i + res + 1] - nd[i - res - 1]);
                    cnt++;
                }
            gx /= cnt; gz /= cnt; gd = gd / cnt / 1.41421356;
            float glo = Mathf.Min((float)gx, Mathf.Min((float)gz, (float)gd));
            float ghi = Mathf.Max((float)gx, Mathf.Max((float)gz, (float)gd));
            float iso = glo <= 1e-9f ? 99f : ghi / glo;
            Add("NOISE-ISO", "噪声各向同性（x/z/对角）",
                "三向平均梯度 max/min ≤ 1.30（更大 = 条带/拉丝）且无 NaN/Inf",
                "gx=" + E(gx) + " gz=" + E(gz) + " gdiag=" + E(gd) + " ratio=" + F(iso) + " finite=" + finite,
                finite && iso <= 1.30f);
            Add("NOISE-RANGE", "噪声值域与对比度", "全部落在 [0,1] 且 span ≥ 0.5（否则是常数场/饱和）",
                "min=" + F(mn) + " max=" + F(mx) + " span=" + F(mx - mn),
                mn >= 0f && mx <= 1f && (mx - mn) >= 0.5f);

            double libDiff = 0;
            for (int z = 0; z < res; z++)
                for (int x = 0; x < res; x++)
                    libDiff += Mathf.Abs(nd[z * res + x]
                        - SiWorldSeed.Fbm(x * cell * 0.012f, z * cell * 0.012f, 1337u, 4));
            libDiff /= nd.Length;
            Add("NOISE-LIB", "噪声确由轮子产出（非旧自研 Fbm）",
                "与 SiWorldSeed.Fbm 平均 |Δ| ≥ 0.05（证明真换了实现，不是没接线）",
                "meanAbsDiff=" + E(libDiff), libDiff >= 0.05);

            ulong nh1 = HashNodes(n1, new[] { 0 }), nh2 = HashNodes(n2, new[] { 0 });
            Add("NOISE-DET", "噪声确定性（含线程内实例复用）", "并行/串行两次求值哈希一致",
                "par=" + nh1.ToString("X16") + " ser=" + nh2.ToString("X16"), nh1 == nh2);

            // ---------- B. 热力侵蚀（崖壁崩塌）----------
            var cliff = new SiField(res, meters);
            for (int z = 0; z < res; z++)
                for (int x = 0; x < res; x++)
                    cliff.Data[z * res + x] = x < res / 2 ? 10f : 0f;
            var gt = new SiTerrainGraph
            {
                nodes = new[]
                {
                    new SiNode { op = SiNodeOp.Input, p0 = 0f, a = -1, b = -1, c = -1, mask = -1 },
                    new SiNode { op = SiNodeOp.Thermal, a = 0, p0 = 0.5f * cell, p1 = 64f, p2 = 0.5f, b = -1, c = -1, mask = -1 },
                },
                heightOut = 1, grassOut = -1, soilOut = -1, rockOut = -1, litterOut = -1,
                Externs = new[] { cliff },
            };
            var thA = gt.Evaluate(res, meters)[1];
            var thB = gt.Evaluate(res, meters)[1];
            var th = thA.Data;
            double s0 = 0, s1 = 0;
            float drop0 = 0f, drop1 = 0f;
            for (int z = 0; z < res; z++)
                for (int x = 0; x < res; x++)
                {
                    int i = z * res + x;
                    s0 += cliff.Data[i]; s1 += th[i];
                    if (x == 0 || z == 0 || x == res - 1 || z == res - 1) continue;
                    for (int dz = -1; dz <= 1; dz++)
                        for (int dx = -1; dx <= 1; dx++)
                        {
                            if (dx == 0 && dz == 0) continue;
                            int ni = (z + dz) * res + (x + dx);
                            float a0 = cliff.Data[i] - cliff.Data[ni];
                            float a1 = th[i] - th[ni];
                            if (a0 > drop0) drop0 = a0;
                            if (a1 > drop1) drop1 = a1;
                        }
                }
            double massErr = s0 <= 1e-9 ? 0 : Math.Abs(s1 - s0) / Math.Abs(s0);
            Add("THERMAL-MASS", "热力侵蚀质量守恒", "Σh 相对误差 ≤ 1e-4（只搬运不增减）",
                "sum0=" + E(s0) + " sum1=" + E(s1) + " relErr=" + E(massErr), massErr <= 1e-4);
            Add("THERMAL-ANGLE", "热力侵蚀削崖（休止角）", "处理后最大落差 ≤ 原落差 60%（崖壁必须塌下去）",
                "maxDropBefore=" + F(drop0) + " maxDropAfter=" + F(drop1) + " talus=" + F(0.5f * cell),
                drop0 > 0f && drop1 <= drop0 * 0.6f);

            var flat = new SiField(res, meters);
            for (int i = 0; i < flat.Data.Length; i++) flat.Data[i] = 3f;
            var gflat = new SiTerrainGraph
            {
                nodes = new[]
                {
                    new SiNode { op = SiNodeOp.Input, p0 = 0f, a = -1, b = -1, c = -1, mask = -1 },
                    new SiNode { op = SiNodeOp.Thermal, a = 0, p0 = 0.5f * cell, p1 = 64f, p2 = 0.5f, b = -1, c = -1, mask = -1 },
                },
                heightOut = 1, grassOut = -1, soilOut = -1, rockOut = -1, litterOut = -1,
                Externs = new[] { flat },
            };
            var fl = gflat.Evaluate(res, meters)[1].Data;
            float flatDelta = 0f;
            for (int i = 0; i < fl.Length; i++) flatDelta = Mathf.Max(flatDelta, Mathf.Abs(fl[i] - 3f));
            Add("THERMAL-FLAT", "负控：平地不得被搬运", "平地（无超休止角落差）最大 |Δ| = 0",
                "maxDelta=" + E(flatDelta), flatDelta == 0f);

            ulong th1 = HashNodes(new[] { thA }, new[] { 0 });
            ulong th2 = HashNodes(new[] { thB }, new[] { 0 });
            Add("THERMAL-DET", "热力侵蚀确定性", "两次求值逐位相同",
                "a=" + th1.ToString("X16") + " b=" + th2.ToString("X16"), th1 == th2);

            // ---------- C. 河网节点 + 河谷下切 ----------
            var gf = new SiTerrainGraph
            {
                seed = g.seed,
                nodes = new[]
                {
                    new SiNode { op = SiNodeOp.Input, p0 = 0f, a = -1, b = -1, c = -1, mask = -1 },
                    new SiNode { op = SiNodeOp.Flow, a = 0, p0 = 0f, b = -1, c = -1, mask = -1 },
                },
                heightOut = 1, grassOut = -1, soilOut = -1, rockOut = -1, litterOut = -1,
                Externs = new[] { fields[g.heightOut] },
            };
            var ff = gf.Evaluate(FullRes, SiMapLayout.MapMeters)[1].Data;
            int river = 0; float fmax = 0f;
            for (int i = 0; i < ff.Length; i++) { if (ff[i] > 0.6f) river++; if (ff[i] > fmax) fmax = ff[i]; }
            float cov = (float)river / ff.Length;
            Add("FLOW-NODE", "河网节点（可被下游引用）", "coverage(flow>0.6) ∈ [1%,15%] 且 max ≥ 0.9",
                "coverage=" + P(cov) + " max=" + F(fmax), cov >= 0.01f && cov <= 0.15f && fmax >= 0.9f);

            var hc = new SiField(65, 256f);
            var fc = new SiField(65, 256f);
            for (int z = 0; z < 65; z++)
                for (int x = 0; x < 65; x++)
                {
                    hc.Data[z * 65 + x] = 10f;
                    fc.Data[z * 65 + x] = (x >= 30 && x <= 34) ? 1f : 0f;
                }
            var gc = new SiTerrainGraph
            {
                nodes = new[]
                {
                    new SiNode { op = SiNodeOp.Input, p0 = 0f, a = -1, b = -1, c = -1, mask = -1 },
                    new SiNode { op = SiNodeOp.Input, p0 = 1f, a = -1, b = -1, c = -1, mask = -1 },
                    new SiNode { op = SiNodeOp.Carve, a = 0, b = 1, p0 = 1.2f, p1 = 0.35f, p2 = 0.85f, c = -1, mask = -1 },
                },
                heightOut = 2, grassOut = -1, soilOut = -1, rockOut = -1, litterOut = -1,
                Externs = new[] { hc, fc },
            };
            var cf = gc.Evaluate(65, 256f)[2].Data;
            float inRiver = cf[32 * 65 + 32], outRiver = cf[32 * 65 + 5];
            Add("CARVE-DEPTH", "河谷下切按流量", "河道内下切 = depth(1.2) ± 0.01；河道外 = 0",
                "inRiver=" + F(inRiver) + " outRiver=" + F(outRiver) + " depth=" + F(10f - inRiver),
                Mathf.Abs(10f - inRiver - 1.2f) <= 0.01f && Mathf.Abs(outRiver - 10f) <= 1e-4f);
        }

        /// <summary>⑫ 地形材质 PBR 全通道（2026-12-09）：24 套现成 PBR 的 Roughness/AO/Height
        /// 必须真的声明在 shader 里 —— 否则素材拿在手里也用不上（此前只接了 BaseColor+Normal）。</summary>
        private static void CheckMaterialPBR()
        {
            var sh = Shader.Find("SiliconToon/Terrain");
            if (sh == null)
            {
                Add("MAT-PBR", "地形材质 PBR 全通道", "SiliconToon/Terrain 可加载", "shader=missing", false);
                return;
            }
            var m = new Material(sh);
            int have = 0;
            var miss = new System.Text.StringBuilder();
            string[] chs = { "Roughness", "AO", "Height", "Mask" };
            for (int i = 0; i < 4; i++)
                foreach (var ch in chs)
                {
                    string prop = "_Layer" + i + ch;
                    if (m.HasProperty(prop)) have++; else miss.Append(prop).Append(' ');
                }
            bool hasBlend = m.HasProperty("_SiHeightBlend") && m.HasProperty("_SiAOStrength");
            UnityEngine.Object.DestroyImmediate(m);
            Add("MAT-PBR", "地形材质 PBR 全通道（+ 打包遮罩）",
                "4 层 × 4 槽（Rough/AO/Height/Mask）= 16 全部声明，且 _SiHeightBlend/_SiAOStrength 存在",
                "declared=" + have + "/16" + (hasBlend ? "" : " blendProps=missing")
                + (have < 16 ? " missing=" + miss : ""),
                have == 16 && hasBlend);

            // ---- 低配关键：通道打包必须真的生效（12 次采样 → 4 次），不能"声明了还按老路采" ----
            const string shPath = "Assets/SiliconToon/Shaders/SiliconToon_Terrain.shader";
            if (!File.Exists(shPath))
            {
                Add("MAT-PACK", "通道打包（12 采样 → 4 采样）", "shader 文件可读", "path=missing", false);
                return;
            }
            string src = File.ReadAllText(shPath);
            int direct = System.Text.RegularExpressions.Regex.Matches(
                src, @"SAMPLE_TEXTURE2D\(_Layer\w+(Height|Roughness|AO)").Count;
            int packed = System.Text.RegularExpressions.Regex.Matches(
                src, @"SAMPLE_TEXTURE2D\(_Layer\w+Mask").Count;
            bool tiers = src.Contains("_SI_Q_MED") && src.Contains("_SI_Q_LOW");
            Add("MAT-PACK", "通道打包（12 采样 → 4 采样）",
                "逐通道 AO/Rough/Height 采样数 = 0；打包遮罩采样数 = 4；且 _SI_Q_MED/_SI_Q_LOW 三档在",
                "direct=" + direct + " packed=" + packed + " tiers=" + tiers,
                direct == 0 && packed == 4 && tiers);

            // 陡坡侧投影：竖壁不能再用 XZ 平面投影（会拉成长条）——结构不变量可机检
            bool steepProp = src.Contains("_SiSteepUV");
            bool steepSel = src.Contains("an3.x > an3.z") && src.Contains("lerp(wuv,");
            Add("STEEP-UV", "陡坡侧投影（主轴选择，零额外采样）",
                "shader 声明 _SiSteepUV，且按 |n| 主轴在 ZY/XY 之间切换采样 UV",
                "prop=" + steepProp + " sel=" + steepSel, steepProp && steepSel);

            // ---- 显存预算：4 层 × 主贴图，按 BC 压缩(1 byte/px + mip) 估算 ----
            string[] L4 = { "01_grass_flower", "03_cracked_earth", "04_cobblestone", "12_beige_sandstone" };
            string[] c3 = { "_BaseColor", "_Normal", "_SiMask" };
            // 只看估算 = 假绿：必须核对 importer 上真的设了压缩（SiTerrainTexImport 负责落地）
            double bytes = 0; int texN = 0, badImp = 0;
            foreach (var L in L4)
                foreach (var c in c3)
                {
                    string path = "Assets/Art/StylizedTerrain/PBR/" + L + "/" + L + c + ".png";
                    var ti = AssetImporter.GetAtPath(path) as TextureImporter;
                    var t = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
                    if (t == null || ti == null) { badImp++; continue; }
                    texN++;
                    bool okImp = ti.maxTextureSize <= 1024 && ti.mipmapEnabled
                              && ti.textureCompression == TextureImporterCompression.CompressedHQ;
                    if (!okImp) badImp++;
                    bytes += t.width * (double)t.height * 1.0 * 1.34;
                }
            double mb = bytes / (1024.0 * 1024.0);
            Add("TEX-BUDGET", "地形贴图显存（importer 实测压缩 + 预算）",
                "12 张 maxSize≤1024 / mipmap / CompressedHQ 全部生效，且估算 ≤64MB",
                "textures=" + texN + " bad=" + badImp
                + " estMB=" + mb.ToString("0.0", CultureInfo.InvariantCulture),
                texN == 12 && badImp == 0 && mb <= 64.0);

            // ---- 低配自动降档：分档函数是纯函数，用固定样例断言（不靠"跑起来看看"）----
            int t0 = SiTerrainQuality.PickTier(1024, 2, false);
            int t1 = SiTerrainQuality.PickTier(4096, 6, false);
            int t2 = SiTerrainQuality.PickTier(8192, 16, false);
            int t3 = SiTerrainQuality.PickTier(4096, 8, true);
            int t4 = SiTerrainQuality.PickTier(8192, 16, true);
            Add("TIER-PICK", "低配自动降档（纯函数分档）",
                "1GB/2核→LOW(2)；4GB/6核→MED(1)；8GB/16核→HIGH(0)；移动端封顶 MED(1)",
                "low=" + t0 + " mid=" + t1 + " high=" + t2 + " mob=" + t3 + "/" + t4,
                t0 == 2 && t1 == 1 && t2 == 0 && t3 == 1 && t4 == 1);
        }

        /// <summary>⑬ 地形工作室 UX + 笔刷内核（2026-12-09）。六条：
        /// 笔刷数学（抬升/互逆/平滑/确定性）、存档往返、窗口结构不变量。
        /// 为什么机检数学：笔刷手感可以调，但"对称/互逆/确定"是硬契约，坏了用户会看到地形歪。</summary>
        private static void CheckSculptUx()
        {
            const int res = 129; const float meters = 512f;
            const float cx = meters * 0.5f, cz = meters * 0.5f;
            int c = (res / 2) * res + (res / 2);

            var d = new float[res * res];
            int touched = SiSculptBrush.Apply(d, res, meters, SiBrushType.Raise, cx, cz, 64f, 1f, null);
            float outside = d[res * (res / 2) + 5];
            float left = d[res * (res / 2) + (res / 2 - 10)];
            float right = d[res * (res / 2) + (res / 2 + 10)];
            Add("BRUSH-RAISE", "抬升笔刷：中心抬升 / 圈外为 0 / 径向对称",
                "center>0；圈外=0；左右对称 |Δ| ≤ 1e-6",
                "touched=" + touched + " center=" + F(d[c]) + " outside=" + E(outside)
                + " L=" + F(left) + " R=" + F(right),
                d[c] > 0f && outside == 0f && Mathf.Abs(left - right) <= 1e-6f);

            var d2 = new float[res * res];
            SiSculptBrush.Apply(d2, res, meters, SiBrushType.Raise, cx, cz, 64f, 1f, null);
            SiSculptBrush.Apply(d2, res, meters, SiBrushType.Lower, cx, cz, 64f, 1f, null);
            float resid = 0f;
            for (int i = 0; i < d2.Length; i++) resid = Mathf.Max(resid, Mathf.Abs(d2[i]));
            Add("BRUSH-CANCEL", "抬升 / 压低互逆", "同参数抬升再压低，残差 = 0",
                "maxResid=" + E(resid), resid <= 1e-6f);

            var d3 = new float[res * res];
            d3[c] = 10f;
            var scratch = new float[res * res];
            float nbBefore = d3[c + 1];
            SiSculptBrush.Apply(d3, res, meters, SiBrushType.Smooth, cx, cz, 40f, 1f, scratch);
            Add("BRUSH-SMOOTH", "平滑笔刷：尖峰降、邻居升", "center 下降且 c+1 上升",
                "center=" + F(d3[c]) + " nbBefore=" + F(nbBefore) + " nbAfter=" + F(d3[c + 1]),
                d3[c] < 10f && d3[c + 1] > nbBefore);

            var a1 = new float[res * res]; var a2 = new float[res * res];
            SiSculptBrush.Apply(a1, res, meters, SiBrushType.Noise, meters * 0.4f, meters * 0.6f, 50f, 0.7f, null);
            SiSculptBrush.Apply(a2, res, meters, SiBrushType.Noise, meters * 0.4f, meters * 0.6f, 50f, 0.7f, null);
            bool same = true;
            for (int i = 0; i < a1.Length; i++) if (a1[i] != a2[i]) { same = false; break; }
            Add("BRUSH-DET", "笔刷确定性", "同参数两次结果逐位相同", "same=" + same, same);

            // 存档往返（生成器走的就是 ParseJson 这条路）
            var src = new float[] { 0f, 1.5f, -2.25f, 3.75f, 0.5f, -0.125f, 8f, -8f };
            var bytes = new byte[src.Length * 4];
            Buffer.BlockCopy(src, 0, bytes, 0, bytes.Length);
            string json = "{\"res\":8,\"meters\":64,\"delta\":\"" + Convert.ToBase64String(bytes) + "\"}";
            SiTerrainSculpt.ParseJson(json, out int pres, out float pmeters, out float[] pdelta);
            bool ioOk = pres == 8 && Mathf.Abs(pmeters - 64f) < 1e-4f && pdelta != null && pdelta.Length == src.Length;
            if (ioOk) for (int i = 0; i < src.Length; i++) if (pdelta[i] != src[i]) { ioOk = false; break; }
            Add("SCULPT-IO", "雕刻存档往返（JSON + base64）", "res/meters/逐元素全部一致",
                "res=" + pres + " meters=" + F(pmeters) + " n=" + (pdelta == null ? 0 : pdelta.Length), ioOk);

            const string studioPath = "Assets/Editor/SiTerrainStudio.cs";
            if (!File.Exists(studioPath))
            {
                Add("UX-STRUCT", "地形工作室 UX 结构", "窗口脚本存在", "missing", false);
                return;
            }
            string s2 = File.ReadAllText(studioPath);
            int menus = System.Text.RegularExpressions.Regex.Matches(s2, @"\[MenuItem\(").Count;
            bool undo = s2.Contains("Undo.RegisterCompleteObjectUndo");
            bool keys = s2.Contains("KeyCode.LeftBracket") && s2.Contains("KeyCode.Alpha1");
            bool brushes = s2.Contains("SiSculptBrush.Names");
            bool hint = s2.Contains("HelpBox");
            Add("UX-STRUCT", "地形工作室 UX 结构",
                "≥2 菜单入口 + Undo 注册 + [ ] 与 1–6 快捷键 + 笔刷按钮表 + 常驻提示",
                "menus=" + menus + " undo=" + undo + " keys=" + keys + " brushes=" + brushes + " hint=" + hint,
                menus >= 2 && undo && keys && brushes && hint);
        }

        private static void Add(string id, string name, string criterion, string measured, bool pass)
        {
            Items.Add(new Item { Id = id, Name = name, Criterion = criterion, Measured = measured, Pass = pass });
            string line = Tag + " " + id + " " + name + " | measured=" + measured + " | criterion=" + criterion
                        + " => " + (pass ? "PASS" : "FAIL");
            Log.AppendLine(line);
            Debug.Log(line);
        }

        private static SiTerrainGraph LoadGraphOnDiskOrDefault(out string source)
        {
            string abs = Path.Combine(ProjectRoot, GraphAssetPath.Replace('/', Path.DirectorySeparatorChar));
            if (File.Exists(abs))
            {
                if (SiTerrainGraphJson.TryLoad(File.ReadAllText(abs), out SiTerrainGraph g, out string err))
                { source = "json:" + GraphAssetPath; return g; }
                // 盘上图不可用必须显式红，不能悄悄换成默认图冒充通过
                Add("GRAPH-LOAD", "盘上图可加载", "TryLoad 成功（schemaVersion + IsValid）",
                    "path=" + GraphAssetPath + " err=" + err, false);
                source = "default(盘上图拒收)";
                return SiTerrainGraph.CreateDefault();
            }
            source = "default(盘上无图)";
            return SiTerrainGraph.CreateDefault();
        }

        private static string ProjectRoot =>
            Path.GetDirectoryName(Application.dataPath.Replace('\\', '/'));

        private static SiTerrainGraph Clone(SiTerrainGraph g)
        {
            return new SiTerrainGraph
            {
                seed = g.seed, amplitude = g.amplitude,
                heightOut = g.heightOut, grassOut = g.grassOut, soilOut = g.soilOut,
                rockOut = g.rockOut, litterOut = g.litterOut,
                nodes = (SiNode[])g.nodes.Clone(),
                Externs = g.Externs,
            };
        }

        /// <summary>解析合成场：只依赖 sin/cos，不碰 SiWorldSeed 与被测算子（避免自己验自己）。</summary>
        private static SiField Synthetic(int res, float meters)
        {
            var f = new SiField(res, meters);
            for (int z = 0; z < res; z++)
                for (int x = 0; x < res; x++)
                {
                    float wx = x * f.Cell, wz = z * f.Cell;
                    f.Data[z * res + x] = 0.8f * Mathf.Sin(wx * 0.021f) * Mathf.Cos(wz * 0.017f)
                                        + 0.35f * Mathf.Sin((wx + wz) * 0.05f);
                }
            return f;
        }

        /// <summary>与 SiTerrainBlockData 图驱动分支同一套归一化公式（图集怎么出，闸门怎么量）。</summary>
        private static ChannelShares Measure(SiTerrainGraph g, SiField[] f)
        {
            var r = new ChannelShares();
            if (f == null || f.Length == 0) return r;
            var fs = g.soilOut >= 0 && g.soilOut < f.Length ? f[g.soilOut] : null;
            var fr = g.rockOut >= 0 && g.rockOut < f.Length ? f[g.rockOut] : null;
            var fl = g.litterOut >= 0 && g.litterOut < f.Length ? f[g.litterOut] : null;
            int n = f[0].Data.Length;
            double sv = 0, ss = 0, sr = 0, sc = 0, ssr = 0, scr = 0;
            for (int i = 0; i < n; i++)
            {
                float ws = fs != null ? Mathf.Clamp01(fs.Data[i]) : 0f;
                float wr = fr != null ? Mathf.Clamp01(fr.Data[i]) : 0f;
                float wl = fl != null ? Mathf.Clamp01(fl.Data[i]) : 0f;
                float wg = Mathf.Max(0f, 1f - ws - wr - wl);
                float tot = wg + ws + wr + wl;
                if (tot < 1e-4f) { wg = 1f; tot = 1f; }
                sv += wg / tot; ss += ws / tot; sr += wr / tot; sc += wl / tot;
                ssr += ws * wr; scr += wl * wr;
            }
            r.Veg = (float)(sv / n); r.Soil = (float)(ss / n);
            r.Road = (float)(sr / n); r.Curb = (float)(sc / n);
            r.SoilOnRoad = (float)(ssr / n); r.CurbOnRoad = (float)(scr / n);
            return r;
        }

        /// <summary>沿输入端口回溯：idx 是否由某种算子派生（含自身）。</summary>
        private static bool DerivesFrom(SiTerrainGraph g, int idx, SiNodeOp op)
        {
            if (idx < 0 || idx >= g.nodes.Length) return false;
            var seen = new bool[g.nodes.Length];
            var stack = new Stack<int>();
            stack.Push(idx); seen[idx] = true;
            while (stack.Count > 0)
            {
                var n = g.nodes[stack.Pop()];
                if (n.op == op) return true;
                Push(g, stack, seen, n.a); Push(g, stack, seen, n.b);
                Push(g, stack, seen, n.c); Push(g, stack, seen, n.mask);
            }
            return false;
        }

        /// <summary>广度优先找最近的阈值节点（SelectHeight / HeightMask），用于灵敏度自测。</summary>
        private static int FindThresholdAncestor(SiTerrainGraph g, int idx)
        {
            if (idx < 0 || idx >= g.nodes.Length) return -1;
            var seen = new bool[g.nodes.Length];
            var q = new Queue<int>();
            q.Enqueue(idx); seen[idx] = true;
            while (q.Count > 0)
            {
                int i = q.Dequeue();
                var n = g.nodes[i];
                if (n.op == SiNodeOp.SelectHeight || n.op == SiNodeOp.HeightMask) return i;
                Push(g, q, seen, n.a); Push(g, q, seen, n.b);
                Push(g, q, seen, n.c); Push(g, q, seen, n.mask);
            }
            return -1;
        }

        private static void Push(SiTerrainGraph g, Stack<int> s, bool[] seen, int i)
        { if (i >= 0 && i < g.nodes.Length && !seen[i]) { seen[i] = true; s.Push(i); } }

        private static void Push(SiTerrainGraph g, Queue<int> q, bool[] seen, int i)
        { if (i >= 0 && i < g.nodes.Length && !seen[i]) { seen[i] = true; q.Enqueue(i); } }

        private static string NodeDesc(SiTerrainGraph g, int idx)
            => idx < 0 || idx >= g.nodes.Length ? "未接(-1)" : "#" + idx + ":" + g.nodes[idx].op;

        private static double Sum(SiField f)
        { double s = 0; for (int i = 0; i < f.Data.Length; i++) s += f.Data[i]; return s; }

        private static double Std(SiField f)
        {
            double n = f.Data.Length, s = 0, s2 = 0;
            for (int i = 0; i < f.Data.Length; i++) { double v = f.Data[i]; s += v; s2 += v * v; }
            double m = s / n, v2 = s2 / n - m * m;
            return v2 > 0 ? Math.Sqrt(v2) : 0;
        }

        private static float Min(SiField f)
        { float m = float.MaxValue; for (int i = 0; i < f.Data.Length; i++) if (f.Data[i] < m) m = f.Data[i]; return m; }

        private static float Max(SiField f)
        { float m = float.MinValue; for (int i = 0; i < f.Data.Length; i++) if (f.Data[i] > m) m = f.Data[i]; return m; }

        private static ulong HashFields(SiField[] f)
        {
            ulong h = 14695981039346656037UL;
            for (int k = 0; k < f.Length; k++)
            {
                var d = f[k].Data;
                for (int i = 0; i < d.Length; i++)
                {
                    h ^= new FloatBits { f = d[i] }.u;
                    h *= 1099511628211UL;
                }
            }
            return h;
        }

        /// <summary>按图集公式独立重算四通道字节（与 SiTerrainBlockData 图驱动分支同式，
        /// 但在闸门侧重写一遍 —— 用来验证"块真的取了哪份场"，不是复用被测代码自证）。</summary>
        private static byte[] SplatBytes(SiTerrainGraph g, SiField[] f, float wx, float wz)
        {
            float ws = g.soilOut >= 0 && f[g.soilOut] != null ? Mathf.Clamp01(f[g.soilOut].Sample(wx, wz)) : 0f;
            float wr = g.rockOut >= 0 && f[g.rockOut] != null ? Mathf.Clamp01(f[g.rockOut].Sample(wx, wz)) : 0f;
            float wl = g.litterOut >= 0 && f[g.litterOut] != null ? Mathf.Clamp01(f[g.litterOut].Sample(wx, wz)) : 0f;
            float wg = Mathf.Max(0f, 1f - ws - wr - wl);
            float tot = wg + ws + wr + wl;
            if (tot < 1e-4f) { wg = 1f; tot = 1f; }
            return new[] { (byte)(wg / tot * 255f), (byte)(ws / tot * 255f),
                           (byte)(wr / tot * 255f), (byte)(wl / tot * 255f) };
        }

        /// <summary>只哈希指定节点（分块求值只分配 wanted 节点，其余为 null，不能整数组哈希）。</summary>
        private static ulong HashNodes(SiField[] f, int[] idx)
        {
            ulong h = 14695981039346656037UL;
            foreach (int k in idx)
            {
                if (k < 0 || k >= f.Length || f[k] == null) continue;
                var d = f[k].Data;
                for (int i = 0; i < d.Length; i++)
                {
                    h ^= new FloatBits { f = d[i] }.u;
                    h *= 1099511628211UL;
                }
            }
            return h;
        }

        private static ulong BlockHash(SiHeightField field, int radius)
        {
            ulong acc = 14695981039346656037UL;
            for (int bz = -radius; bz <= radius; bz++)
                for (int bx = -radius; bx <= radius; bx++)
                { acc ^= SiTerrainBlockData.Compute(bx, bz, field).ContentHash(); acc *= 1099511628211UL; }
            return acc;
        }

        private static int FirstDiff(string a, string b)
        {
            int lim = Mathf.Min(a.Length, b.Length);
            for (int i = 0; i < lim; i++) if (a[i] != b[i]) return i;
            return a.Length == b.Length ? -1 : lim;
        }

        /// <summary>p1–p99 跨度（排序后取分位）。用分位而不是 min/max：极值会被单个尖峰决定。</summary>
        private static float Span(List<float> v, out float lo, out float hi)
        {
            if (v == null || v.Count == 0) { lo = 0f; hi = 0f; return 0f; }
            var a = v.ToArray();
            Array.Sort(a);
            lo = a[Mathf.Clamp((int)(a.Length * 0.01f), 0, a.Length - 1)];
            hi = a[Mathf.Clamp((int)(a.Length * 0.99f), 0, a.Length - 1)];
            return hi - lo;
        }

        private static string F(double v) => v.ToString("0.######", CultureInfo.InvariantCulture);
        private static string E(double v) => v.ToString("0.###E+00", CultureInfo.InvariantCulture);
        private static string P(float v) => (v * 100f).ToString("0.00", CultureInfo.InvariantCulture) + "%";

        private static string Esc(string s)
        {
            if (string.IsNullOrEmpty(s)) return "";
            return s.Replace("\\", "\\\\").Replace("\"", "\\\"").Replace("\r", "").Replace("\n", "\\n");
        }

        private static void WriteReceipt(SiTerrainGraph g, string source, bool ok, int pass, int fail)
        {
            var sb = new StringBuilder(4096);
            sb.Append("{\n  \"gate\": \"SiTerrainAcceptance\"");
            sb.Append(",\n  \"generatedAt\": \"").Append(DateTime.Now.ToString("yyyy-MM-ddTHH:mm:sszzz", CultureInfo.InvariantCulture)).Append('"');
            sb.Append(",\n  \"unity\": \"").Append(Esc(Application.unityVersion)).Append('"');
            sb.Append(",\n  \"graph\": {\"source\": \"").Append(Esc(source)).Append("\", \"nodes\": ").Append(g.nodes.Length)
              .Append(", \"seed\": ").Append(g.seed).Append(", \"amplitude\": ").Append(F(g.amplitude))
              .Append(", \"heightOut\": ").Append(g.heightOut).Append(", \"grassOut\": ").Append(g.grassOut)
              .Append(", \"soilOut\": ").Append(g.soilOut).Append(", \"rockOut\": ").Append(g.rockOut)
              .Append(", \"litterOut\": ").Append(g.litterOut).Append('}');
            sb.Append(",\n  \"items\": [");
            for (int i = 0; i < Items.Count; i++)
            {
                var it = Items[i];
                if (i > 0) sb.Append(',');
                sb.Append("\n    {\"id\": \"").Append(Esc(it.Id))
                  .Append("\", \"name\": \"").Append(Esc(it.Name))
                  .Append("\", \"criterion\": \"").Append(Esc(it.Criterion))
                  .Append("\", \"measured\": \"").Append(Esc(it.Measured))
                  .Append("\", \"pass\": ").Append(it.Pass ? "true" : "false").Append('}');
            }
            sb.Append("\n  ]");
            sb.Append(",\n  \"passCount\": ").Append(pass).Append(", \"failCount\": ").Append(fail);
            sb.Append(",\n  \"verdict\": \"").Append(ok ? "PASS" : "FAIL").Append("\"\n}\n");

            string abs = Path.Combine(ProjectRoot, ReceiptRel.Replace('/', Path.DirectorySeparatorChar));
            Directory.CreateDirectory(Path.GetDirectoryName(abs));
            File.WriteAllText(abs, sb.ToString(), new UTF8Encoding(false));
            Debug.Log(Tag + " RECEIPT " + abs);
        }
    }
}
#endif
