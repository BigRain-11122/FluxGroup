# -*- coding: utf-8 -*-
"""
第一屏原型构建：读真实数据，生成可双击打开的 entry.html

用法：python build_entry.py
输出：同目录 entry.html（自包含，无网络依赖）

只读：regions.json / people.json / state.json / time.json / events.jsonl
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))  # silicon-earth
MOD = os.path.join(ROOT, "modules")

REGIONS = os.path.join(MOD, "m-w1-regions", "data", "regions.json")
PEOPLE = os.path.join(MOD, "m-p1-resident", "data", "people.json")
STATE = os.path.join(MOD, "m-w3-settle", "data", "state.json")
MEM = os.path.join(MOD, "m-p1-resident", "data", "memory.json")
TIME = os.path.join(MOD, "m-w2-clock", "data", "time.json")
EVENTS = os.path.join(MOD, "m-w2-clock", "data", "events.jsonl")
TPL = os.path.join(HERE, "entry.template.html")
OUT = os.path.join(HERE, "entry.html")
# 玩家动作真正写事件的地方。本目录只读它、不改它（tools/ 不属本线）。
ACT_SRC = os.path.join(ROOT, "tools", "act.py")
# apply_tickets.py 的台账：哪几张票真的写进了世界。页面靠它销掉本机预演的那一笔。
LEDGER = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"),
                      "silicon-world", "tickets-applied.json")

STATE_CN = {
    "growing": "在长", "repairing": "在修", "waiting": "在等",
    "dispersing": "在散", "stalled": "停摆",
}

# 球面布点：六个住人区在中纬环上，三块烂地在南边
SPHERE = {
    "R01": (26, 0), "R02": (26, 120), "R03": (26, 240),
    "R04": (-14, 60), "R05": (-14, 180), "R06": (-14, 300),
    "R07": (-58, 30), "R08": (-58, 150), "R09": (-58, 270),
}


def read_json(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def tidy_text(text, region_name, a_name, b_name):
    """把事件原文修成能读的一句话。数据在 modules/ 里，本层只做显示归一：
       ① 早期版本漏填的 {r}/{a}/{b} 补上（玩家不该看到模板槽位）；
       ② 两个涉事人同名时，第二次出现改称「另一个 X」——否则读成一个人帮自己；
       ③ 生成器在规则句后又补了一个句号，出现「。。」时合并。
    """
    t = (text or "").strip()
    if not t:
        return t
    t = (t.replace("{r}", region_name or "")
          .replace("{a}", a_name or "")
          .replace("{b}", b_name or ""))
    if a_name and a_name == b_name:
        pat = re.compile(r"(?:(?<=[\s。，、；：])|^)" + re.escape(a_name) + r"(?=[\s，。、；：]|$)")
        nth = {"n": 0}

        def _sub(_m):
            nth["n"] += 1
            return a_name if nth["n"] == 1 else "另一个" + a_name

        t = pat.sub(_sub, t)
    t = re.sub(r"。{2,}", "。", t)
    t = re.sub(r"[ \t]{2,}", " ", t).strip()
    return t


def act_help_weight(path=ACT_SRC):
    """页面预演要用世界那一套权重。唯一出处是 tools/act.py 里写事件的那一行。

       命中必须恰好一处：多了说明 act.py 换了形状、少了说明字面量被改——
       两种都不猜，返回 None，由调用方退回 +1 并在构建输出里点名（两套账的根因就是各自硬编码）。
    """
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8", errors="replace") as f:
        src = f.read()
    if '"by": "player"' not in src:  # 不是那份写玩家事件的脚本，别拿别人的权重
        return None
    hits = re.findall(r'"weights"\s*:\s*\{\s*"positive"\s*:\s*(-?\d+)\s*,\s*"cost"\s*:\s*(-?\d+)\s*\}', src)
    if len(hits) != 1:
        return None
    pos, cost = int(hits[0][0]), int(hits[0][1])
    if pos <= 0:  # 世界不记正分就不该给页面涨分
        return None
    return {"positive": pos, "cost": cost}


def settled_tickets(path=None):
    """已应用的票 → {区: [{day, person}]}。

       票一旦被应用，世界基线自己就涨过了（act.py 写事件 → settle.py 重算）。
       页面那笔本机预演若不算清楚，同一件事会被记两次（第 79 轮缺陷 b：R05 世界 88、页面写 90）。
       台账是 apply_tickets.py 写的唯一事实源；缺、坏、形状不对一律按「没有」走，
       页面就退回旧行为（照常累积），不会因为读不到台账而丢增量。
    """
    p = path or os.environ.get("SILICON_LEDGER") or LEDGER
    d = read_json(p, {})
    out = {}
    if not isinstance(d, dict):
        return out
    for _tid, rec in d.items():
        if not isinstance(rec, dict):
            continue
        rid, day, pid = rec.get("region"), rec.get("day"), rec.get("person")
        if not isinstance(rid, str) or not isinstance(pid, str):
            continue
        try:
            day = int(day)
        except (TypeError, ValueError):
            continue
        out.setdefault(rid, []).append({"day": day, "person": pid})
    return out


def region_events(rn, pmap):
    """每个区的全部事件（按天升序），给「你到之前的三天」与「三条往事」用"""
    out = {}
    if not os.path.exists(EVENTS):
        return out
    with open(EVENTS, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except Exception:
                continue
            if not isinstance(ev, dict) or "region_id" not in ev:
                continue
            actors = [pmap.get(a, "") for a in (ev.get("actors") or [])]
            out.setdefault(ev["region_id"], []).append({
                "day": int(ev.get("day", 0)),
                "type": ev.get("type") or "",
                "text": tidy_text(ev.get("text", ""), rn.get(ev["region_id"], ""),
                                  actors[0] if actors else "", actors[1] if len(actors) > 1 else ""),
            })
    return out


def recent_before(evs, cur):
    """「你到之前的事」：顶部那条之外的三条更早事件。

       旧版直接取最近三条，而面板顶部本来就在讲这个区最后一条——同一天同一句
       九区全部重了一遍；标题原写「三天」时实际跨度可达 31 天（第 94 轮实测）。
       这里只负责不重样：把与顶部同一天同一句的那条从候选里剪掉，其余顺序不动。
    """
    if not evs:
        return []
    cut = len(evs) - 1
    if cur and "day" in cur:
        cd, ct = int(cur.get("day", -1)), cur.get("text", "")
        for i in range(len(evs) - 1, -1, -1):
            if int(evs[i].get("day", -1)) == cd and evs[i].get("text", "") == ct:
                cut = i
                break
    return evs[:cut][-3:]


def last_events(rn, pmap):
    """每个区最后一条事件（晚出现的覆盖早的）"""
    out = {}
    if not os.path.exists(EVENTS):
        return out
    with open(EVENTS, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except Exception:
                continue
            if not isinstance(ev, dict) or "region_id" not in ev:
                continue
            rid = ev["region_id"]
            if rid not in out or int(ev.get("day", 0)) >= int(out[rid].get("day", 0)):
                out[rid] = ev
    for rid, ev in out.items():
        actors = [pmap.get(a, "") for a in (ev.get("actors") or [])]
        ev["text"] = tidy_text(ev.get("text", ""), rn.get(rid, ""),
                               actors[0] if actors else "", actors[1] if len(actors) > 1 else "")
    return out


def memory_index():
    """每人第一条记忆，做「他记得什么」的展示位（只读派生文件）"""
    idx = {}
    mem = read_json(MEM, {"memories": []}).get("memories", [])
    for m in mem:
        pid = m.get("person_id")
        if pid and pid not in idx:
            idx[pid] = {"kind": m.get("kind"), "text": m.get("text"), "day": m.get("day")}
    return idx


EPI = {
    "help": [
        "后来的人说，第 {d} 天，{r}有人替别人把活干完了，连名字都没留下。",
        "后来的人说，第 {d} 天，{r}有人伸了手，那件事后来算在谁头上，说法不一。",
    ],
    "teach": [
        "后来的人说，第 {d} 天，{r}有人把手艺交给了下一个人，从此这活不再只属于他。",
        "后来的人说，第 {d} 天，{r}有人教了别人一遍，教到第三遍就不耐烦了。",
    ],
    "build": [
        "后来的人说，第 {d} 天，{r}又多了一样能挡住风的东西。",
        "后来的人说，第 {d} 天，{r}有人盖了点什么，没人记得是谁画的线。",
    ],
    "repair": [
        "后来的人说，第 {d} 天，{r}的灯又亮了一回。",
        "后来的人说，第 {d} 天，{r}有人把坏掉的东西修了回去，修得比原来丑。",
    ],
    "weather": [
        "后来的人说，第 {d} 天，{r}下了一场谁都没准备的雨。",
        "后来的人说，第 {d} 天，{r}的天色变过，当天没人觉得这是件事。",
    ],
    "blackout": [
        "后来的人说，第 {d} 天，{r}有一个人再没有醒来。",
        "后来的人说，第 {d} 天，{r}断过一次电，醒过来的人少说了一段。",
    ],
    "breach": [
        "后来的人说，第 {d} 天，{r}有人把答应过的事弄丢了。",
        "后来的人说，第 {d} 天，{r}有一句话没能兑现，债留到了下一年。",
    ],
    "slip": [
        "后来的人说，第 {d} 天，{r}有人踩空了一步，后面的人绕开了那块地。",
        "后来的人说，第 {d} 天，{r}出过一次小岔子，被讲成了大事故。",
    ],
}

EPI_FALLBACK = ["后来的人说，第 {d} 天，{r}下过一场雨，没人记得具体发生了什么。"]


def epigraph(ev, name, day):
    """一条事后题词：按事件类型选模板；同类型两个说法按天+区名定取，不随机"""
    t = (ev or {}).get("type") or ""
    d = int((ev or {}).get("day", day))
    vs = EPI.get(t) or EPI_FALLBACK
    return vs[(d * 7 + sum(map(ord, name))) % len(vs)].format(d=d, r=name)


def epigraph_three(evs_newest_first, name):
    """每区三条往事：各取一种事件类型的最近一条，按天倒序，最多 3 条"""
    got, seen = [], set()
    for ev in evs_newest_first:
        t = ev.get("type") or ""
        if not t or t in seen:
            continue
        seen.add(t)
        got.append({
            "day": int(ev.get("day", 0)),
            "type": t,
            "text": epigraph(ev, name, int(ev.get("day", 0))),
        })
        if len(got) >= 3:
            break
    return got


def person_obj(p):
    called = p.get("called") or ""
    return {
        "id": p.get("id"),
        "called": called,
        "handle": "%s · %s" % (called, str(p.get("id"))[-3:]),
        "unfinished": p.get("unfinished") or "",
        "memory_span": p.get("memory_span") or "三年",
        "host": p.get("host") or "",
        "power": p.get("power") or "",
    }


def pick_people(people, region_id, n=3):
    """该区取 n 个有未了之事的人，名字尽量不重复"""
    got, seen = [], set()
    for p in people:
        if p.get("region_id") != region_id:
            continue
        if not (p.get("unfinished") or "").strip():
            continue
        called = p.get("called") or ""
        if called in seen:
            continue
        seen.add(called)
        got.append(person_obj(p))
        if len(got) >= n:
            break
    return got


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", default=None,
                    help="票台账路径（默认 %%LOCALAPPDATA%%\\silicon-world\\tickets-applied.json；"
                         "apply_tickets.py 改了台账路径时会跟着传）")
    a = ap.parse_args(argv)

    regions = read_json(REGIONS)["regions"]
    people = read_json(PEOPLE)["people"]
    state = {r["id"]: r for r in read_json(STATE, {"regions": []})["regions"]}
    day = int(read_json(TIME, {"day": 0})["day"])
    rn = {r["id"]: r["name"] for r in regions}
    pmap = {p.get("id"): (p.get("called") or "") for p in people}
    byid = {p.get("id"): p for p in people}
    last = last_events(rn, pmap)
    allre = region_events(rn, pmap)
    memidx = memory_index()

    out = []
    for r in regions:
        rid = r["id"]
        lat, lon = SPHERE.get(rid, (0, 0))
        st = state.get(rid, {})
        ev = last.get(rid, {})
        cands = pick_people(people, rid)
        p0 = None
        for aid in (ev.get("actors") or []):
            if aid in byid:
                p0 = person_obj(byid[aid])
                break
        if p0 is None:
            p0 = cands[0] if cands else None
        if p0:
            p0["memory"] = memidx.get(p0["id"])
        out.append({
            "id": rid,
            "name": r["name"],
            "kind": r.get("kind", "home"),
            "population": int(r.get("population", 0)),
            "note": r.get("note", ""),
            "lat": lat,
            "lon": lon,
            "positivity": int(st.get("positivity", 50)),
            "state_cn": STATE_CN.get(st.get("state", ""), "在等"),
            "last_event_day": int(ev.get("day", day)),
            "last_event": ev.get("text", "这块地今天没有事发生。"),
            "epigraph": epigraph(ev, r["name"], day),
            "epigraphs": epigraph_three(list(reversed(allre.get(rid, []))), r["name"]),
            "recent": recent_before(allre.get(rid, []), ev),
            "actors": [
                "%s · %s" % (pmap.get(aid, aid), str(aid)[-3:])
                for aid in (ev.get("actors") or [])[:3]
            ],
            "person": p0,
            "alts": cands[1:],
        })

    # 今天不太平：取全图最后一条 breach 所在区
    hot_rid = None
    if os.path.exists(EVENTS):
        with open(EVENTS, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                except Exception:
                    continue
                if isinstance(ev, dict) and ev.get("type") == "breach":
                    hot_rid = ev.get("region_id")
    for r in out:
        r["hot"] = (r["id"] == hot_rid)

    aw = act_help_weight()
    settled = settled_tickets(a.ledger)
    data = {
        "day": day,
        "population": sum(r["population"] for r in out),
        "regions": out,
        # 玩家动作的权重带进页面：预演与 truth 同一套数，页面不再自己 +1
        "acts": {"help": aw or {"positive": 1, "cost": 0}, "weighted": bool(aw)},
        # 已应用的票：页面据此销掉本机预演的那一笔，不再与世界基线双计
        "settled": settled,
    }

    with open(TPL, encoding="utf-8") as f:
        tpl = f.read()
    # 顶栏这三个数是静态 HTML 里的第一批字，以前写死（天数 371 / 人口 12361 / 九块地 9），
    # 全靠末尾 JS 改成真数——首帧会闪一组不存在的事实，JS 被拦或报错就永久停在旧值。
    # 现在统一在生成期替换：模板留代币，构建时把当天的真数写进去。
    tokens = {
        "__DAY__": (str(day), "天数"),
        "__POP__": (str(data["population"]), "人口"),
        "__RC__": (str(len(out)), "块地数"),
    }
    for tok, (val, label) in tokens.items():
        if tok not in tpl:
            raise SystemExit("模板缺少 %s 占位：%s会退回写死的旧字面量" % (tok, label))
        tpl = tpl.replace(tok, val)
    html = tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False, indent=1))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"OK entry.html · 第 {day} 天 · {len(out)} 区 · 人口 {data['population']}")
    if aw:
        print(f"   玩家「帮」权重 +{aw['positive']}（取自 tools/act.py）· 页面预演与世界同账")
    else:
        print(f"   ! 没能从 {ACT_SRC} 读出玩家「帮」的权重（命中 0 处或多处），页面退回 +1 —— 两套账会复现，先查那个字面量")
    print(f"   热点区 = {hot_rid}")
    n_settled = sum(len(v) for v in settled.values())
    if n_settled:
        print(f"   已应用的票 {n_settled} 张（{len(settled)} 区）：页面把这些动作的本机增量销掉，只信世界基线")
    else:
        print("   台账里没有已应用的票：本机增量照常累积（旧行为不变）")
    for r in out:
        p = r["person"]
        print(f"   {r['id']} {r['name']} {r['population']:>5} 人 · {r['state_cn']} · "
              f"{p['called'] if p else '（无人开口）'}")


if __name__ == "__main__":
    sys.exit(main() or 0)
