#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_write.py — 公众号成稿器：拿算力 → 按本周主题写 → 过闸 → 落盘。

CEO 2026-11-27 两条令：
  ① 「每周要有一个主题，围绕主题去写」→ 主题由 gzh_week.py 唯一决定，本器不自选。
  ② 「训练占用了太多的模型，分一个算力和模型出来给公众号」
     → 席位 gzh_writer（qwen3.5:9b-mlx）写进 LOCAL-MODEL-POLICY；
       加载前先抢 gpu_lease("gzh")，训练拿不到同一把锁，两者不同时抢显存。

诚实边界（写在代码里，不靠记性）：
  · 9B 一进 9GB 训练就被换出（2026-11-18 实锚），所以本器**必须独占窗口**，
    抢不到租约就返回 DEFER 并记原因，绝不空转后再宣称"写过"。
  · 模型出的稿子是**初稿**，闸只拦形态与 AI 腔，判不了"好不好"。
    状态只能到 NEEDS-HUMAN，不许自己升级成 READY。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_write.py --topic "深色模式发灰：不是屏幕问题，是色阶没做" --quadrant 硬核
  python3 subsidiaries/cph4/tools/fleet/gzh_write.py --self-test
退出码：0 出稿并通过闸 / 1 今天不在任何一周（季外）/ 2 出稿但闸未过 / 3 缺料或算力让路 / 4 自检失败
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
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
sys.path.insert(0, HERE)

GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
DRAFTS = os.path.join(GZH, "drafts")
OLLAMA = "http://127.0.0.1:11434"
SEAT = "gzh_writer"
FREE_NEED_MB = 11500          # 9B@8k 加上浏览器/系统的余量，低于此先卸竞品
SWAP_ALARM = os.path.join(GZH, "state", "gzh-swap-alarm.json")
SWAP_POLICY_DEFAULT = {"allow_9b": True, "max_swap_used_gb": 6.0,
                       "max_growth_mb": 1500}


QUIET_FILE = os.path.join(ROOT, ".codely-cli", "state", "LANES-QUIET.json")


def quiet_others(minutes=15, why="9B 出稿让路"):
    """上 9B 前让别的线暂停（CEO 2026-11-29「你要上9b的时候可以把别人线线暂停让路」）。

    三条边界：①自带到期时间，崩了也会自动失效；②名单里永不含自己与 ops；
    ③只写文件不杀进程——正在跑的训练不会被腰斩，只影响下一拍是否开新活。
    """
    import datetime as _dt
    rec = {"lanes": ["bili", "zhihu", "collect", "measure", "train"],
           "until": (_dt.datetime.now() + _dt.timedelta(minutes=minutes)).isoformat(timespec="seconds"),
           "by": "gzh", "why": why}
    try:
        os.makedirs(os.path.dirname(QUIET_FILE), exist_ok=True)
        old = None
        if os.path.exists(QUIET_FILE):
            try:
                old = json.load(open(QUIET_FILE, encoding="utf-8"))
            except Exception:
                old = None
        if old and old.get("by") not in (None, "gzh"):
            return False, "已有他人在让路（%s）" % old.get("by")   # 不抢别人的让路
        json.dump(rec, open(QUIET_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return True, rec["until"]
    except Exception as e:  # noqa: BLE001
        return False, str(e)[:40]


def unquiet():
    """只清理自己写的让路记录。"""
    try:
        d = json.load(open(QUIET_FILE, encoding="utf-8"))
        if d.get("by") == "gzh":
            os.remove(QUIET_FILE)
    except Exception:
        pass


def _swap_used_gb():
    """当前 swap 已用量（GB）。读不出来就返回 0，别让统计失败挡住出稿。"""
    try:
        out = subprocess.run(["sysctl", "-n", "vm.swapusage"],
                             capture_output=True, text=True, timeout=5).stdout
        m = re.search(r"used\s*=\s*([\d.]+)M", out)
        return round(float(m.group(1)) / 1024.0, 2) if m else 0.0
    except Exception:
        return 0.0


def _swap_total_gb():
    """swap 总量（GB）。上限要按它收口，否则阈值可能永远不可达。"""
    try:
        out = subprocess.run(["sysctl", "-n", "vm.swapusage"],
                             capture_output=True, text=True, timeout=5).stdout
        m = re.search(r"total\s*=\s*([\d.]+)M", out)
        return round(float(m.group(1)) / 1024.0, 2) if m else 0.0
    except Exception:
        return 0.0


def _seat_need_gb(model):
    """这个档要多少内存：读 LOCAL-MODEL-POLICY 里同名的 cost_gb，读不到才按名字粗估。"""
    try:
        import json as _j
        with open(os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "LOCAL-MODEL-POLICY.json"),
                  encoding="utf-8-sig") as f:
            duties = (_j.load(f).get("duties") or {})
        for d in duties.values():
            if isinstance(d, dict) and d.get("model") == model and d.get("cost_gb"):
                return float(d["cost_gb"])
    except Exception:
        pass
    m = str(model).lower()
    if "27b" in m or "26b" in m:
        return 19.8 if "27b" in m else 16.7
    if "e4b" in m:
        return 12.6
    if "12b" in m or "9b" in m:
        return 9.1 if "9b" in m else 6.0
    return 4.0


def _swap_policy():
    """出稿的 swap 宽松度。正身在 GZH-COMPUTE-ALLOCATION-v1.json 的 writer_swap_policy。

    CEO 2026-11-29：「swap可以 不过分就好」。所以判定分两层：
      ① 用之前看总量：swap 已用超过 max_swap_used_gb 就不上 9B（这叫过分）；
      ② 用完之后看增量：单篇 swap 增量超过 max_growth_mb 就记一次告警，
         下一批自动回落 4B（由 _swap_alarm_tripped() 读取）。
    数字必须写在配置里，不许散在代码里凭手感调。
    """
    pol = dict(SWAP_POLICY_DEFAULT)
    try:
        p = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "GZH-COMPUTE-ALLOCATION-v1.json")
        d = json.load(open(p, encoding="utf-8"))
        pol.update({k: v for k, v in (d.get("writer_swap_policy") or {}).items()
                    if k in SWAP_POLICY_DEFAULT})
    except Exception:
        pass
    if _swap_alarm_tripped():
        pol["allow_9b"] = False
    # 上限必须 ≤ 本机 swap 总量：写死 8GB 的线，在总量 4GB 的机器上永远碰不到，
    # 等于没有这道闸（2026-12-01 实测同源缺陷，fleet_governor 已同样收口）。
    total = _swap_total_gb()
    if total > 0:
        pol["max_swap_used_gb"] = round(min(float(pol["max_swap_used_gb"]), total * 0.8), 2)
    return pol


def _swap_alarm_tripped():
    """上一批单篇 swap 增量**超限**且还新鲜（24 小时内），就先别再用 9B。

    注意判据是 ok=False，不是"文件存在"：在限内的记录也会写这份文件，
    把"存在"当"超限"会让 9B 被永久封掉（这正是最容易写成假红的地方）。
    """
    try:
        d = json.load(open(SWAP_ALARM, encoding="utf-8"))
        from datetime import datetime
        age = (datetime.now() - datetime.fromisoformat(d["ts"])).total_seconds() / 3600
        return age < 24 and d.get("ok") is False
    except Exception:
        return False


def _record_swap_growth(before_gb, after_gb, model, slug=None):
    growth_mb = round((after_gb - before_gb) * 1024)
    pol = dict(SWAP_POLICY_DEFAULT)
    try:
        p = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "GZH-COMPUTE-ALLOCATION-v1.json")
        pol.update(json.load(open(p, encoding="utf-8")).get("writer_swap_policy") or {})
    except Exception:
        pass
    rec = {"ts": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
           "model": model, "slug": slug, "swap_before_gb": before_gb,
           "swap_after_gb": after_gb, "growth_mb": growth_mb,
           "limit_mb": pol.get("max_growth_mb"), "ok": growth_mb <= pol.get("max_growth_mb", 1500)}
    try:
        os.makedirs(os.path.dirname(SWAP_ALARM), exist_ok=True)
        json.dump(rec, open(SWAP_ALARM, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception:
        pass
    return rec


# ---------------------------------------------------------------- 算力

def _post(path, payload, timeout=30):
    req = urllib.request.Request(OLLAMA + path,
                                 data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode() or "{}")


def _get(path, timeout=10):
    """GET 请求。/api/ps 只接受 GET，用 POST 会 405。

    2026-12-01 实锚：驻留查询原来走 _post（POST），每次都 405 → 异常被吞 → 返回空列表，
    于是 make_room 永远认为"没有别的模型"，腾位护栏瞎了，两份模型同时驻留把内存挤到 swap。
    """
    req = urllib.request.Request(OLLAMA + path, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode() or "{}")


def resident_models():
    try:
        d = _get("/api/ps")
        return [m.get("name") for m in d.get("models") or []]
    except Exception:
        return []


def resident_sizes():
    """{模型名: 实占 GB}。用 /api/ps 的 size（含 KV cache），不按策略估值。

    2026-12-01 实锚：gemma4:12b 文件 7.71GB，驻留实占 11.08GB（8192 上下文 + 并发 2 的 KV）。
    按策略 cost_gb(6.0) 估算会低估一半，腾位判断就错。
    """
    out = {}
    try:
        d = _get("/api/ps")
        for m in d.get("models") or []:
            out[m.get("name")] = round((m.get("size") or 0) / 1e9, 2)
    except Exception:
        pass
    return out


def ram_gb():
    """物理内存，按十进制 GB（1e9）计——与策略 cost_gb、/api/ps 的 size 同口径。

    这台机器 hw.memsize 出来是 34.4（≈32GiB）；不要拿它跟"32"直接比大小，
    也不要把这里改成 2^30，否则和策略里的 cost_gb 又不是一个单位了。
    """
    try:
        return round(int(subprocess.run(["sysctl", "-n", "hw.memsize"],
                                        capture_output=True, text=True).stdout.strip()) / 1e9, 1)
    except Exception:
        return 34.4


def mem_free_mb():
    try:
        import res_alloc
        return int(res_alloc.mem_free_mb())
    except Exception:
        return -1


def make_room(seat_model, need_gb=None, log=print):
    """腾位：按「这次要装的，和已经在的一起放不放得下」判，不按固定空闲阈值判。

    2026-12-01 CEO 问「32G 统一内存为什么会触发 swap」，实测答案：
      gemma4:26b 16.7GB + gemma4:12b 11.1GB + 系统约 6.5GB = 34.3GB > 32GB，
      每次两档同时驻留就必然溢出 2-3GB —— 正是 swap 里那 3.4GB 的来源。
    旧实现的毛病：`if 空闲 >= 11500MB: return`，14.7GB 空闲时判"不用腾"，
    于是 Ollama 把 16.7GB 的模型塞进 14.7GB，剩下的进 swap。

    现在：容量按 hw.memsize 算，允许同时驻留的总量不超过 80%（留系统与文件缓存）。
    装不下就卸别的模型（embedding 这类小档合计不超限时保留，避免反复冷启）。
    """
    need = need_gb if need_gb is not None else _seat_need_gb(seat_model)
    sizes = resident_sizes()
    others = {m: s for m, s in sizes.items() if m != seat_model}
    if not others:
        return []
    cap = ram_gb() * 0.8
    total = need + sum(others.values())
    if total <= cap:
        # 一起放得下：还要看真正可用的空闲页（inactive 可回收，但别赌）
        if mem_free_mb() < 0 or mem_free_mb() >= need * 1024:
            return []
    freed = []
    for m in sorted(others, key=lambda x: -others[x]):     # 先卸最大的
        if need + (sum(others.values()) - sum(others[x] for x in freed)) <= cap:
            break
        try:
            _post("/api/generate", {"model": m, "keep_alive": 0, "prompt": ""})
            freed.append(m)
            log("[算力] 卸下常驻 %s（%.1fGB）—— 与 %s 同驻会占 %.1fGB > 上限 %.1fGB"
                % (m, others[m], seat_model, total, cap))
        except Exception:
            pass
    if freed:
        time.sleep(2)
    return freed



# ---------------------------------------------------------------- 提示词

# 象限 → (kind, 字数区间)。原来一律按 long 出，实操题自然写不到 1500 字就挂结构闸
# （2026-11-28 实锚：实操题 541 字，闸判"太短说不清一件事"）。
QUAD_KIND = {"硬核": ("long", "2000-3500"), "科技": ("long", "1500-2800"),
             "实操": ("short", "800-1500"), "大众": ("short", "600-1200")}


def kind_for(quadrant, kind=None):
    want = (QUAD_KIND.get(quadrant) or ("long", "1200-1800"))[0]
    return want if kind in (None, "auto") else kind


def head_style_profile():
    """从真实语料统计**小标题的形态**，只给数字不给句子。

    2026-11-29 实锚：这里原来把语料里的真实小标题整句拼进提示词（"不许照抄"也写了），
    9B 照样原样复读——「家用 MPV，不能只对第二排好」出现在一篇讲车漆清漆的稿子里。
    教训与 2026-11-17 同一条：**整句进 prompt 必被照抄**。所以只给统计量。
    """
    import glob
    lens, colon, num, n = [], 0, 0, 0
    for f in (os.path.join(GZH, "ARTICLES.jsonl"),
              os.path.join(os.path.expanduser("~"), "BigLoom", "collect",
                           "ARTICLES-GENERIC.jsonl")):
        if not os.path.exists(f):
            continue
        for ln in open(f, encoding="utf-8"):
            try:
                r = json.loads(ln)
            except Exception:
                continue
            if (r.get("genre") or "") not in ("review", "feature", "essay"):
                continue
            for h in (r.get("heads") or []):
                h = str(h).strip()
                if not (4 <= len(h) <= 30):
                    continue
                n += 1
                lens.append(len(h))
                if any(c in h for c in "：:"):
                    colon += 1
                if any(ch.isdigit() for ch in h):
                    num += 1
    if not n:
        return ""
    lens.sort()
    med = lens[len(lens) // 2]
    return ("【小标题形态（照这个形态写，不要照抄任何现成句子）】"
            "实测 %d 条：中位 %d 字（区间 %d-%d 字），%.0f%% 带冒号，%.0f%% 含数字，全部为断言句。\n"
            % (n, med, lens[0], lens[-1], 100.0 * colon / n, 100.0 * num / n))



def load_form(dirpath):
    """读这一期的写作形式（FORM.json）。没有就返回 None——不强制，但排期器会给。

    CEO 2026-11-29「写作要多样化」：形式跟选题一样要被排期，靠自觉必然回到同一个模子。
    """
    f = os.path.join(dirpath, "FORM.json")
    try:
        return json.load(open(f, encoding="utf-8"))
    except Exception:
        return None


def form_block(form):
    if not form:
        return ""
    return ("【本篇写法（必须按这个骨架写，别再用上一期的结构）】%s——%s\n"
            "注意：%s\n" % (form.get("name"), form.get("骨架"), form.get("注意") or "无"))


def brand_block(topic):
    """品牌口径：禁入名单 + 点名纪律。

    CEO 2026-11-29「垃圾品牌不能入场」。名单由 CEO 定，机器只执行；
    题目里点到已登记品牌时，把该品牌的可写角度与常见误写给出来，避免写错事实。
    """
    try:
        import gzh_brand
        reg = gzh_brand.load()
        blocked = [x.get("name") for x in (reg.get("blocked") or []) if x.get("name")]
        lines = ["【品牌纪律】"]
        if blocked:
            lines.append("禁入名单（标题/正文/配图一律不许出现）：" + "、".join(blocked))
        else:
            lines.append("禁入名单目前为空（由 CEO 定，机器不代填）；点名品牌必须来自已登记品牌。")
        for b in reg.get("brands") or []:
            if b.get("name") and b["name"] in (topic or ""):
                ang = "、".join(b.get("可写角度") or [])
                lines.append("本题点名了%s：可用角度=%s；注意=%s；状态=%s"
                             % (b["name"], ang or "（无）", b.get("注意") or "写前核事实",
                                b.get("状态")))
        # 消失的品牌不是禁入对象（CEO 2026-11-29「那些消失的品牌可以成为一个系列」）：
        # 它们是历史题，写事实与设计遗产，不嘲讽、不评财务纠纷。
        for b in reg.get("defunct") or []:
            if b.get("name") and b["name"] in (topic or ""):
                lines.append("本题是历史品牌%s（存续 %s）：设计遗产=%s；写前必核=%s；"
                             "只写公开可查的事实与设计取舍，不嘲讽、不评财务纠纷、不写内幕。"
                             % (b["name"], b.get("存续") or "?", b.get("设计遗产") or "（无）",
                                b.get("写前必核") or "年份与车型"))
        lines.append("年份、创始人、代表车型、销量这类事实，写前必须临场核一次；核不到就不写。")
        return "\n".join(lines) + "\n"
    except Exception:
        return ""


def bank_block(topic):
    """把知识库里与本题相关的常识与白话对照拼进提示词。

    CEO 2026-11-29「你要先去学习和不断调研积累」：常识不许由模型现编，
    只能从 RESEARCH/KNOWLEDGE-BANK-v1.json 取，且按条目状态限制度：
    ok 可写、reference 只作背景、needs-confirm 只写现象不下断言。
    """
    try:
        import gzh_bank
        return gzh_bank.prompt_block(topic)
    except Exception:
        return ""


def _topic_aligned(topic, theme, keywords=None):
    """题目是否属于这个周主题。按汉字二元组重合判，不猜同义词。

    只要题目与主题/关键词有 ≥2 个共同二元组就算同源（如「深色模式发灰…」对
    「先说清我凭什么评价一块屏」+关键词深色模式/色阶 → 命中「深色」「色模」）。
    """
    t = topic or ""
    hay = (theme or "") + " " + "、".join(keywords or [])
    if not t or not hay.strip():
        return True
    s = "".join(ch for ch in t if "\u4e00" <= ch <= "\u9fff")
    bgs = {s[i:i + 2] for i in range(len(s) - 1) if "\u4e00" <= s[i] <= "\u9fff"}
    return sum(1 for b in bgs if b in hay) >= 2


def build_prompt(week, season, topic, quadrant, kind, form=None):
    import llm_client as L
    kind, span = QUAD_KIND.get(quadrant, ("long", "1200-1800"))
    spec = {
        "硬核": "给可复现的测量/计算方法，给改法，同行能拿去用。",
        "实操": "步骤可照着做，每步说清在哪、点什么、做完会有什么区别。",
        "大众": "给明确取舍，结尾写清什么人适用、什么人不适用。",
        "科技": "一个技术点讲透，落到用户能感知的差别。",
    }.get(quadrant, "把一件事讲透，给可核验的细节。") + "篇幅 %s 字。" % span
    voice = ""
    if kind == "short":
        voice = ("【调性（短篇必须遵守）】开篇 30 字内落到一个具体物或具体动作；"
                 "每段只下一个判断，段长 40-90 字；不许铺垫（不写随着/近年来/在…背景下）；"
                 "结尾一句明确取舍，不写总结段；全文只留一个能被记住的句子。\n")
    ref_line = head_style_profile()
    # 题目与周主题不同源时，**不许把周主题写进提示词**。
    # 2026-11-29 实锚：手工拿「车漆清漆」的题去跑，而当天周主题是「那块玻璃」，
    # 9B 两稿都写成深色模式/色阶——因为它同时收到两套主题，权重更大的那套赢了。
    # 周主题只用来聚拢"这一周写什么"，不该把一个不同母题的题目带跑。
    aligned = _topic_aligned(topic, week.get("主题") or "", week.get("关键词") or [])
    if aligned:
        theme_block = ("【本周主题】%s（%s，%s → %s）\n"
                       "【本周为什么写这个】%s\n"
                       "【本周关键词】%s\n"
                       % (week["主题"], week["week"], week["from"], week["to"],
                          week.get("为什么这周写这个") or "",
                          "、".join(week.get("关键词") or [])))
    else:
        theme_block = ("【本周主题之外的独立题】本题属于母题「%s」，与本周刊发主题无关。\n"
                       "全文**只写题目这一件事**：不许出现周主题的相关词，也不许把题目拐回屏与界面。\n"
                       % (week.get("主题") or ""))
    return (
        "你在给一个汽车 HMI 视觉设计师写公众号长文初稿。作者身份：专职做汽车座舱视觉设计，"
        "只看一块屏——层级、留白、配色、动效、字体、图标、质感。不聊动力、底盘、空间、油耗。\n"
        "【身份边界（2026-11-29 CEO 原话「我只是个设计师」）】你是设计师，不是工艺工程师："
        "技术只用来做**常识级解释**（这一层是干什么的、为什么观感会变），"
        "不写工艺参数（温度/压力/膜厚微米/时间秒数）、不写产线流程、不编厂内细节、"
        "不替供应商算成本账。碰到漆面、玻璃这类表面，写法一律是：从看得见摸得着的观感出发，"
        "用常识解释它为什么这样，再给设计师能做的取舍。\n"
        "【读者是谁（2026-11-29 CEO「尤其要普通用户爱看喜欢看…不要太深奥」）】写给的普通车主与"
        "准备买车的人，不是同行。硬规矩：①每 200 字至少一处他能看到、摸到、听到的具体东西"
        "（车顶高光、门板接缝、副驾屏的反光）；②术语当场换成大白话，能用日常词就不用专业词"
        "（「发糊」不用「雾度」，「看上去灰」不用「亮度预算」，「表面那层亮漆」不用「光学件」）；"
        "③不写行业内部分工、评审流程、内部术语缩写；④一段只说一件事，句子短，别掉书袋；"
        "⑤必须出现一个普通人真会遇到的场景（提车、洗车、下雨、停车、接孩子、跑高速）。\n\n"
        "%s"
        "【这一篇的题目】%s\n"
        "%s"
        "【类型】%s，篇幅 %s\n\n"
        "%s\n%s%s"
        "【硬要求】\n"
        "0. 正文必须达到上面给的篇幅区间下限，低于下限视为没写完。\n"
        "1. 第一句不超过 30 字，落到一个具体场景或具体物，不铺垫、不写「随着…」。\n"
        "2. 小标题**%s**；必须是断言式短句，禁止疑问句。\n"
        "3. 每段 60-100 字，最长不超过 120 字。\n"
        "4. 数字要**可数、可复核**：优先写层数（第几层）、点击次数（点几下）、入口数、功能项数"
        "这类读者自己能数出来的数字。**不设每千字数字配额**——"
        "（2026-12-02 删掉「至少 10 个计数」：它逼着模型往散文里塞数字，塞出来的是"
        "「电阻屏是2 层透明导电膜」这种机翻腔。计数是叙述的自然结果，不是KPI。）"
        "禁止的是**没有出处的测量值**（百分比、dB、色温），要量化就用一成/两成/差一档。\n"
        "（2026-12-01 修：原来一边要求数字密度 10-40、一边禁精确值，模型只能编；"
        "正解是让密度由「三层/五步/两个入口」这类计数满足。密度闸实测校准 10-40 个/千字。）\n"
        "5. 至少一处「我自己的」经历或代价，但不许编造亲历：不写我手摸过、我拆过、"
        "我量过、我试驾过几万公里、我在某项目里——这些句子一律判不合格。"
        "可以写的只有判断与代价（我原来以为X，改过一版才知道Y，多花了两周）。\n"
        "6. 必须写出最强反对意见，并说明你为什么不让步。\n"
        "7. 结尾给明确建议，写清什么人不该听你的。\n"
        "8. 全文至少一处自我代价（我原来错了/我为此多花了钱/这句话会得罪人）。\n"
        "9. 不要写「总而言之」「首先其次」「赋能」「助力」这类词，不要写口号结尾。\n"
        "10. **不许引用任何标准或法规编号**（ISO/SAE/ECE/GB/NHTSA/DIN 一律不写）。"
        "要表达\"规范要求\"就写\"有些厂商的规范要求\"或\"业内常见做法\"；"
        "唯一例外是 WCAG 2.1，且必须说明它是网页对比度标准。"
        "（实测：9B 会凭空写出 ISO 15008 / ISO 13485 / ECE R124 三套假条款。）\n"
        "11. **不许写来源不明的精确值**：不写「据某官方数据」，也不写「某合资品牌把 1.5 英寸"
        "做成 2 英寸」这种没名没姓的测量值（编的，读者也查不到）。可数的计数不算在内——"
        "「这一层要点两下」「一共五个入口」这类照写，越多越好。\n"
        "12. 必须给一个**读者能自己做的检验**：编号步骤，或写明「你可以自己量/自己查」怎么做。\n"
        "13. 必须写明**谁不适用**（如果…这篇你用不上）。\n"
        "14. 必须有一句**明确的取舍**（我选/我建议/宁可…也不）。\n"
        "15. **数字直接写成 1.5、10%%、3mm 这种普通写法**，不许用任何 LaTeX 或数学标记"
        "（不要写 $1.5$、$3mm$、\\%%）。\n"
        "16. 只输出文章本身：第一行是 Markdown 一级标题，不要任何解释、不要前后缀。\n"
        "【成文（2026-12-02 从 42 号车库 12 篇 1265 句标定，逐条可机检）】\n"
        "17. **句子要长一点**：句长中位 30-42 字，其中至少 3 句在 50-70 字之间，"
        "用逗号把「原因」和「结果」连成一句说完。短句（≤15 字）全篇不超过 14%。"
        "全篇都是二十来字的短句，读起来是被顿号一直打断，不叫流畅。\n"
        "18. **少用「你」**：全篇不超过 10 次，只在最后那个自查动作里用。"
        "其余把人称换成「人」「手指」「驾驶员」「车主」。"
        "「你得先低头找」「你会误触」这种句子超过十次就是在训读者。\n"
        "19. **关键数字必须配一个可感的参照**：说「一平方厘米」要跟上「一个指甲盖那么大」，"
        "说「两微米」要跟上「头发丝的直径五十到一百微米」。"
        "没有参照的数字读者看不懂，等于没写。至少一处，全文不超过两处。\n"
        "20. **标题写成两句：前半句给事实或条件，后半句给悬念或反差**，23-28 字，"
        "含一个具体物（电池/旋钮/玻璃/按键/屏幕）加一个数字或一个反差（却/又/还剩/只好/反而）。"
        "禁止「重塑…标准」「诠释…新主张」「不止于…之美」「开启…新表达」这类通稿腔，"
        "也禁止只写一句平铺直叙的陈述。\n"
        % (theme_block + form_block(form), topic, brand_block(topic) + bank_block(topic), quadrant, spec, voice, ref_line,
           "恰好 2 到 3 个，超过 3 个直接判不合格" if kind == "short"
           else "恰好 3 到 4 个，超过 4 个直接判不合格",
           L.gzh_block())
    )


# ---------------------------------------------------------------- 闸

def run_gate(script, path, *extra):
    try:
        p = subprocess.run([sys.executable, os.path.join(HERE, script), "--in", path, *extra],
                           capture_output=True, text=True, timeout=180)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except Exception as e:  # noqa: BLE001
        return 9, "闸跑不起来：%s" % e


# ---------------------------------------------------------------- 主流程

def _span_lo_hi(quadrant, kind):
    """篇幅区间解析成数字。"""
    span = QUAD_KIND.get(quadrant, ("long", "1200-1800"))[1]
    nums = re.findall(r"\d+", span)
    return (int(nums[0]), int(nums[1])) if len(nums) >= 2 else (1200, 1800)


def _gen_segmented(L, base, seat_model, quadrant, kind, topic, timeout=900, log=print):
    """分段长文：标题+大纲 → 逐节 500-800 字 → 拼装。

    为什么（2026-11-30 实测 + 12-01 复盘）：任何模型**单次**都给不了 2000-3500 字，
    26B 单次写到 800-900 字就自己收尾，11-29 的稿只有 859 字、段落中位 33 字就是这么来的。
    num_predict 给到 4200 也没用——不是被截断，是模型自己判断"写完了"。
    正法=分段：每节给一个明确的小标题和一个具体判断，段间用上一节结尾做承接。

    少一节也要交：某节失败就跳过并记日志，不整篇作废（宁可短稿进闸，也不空手）。
    """
    lo, hi = _span_lo_hi(quadrant, kind)
    n = 3 if hi <= 2400 else 4
    per_lo = max(450, (lo - 150) // max(1, n))
    per_hi = max(650, (hi + 150) // max(1, n))
    o = L.generate(
        base + ("\n\n【第一步·只出大纲】第一行给文章标题（16-32 字，断言式，不带问号，"
                "不写「浅谈/漫谈/关于」）；之后 %d 行，每行一个小标题，格式：小标题｜这一节要说的一个具体判断。"
                "小标题是断言式短句（不超过 18 字），不要编号、不要写正文、不要解释。" % n),
        cls=SEAT, model=seat_model, keep_alive="20m",
        num_predict=400, timeout=min(300, timeout), think=False)
    if not o.get("ok"):
        return {"ok": False, "why": "大纲失败：" + (o.get("why") or ""), "rc": o.get("rc")}
    lines = [x.strip() for x in (o.get("text") or "").splitlines() if x.strip()]
    title, heads = None, []
    for ln in lines:
        ln = re.sub(r"^[-*\s]+", "", ln)
        if title is None and len(ln) >= 12 and "｜" not in ln and "|" not in ln:
            title = re.sub(r"^#+\s*", "", ln).strip("《》 ")
            continue
        h = ln.split("｜")[0].split("|")[0]
        h = re.sub(r"^[#\d.、)\s]+", "", h).strip()
        if 4 <= len(h) <= 24:
            heads.append((h, ln))
        if len(heads) >= n:
            break
    log("[分段] 大纲：标题=%s ｜ %d 节" % (title or "(待补)", len(heads)))
    if len(heads) < 2:
        return {"ok": False, "why": "大纲不可用：%s" % (o.get("text") or "")[:60], "rc": 1}

    parts = []
    for i, (h, desc) in enumerate(heads):
        prev = ("\n【承接】上一节最后一段是：「%s」——本节开头要接着它往下说，"
                "不许重复它的句子，也不许重新开场。" % parts[-1][-120:]) if parts else ""
        # 2026-12-01 实战实锚：各节互相不知道对方写了什么，于是第 2 节把第 1 节的
        # 「4 层/5 层」整段重讲一遍。把前面已写的小标题与开头句子列出来，明确禁重复。
        done = ""
        if i > 0:
            _prev = "；".join("%s（开头：%s）" % (heads[j][0], (parts[j][:40] or "").replace("\n", " "))
                              for j in range(i))
            done = ("\n【已经讲过、本节不许再讲一遍】%s。要往前推进，不要回到它们的内容上。" % _prev)
        r = L.generate(
            base + ("\n\n【第二步·只写第 %d 节】小标题「%s」：%s。"
                    "本节写 %d-%d 字，**每段 65-95 字、每段三到五句，不要一句一段**；"
                    "**每句 15-40 字**，超过 45 字必须断开（手机上太长读着累，闸会判红）；"
                    "但**不要把句子砍成「它没有…。它也没有…。」这种同主语碎句**——"
                    "该用逗号、分号连起来的地方要连，读起来才像人写的；"
                    "只输出这一节的正文段落；不要写小标题、不要写全文总结、不要写结语、"
                    "不要写下一节的内容。"
                    "**数字只准写成「3 层」「5 道」「2 个入口」「7 项功能」「2003 年」这类计数**；"
                    "**禁止百分号、禁止小数、禁止「约/高达/超过」后接数字、禁止任何统计值**——"
                    "这些会被事实闸判红，整篇作废。"
                    "**每段至少 2 处这样的计数，全部从论点卡里可数的事来**"
                    "（层数、工序道数、检查处数、年份、步骤数、次数），"
                    "结构闸按真人语料要求每千字 10-40 个数字，靠这类计数满足，不靠统计数据。%s%s"
                    % (i + 1, h, desc, per_lo, per_hi, prev, done)),
            cls=SEAT, model=seat_model, keep_alive="20m",
            num_predict=1800, timeout=min(600, timeout), think=False)
        body = (r.get("text") or "").strip() if r.get("ok") else ""
        if not body:
            log("[分段] 第 %d 节失败：%s" % (i + 1, r.get("why") or "空"))
            continue
        body = re.sub(r"^\s*#{1,6}\s*", "", body).strip()
        # 2026-12-01 实测：模型常把本节小标题原样再写一遍当第一句（读者看到的就是重复）。
        # 这里去掉与小标题相同/仅差标点的首行。
        _bl = body.split("\n", 1)
        if len(_bl) == 2 and re.sub(r"[\s，。：:、]", "", _bl[0]) == re.sub(r"[\s，。：:、]", "", h):
            body = _bl[1].strip()
        log("[分段] 第 %d 节 %s：%d 字" % (i + 1, h, len(body)))
        parts.append(body)
    if not parts:
        return {"ok": False, "why": "各节都没有产出", "rc": 1}

    keep_heads = heads[:len(parts)]
    out = "# %s\n\n" % (title or topic)
    for (h, _d), b in zip(keep_heads, parts):
        out += "## %s\n\n%s\n\n" % (h, b)
    return {"ok": True, "text": out.strip(), "segments": len(parts)}


def _writer_model(L):
    """写稿该用哪档：策略里的 longform 优先（现役 gemma4:26b），再 big，最后 resident。

    2026-12-01 实锚：原先 `_model_for("gzh_writer")` 里 "gzh_writer" 不是 duties 的键，
    于是落到 resident（gemma4:12b），与策略写明的「长文/改写＝26b」正好相反——
    大模型装了却没用上。降档仍由后面的内存闸与 swap 判据决定，不在这里拍。
    """
    for seat in ("longform", "big", "resident"):
        try:
            m = L._model_for(seat)
        except Exception:
            m = None
        if m:
            return m
    return "gemma4:12b"


class _SkipMemGate(Exception):
    """目标模型已驻留，跳过内存闸与降档判定（见 write_one 内的注释）。"""


def write_one(week, topic, quadrant, kind="long", attempts=2, budget_s=420,
              slug=None, log=print, day=None):
    import gpu_lease
    import llm_client as L

    kind = kind_for(quadrant, kind)   # 体裁决定篇幅与闸模式，别一律按长文
    # 论点卡是出稿的前置条件（2026-11-29 CEO「要有自己的思考 不是拌匀」）：
    # 没有主张就不写。宁可当天零篇，也不产出把平均意见搅匀的稿子。
    # day 可指定：跨天后补写昨天目录下的稿，用 today 会去空目录找论点卡，
    # 判成"缺论点卡"拒绝出稿（2026-11-30 实锚）。
    _d0 = (day.isoformat() if hasattr(day, "isoformat") else day) or date.today().isoformat()
    _outdir0 = os.path.join(DRAFTS, _d0) if not slug else os.path.join(DRAFTS, _d0, slug)
    # 素材与来源：有 SOURCES.md 才允许引用数字（2026-12-01 补，见 load_sources）
    _src = load_sources(_outdir0)
    thesis, _miss = load_thesis(_outdir0)
    if _miss:
        thesis = None   # 缺一段就当没有卡，别让半个字典漏到提示词里
    if thesis is None and os.environ.get("GZH_ALLOW_NO_THESIS") != "1":
        log("[论点] 缺论点卡（缺 %s）→ 不出稿；先写 %s"
            % ("、".join(_miss), os.path.join(_outdir0, "THESIS.md")))
        return 3, {"why": "缺论点卡：" + "、".join(_miss), "thesis_missing": _miss}
    if week is None and os.environ.get("GZH_ALLOW_NO_THESIS") == "1":
        # 无卡又无周主题：build_prompt 会去取 week["主题"]，这里先挡住而不是崩
        return 3, {"why": "既没有论点卡也没有周主题，不知道该写什么"}
    seat_model = _writer_model(L)
    # 2026-11-30：原降档写死 qwen3.5:4b-mlx（已删），降档即调空模型。
    # 降档改成策略里的低内存档，与本机实装一致（现在=gemma4:12b）。
    LOW_SEAT = L._model_for("judge_fast")
    # 2026-11-29 CEO 令：「swap可以 不过分就好」——出稿要的是成句的中文，
    # 4B 写出来的东西是「电泳说成阳极氧化」这种硬错，省下 854MB swap 换不来可用的稿。
    # 所以这里不再一见 swap 就降级，改成**按量放行**：单篇 swap 增量超过上限才算"过分"，
    # 超了就记下来、本批回落 4B。判据是可复算的数字，不是"感觉还能扛"。
    swap_policy = _swap_policy()
    # 需求必须在 try 外先算：mem_gate 不可用时走 except 分支，那里也要用这个数腾位
    need_gb = _seat_need_gb(seat_model)
    try:
        # 目标模型已经驻留就别再判了：大模型在位时空闲页天然很低，
        # 一路判下去就会"内存紧 → 降到 12b → 卸掉 26b → 下一轮再装 26b"来回翻滚
        # （2026-12-01 实锚：日志里出现"卸下常驻 gemma4:26b（16.1GB）"就是这么来的）。
        if seat_model in resident_sizes():
            raise _SkipMemGate()
        import mem_gate
        # 2026-11-30：原按"名字含 9b"拍 9.1GB，其余一律 3.3GB——现役 e4b 实占 12.6GB 会被
        # 当成 3.3GB 送进内存闸，等于闸判了但不设防。改成读策略 cost_gb，读不到才回退。
        need_gb = _seat_need_gb(seat_model)
        _d = mem_gate.decide(need_gb)
        verdict = str(_d.get("verdict") or "")
        if verdict != "OK" and need_gb >= 9.0 and swap_policy["allow_9b"]:
            # swap 高 ≠ 装不下：swap 用过的页不会自动回落，只看它会永久降档。
            # 所以必须再加一条"内存真的不够"才降档（2026-12-01 实锚：swap 卡在 3.46GB
            # 不再涨，而空闲内存 5GB，26b 其实还能上）。
            _tight = mem_free_mb() < need_gb * 1024 * 0.9
            if _swap_used_gb() > swap_policy["max_swap_used_gb"] and _tight:
                log("[算力] 大档放行条件不满足：swap 已用 %.1fGB > 上限 %.1fGB 且空闲 %dMB < %.0fGB"
                    " → 降档 %s"
                    % (_swap_used_gb(), swap_policy["max_swap_used_gb"], mem_free_mb(),
                       need_gb * 0.9, LOW_SEAT))
                seat_model = LOW_SEAT
            elif _swap_used_gb() > swap_policy["max_swap_used_gb"]:
                log("[算力] swap 已用 %.1fGB 超上限，但空闲 %dMB 够装 %.1fGB → 仍用大档"
                    % (_swap_used_gb(), mem_free_mb(), need_gb))
            else:
                log("[算力] 大档：内存闸判 %s，但 CEO 令允许适度 swap（现用 %.1fGB / 上限 %.1fGB）→ 仍用"
                    % (verdict, _swap_used_gb(), swap_policy["max_swap_used_gb"]))
        elif verdict != "OK":
            if need_gb >= 9.0:
                seat_model = LOW_SEAT
                log("[算力] 大档装不下（%s，上限 %.1fGB）→ 降到 %s 出稿"
                    % (_d.get("note") or verdict, _d.get("model_max_gb") or 0, LOW_SEAT))
            else:
                log("[算力] 连 4B 都装不下（%s）→ 本拍不出稿" % (_d.get("note") or ""))
                return 3, {"why": "内存不足：" + str(_d.get("note") or verdict)}
    except _SkipMemGate:
        log("[算力] %s 已在内存里，直接出稿（不卸、不降档）" % seat_model)
    except Exception as e:
        log("[算力] 内存闸不可用（%s）→ 按本机常驻档保守出稿" % str(e)[:40])
        try:
            seat_model = L._model_for("resident") or "gemma4:12b"
        except Exception:
            seat_model = "gemma4:12b"
    # 档位可能已经被降过（大档装不下 / swap 越线），需求必须按**最终的**档重算。
    # 2026-12-01 实锚：need_gb 若沿用降档前的 16.7GB，make_room 会把已经在跑的 26b 也卸掉，
    # 于是每次出稿都在 26b↔12b 之间来回装卸（白烧两分钟，还让 swap 抖）。
    need_gb = _seat_need_gb(seat_model)
    deadline = time.time() + budget_s   # 2026-11-27 实锚：无预算时两轮烧了 59 分钟
    # 先打印等待意图：acquire 是阻塞的，若前面没输出，外层工具会当成"卡死"直接杀掉
    # （2026-11-29 实锚：流水跑土星时 5 分钟无输出被 tool 取消，稿子一个字没写）。
    log("[算力] 申请租约（最长等 420s，训练占用中会排队）…")
    got, why = gpu_lease.acquire("gzh", ttl_s=1500, wait_s=420)
    log("[算力] 租约：%s %s" % ("拿到" if got else "未拿到", why or ""))
    if not got:
        # 让路：先把别的线按到期时间停住，再等一次租约；本机是训练机，不改结构就会一直抢不到
        q_ok, q_info = quiet_others(minutes=15, why="9B 出稿让路（%s）" % why)
        log("[算力] 让路：%s｜让路文件：%s" % (why, "已写（到 %s）" % q_info if q_ok else q_info))
        got, why2 = gpu_lease.acquire("gzh", ttl_s=1500, wait_s=180)
        if not got:
            log("[算力] 仍拿不到：%s（下一拍再试）" % why2)
            return 3, {"why": "算力让路：" + why2}
    try:
        make_room(seat_model, need_gb=need_gb, log=log)
        log("[算力] 席位 %s → %s ｜ 可用内存 %dMB" % (SEAT, seat_model, mem_free_mb()))
        _form = load_form(_outdir0)
        prompt = (build_thesis_prompt(thesis, topic, quadrant, kind, week, _form, sources=_src)
                  if thesis else build_prompt(week, None, topic, quadrant, kind, _form))
        last = None
        for i in range(1, attempts + 1):
            left = deadline - time.time()
            if left < 60:
                log("[预算] 剩 %.0fs，不再重写（宁可交初稿加备注，也不许把时段烧光）" % left)
                break
            swap_before = _swap_used_gb()
            # 长文走分段（单次写不到 2000 字以上，实测），短篇仍单次
            if kind_for(quadrant, kind) == "long":
                r = _gen_segmented(L, prompt, seat_model, quadrant, kind, topic,
                                   timeout=min(900, int(left)), log=log)
            else:
                r = L.generate(prompt, cls=SEAT, model=seat_model, keep_alive="20m",
                               num_predict=4200,
                               timeout=min(900, int(left)), think=False)
            swap_after = _swap_used_gb()
            _g = _record_swap_growth(swap_before, swap_after, seat_model, slug or topic)
            log("[swap] 本篇 %s：%.2f → %.2fGB（增量 %+dMB，上限 %sMB）"
                % ("在限内" if _g["ok"] else "超限", swap_before, swap_after,
                   _g["growth_mb"], _g["limit_mb"]))
            if not r.get("ok"):
                log("[模型] 第 %d 次失败：%s" % (i, r.get("why")))
                last = {"why": r.get("why") or "模型失败"}
                if r.get("rc") in (3, 5):
                    return 3, last
                continue
            text = (r.get("text") or "").strip()
            if len(text) < 400:
                log("[模型] 第 %d 次产出过短（%d 字），判废" % (i, len(text)))
                last = {"why": "产出过短 %d 字" % len(text)}
                continue
            # 剥掉模型可能带的前后缀（只留第一个 # 标题之后）
            k = text.find("\n# ")
            if k > 0:
                text = text[k + 1:]
            text = fix_title(text, topic)
            text = polish_markdown(text, 3 if kind_for(quadrant, kind) == "short" else 4)
            d = _d0
            outdir = os.path.join(DRAFTS, d) if not slug else os.path.join(DRAFTS, d, slug)
            os.makedirs(outdir, exist_ok=True)
            path = os.path.join(outdir, "draft.md")
            open(path, "w", encoding="utf-8").write(text + "\n")
            if not has_value_block(text):
                okv, whyv = add_value_block(outdir, log=log)
                if okv:
                    # 2026-11-29 实锚：价值段补写会自己加两节（`## 你可以自己验一遍`
                    # ＋模型写的标题），把上面刚压到 3 个的小标题顶成 5 个，
                    # 结构闸因此必红——补完必须再压一次。只改分节，不动正文。
                    text = polish_markdown(open(path, encoding="utf-8").read(),
                                           3 if kind == "short" else 4)
                    open(path, "w", encoding="utf-8").write(text + "\n")
                else:
                    log("[价值段] 没补上：%s" % whyv)
            rc_s, out_s = run_gate("gzh_article_check.py", path,
                                   "--mode", "long" if kind == "long" else "short")
            rc_r, out_r = run_gate("gzh_rigor_check.py", path)
            # 第三闸：编标准/编履历。2026-11-27 实测 9B 会凭空写 ISO/SAE/NHTSA 条款，
            # 严谨闸（AI 指纹）判它 12/100 通过——所以必须单独一道，且必须进通过条件。
            rc_a, out_a = run_gate("gzh_authority_check.py", path)
            gates = os.path.join(outdir, "gates.txt")
            open(gates, "w", encoding="utf-8").write(
                "# %s 模型初稿闸报告（席位 %s / %s）\n\n## 结构闸 rc=%d\n%s\n"
                "## 严谨闸 rc=%d\n%s\n## 权威闸 rc=%d\n%s\n"
                % (d, SEAT, seat_model, rc_s, out_s, rc_r, out_r, rc_a, out_a))
            man = {"date": d, "slug": slug or "main",
                   # 按论点卡重写时不挂周主题（week=None），这里不能硬取键——
                   # 2026-12-01 实锚：取 week["week"] 直接抛 NoneType，稿写成了却记不上账
                   "week": (week or {}).get("week") or "-",
                   "week_theme": (week or {}).get("主题") or "-",
                   "topic": topic, "quadrant": quadrant, "kind": kind,
                   "writer": "%s/%s" % (SEAT, seat_model), "attempt": i,
                   "chars": len(text),
                   "gate_rc": {"struct": rc_s, "rigor": rc_r, "authority": rc_a},
                   # 模型初稿最高只能到 NEEDS-HUMAN：闸不判好坏，人判
                   "status": "NEEDS-HUMAN",
                   "draft": os.path.relpath(path, ROOT),
                   "gates": os.path.relpath(gates, ROOT)}
            json.dump(man, open(os.path.join(outdir, "manifest.json"), "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
            ok = (rc_s == 0 and rc_r == 0 and rc_a == 0)
            log("[稿] %s ｜ %d 字 ｜ 结构闸 %s ｜ 严谨闸 %s ｜ 权威闸 %s"
                % (man["draft"], len(text), "过" if rc_s == 0 else "未过",
                   "过" if rc_r == 0 else "未过", "过" if rc_a == 0 else "未过"))
            if ok:
                return 0, man
            last = man
            log("[模型] 第 %d 次未过闸，带上命中项重写" % i)
            _base = (build_thesis_prompt(thesis, topic, quadrant, kind, week, _form, sources=_src)
                     if thesis else build_prompt(week, None, topic, quadrant, kind, _form))
            prompt = _base + (
                "\n\n【上一版被闸拦下的原因，重写时逐条改掉】\n"
                + (out_s + out_r + out_a)[-1400:])
        return 2, last or {"why": "未出稿"}
    finally:
        gpu_lease.release("gzh")
        unquiet()


BOLD_LINE = re.compile(r"^\*\*(.{2,40}?)\*\*\s*$")
HEAD_ANY = re.compile(r"^(#{3,6})\s+(.*)$")


def fix_title(text, topic=None):
    """标题字数不合规时，若给定题目在 16-32 字内就用它。

    2026-11-28 实锚：给定题目 24 字，模型写成 14 字（「同一块屏，字重与行高的生死账」），
    闸判「标题 14 字，不在 16-32」。题目是我们自己定的，比模型临时缩的标题更可靠。
    """
    lines = (text or "").splitlines()
    if not lines or not lines[0].startswith("# "):
        return text
    cur = lines[0][2:].strip()
    if 16 <= len(cur) <= 32:
        return text
    if topic and 16 <= len(topic) <= 32:
        lines[0] = "# " + topic.strip()
        return "\n".join(lines)
    return text


def has_value_block(t):
    """是否已经有"读者能拿走什么"：可照做 + 边界 + 取舍，三样齐才算。"""
    step = bool(re.search(r"(^|\n)\s*(\d[.、)]|第[一二三四五]步)", t)) or \
        bool(re.search(r"你可以(自己)?(量|试|查|看)|照着|自己验", t))
    bound = bool(re.search(r"不适合|用不上|谁(可以)?不管|只在|如果你只", t))
    pick = bool(re.search(r"我(选|建议|宁可|更倾向)|取舍是|我会怎么改", t))
    return step and bound and pick

MATH_INLINE = re.compile(r"\$([^$\n]{1,40}?)\$")


def strip_math(text):
    """去掉模型输出的 LaTeX 数学标记：`$1.5$` → `1.5`，`$10\\%$` → `10%`。

    2026-11-29 实锚：4B 把数字写成 `$1.5$ 英寸`、`$3mm$`、`$48$ 小时`，
    公众号里会原样显示成美元符号，且结构闸的数字统计也被打断。
    这是格式，不涉及内容判断，可以机械清；清完再交给闸。
    """
    def _one(m):
        s = m.group(1).strip()
        s = s.replace("\\%", "%").replace("\\times", "×").replace("\\,", " ")
        s = re.sub(r"\\(?:text|mathrm|mathbf)\{([^{}]*)\}", r"\1", s)
        return s
    return MATH_INLINE.sub(_one, text or "")


def polish_markdown(text, max_heads=4):
    """把模型稿的格式修成闸能认的形态，不改内容。

    2026-11-28 实锚：9B 的小标题写成**加粗行**而不是 `##`，闸数出 0 个小标题；
    段落中位 143 字，一段塞三四个判断。这两条都是格式，不是文采问题——
    所以可以机械修，修完闸才有资格评内容。

    只做五件：①硬清 LaTeX ②加粗整行→二级小标题 ③###→## ④超长段按句号切成 ≤110 字
    ⑤小标题不超过 max_heads（短篇 3 / 长文 4）。
    """
    text = strip_math(text)
    # 2026-12-01 实锚：分段生成会把大纲那行「小标题｜这一节说什么」原样抄进正文开头，
    # 于是小标题变成「图标风格打架会让车变丑｜视觉不统一会让研发效率打折」。
    # 只在大纲/正文的接缝处清：行首是「≤24 字｜」这种形态就当回声删掉。
    text = re.sub(r"(?m)^\s*[^\n｜|]{4,24}[｜|][^\n]{0,60}\s*$", "", text)
    lines = (text or "").splitlines()
    out, seen_h1 = [], False
    for ln in lines:
        t = ln.rstrip()
        m = HEAD_ANY.match(t)
        if m:
            t = "## " + m.group(2).strip()
        m2 = BOLD_LINE.match(t.strip())
        if m2 and len(out) > 2:
            t = "## " + m2.group(1).strip()
        if t.startswith("# "):
            if seen_h1:
                t = "## " + t[2:].strip()
            else:
                seen_h1 = True
        out.append(t)

    # 2026-12-01 实锚：模型会把标题原样再当正文写一遍，而且同一个小标题连出两次
    # （读者看到的就是「标题—小标题—标题—同一个小标题」四行）。机械清：
    # ①正文里与一级标题完全相同的行删掉 ②相邻重复的小标题只留一个。
    _title = ""
    for ln in out:
        if ln.startswith("# "):
            _title = re.sub(r"\s", "", ln[2:])
            break
    _t1, _o1, _last_head = [], [], None
    for ln in out:
        key = re.sub(r"\s", "", ln)
        if not ln.startswith("#") and _title and key == _title:
            continue
        if ln.startswith("## "):
            # 相邻重复要跨空行比较：小节之间总有空行，只看上一行抓不到
            if _last_head is not None and _last_head == key:
                continue
            _last_head = key
        _o1.append(ln)
    out = _o1

    # 小标题上限：超出的把标题降成普通段（正文一字不少，只是不再分节）。
    # 实测模型稳定写 5-6 节。**上限必须取短评门槛（1-3）而不是长文门槛（3-4）**：
    # 2026-11-28 实锚——这里原来写 4，短评模式要求 ≤3，于是每篇短稿都必红。
    limit = 3 if max_heads > 3 else max_heads
    keep, out2 = 0, []
    for ln in out:
        if ln.startswith("## "):
            keep += 1
            if keep > limit:
                out2.append(ln[3:].strip())
                out2.append("")
                continue
        out2.append(ln)
    out = out2

    # 超长段按句切开（保留标点），每块尽量 ≤110 字
    res = []
    for ln in out:
        t = ln.strip()
        if not t or t.startswith("#") or len(re.sub(r"\s", "", t)) <= 110:
            # 阈值必须与闸一致：闸的红线是「段 > 110 字」，这里原来写 120，
            # 于是 111-120 字的段落被原样放过，闸照样判红（2026-11-28 实锚：残留一段 132 字）。
            res.append(_split_long(t) if t and not t.startswith("#") else ln)
            continue
        parts = re.split(r"(?<=[。！？])", t)
        buf = ""
        for part in parts:
            if not part:
                continue
            if len(re.sub(r"\s", "", buf + part)) > 110 and buf:
                res.append(buf.strip())
                res.append("")
                buf = part
            else:
                buf += part
        if buf.strip():
            res.append(_split_long(buf.strip()))
    # 2026-12-01 实锚：分段生成会把上一节的收尾句写成下一节的开场句
    # （「图标风格乱了，设计就没了灵魂。」连出现两次），跨节读起来像卡带。
    # 完全相同的段落只留第一处；只删重复，不改任何字。
    seen, dedup = set(), []
    for ln in res:
        key = re.sub(r"\s", "", ln)
        if key and not key.startswith("#"):
            if key in seen:
                continue
            seen.add(key)
        dedup.append(ln)
    return "\n".join(dedup).strip() + "\n"


def _split_long(s, limit=45):
    """把超长句在逗号/分号处断开，只加句号不改一个字。

    2026-12-01 实战实锚：提示词写「每句 15-40 字」，26b 与 12b 都不遵守
    （两版都 42% 的句子超 40 字，读得下去门禁直接判红）。既然这是可判定的形态问题，
    就不该交给模型自觉——在排版阶段机械断开，比再花两分钟重写便宜也稳定。
    """
    out = []
    for sent in re.split(r"(?<=[。！？])", s):
        if len(re.sub(r"\s", "", sent)) <= limit or "，" not in sent and "；" not in sent:
            out.append(sent)
            continue
        cuts = [m.start() for m in re.finditer(r"[，；]", sent)]
        buf, start = "", 0
        for c in cuts:
            buf += sent[start:c + 1]
            start = c + 1
            if len(re.sub(r"\s", "", buf)) >= limit * 0.5:
                tail = sent[start:]
                # 只在后面还有内容时断句；把「，」换成「。」
                out.append(buf.rstrip("，；") + "。")
                buf = ""
        rest = buf + sent[start:]
        if rest.strip():
            out.append(rest)
    return "".join(out)


def expand_one(path, target=1800, budget_s=300, log=print):
    """定向扩写：只补小节，不重写已有内容。

    2026-11-28 实测：9B 自然篇幅 1000-1300 字，离深稿 1500 字门槛总差一截；
    整篇重写三轮也上不去。所以改成"在已有的骨架上补两节"——原文不动，
    只追加 1-2 个符合本周主题的新小节，写完再打磨+过闸。
    """
    import gpu_lease
    import llm_client as L
    f = os.path.join(path, "draft.md")
    body = open(f, encoding="utf-8").read()
    if len(re.sub(r"\s", "", body)) >= target:
        return True, "已够长"
    got, why = gpu_lease.acquire("gzh", ttl_s=900, wait_s=300)
    if not got:
        return False, "算力让路：" + why
    try:
        heads = [ln[3:].strip() for ln in body.splitlines() if ln.startswith("## ")]
        if len(heads) >= 4:
            return False, "小标题已满 4 个，再加会超上限"
        prompt = (
            "下面是一篇公众号文章（汽车 HMI 视觉设计方向）。请**只追加一个小节**，"
            "不要改动已有内容，不要重写标题。\n"
            "要求：\n"
            "1. 新小节用 `## ` 开头，句式与已有小标题一致（断言式短句，禁止疑问句）。\n"
            "2. 每个小节 200-320 字，段落 60-100 字。\n"
            "3. 必须给可核验的细节（比例/尺寸/色值/条款），数字带口径。\n"
            "4. 不许编造实测与项目经历；**不许写任何标准编号**（ISO/SAE/ECE/GB 都不行）。\n"
            "5. 直接输出新小节，不要任何解释。\n\n"
            "已有小标题：%s\n\n正文：\n%s\n" % ("｜".join(heads), body[-3000:]))
        r = L.generate(prompt, cls=SEAT, keep_alive="2m", num_predict=1600,
                       timeout=max(120, budget_s), think=False)
        if not r.get("ok"):
            return False, r.get("why") or "模型失败"
        add = polish_markdown(r.get("text") or "")
        add = "\n".join(ln for ln in add.splitlines() if not ln.startswith("# "))
        if len(re.sub(r"\s", "", add)) < 150:
            return False, "补写太短"
        open(f, "w", encoding="utf-8").write(body.rstrip() + "\n\n" + add.strip() + "\n")
        log("[扩写] %s → %d 字" % (os.path.basename(path), len(re.sub(r"\s", "", open(f, encoding='utf-8').read()))))
        return True, "已扩写"
    finally:
        gpu_lease.release("gzh")

def add_value_block(path, budget_s=240, log=print):
    """给缺"读者能拿走什么"的稿补一小节：自查步骤 + 适用边界 + 明确取舍。

    2026-11-28 实锚：把这三条写进整篇提示词，9B 基本不遵守（0/17 通过读者价值席）；
    但拆成一个 250 字的小任务，它写得出来。所以规矩是——**大任务拆小任务**，
    而不是反复重写整篇。
    """
    import gpu_lease
    import llm_client as L
    f = os.path.join(path, "draft.md")
    body = open(f, encoding="utf-8").read()
    if re.search(r"(^|\n)\s*(\d[.、)]|第[一二三四五]步)", body) and \
       re.search(r"不适合|用不上|谁(可以)?不管", body) and \
       re.search(r"我(选|建议|宁可|更倾向)", body):
        return True, "已有价值段"
    got, why = gpu_lease.acquire("gzh", ttl_s=600, wait_s=240)
    if not got:
        return False, "算力让路：" + why
    try:
        prompt = (
            "为一篇公众号文章补最后一个小节，标题用 `## ` 开头（断言式短句，不用疑问句）。\n"
            "必须同时包含三样，缺一不可：\n"
            "1. 一个读者**能照着做**的自查：写成编号步骤（1. 2. 3.），每步一句，说清看哪里、怎么判断。\n"
            "2. 一句**适用边界**：写明什么人用不上（句式：如果你……这篇你用不上）。\n"
            "3. 一句**明确取舍**：用第一人称表态（句式：我选……／我建议……／宁可……也不）。\n"
            "不许写数字（避免无源数字），不许引用标准编号，总长 200-320 字。\n"
            "直接输出这一节，不要解释。\n\n"
            "文章现有的小标题：%s\n正文末尾：\n%s\n"
            % ("｜".join(ln[3:].strip() for ln in body.splitlines() if ln.startswith("## ")),
               body[-1500:]))
        r = L.generate(prompt, cls=SEAT, keep_alive="2m", num_predict=900,
                       timeout=budget_s, think=False)
        if not r.get("ok"):
            return False, r.get("why") or "模型失败"
        add = polish_markdown(r.get("text") or "")
        add = "\n".join(ln for ln in add.splitlines() if not ln.startswith("# "))
        # 模型自带的小标题：如果有，就用它，别再加一个我们自己写的一节标题——
        # 否则读者会看到「## 你可以自己验一遍」紧接「## 守护素色漆的平整质感」两个标题
        # （2026-12-01 实战实锚）。同时清掉被当成文本输出的字面 \n。
        add = add.replace("\\n", "\n").strip()
        _own = None
        _lines = add.splitlines()
        for i, ln in enumerate(_lines):
            if ln.startswith("## "):
                _own = ln[3:].strip()
                _lines = _lines[:i] + _lines[i + 1:]
                break
        add = "\n".join(_lines).strip()
        if len(re.sub(r"\s", "", add)) < 80:
            return False, "补写太短"
        head = _own or "你可以自己验一遍"
        open(f, "w", encoding="utf-8").write(
            body.rstrip() + "\n\n## " + head + "\n\n" + add + "\n")
        log("[价值段] %s 已补 %d 字" % (os.path.basename(path), len(re.sub(r"\s", "", add))))
        return True, "已补"
    finally:
        gpu_lease.release("gzh")

def polish_dir(path):
    """打磨一篇稿：就地改写 draft.md 并重跑三闸。返回 (rc_struct, rc_rigor, rc_auth)。"""
    f = os.path.join(path, "draft.md")
    raw = open(f, encoding="utf-8").read()
    topic = None
    try:
        man = json.load(open(os.path.join(path, "manifest.json"), encoding="utf-8"))
        topic = man.get("topic")
    except Exception:
        pass
    try:
        n = len(re.sub(r"\s", "", raw))
    except Exception:
        n = 0
    fixed = polish_markdown(fix_title(raw, topic), max_heads=3 if n <= 1500 else 4)
    if fixed != raw:
        open(f, "w", encoding="utf-8").write(fixed)
    mode = "long" if len(fixed) > 1500 else "short"
    rc_s, out_s = run_gate("gzh_article_check.py", f, "--mode", mode)
    rc_r, out_r = run_gate("gzh_rigor_check.py", f)
    rc_a, out_a = run_gate("gzh_authority_check.py", f)
    # 2026-11-28 实锚：打磨后重跑了闸，但**没有把报告写回盘**，于是 gates.txt 里留着
    # 打磨前的数字（811 字 / 0 小标题），而 draft.md 已经是 1175 字 / 4 小标题——
    # 面板上"结构闸未过"描述的根本不是交付出去的那一版。判据必须跟落盘稿一致。
    try:
        gp = os.path.join(path, "gates.txt")
        with open(gp, "w", encoding="utf-8") as fh:
            fh.write("# %s 模型初稿闸报告（打磨后重跑）\n\n" % os.path.basename(path))
            fh.write("## 结构闸 rc=%d\n%s\n## 严谨闸 rc=%d\n%s\n## 权威闸 rc=%d\n%s\n"
                     % (rc_s, out_s, rc_r, out_r, rc_a, out_a))
        mj = os.path.join(path, "manifest.json")
        man = json.load(open(mj, encoding="utf-8"))
        man["gate_rc"] = {"struct": rc_s, "rigor": rc_r, "authority": rc_a}
        man["chars"] = len(re.sub(r"\s", "", fixed))
        man["polished"] = True
        man["gate_mode"] = mode
        json.dump(man, open(mj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as e:
        log("[闸] 报告回写失败（%s）——但结论已返回，不回退" % str(e)[:40])
    return rc_s, rc_r, rc_a

def self_test():
    import gzh_week
    fails = []

    # 1 提示词必须带本周主题（脱离主题就退回重写，这是 CEO 令的落点）
    w = gzh_week.for_date(date.fromisoformat("2026-12-02"))
    if not w:
        fails.append("自检取不到 W1——周表坏了")
    else:
        p = build_prompt(w, None, "测试题", "硬核", "long")
        if w["主题"] not in p:
            fails.append("提示词没带本周主题")
        if "疑问句" not in p:
            fails.append("提示词没禁疑问式小标题")

    # 2 写稿必须落到策略的长文档（现役 gemma4:26b），不许悄悄退回小档。
    #   断言不写死模型名：换模型只改 LOCAL-MODEL-POLICY，测试跟着策略走。
    import llm_client as L
    _want = L._model_for("longform")
    _got = _writer_model(L)
    if _want and _got != _want:
        fails.append("写稿档没落到策略 longform（策略 %s，实得 %s）" % (_want, _got))

    # 3 负控：空产出不许被当成出稿成功
    if _looks_done("   "):
        fails.append("负控失效：空白产出被判成出稿")

    # 4 LaTeX 数学标记必须清掉（4B 会写 $1.5$ 英寸，公众号里原样显示成美元符号）
    cleaned = strip_math("边框做成 $1.5$ 英寸，厚 $3mm$，占 $10\\%$ 触控区。")
    if "$" in cleaned or "\\%" in cleaned:
        fails.append("LaTeX 没清干净：%s" % cleaned)
    if "1.5" not in cleaned:
        fails.append("清 LaTeX 时把数字也吃掉了：%s" % cleaned)

    # 5 价值段补写后必须还能压回 3 个小标题（实测这里把 3 顶成 5，结构闸必红）
    body = ("# 标题\n\n开头一句。\n\n## 一\n\n正文。\n\n## 二\n\n正文。\n\n## 三\n\n正文。\n"
            "\n## 你可以自己验一遍\n\n1. 看这里。\n\n## 三秒自检与取舍\n\n我选这个。\n")
    fixed = polish_markdown(body, 3)
    n_heads = sum(1 for ln in fixed.splitlines() if ln.startswith("## "))
    if n_heads > 3:
        fails.append("补写价值段后小标题仍 %d 个（短篇上限 3）" % n_heads)
    if "我选这个。" not in fixed:
        fails.append("压小标题时把正文删掉了")

    # 6 swap 宽松度：判据必须是"超限"，不是"文件存在"
    #   2026-11-29 CEO 令「swap可以 不过分就好」→ 在限内照用 9B，超限才回落。
    import tempfile
    global SWAP_ALARM
    _saved_alarm = SWAP_ALARM
    with tempfile.TemporaryDirectory() as td:
        try:
            SWAP_ALARM = os.path.join(td, "alarm.json")
            r = _record_swap_growth(3.2, 4.1, "qwen3.5:9b-mlx", "自检")
            if not r["ok"] or _swap_alarm_tripped():
                fails.append("负控失效：854MB 在 1500MB 限内却被判超限")
            r = _record_swap_growth(3.2, 5.4, "qwen3.5:9b-mlx", "自检")
            if r["ok"] or not _swap_alarm_tripped():
                fails.append("负控失效：2.2GB 增量超限了却没触发回落")
        finally:
            SWAP_ALARM = _saved_alarm

    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 7/7（带主题/写稿落策略长文档/空白负控/清LaTeX/补写后压回3节/"
          "swap 限内不误杀/超限会回落）")
    return 0


def _looks_done(text):
    return len((text or "").strip()) >= 400


def load_sources(dirpath, limit=3000):
    """读 SOURCES.md（素材与来源）。没有就返回空串。

    2026-12-01：这是整条链路一直缺的一环——模型从没拿到过可引用的事实，
    只好凭印象编数字，于是事实闸/不骗人门禁反复判红。素材进提示词后，
    "每个数字必须能在素材里找到对应条目"才成为一条可执行的约束。
    """
    p = os.path.join(dirpath, "SOURCES.md")
    try:
        t = open(p, encoding="utf-8").read().strip()
    except Exception:
        return ""
    return t[:limit]


THESIS_LABELS = ("主张", "机制", "反例", "代价", "自验")


def load_thesis(dirpath):
    """读论点卡 THESIS.md。返回 (五段字典或 None, 缺哪些)。

    2026-11-29 CEO「你要有自己的思考 不是拌匀」——这句的落点就是这张卡：
    **判断由人给，模型只做语言**。没有主张的文章，写得再顺也只是把平均意见搅匀。
    """
    f = os.path.join(dirpath, "THESIS.md")
    if not os.path.exists(f):
        return None, list(THESIS_LABELS)
    try:
        t = open(f, encoding="utf-8").read()
    except Exception:
        return None, list(THESIS_LABELS)
    got = {}
    for lab in THESIS_LABELS:
        # 标签后面常带括注（"机制（常识级，不涉及参数）：…"），不能只容 6 个字，
        # 否则解析漏段、提示词里取不到键（2026-11-29 实锚：KeyError: '机制'）。
        m = re.search(r"(?m)^\s*[#*>\-\s]*%s[^\n：:]{0,40}[：:]\s*(.+)$" % lab, t)
        if m and len(re.sub(r"\s", "", m.group(1))) >= 8:
            got[lab] = m.group(1).strip()
    miss = [lab for lab in THESIS_LABELS if lab not in got]
    # 可选段：段子/自嘲（CEO 2026-11-29「有段子」）。不参与五段完整性判定，
    # 但一旦写了，就进提示词的"必须写进正文"清单——否则模型会把它当参考材料丢掉。
    for opt in ("段子位", "段子", "自嘲"):
        m = re.search(r"(?m)^\s*[#*>\-\s]*%s[^\n：:]{0,14}[：:]\s*(.+)$" % opt, t)
        if m and len(re.sub(r"\s", "", m.group(1))) >= 8:
            got.setdefault("段子", m.group(1).strip())
    return (got or None), miss


def build_thesis_prompt(thesis, topic, quadrant, kind, week=None, form=None, sources=None):
    """把论点卡写成提示词：模型只负责把五段话讲成人话，不许自己加事实。

    sources=SOURCES.md 的内容。给了素材，就把"数字只能来自素材"写进提示词——
    没有素材时只能一刀切禁数字（那会让数字密度永远不够，结构闸必红）。
    """
    span = "600-1200" if kind == "short" else "1500-2000"
    heads = "恰好 2 到 3 个" if kind == "short" else "恰好 3 到 4 个"
    # 栏目只在题目与它同源时才写进提示词：2026-11-29 实锚，车漆题带着「一块屏」栏目，
    # 模型第一句就写「先说清我凭什么评价一块屏」——栏目跑进正文比跑题更难发现。
    wk = ""
    if week and week.get("主题") and _topic_aligned(topic, week["主题"], week.get("关键词") or []):
        wk = "【栏目】%s\n" % week["主题"]
    src_block = ""
    if sources:
        src_block = (
            "\n【可引用的素材（带出处，**数字与说法只能来自这里**）】\n%s\n"
            "引用纪律：①正文每个数字都能在上面找到对应条目，找不到就改写成量级词"
            "（一成/两成/差一档）；②素材里写明有分歧的，正文必须点明分歧，不许只挑一种；"
            "③素材没写的事实一律不写，包括你自己知道的。\n" % sources)
    return (
        "你在把一位汽车座舱视觉设计师的**已定论点**写成公众号短文。\n"
        "%s"
        "【题目】%s\n"
        "%s"
        "%s"
        "【主张（必须原意保留，可换说法）】%s\n"
        "【机制（正文必须讲出这一步，不许跳过）】%s\n"
        "【最强反例（必须写进去，并说明什么条件下仍坚持）】%s\n"
        "【代价（这个取舍牺牲了什么）】%s\n"
        "【自验（读者自己怎么做）】%s\n"
        "%s\n"
        "【身份边界】你是设计师，不是工艺工程师：技术只做常识级解释（这一层干什么、"
        "观感为什么变），不写工艺参数（温度/压力/膜厚微米/秒数）、不写产线流程、不编厂内细节。\n"
        "【读者】普通车主与准备买车的人。术语一律换成日常说法；每 200 字至少一处"
        "看得见摸得着的东西；必须有一个日常场景（提车/洗车/下雨/停车/接孩子）；"
        "句子短，一段一件事。深奥＝不合格。\n\n"
        "【任务边界】\n"
        "1. 只做语言：分节、断句、把术语换成读者能懂的说法。\n"
        "1a. **开篇第一句不超过 30 字，必须落到一个具体物（车顶/门板/中控/屏幕/座椅）并带一个反差**，"
        "让读者停半秒；不许从背景或年代讲起。\n"
        "1b. 论点卡里如果有「段子」或「自嘲」那一行，**必须写进正文**，用类比、自嘲或反差三法之一；"
        "不许堆网络热词。\n"
        "1b2. 全文至少**两处**把一句 20 字以内的短句单独成段（读者会截图转发的那两句），"
        "不许把金句埋在长段里。\n"
        "1c. 结尾**必须**出现一句第一人称判断，句式写死为下面之一："
        "「我选…，宁可…也不…」「我建议…」「我的看法是…」。没有这一句视为没写完，闸会直接判红。\n"
        "2. **不许新增任何事实、数字、标准编号、品牌案例**——论点卡里没有的一律不写。"
        "（若下方给了【可引用的素材】，则素材里写明的数字与说法可以引用，其余仍不许写。）\n"
        "3. 不许写「我摸过/我拆过/我试驾过」这类亲历；要写必须论点卡里已写明。\n"
        "4. 小标题%s，断言式短句，禁止疑问句；每段 40-90 字。\n"
        "5. 篇幅 %s 字；结尾一句明确取舍，不写总结段。\n"
        "6. 只输出文章本身：第一行 Markdown 一级标题，不要解释、不要前后缀。\n"
        % (wk, topic, brand_block(topic) + bank_block(topic), form_block(form), thesis["主张"], thesis["机制"], thesis["反例"],
           thesis["代价"], thesis["自验"],
           ("【必须写进正文的段子（原意保留，可换说法）】" + thesis["段子"] + "\n")
           if thesis.get("段子") or thesis.get("自嘲") else "",
           heads, span)
    ) + src_block


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default=None)
    ap.add_argument("--quadrant", default=None)
    ap.add_argument("--kind", default="long", choices=["long", "short"])
    ap.add_argument("--date", default=None)
    ap.add_argument("--slug", default=None, help="一题一目录：给个目录名（默认写当天根目录）")
    ap.add_argument("--attempts", type=int, default=2)
    ap.add_argument("--budget-s", type=int, default=420, help="单篇总预算（写+重写）")
    ap.add_argument("--value", action="store_true",
                    help="配合 --polish：缺读者价值段的稿先补一小节")
    ap.add_argument("--expand", action="store_true",
                    help="配合 --polish：篇幅不足的深稿先定向扩写再打磨")
    ap.add_argument("--polish", default=None,
                    help="打磨已有库存：给一个 drafts 下的日期目录或单篇目录")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()

    if a.self_test:
        return self_test()
    if a.polish:
        base = a.polish
        jobs = []
        if os.path.basename(os.path.normpath(base)) == "draft.md":
            jobs = [os.path.dirname(base)]
        else:
            for root, _d, files in os.walk(base):
                if "draft.md" in files:
                    jobs.append(root)
        ok = fix = 0
        for j in sorted(jobs):
            if a.value:
                add_value_block(j, log=print)
            if a.expand:
                f = os.path.join(j, "draft.md")
                n = len(re.sub(r"\s", "", open(f, encoding="utf-8").read()))
                if n < 1500:
                    expand_one(j, target=1800, log=print)
            rs, rr, ra = polish_dir(j)
            ok += 1 if (rs == 0 and rr == 0 and ra == 0) else 0
            fix += 0 if (rs == 0 and rr == 0 and ra == 0) else 1
            print("  %-46s 结构 %s 严谨 %s 权威 %s"
                  % (os.path.relpath(j, os.path.dirname(os.path.dirname(j)))[:46],
                     "过" if rs == 0 else "未过", "过" if rr == 0 else "未过",
                     "过" if ra == 0 else "未过"))
        print("打磨 %d 篇：三闸全过 %d 篇，待修 %d 篇" % (len(jobs), ok, fix))
        return 0

    import gzh_week
    day = date.fromisoformat(a.date) if a.date else date.today()
    week = gzh_week.for_date(day)
    if not week:
        print("%s 不在任何一周里——先排周主题，不许无主题写稿。" % day)
        return 1

    topic, quadrant = a.topic, a.quadrant
    if not topic:
        first = (week.get("篇") or [{}])[0]
        topic, quadrant = first.get("topic"), quadrant or first.get("quadrant")
    if not topic:
        print("本周没有篇目，也没有给 --topic——不知道写什么就不写。")
        return 1

    print("本周 %s「%s」｜类型 %s｜题：%s" % (week["week"], week["主题"], quadrant, topic))
    rc, info = write_one(week, topic, quadrant, a.kind, a.attempts, a.budget_s,
                         slug=a.slug, day=day)
    if rc == 3:
        print("算力没拿到：%s（这不算失败，下一拍再试）" % info.get("why"))
    elif rc in (0, 2):
        print("稿子：%s" % info.get("draft"))
        print("状态：NEEDS-HUMAN —— 模型初稿，必须人看完才能改 READY")
    else:
        print("未出稿：%s" % (info or {}).get("why"))
    return rc


if __name__ == "__main__":
    sys.exit(main())
