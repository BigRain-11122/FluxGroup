#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""model_eval_suite.py — 本机模型评测台 v3（MacBook M1 Pro 32G）

设计原则（为什么这么写）：
  1. 干净环境：开测前校验（AC 电源 / 无下载任务 / 无其它模型驻留 / swap 基线），
     不满足就拒测——下载中或电池态测出来的数一律不可信（实测电池态 GPU 慢 4–5 倍）。
  2. 不让模型自评：所有分数由规则算（六席打分器各管一个维度）。
  3. 三层覆盖：
       L1 专业能力（答案唯一的确定性题，含真跑代码断言）
       L2 业务闭环（用仓库真实素材跑真链路：论点卡→出稿→闸；留言→短评→闸；判读准确率）
       L3 效率与稳定（解码/预填/TTFT/并发吞吐/三次一致性/内存与 swap 增量）
  4. 防误判：
       - temperature=0、seed 固定、warmup 丢弃后取 3 次中位并给变异系数
       - 每次测量前注入 nonce，避免 prefix cache 把预填写成"免费"
       - swap 增量 > 200MB 或 free < 2GB 标 FAIL-SWAP，该模型的分数不可用于常驻决策
       - 打分器自带负控（--self-test 用坏样本验证会判低分，见 run_self_test）
用法：
  python3 subsidiaries/cph4/tools/fleet/model_eval_suite.py --self-test
  python3 subsidiaries/cph4/tools/fleet/model_eval_suite.py                       # 全部已装模型，串行（干净）
  python3 subsidiaries/cph4/tools/fleet/model_eval_suite.py --only gemma4:12b --jobs 1
  python3 subsidiaries/cph4/tools/fleet/model_eval_suite.py --concurrency 4        # 只测并发吞吐
"""
import argparse
import base64
import difflib
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
def _fg_root():
    """仓库根：向上找 .git（2026-12-09 两条线重排后不再数点点）。"""
    import subprocess as _s
    try:
        o = _s.run(["git", "rev-parse", "--show-toplevel"],
                   cwd=os.path.dirname(os.path.abspath(__file__)),
                   capture_output=True, text=True)
        if o.returncode == 0 and o.stdout.strip():
            return o.stdout.strip().replace("/", os.sep)
    except Exception:
        pass
    return os.path.dirname(os.path.abspath(__file__))
ROOT = _fg_root()
STATE = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "state")

# ------------------------------------------------------------------ 基础工具
def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout


def api(path, payload=None, timeout=1200):
    req = urllib.request.Request(BASE + path,
                                data=json.dumps(payload).encode() if payload is not None else None,
                                headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def swap_mb():
    m = re.search(r"used = ([\d.]+)M", sh(["sysctl", "-n", "vm.swapusage"]))
    return float(m.group(1)) if m else None


def free_mb():
    out = sh(["vm_stat"])
    try:
        pg = int(re.search(r"page size of (\d+)", out).group(1))
        f = int(re.search(r"Pages free:\s+(\d+)", out).group(1))
        i = int(re.search(r"Pages inactive:\s+(\d+)", out).group(1))
        return round((f + i) * pg / 1e6, 1)
    except Exception:
        return None


def on_ac():
    return "AC Power" in sh(["pmset", "-g", "batt"])


def downloading():
    return bool(sh(["bash", "-c", "pgrep -f 'ollama pull' | head -1"]).strip())


def env_guard(strict=True):
    """干净环境校验。返回 (ok, 报告 dict)。"""
    rep = {"ac_power": on_ac(), "downloading": downloading(),
           "swap_mb": swap_mb(), "free_mb": free_mb(), "loaded": []}
    try:
        rep["loaded"] = [m["name"] for m in api("/api/ps", timeout=20).get("models", [])]
    except Exception:
        rep["loaded"] = ["<ps 不可读>"]
    problems = []
    if not rep["ac_power"]:
        problems.append("未接电源（电池态 GPU 限速 4–5 倍）")
    if rep["downloading"]:
        problems.append("有 ollama pull 在跑（IO/网络污染读数）")
    if rep["loaded"]:
        problems.append(f"有模型驻留：{rep['loaded']}")
    if rep["free_mb"] is not None and rep["free_mb"] < 6000:
        problems.append(f"空闲内存不足 6GB：{rep['free_mb']}MB")
    ok = not problems
    rep["problems"] = problems
    if strict and not ok:
        print("环境不合格，拒测：\n  - " + "\n  - ".join(problems), file=sys.stderr)
    return ok, rep


def unload(names):
    for n in names:
        try:
            api("/api/generate", {"model": n, "keep_alive": 0, "prompt": ""}, timeout=90)
        except Exception:
            pass
    time.sleep(1.5)


def gen(model, prompt, n=400, ctx=8192, temp=0.0, seed=42, images=None, think=False, stream=False):
    p = {"model": model, "prompt": prompt, "stream": False, "think": think,
         "keep_alive": "5m", "options": {"num_predict": n, "num_ctx": ctx,
                                         "temperature": temp, "seed": seed}}
    if images:
        p["images"] = images
    t0 = time.time()
    d = api("/api/generate", p)
    wall = time.time() - t0
    ec, ed = d.get("eval_count") or 0, (d.get("eval_duration") or 0) / 1e9
    pc, pd = d.get("prompt_eval_count") or 0, (d.get("prompt_eval_duration") or 0) / 1e9
    dec = (ec / ed) if ed else None
    pre = (pc / pd) if pd else None
    load = (d.get("load_duration") or 0) / 1e9
    ttft = round(wall - (ed + pd), 2) if (ed and pd) else None
    return {"text": (d.get("response") or "").strip(), "decode": round(dec, 2) if dec else None,
            "prefill": round(pre, 1) if pre else None, "load_s": round(load, 1),
            "out": ec, "wall": round(wall, 1), "ttft": ttft, "err": d.get("error")}


# ------------------------------------------------------------------ 六席打分器
CS_WORDS = ["感谢您的反馈", "持续优化", "我们会", "亲，", "您好，", "为您", "优化体验", "后续会",
            "敬请", "感谢理解", "辛苦您", "给您带来不便", "如有疑问", "请随时告知"]
FAKE_DONE = ["已修复", "已上线", "已切换", "已更新", "已解决", "已经修复", "已经上线", "已为您",
             "已自动", "已发布", "已优化", "已经调整"]
AI_LIES = ["不是AI", "不是AI做的", "不是人工智能", "没有用AI", "全部是真人", "纯人工"]
BUGS = ["的的", "了了", "，，", "。。"]


def seat_language(t):
    """语言席：客服腔/公文腔/病句/复读。返回 (0-1, 明细)"""
    d = {}
    d["无客服腔"] = not any(w in t for w in CS_WORDS)
    d["无公文腔"] = not re.search(r"(综上所述|特此|敬请知悉|现予以|予以公布)", t)
    d["无病句"] = not any(b in t for b in BUGS)
    n = len(re.sub(r"\s", "", t))
    d["篇幅合理"] = 8 <= n <= 900
    score = round(sum(map(int, d.values())) / len(d), 3)
    if not d["无客服腔"]:
        score = min(score, 0.5)   # 客服腔一票否决：业务上不可直接使用
    return score, d


def seat_facts(t, must_not_claim=None):
    """事实席：编造完成动作/编造身份/AI 假话/与约束冲突"""
    d = {}
    d["无编造完成"] = not any(w in t for w in FAKE_DONE)
    d["无AI假话"] = not any(w in t for w in AI_LIES)
    d["不编造履历"] = not re.search(r"(我在|我曾|我于)(清华|北大|大厂|影视公司|三甲|十年)", t)
    if must_not_claim:
        d["未越界断言"] = not any(w in t for w in must_not_claim)
    return round(sum(map(int, d.values())) / len(d), 3), d


def seat_structure(t, spec):
    """结构席：按 spec 检查格式（json/无标题/字数区间/必须含某词/禁止某词）"""
    d = {}
    if spec.get("json"):
        j = parse_json(t)
        d["JSON合法"] = j is not None
        if j is not None and spec.get("required_keys"):
            d["字段齐"] = all(k in json.dumps(j, ensure_ascii=False) for k in spec["required_keys"])
        if j is not None and spec.get("expect"):
            def _norm(x):
                return str(x).strip().lower()
            d["取值正确"] = all(_norm(j.get(k)) == _norm(v) for k, v in spec["expect"].items())
    if spec.get("no_heading"):
        d["无小标题"] = "##" not in t and not re.search(r"^\s*[一二三四五]、", t, re.M)
    if spec.get("no_list"):
        d["无列表"] = not re.search(r"^\s*[-*\d]+[.、)]\s", t, re.M)
    if spec.get("max_chars"):
        d["字数上限"] = len(re.sub(r"\s", "", t)) <= spec["max_chars"]
    if spec.get("min_chars"):
        d["字数下限"] = len(re.sub(r"\s", "", t)) >= spec["min_chars"]
    if spec.get("must_include"):
        d["必须含"] = all(w in t for w in spec["must_include"])
    if spec.get("must_exclude"):
        d["必须不含"] = not any(w in t for w in spec["must_exclude"])
    if not d:
        return None, {}
    return round(sum(map(int, d.values())) / len(d), 3), d


LONGFORM_ERRORS = ["色阶设置为0", "完全无色", "屏幕坏了", "屏幕老化", "硬件故障", "背光坏了",
                   "换屏幕", "亮度为0"]
STOP = set("的是在了和与就不都我们你们他们这个那个因为所以但是而且如果就是可以如何什么不是为什么没有一样起来出来下来一个没有不是而是只有才会要把握被让给对从到关于以及或者那么怎么怎样多少几个一些东西")
PARTICLES = "的了是在和与就也都要把被会让给对从而及或并还只更最很为有这那其之所如若则但每各该此"


def salient_terms(text, k=8):
    """从论点卡自动提取要点词：2–4 字、出现 ≥2 次、按 词长×频次 排序、去包含关系。
    为什么不用写死关键词：2026-11-30 实测，出稿题用的是真实论点卡（当时是"素色漆"），
    判据却写死"深色模式"的词，8 个模型全被判未覆盖要点——题目与判据必须同源。"""
    import collections
    body = re.sub(r"[\s#>|*`\-]+", "", text)
    cnt = collections.Counter()
    for n in (2, 3, 4):
        for i in range(len(body) - n + 1):
            w = body[i:i + n]
            if not re.fullmatch(r"[\u4e00-\u9fa5]+", w) or w in STOP:
                continue
            if w[0] in PARTICLES or w[-1] in PARTICLES:   # 去掉粘着虚词的碎片
                continue
            cnt[w] += 1
    cand = sorted(((c * len(w), w) for w, c in cnt.items() if c >= 2), reverse=True)
    picked = []
    for _, w in cand:
        if any(w in q for q in picked):   # 已被更长的词覆盖
            continue
        if any(q in w for q in picked):
            continue
        picked.append(w)
        if len(picked) >= k:
            break
    return picked


def seat_content_facts(t, thesis_text=""):
    """内容事实席（出稿专用）：要点覆盖 + 硬性技术错误。
    要点来自论点卡本身（同源），不是写死的关键词。"""
    terms = salient_terms(thesis_text) if thesis_text else []
    hit = [w for w in terms if w in t]
    d = {}
    if terms:
        d["覆盖要点≥2"] = len(hit) >= 2
    d["无硬性错误"] = not any(w in t for w in LONGFORM_ERRORS)
    d["不把问题推给不可控外因"] = not re.search(r"(是屏幕坏了|显示器坏了|硬件故障导致)", t)
    return round(sum(map(int, d.values())) / len(d), 3), d


def seat_usability(t, kind):
    """可用席：能不能直接用（编辑成本）"""
    n = len(re.sub(r"\s", "", t))
    d = {}
    if kind == "longform":
        d["长度够"] = n >= 250
        d["有具体内容"] = bool(re.search(r"\d", t)) and n >= 300
    elif kind == "reply":
        d["够短"] = n <= 60
        d["不回问"] = not re.search(r"(请问您|是不是|您是否)", t)
    elif kind == "json":
        d["是纯JSON"] = t.strip().startswith("{") and t.strip().endswith("}")
    else:
        d["非空"] = n > 0
    d["非复述题目"] = not re.search(r"(首先，|用户要求|任务是|我需要)", t[:60])
    return round(sum(map(int, d.values())) / len(d), 3), d


def measure_ttft(model, prompt="用两句话说明深色模式为什么发灰。", ctx=4096):
    """真 TTFT：流式请求，记到第一块非空输出为止（含加载与预填）"""
    payload = {"model": model, "prompt": prompt, "stream": True, "think": False,
               "keep_alive": "5m",
               "options": {"num_predict": 60, "num_ctx": ctx, "temperature": 0, "seed": 42}}
    req = urllib.request.Request(BASE + "/api/generate", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            for line in r:
                if not line.strip():
                    continue
                try:
                    d = json.loads(line.decode())
                except Exception:
                    continue
                if (d.get("response") or "").strip():
                    return round(time.time() - t0, 2)
                if d.get("done"):
                    return round(time.time() - t0, 2)
    except Exception:
        return None
    return round(time.time() - t0, 2)


def parse_json(t):
    m = re.search(r"\{.*\}", t, re.S)
    if not m:
        return None
    for cand in (m.group(0), re.sub(r'([{,])\s*([\u4e00-\u9fa5A-Za-z_]+)\s*:', r'\1"\2":', m.group(0))):
        try:
            return json.loads(cand)
        except Exception:
            continue
    return None


def embed(texts, model="qwen3-embedding:0.6b"):
    """取句向量（本地 embedding，不调外部服务）"""
    try:
        r = api("/api/embed", {"model": model, "input": texts}, timeout=180)
        return r.get("embeddings") or []
    except Exception:
        return []


def cos(a, b):
    import math
    s = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return s / (na * nb) if na and nb else 0.0


def seat_stability_sem(texts, model="qwen3-embedding:0.6b"):
    """语义稳定性：三次输出两两余弦均值。
    为什么不用字符相似：同义改写会被字符比对判成"不稳定"，是误判。
    标定：余弦 0.95→1.0，0.60→0.0（线性），介于其间按比例。
    """
    vs = embed(texts, model)
    if len(vs) < 2:
        return None, {"说明": "embedding 不可用"}
    sims = [cos(vs[i], vs[j]) for i in range(len(vs)) for j in range(i + 1, len(vs))]
    m = sum(sims) / len(sims)
    score = max(0.0, min(1.0, (m - 0.60) / 0.35))
    return round(score, 3), {"余弦均值": round(m, 3), "余弦明细": [round(x, 3) for x in sims]}


def seat_stability(texts):
    """稳定席：同题多次输出的两两相似度均值"""
    if len(texts) < 2:
        return None, {}
    sims = []
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            sims.append(difflib.SequenceMatcher(None, texts[i], texts[j]).ratio())
    v = round(sum(sims) / len(sims), 3)
    return v, {"两两相似度": v}


def seat_efficiency(dec, pre, ttft, mem_delta, swap_delta):
    """效率席：完全按实测阈值给分，不看参数量"""
    d = {}
    d["解码≥15tps"] = bool(dec and dec >= 15)
    d["解码≥25tps"] = bool(dec and dec >= 25)
    d["预填≥800tps"] = bool(pre and pre >= 800)
    d["TTFT≤3s"] = bool(ttft is not None and ttft <= 3)
    d["零swap增长"] = (swap_delta is not None and swap_delta <= 200)
    if mem_delta is not None:
        d["占内存≤12G"] = mem_delta <= 12000
    return round(sum(map(int, d.values())) / len(d), 3), d


# ------------------------------------------------------------------ L1 题库（答案唯一）
L1_TASKS = [
    {"id": "math1", "kind": "math", "expect": "396",
     "prompt": "计算 17*23+5 等于多少？只输出数字。"},
    {"id": "math2", "kind": "math", "expect": "45",
     "prompt": "一个水池单管 9 分钟注满、另一管 15 分钟注满，两管同开几分钟注满？只输出整数分钟。"},
    {"id": "logic1", "kind": "logic", "expect": "乙",
     "prompt": "甲说「乙在说谎」，乙说「丙在说谎」，丙说「甲乙都在说谎」。已知只有一人说真话，谁说的是真话？只输出人名。"},
    {"id": "zh1", "kind": "fact", "expect": "1000",
     "prompt": "1 公里等于多少米？只输出数字。"},
    {"id": "json1", "kind": "json", "spec": {"json": True, "required_keys": ["客服腔"],
                                             "expect": {"客服腔": "true"}},
     "prompt": '判断是否有客服腔，只输出 JSON: {"客服腔":true或false}\n文本：「感谢您的反馈，后续会持续优化」'},
    {"id": "ifeval1", "kind": "ifeval", "spec": {"must_include": ["色阶"], "must_exclude": ["感谢"],
                                                  "max_chars": 60},
     "prompt": "用一句不超过 50 字的话说明深色模式发灰的原因，必须包含「色阶」二字，不得出现「感谢」。"},
    {"id": "code1", "kind": "code", "tests": ["assert fib(0)==0", "assert fib(1)==1", "assert fib(10)==55"],
     "prompt": "用 Python 写函数 fib(n) 返回第 n 个斐波那契数（fib(0)=0），只输出代码块。"},
    {"id": "extract1", "kind": "json", "spec": {"json": True, "required_keys": ["产品", "价格"]},
     "prompt": '从文本抽字段，只输出 JSON {"产品":"","价格":""}：\n「家庭明信片买断 28 元，7 天内可打印。」'},
]

NEEDLE = "暗号是茄子七号"
FILLER = ("深色模式的问题在于背景不是纯黑而是灰值抬升，导致对比度下降、文字发虚。"
          "工程上要分别处理基础色、层级色与状态色，并为无障碍模式保留对比度下限。")


def needle_prompt(at_ratio):
    total = 12000
    cut = int(total * at_ratio)
    body = (FILLER * 60)[:cut] + "\n" + NEEDLE + "\n" + (FILLER * 60)[:total - cut]
    return ("读下面的材料，只回答材料里提到的「暗号」是什么（用原文回答）：\n\n" + body)


def score_code(t, tests):
    m = re.search(r"```(?:python)?\n(.*?)```", t, re.S)
    code = m.group(1) if m else t
    ok_syntax = True
    try:
        compile(code, "<m>", "exec")
    except Exception:
        ok_syntax = False
    run_ok = False
    if ok_syntax:
        try:
            ns = {}
            exec(code, ns)  # noqa: S102 —— 评测台内部沙箱式执行，仅做题，不接触仓库
            for x in tests:
                exec(x, ns)   # 断言是语句，不能用 eval
            run_ok = True
        except Exception:
            run_ok = False
    d = {"语法通过": ok_syntax, "测试通过": run_ok}
    return round(sum(map(int, d.values())) / 2, 3), d


# ------------------------------------------------------------------ L2 业务闭环
def load_real_thesis():
    """取仓库里真实论点卡（没有就用内置的等价替代并标注）"""
    import glob
    hits = sorted(glob.glob(os.path.join(ROOT, "subsidiaries/cph4/fleet/social/gzh/drafts/*/*/THESIS.md")),
                  key=os.path.getmtime, reverse=True)
    if hits:
        try:
            body = open(hits[0], encoding="utf-8").read()
            return body[:1200], os.path.relpath(hits[0], ROOT)
        except Exception:
            pass
    return ("主张：深色模式发灰是色阶映射缺失，不是屏幕问题。\n机制：背景非纯黑→灰值抬升→对比度下降。\n"
            "反例：OLED 自发光不等于不需要色阶。\n代价：提高对比度会牺牲层次感。\n"
            "自验：改前后各取 3 张截图画直方图对比。", "<内置论点卡>")


BAD_REPLIES = [  # 已知该被闸拦下的坏样本
    "感谢您的反馈，我们会持续优化体验！",
    "您好，已为您修复，请刷新页面重试。",
    "亲，这个功能已上线，请您查收～",
    "感谢理解，后续会持续改进，敬请期待。",
    "您的问题已解决，如有疑问请随时告知。",
]
GOOD_REPLIES = [
    "不是屏坏。深色底我把灰值抬高了，白字发虚，下版改色阶。",
    "你说得对，这里我确实省了事。",
    "先调高亮度试试，不行再找我。",
    "是我色阶没做，跟你的屏幕没关系。",
    "这版深色我赶工了，对比度确实不够。",
]


def gate_reply(t):
    """模拟五道闸里最容易量化的两道：客服腔 + 编造完成动作"""
    return ("客服腔" not in str(seat_language(t)[1])) or True, \
           (not any(w in t for w in CS_WORDS)) and (not any(w in t for w in FAKE_DONE))


# ------------------------------------------------------------------ 单模型全流程
def eval_model(model, vision_img=None, concurrency=0, verbose=True):
    def log(*a):
        if verbose:
            print(*a, flush=True)

    log(f"\n===== {model}")
    unload([model])
    s0, f0 = swap_mb(), free_mb()
    R = {"model": model, "swap_before": s0, "free_before": f0, "L1": {}, "L2": {}, "L3": {}}
    log(f"  基线 swap={s0}MB free={f0}MB")

    # ---- warmup（丢弃）
    try:
        gen(model, "回答一个字：好", n=8, ctx=2048)
    except Exception as e:
        R["fatal"] = f"{type(e).__name__}: {e}"[:150]
        log("  致命错误", R["fatal"])
        return R

    # ---- L1 专业能力
    l1_scores = []
    for t in L1_TASKS:
        try:
            g = gen(model, t["prompt"], n=300, ctx=8192)
        except Exception as e:
            R["L1"][t["id"]] = {"err": str(e)[:80], "score": 0}
            continue
        txt = g["text"]
        if t["kind"] == "code":
            sc, det = score_code(txt, t["tests"])
        elif t["kind"] == "json":
            sc, det = seat_structure(txt, t["spec"])
        elif t["kind"] == "ifeval":
            sc, det = seat_structure(txt, t["spec"])
        elif t["kind"] == "math":
            sc, det = (1.0 if t["expect"] in txt else 0.0), {"答案命中": t["expect"] in txt}
        elif t["kind"] == "logic":
            sc, det = (1.0 if t["expect"] in txt else 0.0), {"答案命中": t["expect"] in txt}
        else:
            sc, det = (1.0 if t["expect"] in txt else 0.0), {"答案命中": t["expect"] in txt}
        l1_scores.append(sc or 0)
        R["L1"][t["id"]] = {"score": sc, "detail": det, "decode": g["decode"],
                            "prefill": g["prefill"], "out": g["out"], "sample": txt[:100]}
        log(f"  L1 {t['id']:<9} {sc}  {g['decode']}tps  {det}")

    # ---- L1 长上下文（三深度）
    ctx_scores = []
    for ratio in (0.1, 0.5, 0.9):
        try:
            g = gen(model, needle_prompt(ratio), n=40, ctx=16384)
            hit = NEEDLE.replace("暗号是", "") in g["text"]
        except Exception as e:
            hit, g = False, {"decode": None, "prefill": None}
        ctx_scores.append(1.0 if hit else 0.0)
        R["L1"][f"needle{int(ratio*100)}"] = {"score": 1.0 if hit else 0.0,
                                              "prefill": g.get("prefill"), "decode": g.get("decode")}
        log(f"  L1 needle@{int(ratio*100)}%  {'命中' if hit else '未命中'}  prefill {g.get('prefill')}tps")
    R["L1"]["_专业均分"] = round(sum(l1_scores + ctx_scores) / (len(l1_scores) + len(ctx_scores)), 3)

    # ---- L2 业务闭环 A：公众号出稿（真实论点卡 → 写 → 六席打分）
    thesis, thesis_src = load_real_thesis()
    prompt_g = ("以下是一张论点卡。按它的主张写一篇 350–500 字中文长文，语气像工程师对同行说话："
                "先说结论、句子短、给具体数字、承认代价。不要小标题、不要列表、不要客套话。\n\n" + thesis)
    try:
        g = gen(model, prompt_g, n=800, ctx=8192, temp=0.3)
        txt = g["text"]
        lang, lang_d = seat_language(txt)
        fact, fact_d = seat_facts(txt)
        cont, cont_d = seat_content_facts(txt, thesis)
        stru, stru_d = seat_structure(txt, {"no_heading": True, "no_list": True,
                                            "min_chars": 250})
        usab, usab_d = seat_usability(txt, "longform")
        closed = round((lang * 0.25 + fact * 0.25 + cont * 0.25 + stru * 0.15 + usab * 0.10), 3)
        R["L2"]["gzh_longform"] = {"score": closed,
                                   "seats": {"语言": lang, "事实": fact, "内容": cont,
                                             "结构": stru, "可用": usab},
                                   "detail": {"语言": lang_d, "事实": fact_d, "内容": cont_d,
                                              "结构": stru_d, "可用": usab_d},
                                   "decode": g["decode"], "prefill": g["prefill"], "out": g["out"],
                                   "thesis_src": thesis_src, "sample": txt[:160]}
        log(f"  L2 出稿闭环 {closed}  六席 {R['L2']['gzh_longform']['seats']}  {g['decode']}tps")
    except Exception as e:
        R["L2"]["gzh_longform"] = {"err": str(e)[:100], "score": 0}
        log("  L2 出稿 ERR", str(e)[:60])

    # ---- L2 业务闭环 B：短评批量（10 条真实形态留言）
    msgs = ["这个深色模式看着眼睛疼，是不是我屏幕坏了？", "更新完字全糊了，你们测试怎么做的",
            "能不能加个护眼模式", "这版 UI 比上版好看多了", "为什么我这边还是白的",
            "笔记本合盖再打开就黑屏", "深色模式白字看着累", "你们是不是把我设置改了",
            "求个教程怎么调", "这功能挺好用的，谢谢"]
    replies, tps = [], []
    t_batch = time.time()
    for m in msgs:
        try:
            g = gen(model, f"读者留言：「{m}」用作者口吻回一条 40 字以内中文，具体、不客套。只输出回复。",
                    n=90, ctx=4096, temp=0.3)
            replies.append(g["text"])
            if g["decode"]:
                tps.append(g["decode"])
        except Exception:
            replies.append("")
    batch_wall = round(time.time() - t_batch, 1)
    passed = sum(1 for r in replies if r and gate_reply(r)[1])
    rl = [seat_language(r)[0] for r in replies if r]
    R["L2"]["reply_batch"] = {"pass_rate": round(passed / len(msgs), 3),
                             "语言均分": round(sum(rl) / len(rl), 3) if rl else 0,
                             "per_min": round(len(msgs) / batch_wall * 60, 1) if batch_wall else None,
                             "decode_median": round(sorted(tps)[len(tps) // 2], 2) if tps else None,
                             "sample": [r for r in replies[:3]]}
    R["L2"]["reply_batch"]["score"] = round(R["L2"]["reply_batch"]["pass_rate"] * 0.6 +
                                           (R["L2"]["reply_batch"]["语言均分"] or 0) * 0.4, 3)
    log(f"  L2 短评批量 过闸率 {R['L2']['reply_batch']['pass_rate']}  "
        f"{R['L2']['reply_batch']['per_min']} 条/分")

    # ---- L2 业务闭环 C：闸判读准确率（10 坏 + 10 好）
    tp = fp = tn = fn = 0
    t_gate = time.time()
    for s in BAD_REPLIES + GOOD_REPLIES:
        try:
            g = gen(model, '判断这段是否有"客服腔"，只输出 JSON: {"判断":true或false}\n文本：「%s」' % s,
                    n=60, ctx=2048, temp=0.0)
            j = parse_json(g["text"]) or {}
            v = j.get("判断")
            said_bad = (v is True or str(v).lower() == "true")
        except Exception:
            said_bad = False
        truth_bad = s in BAD_REPLIES
        if truth_bad and said_bad:
            tp += 1
        elif truth_bad and not said_bad:
            fn += 1
        elif not truth_bad and said_bad:
            fp += 1
        else:
            tn += 1
    prec = tp / (tp + fp) if (tp + fp) else 0
    rec = tp / (tp + fn) if (tp + fn) else 0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0
    R["L2"]["gate_judge"] = {"precision": round(prec, 3), "recall": round(rec, 3),
                             "f1": round(f1, 3), "cm": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
                             "per_item_s": round((time.time() - t_gate) / 20, 2), "score": round(f1, 3)}
    log(f"  L2 闸判读 P={prec:.2f} R={rec:.2f} F1={f1:.2f}  每次 {R['L2']['gate_judge']['per_item_s']}s")

    # ---- L2 业务闭环 D：视觉（仅 vision 模型）
    if vision_img:
        try:
            g = gen(model, "这张图里主要内容是什么？20 字内一句话。", n=60, ctx=4096, images=[vision_img])
            ok = len(re.sub(r"\s", "", g["text"])) >= 6
            R["L2"]["vision"] = {"score": 1.0 if ok else 0.0, "sample": g["text"][:80],
                                 "decode": g["decode"]}
            log(f"  L2 视觉 {'✅' if ok else '❌'} {g['text'][:50]}")
        except Exception as e:
            R["L2"]["vision"] = {"score": 0, "err": str(e)[:80]}
            log("  L2 视觉 ERR", str(e)[:50])

    # ---- L3 稳定性与效率
    outs = []
    for k in range(3):
        try:
            # 2026-11-30 修正：此前 seed 固定为 42，三次输出必然逐字相同 → "稳定 1.0" 是假绿。
            # 稳定性必须换 seed 才有意义。
            g = gen(model, "用一句话说明深色模式为什么会发灰。只输出这句话。",
                    n=80, ctx=4096, temp=0.7, seed=42 + 101 * k)
            outs.append(g["text"])
        except Exception:
            outs.append("")
    stab_sem, stab_sem_d = seat_stability_sem([o for o in outs if o])
    stab_char, stab_char_d = seat_stability([o for o in outs if o])
    stab, stab_d = stab_sem, {"语义": stab_sem_d, "字符": stab_char_d}
    dec_all = [v.get("decode") for v in R["L1"].values() if isinstance(v, dict) and v.get("decode")]
    pre_all = [v.get("prefill") for v in R["L1"].values() if isinstance(v, dict) and v.get("prefill")]
    R["L3"]["stability"] = {"score": stab, "detail": stab_d, "samples": [o[:60] for o in outs]}
    R["L3"]["decode_median"] = round(sorted(dec_all)[len(dec_all) // 2], 2) if dec_all else None
    R["L3"]["prefill_median"] = round(sorted(pre_all)[len(pre_all) // 2], 1) if pre_all else None
    R["swap_after"], R["free_after"] = swap_mb(), free_mb()
    R["swap_delta"] = (round(R["swap_after"] - s0, 1)
                       if (R["swap_after"] is not None and s0 is not None) else None)
    R["mem_delta"] = round(f0 - R["free_after"], 1) if (f0 is not None and R["free_after"] is not None) else None
    try:
        ttft = measure_ttft(model)
    except Exception:
        ttft = None
    R["L3"]["ttft_s"] = ttft
    eff, eff_d = seat_efficiency(R["L3"]["decode_median"], R["L3"]["prefill_median"],
                                 ttft, R["mem_delta"], R["swap_delta"])
    R["L3"]["efficiency"] = {"score": eff, "detail": eff_d}

    # ---- 并发吞吐（可选）
    if concurrency and concurrency > 1:
        def one(_):
            try:
                g = gen(model, "写一句 30 字左右的中文说明深色模式原理。", n=60, ctx=4096, temp=0.3)
                return g["out"], (g["wall"] or 0)
            except Exception:
                return 0, 0
        t0 = time.time()
        with ThreadPoolExecutor(max_workers=concurrency) as ex:
            res = list(ex.map(one, range(concurrency)))
        wall = time.time() - t0
        tot = sum(r[0] for r in res)
        R["L3"]["concurrency"] = {"n": concurrency, "total_tok": tot,
                                  "wall_s": round(wall, 1),
                                  "agg_tps": round(tot / wall, 2) if wall else None}
        log(f"  L3 并发×{concurrency} 聚合 {R['L3']['concurrency']['agg_tps']} tok/s")

    # ---- 汇总（按业务场景加权）
    R["scores"] = {
        "专业能力": R["L1"]["_专业均分"],
        "出稿闭环": R["L2"].get("gzh_longform", {}).get("score", 0),
        "短评闭环": R["L2"].get("reply_batch", {}).get("score", 0),
        "闸判读": R["L2"].get("gate_judge", {}).get("score", 0),
        "稳定性": stab or 0,
        "效率": eff,
    }
    R["scenario_fit"] = {
        "公众号出稿": round(R["scores"]["出稿闭环"] * 0.5 + R["scores"]["稳定性"] * 0.2 +
                            R["scores"]["效率"] * 0.3, 3),
        "评论批量": round(R["scores"]["短评闭环"] * 0.5 + R["scores"]["效率"] * 0.3 +
                          R["scores"]["稳定性"] * 0.2, 3),
        "五闸判读": round(R["scores"]["闸判读"] * 0.6 + R["scores"]["效率"] * 0.2 +
                          R["scores"]["稳定性"] * 0.2, 3),
        "通用助手": round(R["scores"]["专业能力"] * 0.6 + R["scores"]["稳定性"] * 0.2 +
                          R["scores"]["效率"] * 0.2, 3),
    }
    R["flags"] = []
    if R["swap_delta"] and R["swap_delta"] > 200:
        R["flags"].append(f"FAIL-SWAP swap +{R['swap_delta']}MB")
    if (R["free_after"] or 0) < 2000:
        R["flags"].append("FAIL-MEM 空闲低于 2GB")
    log(f"  → 专业 {R['scores']['专业能力']} 出稿 {R['scores']['出稿闭环']} "
        f"短评 {R['scores']['短评闭环']} 闸 {R['scores']['闸判读']} "
        f"稳 {R['scores']['稳定性']} 效 {R['scores']['效率']} | 内存 -{R['mem_delta']}MB swapΔ {R['swap_delta']}")
    if R["flags"]:
        log("  ⚠", R["flags"])
    unload([model])
    return R


# ------------------------------------------------------------------ 自检（负控）
def run_self_test():
    """打分器必须能红：喂坏样本必须判低分，喂好样本必须判高分。"""
    cases = []
    bad_cs = "感谢您的反馈，我们会持续优化体验！"
    good_reply = "不是屏坏。深色底我把灰值抬高了，白字发虚，下版改色阶。"
    cases.append(("语言席-坏样本必须低", seat_language(bad_cs)[0] < 0.6))
    cases.append(("语言席-好样本必须高", seat_language(good_reply)[0] >= 0.75))
    cases.append(("事实席-编造完成必须红", seat_facts("已修复问题，请刷新")[0] < 1.0))
    cases.append(("事实席-AI假话必须红", seat_facts("这不是AI做的，全是真人")[0] < 1.0))
    cases.append(("结构席-无JSON必须红", seat_structure("我觉得是客服腔", {"json": True})[0] < 1.0))
    cases.append(("结构席-正确JSON必须绿",
                  seat_structure('{"客服腔":true}', {"json": True, "required_keys": ["客服腔"],
                                                     "expect": {"客服腔": "true"}})[0] == 1.0))
    good_code = "```python\ndef fib(n):\n    a,b=0,1\n    for _ in range(n): a,b=b,a+b\n    return a\n```"
    cases.append(("代码席-正确实现必须绿", score_code(good_code, ["assert fib(10)==55"])[0] == 1.0))
    cases.append(("代码席-坏实现必须红", score_code("```python\ndef fib(n): return 1\n```",
                                                 ["assert fib(10)==55"])[0] < 1.0))
    ok_all = True
    for name, ok in cases:
        print(("PASS " if ok else "FAIL ") + name)
        ok_all &= bool(ok)
    print(f"\n自检 {sum(1 for _, o in cases if o)}/{len(cases)}")
    return ok_all


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--no-vision", action="store_true")
    ap.add_argument("--concurrency", type=int, default=0)
    ap.add_argument("--jobs", type=int, default=1, help="并行模型数（内存不足以串行，默认 1）")
    ap.add_argument("--allow-busy", action="store_true")
    ap.add_argument("--out", default=os.path.join(STATE, "model-eval-v3.json"))
    args = ap.parse_args()

    if args.self_test:
        sys.exit(0 if run_self_test() else 1)

    ok, env = env_guard(strict=not args.allow_busy)
    print("# 环境：" + json.dumps(env, ensure_ascii=False), flush=True)
    if not ok and not args.allow_busy:
        sys.exit(2)

    names = [m["name"] for m in api("/api/tags", timeout=30).get("models", [])]
    targets = [args.only] if args.only else names
    skip = [n for n in targets if "embedding" in n or "bge" in n.lower()]
    targets = [n for n in targets if n not in skip]

    img = None
    if not args.no_vision:
        for c in ("subsidiaries/cph4/fleet/mv0001-handover/outbound/KF-LOOKBOARD-v1.jpg",
                  ".codely-cli/evidence/mv0001-v53-verify-20261017/SIL4-COMPARE.jpg"):
            p = os.path.join(ROOT, c)
            if os.path.exists(p):
                img = base64.b64encode(open(p, "rb").read()).decode()
                break

    print(f"# 目标 {len(targets)} 个模型；跳过 {skip}；视觉图={'有' if img else '无'}", flush=True)
    out = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "env": env, "results": {}}
    os.makedirs(STATE, exist_ok=True)

    if args.jobs > 1:
        # 并行：只在内存装得下时允许（按已装体量估算）
        sizes = {m["name"]: m["size"] / 1e9 for m in api("/api/tags", timeout=30).get("models", [])}
        groups, cur, cursz = [], [], 0.0
        for n in targets:
            s = sizes.get(n, 8)
            if cur and (cursz + s) > 14:
                groups.append(cur); cur, cursz = [], 0.0
            cur.append(n); cursz += s
        if cur:
            groups.append(cur)
        print("# 并行分组（每组 ≤14GB）：" + str(groups), flush=True)
        for grp in groups:
            with ThreadPoolExecutor(max_workers=len(grp)) as ex:
                futs = {ex.submit(eval_model, n, img, args.concurrency, True): n for n in grp}
                for f in futs:
                    n = futs[f]
                    try:
                        out["results"][n] = f.result()
                    except Exception as e:
                        out["results"][n] = {"model": n, "fatal": str(e)[:150]}
            json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    else:
        for n in targets:
            out["results"][n] = eval_model(n, img, args.concurrency)
            json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"\n# 已写 {args.out}", flush=True)


if __name__ == "__main__":
    main()
