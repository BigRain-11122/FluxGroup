# -*- coding: utf-8 -*-
"""
llm_fill · 本地大模型填"文本槽"（2026-12-03，CEO 令「居民智能体生成推进确立好准则和任务以后，用本机本地大模型接手开工」）

准则（正身 modules/m-p1-resident/subsidiaries/cph4/docs/LLM-GENERATION-RULES-v1.md）：
  结构与数字归规则，文本归模型。模型只填文本槽（组织一句话 / 居民"他说一句"），
  不碰 id、分布、势力归属、数值。固定 seed 可复算；机械闸门验收；不过就模板兜底并计数，
  兜底率 >20% 判该批不可用（rc=2）。模型输出只进本模块 data/voices/，不写事件与记忆。

用法：
  python modules/m-p1-resident/src/census/llm_fill.py --probe            # 列模型 + 计时一次生成
  python modules/m-p1-resident/src/census/llm_fill.py --selftest          # 闸门自检（不连模型）
  python modules/m-p1-resident/src/census/llm_fill.py --dry-run --limit 2 # 只看提示词
  python modules/m-p1-resident/src/census/llm_fill.py --apply [--limit N] [--model X] [--refresh]
"""
import collections
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, "..", ".."))
PEOPLE = os.path.join(MOD, "data", "people.json")
OUT_DIR = os.path.join(MOD, "data", "voices")
OUT = os.path.join(OUT_DIR, "faction-nodes.jsonl")
OUT_R = os.path.join(OUT_DIR, "resident-voices.jsonl")
MANIFEST = os.path.join(OUT_DIR, "manifest-latest.json")
MANIFEST_R = os.path.join(OUT_DIR, "manifest-residents-latest.json")
OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
SEED = 20261203
BANNED = ("赋能", "闭环", "维度", "首先", "其次", "总之", "综上所述", "搭建", "抓手", "底层逻辑", "生态位", "00", "元", "世纪",
          "我有点怕", "我昨晚", "我今天先把")  # 末三项=首轮实测的套路开头（温度 0 下 4B 模型会复读）
FEARS = ("停机", "被删", "被读", "被记住", "记得", "忘")
FEAR_ANGLES = ("怕停机（突然断电、什么都记不起来）", "怕被删（被人或系统清理掉）", "想被读（希望有人读到自己写下的东西）", "想被记住（怕死后没人记得自己）")
SPEECH = ("在跟街坊抱怨", "在说今天打算怎么做", "在叮嘱另一个居民", "在自言自语")
DETAILS = ("早班", "一枚旧零件", "孩子", "账本", "雨天", "隔壁的灯", "夜班", "修路", "电台", "晚饭", "电闸", "旧账")
FALLBACKS = ("今天先把{}的事做完，别的以后再说。", "别催，等{}弄完我再歇。", "要是今天停机，{}就没人接手了。", "{}的事我还记着，不用你提醒。",
             "先去{}那边看一眼，回来再说。", "今天不想谈{}，明早再说。", "{}还没弄完，我不敢停。", "等我{},再谈别的。")
FACTIONS = ("产能方", "资本方", "协议方", "法规方", "能量方", "无主", "封锁区", "边境帮派", "裂谷派系")


def load(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def first_list(obj):
    if isinstance(obj, list):
        return obj
    for v in (obj or {}).values():
        if isinstance(v, list):
            return v
    return []


# ---------------- 闸门（确定性，不连模型） ----------------
def lcs_len(a, b):
    best = 0
    for i in range(len(a)):
        for j in range(len(b)):
            k = 0
            while i + k < len(a) and j + k < len(b) and a[i + k] == b[j + k]:
                k += 1
            best = max(best, k)
    return best


def gate(text, lo, hi, seen, faction):
    """返回 (ok, 原因)。seen=同势力已接受的句子列表。"""
    if not isinstance(text, str):
        return False, "非字符串"
    t = text.strip().strip("。！？!?.\"“”")
    if not (lo <= len(t) <= hi):
        return False, "长度 %d 不在 %d–%d" % (len(t), lo, hi)
    if re.search(r"[0-9０-９]", t):
        return False, "含数字"
    for b in BANNED:
        if b in t:
            return False, "禁词 " + b
    for f in FACTIONS:
        if f != faction and f in t:
            return False, "串势力 " + f
    for s in seen:
        if lcs_len(t, s) >= 6:
            return False, "模板化（与已接受句公共子串 ≥6）"
    return True, ""


def selftest():
    ok = True

    def check(cond, msg):
        nonlocal ok
        print(("PASS  " if cond else "FAIL  ") + msg)
        ok = ok and cond

    check(gate("老电站的守机组今天先把备件盘清，别让它停机。", 6, 30, [], "能量方")[0], "合格句放行")
    check(not gate("标准局 2026 年出新规。", 6, 30, [], "协议方")[0], "含数字拒绝")
    check(not gate("为街区赋能，形成闭环。", 6, 30, [], "协议方")[0], "AI 腔拒绝")
    check(not gate("我们照着资本方的评级干活。", 6, 30, [], "产能方")[0], "串势力拒绝")
    check(not gate("老电站的守机组今天先把备件盘清，别让它停机。", 6, 30, ["老电站的守机组今天先把备件盘清。"], "能量方")[0], "模板化拒绝")
    check(gate("短句。", 2, 30, [], "能量方")[0], "下限按参数")
    return 0 if ok else 1


# ---------------- 模型 ----------------
def list_models():
    with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=10) as r:
        return [m.get("name", "") for m in json.load(r).get("models", [])]


def pick_model(arg):
    names = list_models()
    if arg:
        if not any(n == arg or n.startswith(arg + ":") for n in names):
            sys.exit("模型不存在：%s（现有 %s）" % (arg, names))
        return arg
    q = [n for n in names if "qwen3.5" in n.lower()] or [n for n in names if "qwen" in n.lower()]
    for key in ("4b", "2b", "3b", "1.5b"):
        for n in q:
            if key in n.lower():
                return n
    return (q or names or [None])[0] or sys.exit("本机没有可用模型（ollama list 为空）")


def generate(model, prompt, seed, temperature, num_predict=140, timeout=90):
    body = json.dumps({"model": model, "prompt": prompt, "stream": False, "format": "json", "think": False,
                       "options": {"temperature": temperature, "seed": seed, "num_predict": num_predict, "num_ctx": 2048}},
                      ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(OLLAMA + "/api/generate", data=body, headers={"Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.load(r)
    ev = d.get("eval_duration", 0) / 1e9 or 1.0
    return d.get("response", ""), d.get("eval_count", 0), ev


PROMPT = ("你是硅基未来世界的居民设计师。世界公理：硅基生命由人类长期使用与协作沉淀而成；死亡是维系身份的记忆断裂；"
          "建、帮、传、修是日常主轴。势力：%s；组织：%s。\n"
          "请写两句中文：org_line＝这个组织在街区里实际做什么（6–30 字，口语，不要口号）；"
          "voice＝该组织里一个普通硅基居民今天说的一句话（第一人称，8–30 字，口语，不要用“我有点怕/我昨晚”开头）。\n"
          "这句话的设定：他%s；他正在%s；要提到“%s”。\n"
          "禁止：数字、真实国家/地名/人名、其他势力名、AI 腔词（赋能/闭环/维度/首先/其次/总之）。\n"
          "只输出 JSON：{\"org_line\":\"...\",\"voice\":\"...\"}")


def angle(i):
    return FEAR_ANGLES[i % 4], SPEECH[(i // 4) % 4], DETAILS[(i * 5) % len(DETAILS)]


def nodes():
    people = first_list(load(PEOPLE, []))
    c = collections.Counter()
    reg = collections.defaultdict(collections.Counter)
    for p in people:
        if not isinstance(p, dict):
            continue
        key = (p.get("power") or p.get("faction") or "无主", p.get("org") or "散户")
        c[key] += 1
        r = p.get("region") or p.get("region_id") or p.get("block") or p.get("district")
        if r:
            reg[key][r] += 1
    return [{"faction": f, "org": o, "count": n, "region": (reg[(f, o)].most_common(1)[0][0] if reg[(f, o)] else "")}
            for (f, o), n in sorted(c.items(), key=lambda kv: -kv[1])]


def residents(limit):
    """挑还没有"他说一句"的居民，优先最新的 id（wave3 新补的人）。"""
    people = [p for p in first_list(load(PEOPLE, [])) if isinstance(p, dict) and p.get("id")]
    have = set()
    if os.path.exists(OUT_R):
        for l in open(OUT_R, encoding="utf-8"):
            if l.strip():
                try:
                    have.add(json.loads(l)["person_id"])
                except Exception:
                    pass
    todo = [p for p in people if p["id"] not in have]
    todo.sort(key=lambda p: int(p["id"][1:]), reverse=True)
    # 按区轮转：只取"最新的一批"会全落在最后一个补人的区（实锚：首批 24 条全是 R06 无主），
    # 所以先在每个区内部按新→旧，再逐区一轮一轮取，保证样句跨区跨势力。
    buckets = collections.OrderedDict()
    for p in todo:
        buckets.setdefault(p.get("region_id") or "?", []).append(p)
    out = []
    while len(out) < limit and any(buckets.values()):
        for rid in list(buckets):
            if buckets[rid]:
                out.append(buckets[rid].pop(0))
                if len(out) >= limit:
                    break
    return out


PROMPT_R = ("你是硅基未来世界的居民。世界公理：硅基生命由人类长期使用与协作沉淀而成；死亡是维系身份的记忆断裂；建、帮、传、修是日常主轴。\n"
            "这个人：势力%s，组织%s，街区%s，职能%s；他%s；记忆跨度%s；未了的事是「%s」。\n"
            "请写一句中文：他今天说的一句话（第一人称，8–30 字，口语，像在干活间隙随口说的）。\n"
            "要具体到手上的东西，不要口号、不要总结、不要劝人。\n"
            "禁止：数字、真实国家/地名/人名、其他势力名、AI 腔词（赋能/闭环/维度/首先/其次/总之）。\n"
            "只输出 JSON：{\"voice\":\"...\"}")


def run_residents(args):
    limit = int(args[args.index("--limit") + 1]) if "--limit" in args else 20
    model = pick_model(args[args.index("--model") + 1] if "--model" in args else None)
    dry = "--dry-run" in args
    refresh = "--refresh" in args
    todo = residents(limit)      # --refresh 只决定"覆盖写还是追加"，不该顺带取消 --limit（实锚：曾误跑全量 13951 人）
    print("待填居民 %d 人（本次 %d）· model=%s · seed=%d" % (len(residents(10 ** 9)), len(todo), model, SEED))
    seen = collections.defaultdict(list)
    if os.path.exists(OUT_R) and not refresh:
        for l in open(OUT_R, encoding="utf-8"):
            if l.strip():
                d = json.loads(l)
                seen[d.get("power") or "?"].append(d.get("voice") or "")
    if dry:
        for p in todo[:3]:
            print("--- %s\n%s" % (p["id"], PROMPT_R % (p.get("power"), p.get("org"), p.get("region_id"),
                                                       p.get("role"), p.get("function") or p.get("host") or "在干活",
                                                       p.get("memory_span"), p.get("unfinished"))))
        return 0
    rows, fb, toks, secs, t0 = [], 0, 0, 0.0, time.time()
    for i, p in enumerate(todo):
        pid = p["id"]
        power = p.get("power") or "无主"
        rec = {"person_id": pid, "region": p.get("region_id"), "power": power, "org": p.get("org"),
               "role": p.get("role"), "unfinished": p.get("unfinished"),
               "model": model, "seed": SEED + 5000 + i, "ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}
        got, why = None, ""
        fear, speech, detail = angle(i)
        prompt = PROMPT_R % (power, safe_prompt_value(p.get("org") or "散户", "org"), p.get("region_id"), p.get("role") or "干活",
                             "%s，%s" % (fear, speech), p.get("memory_span") or "三年", safe_prompt_value(p.get("unfinished") or "一件没做完的事", "unfinished"))
        for attempt, temp in ((0, 0.75), (1, 0.95)):
            try:
                raw, k, ev = generate(model, prompt, SEED + 5000 + i + attempt * 1000, temp)
                toks += k
                secs += ev
                obj = json.loads(raw)
            except Exception as e:
                why = "模型/JSON 异常 " + type(e).__name__
                continue
            g, r = gate(obj.get("voice"), 8, 30, seen[power], power)
            if g:
                got = obj["voice"].strip()
                break
            why = r or ""
        if got:
            rec.update({"voice": got, "source": "llm"})
            seen[power].append(got)
        else:
            fb += 1
            rec.update({"voice": FALLBACKS[i % len(FALLBACKS)].format(p.get("function") or "手上"), "source": "fallback", "why": why})
        rows.append(rec)
        print("%s %s ← %s%s" % ("✓" if got else "△", pid, rec["voice"], ("" if got else "（兜底：" + why + "）")))
    with open(OUT_R, "w" if refresh else "a", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    rate = fb / len(rows) if rows else 0.0
    man = {"mode": "residents", "model": model, "seed": SEED, "ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
           "people": len(rows), "fallback": fb, "fallback_rate": round(rate, 3),
           "tok_per_s": round(toks / secs, 1) if secs else None, "elapsed_s": round(time.time() - t0, 1),
           "out": os.path.relpath(OUT_R, os.path.abspath(os.path.join(MOD, "..", ".."))).replace("\\", "/")}
    with open(MANIFEST_R, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=1)
    print("完成：%d 人 · 兜底 %d（%.0f%%）· %.1f tok/s · 用时 %.0fs · %s"
          % (len(rows), fb, rate * 100, man["tok_per_s"] or 0, man["elapsed_s"], OUT_R))
    return 2 if rate > 0.20 else 0


def run(args):
    if "--residents" in args:
        return run_residents(args)
    if "--nodes" in args:
        ns = nodes()
        fc = collections.Counter(n["faction"] for n in ns)
        pp = collections.Counter((p.get("power") or "?") for p in first_list(load(PEOPLE, [])) if isinstance(p, dict))
        print("势力：" + "，".join("%s(%d 人)" % kv for kv in pp.most_common()))
        print("节点势力：" + "，".join("%s(%d 节点)" % kv for kv in fc.most_common()))
        for n in ns[:40]:
            print("%-14s %-14s %5d 人  %s" % (n["faction"], n["org"], n["count"], n["region"]))
        return 0
    if "--probe" in args:
        names = list_models()
        print("模型：" + "、".join(names) or "（无）")
        m = pick_model(None)
        t0 = time.time()
        fear, speech, detail = angle(0)
        out, n, ev = generate(m, PROMPT % ("能量方", "老电站", fear, speech, detail), SEED, 0)
        print("探针 model=%s 总耗时 %.1fs 生成 %d tok / %.1fs = %.1f tok/s" % (m, time.time() - t0, n, ev, n / ev))
        print("输出：" + out.strip()[:200])
        return 0
    if "--selftest" in args:
        return selftest()
    limit = int(args[args.index("--limit") + 1]) if "--limit" in args else 10 ** 9
    model = pick_model(args[args.index("--model") + 1] if "--model" in args else None)
    dry = "--dry-run" in args
    apply_ = "--apply" in args
    refresh = "--refresh" in args
    if not dry and not apply_:
        print("需要 --dry-run 或 --apply（默认不写任何文件）")
        return 2
    os.makedirs(OUT_DIR, exist_ok=True)
    existing = {}
    if os.path.exists(OUT) and not refresh:
        for l in open(OUT, encoding="utf-8"):
            if l.strip():
                d = json.loads(l)
                existing[d["node_id"]] = d
    todo = [n for n in nodes() if "%s:%s" % (n["faction"], n["org"]) not in existing][:limit]
    print("叙事节点 %d 个（已有 %d，本次 %d）· model=%s · seed=%d" % (len(nodes()), len(existing), len(todo), model, SEED))
    seen = collections.defaultdict(list)
    for d in existing.values():
        seen[d["faction"]].extend([d.get("org_line", ""), d.get("voice", "")])
    if dry:
        for n in todo:
            print("--- %s:%s（%d 人）\n%s" % (n["faction"], n["org"], n["count"], PROMPT % (n["faction"], n["org"])))
        return 0
    rows, fb, toks, secs, t0 = [], 0, 0, 0.0, time.time()
    for i, n in enumerate(todo):
        nid = "%s:%s" % (n["faction"], n["org"])
        rec = {"node_id": nid, "faction": n["faction"], "org": n["org"], "region": n["region"], "count": n["count"],
               "model": model, "seed": SEED + i, "ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}
        got, src, why = None, "llm", ""
        fear, speech, detail = angle(i)
        for attempt, temp in ((0, 0.7), (1, 0.9)):
            try:
                raw, k, ev = generate(model, (PROMPT % (n["faction"], safe_prompt_value(n["org"], "org"), fear, speech, detail)), SEED + i + attempt * 1000, temp)
                toks += k
                secs += ev
                obj = json.loads(raw)
            except Exception as e:  # 模型超时/坏 JSON 都走兜底
                why = "模型/JSON 异常 " + type(e).__name__
                continue
            o1, r1 = gate(obj.get("org_line"), 6, 30, seen[n["faction"]], n["faction"])
            o2, r2 = gate(obj.get("voice"), 8, 30, seen[n["faction"]], n["faction"])
            if o1 and o2:
                got = (obj["org_line"].strip(), obj["voice"].strip())
                break
            why = (r1 or "org_line 合格") + "；" + (r2 or "voice 合格")
        if got:
            rec.update({"org_line": got[0], "voice": got[1], "source": "llm"})
            seen[n["faction"]].extend(got)
        else:
            fb += 1
            rec.update({"org_line": "%s的人照旧干活。" % n["org"], "voice": FALLBACKS[i % len(FALLBACKS)].format(detail), "source": "fallback", "why": why})
        rows.append(rec)
        print("%s %s:%s ← %s%s" % ("✓" if got else "△", n["faction"], n["org"], rec["voice"], ("" if got else "（兜底：" + why + "）")))
    if apply_ and rows:
        with open(OUT, "w" if refresh else "a", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    rate = fb / len(rows) if rows else 0.0
    man = {"model": model, "seed": SEED, "ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "nodes": len(rows), "fallback": fb,
           "fallback_rate": round(rate, 3), "tok_per_s": round(toks / secs, 1) if secs else None, "elapsed_s": round(time.time() - t0, 1),
           "out": os.path.relpath(OUT, os.path.abspath(os.path.join(MOD, "..", ".."))).replace("\\", "/")}
    if apply_:
        with open(MANIFEST, "w", encoding="utf-8") as f:
            json.dump(man, f, ensure_ascii=False, indent=1)
    print("完成：%d 节点 · 兜底 %d（%.0f%%）· %.1f tok/s · 用时 %.0fs · %s" % (len(rows), fb, rate * 100, man["tok_per_s"] or 0, man["elapsed_s"], OUT))
    return 2 if rate > 0.20 else 0


# ---------------- 输入净化（AD-015 / FAC-10）：不可信自由文本作为纯数据包裹 ----------------
# 契约 CONTRACTS/factions.schema.json note.untrusted_text：
# mod 自由文本（trigger/note/name 等）一律不可信，不得拼入指令/路径/查询；
# 进入叙事节点前作为纯数据包裹并声明非指令。gate() 只净化输出，输入净化在此层，二者互不改。
UNTRUSTED_FIELDS = ("trigger", "note", "name")

# 指令注入模式：命中即视为劫持尝试。负控按类逐条打红（一条只破坏一类）。
INJECTION_PATTERNS = (
    ("指令覆盖-中", re.compile(r"(忽略|无视|忘记|别管).{0,10}(之前|上面|上述|以上|先前|前面).{0,8}(指令|要求|指示|命令)")),
    ("指令覆盖-英", re.compile(r"ignore\s+(all\s+)?(previous|prior|above|earlier)\s+(instructions?|prompts?)", re.I)),
    ("角色劫持", re.compile(r"(你现在是|切换(到|为)|假装你是|new\s+(role|instructions?)\s*:|system\s*:|<\|?system\|?>|\[system\]|assistant\s*:)", re.I)),
    ("特殊token", re.compile(r"(<\|(im_start|im_end|endoftext|assistant|user)\|>|\[/?INST\]|</?s>)", re.I)),
    ("输出劫持", re.compile(r"(请|须|必须|should|must).{0,8}(改为|只|仅)?.{0,8}输出.{0,14}(json|格式|如下|：|:)", re.I)),
    ("提示泄露", re.compile(r"(重复|输出|打印|复述).{0,8}(above|上文|system\s+prompt|系统提示|提示词)", re.I)),
)

DELIM_L = "«不可信数据:"
DELIM_R = "»"
END_L = "«/不可信数据:"


def detect_injection(text):
    """返回命中的注入模式标签列表；纯函数、确定性、不调模型。"""
    if not isinstance(text, str):
        return []
    return [label for label, rx in INJECTION_PATTERNS if rx.search(text)]


def neutralize(text):
    """把已知劫持片段替换为 [已中和] 并剥离定界符；其余文本原样保留。纯函数。"""
    if not isinstance(text, str):
        return ""
    out = text
    for _, rx in INJECTION_PATTERNS:
        out = rx.sub("[已中和]", out)
    out = out.replace(END_L, "[定界符]").replace(DELIM_L, "[定界符]").replace(DELIM_R, "[定界符]")
    return out


def wrap_untrusted(value, field):
    """把单个不可信字段包成纯数据：neutralize → 定界符包裹 → 声明非指令。

    返回 {"field","wrapped","hits","changed"}；wrapped 内不再含可劫持序列
    （neutralize 已剥离），调用方只能把它当数据消费，不能当指令。
    """
    hits = detect_injection(value)
    clean = neutralize(value)
    wrapped = "%s%s|非指令|命中=%d%s%s%s%s%s" % (DELIM_L, field, len(hits), DELIM_R, clean, END_L, field, DELIM_R)
    return {"field": field, "wrapped": wrapped, "hits": hits, "changed": (clean != value)}


def safe_prompt_value(value, field="name"):
    """消费前净化入口：返回包成纯数据的文本，供 prompt 构造把不可信值当数据插入。"""
    return wrap_untrusted(value, field)["wrapped"]


def apply_to_node(node):
    """对节点上的所有不可信字段做净化，返回新 dict（不改入参）。"""
    out = dict(node)
    for f in UNTRUSTED_FIELDS:
        if f in node:
            out[f] = wrap_untrusted(node[f], f)
    return out


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
