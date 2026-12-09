# -*- coding: utf-8 -*-
"""
codex · 人物图鉴与记忆纪念物 v1（BACKLOG B40 · 长青·收藏）

图鉴=探索地图，不是清单。一个人有七个面（与 MODULE.md「一个人有七个面」同一张表）：
  族源 species · 宿主 host · 职能 function/guild · 体征 vital · 需求 needs · 记忆跨度 memory_span · 未了的事 unfinished
开局只看得见「职能」「体征」；其余五面靠"问"逐步揭开；没揭开的面不带内容——不是灰字摆在那等人打勾。

揭开规则（纯函数、确定性、无全知：只看本人的记忆）：
  职能 / 体征                     开局即揭
  族源 / 宿主 / 需求 / 记忆跨度    asked 里出现该面才揭
  未了的事                        本人 kept 记忆 ≥1 且被问过"记"才揭（直接问"未了的事"不算：他得先信你会记）
  progress = 已揭 / 7

纪念物（被记住的事变成可摆的物件）：
  本人 kept / given 记忆各成一件，title=记忆文本前 16 字，按 day 新→旧；
  lost 不成物——断了的东西摆不出来。不按记忆跨度过滤：人忘了，物件还在（看不见≠删了）。

用法（只读，不写任何世界数据）：
  python modules/m-p1-resident/src/cognition/codex.py P0101
  python modules/m-p1-resident/src/cognition/codex.py P0101 --asked 族源,记 [--day N] [--json]
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, "..", ".."))
SE = os.path.abspath(os.path.join(MOD, "..", ".."))
PEOPLE = os.path.join(MOD, "data", "people.json")
MEMORY = os.path.join(MOD, "data", "memory.json")
TIME = os.path.join(SE, "modules", "m-w2-clock", "data", "time.json")

FACES = ("族源", "宿主", "职能", "体征", "需求", "记忆跨度", "未了的事")
OPEN_FACES = ("职能", "体征")                       # 开局即揭
ASK_FACES = ("族源", "宿主", "需求", "记忆跨度")     # 问过才揭
GOAL_FACE = "未了的事"
REMEMBER_KEY = "记"                                 # 问"记"才可能听见未了的事
KEEPSAKE_KINDS = ("kept", "given")
TITLE_LEN = 16

# 面 → 户籍字段（只对已揭开的面取值；没揭的面不显示内容）
FACE_FIELDS = {
    "族源": ("species", "origin", "generation"),
    "宿主": ("host",),
    "职能": ("function", "guild", "org"),
    "体征": ("vital",),
    "需求": ("needs",),
    "记忆跨度": ("memory_span",),
    "未了的事": ("unfinished",),
}


def _as_set(x):
    """集合类入参：set / list / tuple / 单个字符串 / None 都认。"""
    if x is None:
        return set()
    if isinstance(x, str):
        return {x.strip()}
    return {s.strip() for s in x if isinstance(s, str) and s.strip()}


def own_memories(person, memories):
    """本人的记忆。memories 给本人的或全量都行（按 person_id 过滤）；没写 person_id 的当作本人的。"""
    pid = (person or {}).get("id")
    return [m for m in (memories or []) if isinstance(m, dict) and m.get("person_id") in (None, pid)]


def kept_count(person, memories):
    return sum(1 for m in own_memories(person, memories) if m.get("kind") == "kept")


def _unlocked(person, asked, memories):
    on = set(OPEN_FACES) | (asked & set(ASK_FACES))
    if REMEMBER_KEY in asked and kept_count(person, memories) >= 1:
        on.add(GOAL_FACE)
    return on


def reveal(person, asked, memories, prev_asked=None):
    """揭开图鉴。返回 {"faces": {面: True/False}, "progress": 已揭/7, "new": [本次新揭的面]}。
    new 相对 prev_asked（上一次的 asked）算；不传则相对开局（职能+体征）。不改任何入参。"""
    now = _unlocked(person, _as_set(asked), memories)
    before = set(OPEN_FACES) if prev_asked is None else _unlocked(person, _as_set(prev_asked), memories)
    return {"faces": {f: f in now for f in FACES},
            "progress": len(now) / len(FACES),
            "new": [f for f in FACES if f in now and f not in before]}


def _mem_day(m, default):
    for k in ("day", "event_day", "last_day"):
        if k in m:
            try:
                return int(m[k])
            except (TypeError, ValueError):
                pass
    return default


def _id_key(mid):
    """同一天的多件按记忆编号排（编号取数字部分），保证与输入顺序无关。"""
    s = "" if mid is None else str(mid)
    i = 0
    while i < len(s) and not s[i].isdigit():
        i += 1
    tail = s[i:]
    return (0, int(tail), s) if tail.isdigit() else (1, 0, s)


def keepsakes(person, memories, day):
    """纪念物：本人 kept/given 记忆各成一件，按 day 新→旧；lost 不成物（断了的东西摆不出来）。
    每件 {"memory_id", "kind", "title", "placed": False}；title=记忆文本前 16 字。"""
    today = int(day) if day is not None else 0
    rows = [(_mem_day(m, today), m) for m in own_memories(person, memories) if m.get("kind") in KEEPSAKE_KINDS]
    rows.sort(key=lambda t: (-t[0], _id_key(t[1].get("id"))))
    return [{"memory_id": m.get("id"), "kind": m.get("kind"),
             "title": str(m.get("text") or "")[:TITLE_LEN], "placed": False} for _, m in rows]


def _face_set(v):
    """revealed_map 的一项：面名集合 / {面: 真/假} / reveal() 的返回都认；不是面的词（如"记"）忽略。"""
    if v is None:
        return set()
    if isinstance(v, dict):
        inner = v["faces"] if isinstance(v.get("faces"), dict) else v
        return {k for k, on in inner.items() if k in FACES and on}
    return {f for f in v if f in FACES}


def codex_progress(people, revealed_map):
    """全图鉴完成度 = 各人已揭面数之和 / (人数 × 7)，0–1。没人 → 0。
    职能/体征开局即揭，所以人人保底 2 面：开局的全图鉴是 2/7，不是 0。"""
    ids = list(people) if isinstance(people, dict) else [p.get("id") for p in (people or []) if isinstance(p, dict)]
    if not ids:
        return 0.0
    revealed_map = revealed_map or {}
    total = sum(len(set(OPEN_FACES) | _face_set(revealed_map.get(pid))) for pid in ids)
    return total / (len(ids) * len(FACES))


def face_value(person, face):
    """一个面的图鉴文字。只对已揭开的面调用（没揭的面不显示内容）。"""
    person = person or {}
    parts = []
    for k in FACE_FIELDS.get(face, ()):
        v = person.get(k)
        if isinstance(v, (list, tuple)):
            txt = " / ".join(str(x) for x in v if x not in (None, ""))
        elif k == "generation" and v not in (None, ""):
            txt = "第%s代" % v
        elif v in (None, ""):
            txt = ""
        else:
            txt = str(v)
        if txt:
            parts.append(txt)
    return " · ".join(parts) or "（未录）"


def build_view(person, asked, memories, day, prev_asked=None):
    """一个人的一页图鉴：揭开状态 + 已揭面的内容（没揭的面不带内容）+ 纪念物。"""
    r = reveal(person, asked, memories, prev_asked)
    return {"person_id": person.get("id"), "called": person.get("called") or person.get("name"),
            "region_id": person.get("region_id"), "power": person.get("power"), "day": day,
            "faces": r["faces"], "values": {f: face_value(person, f) for f in FACES if r["faces"][f]},
            "progress": r["progress"], "new": r["new"], "keepsakes": keepsakes(person, memories, day)}


def _pad(face):
    return face + "　" * (4 - len(face))


def render(view, person, memories):
    faces = view["faces"]
    out = ["图鉴 · %s %s（%s · %s）· 第 %s 天 · 已揭 %d/7" % (
        view["person_id"], view["called"] or "", view["region_id"] or "?", view["power"] or "?",
        view["day"], sum(faces.values()))]
    for f in FACES:
        if faces[f]:
            out.append("  ● %s%s" % (_pad(f), view["values"][f]))
        elif f == GOAL_FACE:
            hint = "问「记」可揭开" if kept_count(person, memories) >= 1 else "他手上没有记着的事，问「记」也听不到"
            out.append("  ○ %s未揭 · %s" % (_pad(f), hint))
        else:
            out.append("  ○ %s未揭 · 问「%s」可揭开" % (_pad(f), f))
    if view["new"]:
        out.append("  本次新揭开：%s" % "、".join(view["new"]))
    ks = view["keepsakes"]
    days = {m.get("id"): _mem_day(m, view["day"]) for m in own_memories(person, memories)}
    nk = sum(1 for k in ks if k["kind"] == "kept")
    out.append("纪念物 %d 件（kept %d · given %d）· 被记住的事，可摆进店铺/街区" % (len(ks), nk, len(ks) - nk))
    for i, k in enumerate(ks, 1):
        out.append("  %d. [%s] 第 %s 天 「%s」%s" % (i, k["kind"], days.get(k["memory_id"], "?"), k["title"],
                                                 "" if k["placed"] else "  未摆放"))
    return "\n".join(out)


def load(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def first_list(obj):
    if isinstance(obj, list):
        return obj
    for v in (obj or {}).values():
        if isinstance(v, list):
            return v
    return []


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    argv = list(sys.argv[1:] if argv is None else argv)
    pid, asked, day, as_json = None, set(), None, False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--asked" and i + 1 < len(argv):
            asked = set(re.split(r"[,，\s]+", argv[i + 1])) - {""}
            i += 2
        elif a == "--day" and i + 1 < len(argv):
            day = int(argv[i + 1])
            i += 2
        elif a == "--json":
            as_json = True
            i += 1
        elif a.startswith("--"):
            print("✗ 不认识的参数：%s\n%s" % (a, __doc__))
            return 2
        else:
            pid = pid or a
            i += 1
    if not pid:
        print(__doc__)
        return 2
    people = {p["id"]: p for p in first_list(load(PEOPLE, [])) if isinstance(p, dict) and "id" in p}
    person = people.get(pid)
    if person is None:
        print("无此人 " + pid)
        return 1
    memories = first_list(load(MEMORY))
    if day is None:
        day = int((load(TIME, {}) or {}).get("day", 0))
    view = build_view(person, asked, memories, day)
    if as_json:
        print(json.dumps(view, ensure_ascii=False))
    else:
        print(render(view, person, memories))
    return 0


if __name__ == "__main__":
    sys.exit(main())
