# -*- coding: utf-8 -*-
"""B40 verify · 人物图鉴与记忆纪念物（cognition/codex v1 · 长青·收藏）。

判据：
  开局只揭职能+体征（2/7）· 问过才揭 · 未了的事需本人 kept≥1 且问过"记" · 无全知（别人的记忆不算）
  lost 不成纪念物 · kept/given 各成一件、按 day 新→旧 · 确定性（同输入同输出、与输入顺序无关、不改入参）
  全图鉴完成度 · 真实数据 P0101 可打印且只读。

跑法：python modules/m-p1-resident/tests/test_codex.py     rc=0 全过 / 1 失败
"""
import copy
import importlib.util
import json
import os
import random
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, ".."))
CLI = os.path.join(MOD, "src", "cognition", "codex.py")
sys.path.insert(0, HERE)

from harness import Suite  # noqa: E402

spec = importlib.util.spec_from_file_location("codex", CLI)
codex = importlib.util.module_from_spec(spec)
spec.loader.exec_module(codex)

PERSON = {
    "id": "P0001", "called": "试人甲", "region_id": "R01", "power": "协议方",
    "species": "silicon", "origin": "本城", "generation": 3, "host": "机源",
    "function": "解歧义", "guild": "译言", "org": "开源基金会",
    "vital": ["感知", "协作"], "needs": ["温度", "算力"], "memory_span": "三天",
    "unfinished": "想把自己写的第一版协议收回来",
}


def mem(mid, kind, day, text="一件事。", pid="P0001"):
    return {"id": mid, "person_id": pid, "day": day, "kind": kind, "text": text,
            "event_id": None, "unrecognized": None}


MEMS = [
    mem("M0001", "kept", 5, "我做过这件事。"),
    mem("M0002", "given", 9, "有人教过我一件事。"),
    mem("M0003", "lost", 12, "那一段被断电截断了。"),
    mem("M0004", "taken", 7, "有人拿走过一样东西。"),
    mem("M0009", "given", 9, "他教过我认路。"),                 # 与 M0002 同一天 → 按编号
    mem("M0005", "kept", 50, "别人家的记忆。", pid="P0002"),     # 他人的，不是本人的
]
ASK4 = {"族源", "宿主", "需求", "记忆跨度"}
FULL = set(codex.FACES)


def on_faces(r):
    return [f for f, on in r["faces"].items() if on]


def main():
    s = Suite("B40 · 人物图鉴与记忆纪念物")

    # 1 开局：只揭职能+体征
    r0 = codex.reveal(PERSON, set(), MEMS)
    s.check("七面齐全、顺序固定", list(r0["faces"]) == ["族源", "宿主", "职能", "体征", "需求", "记忆跨度", "未了的事"] == list(codex.FACES))
    s.check("开局只揭职能+体征", on_faces(r0) == ["职能", "体征"])
    s.check("开局 progress = 2/7", r0["progress"] == 2 / 7, repr(r0["progress"]))
    s.check("开局没有「新揭开」", r0["new"] == [])
    s.check("返回只有约定三键；faces 的值是布尔", set(r0) == {"faces", "progress", "new"}
            and all(isinstance(v, bool) for v in r0["faces"].values()))
    s.check("asked 给 None / [] / 认不出的词 都是开局",
            codex.reveal(PERSON, None, None)["faces"] == r0["faces"]
            == codex.reveal(PERSON, [], [])["faces"] == codex.reveal(PERSON, {"随便问问"}, MEMS)["faces"])

    # 2 问过才揭
    r1 = codex.reveal(PERSON, {"族源"}, MEMS)
    s.check("问过族源后揭开", r1["faces"]["族源"] is True)
    s.check("只揭这一面，其余照旧藏着", on_faces(r1) == ["族源", "职能", "体征"] and r1["progress"] == 3 / 7)
    s.check("new = [族源]（相对开局）", r1["new"] == ["族源"])
    r1b = codex.reveal(PERSON, ["族源", "宿主"], MEMS)
    s.check("list 入参可用：宿主也揭（4/7）", r1b["faces"]["宿主"] is True and r1b["progress"] == 4 / 7)
    s.check("单个字符串不当成字符集", codex.reveal(PERSON, "族源", MEMS)["progress"] == 3 / 7)
    r6 = codex.reveal(PERSON, ASK4, MEMS)
    s.check("四面问齐 = 6/7，未了的事仍藏着", on_faces(r6) == ["族源", "宿主", "职能", "体征", "需求", "记忆跨度"]
            and r6["faces"]["未了的事"] is False and r6["progress"] == 6 / 7)

    # 3 未了的事：kept≥1 且问过"记"
    r7 = codex.reveal(PERSON, ASK4 | {"记"}, MEMS)
    s.check("kept≥1 且问过「记」→ 未了的事揭开（7/7）", r7["faces"]["未了的事"] is True and r7["progress"] == 1.0)
    s.check("new：不传 prev_asked=相对开局的全部问出来的面；传了只报这次新揭的「未了的事」",
            r7["new"] == ["族源", "宿主", "需求", "记忆跨度", "未了的事"]
            and codex.reveal(PERSON, ASK4 | {"记"}, MEMS, prev_asked=ASK4)["new"] == ["未了的事"]
            and codex.reveal(PERSON, ASK4, MEMS, prev_asked=ASK4 | {"记"})["new"] == []
            and codex.reveal(PERSON, set(), MEMS, prev_asked=set())["new"] == [])
    s.check("只有 given/lost（没有 kept）→ 问「记」也不揭",
            codex.reveal(PERSON, {"记"}, [m for m in MEMS if m["kind"] in ("given", "lost")])["faces"]["未了的事"] is False)
    s.check("没有记忆 → 不揭", codex.reveal(PERSON, {"记"}, [])["faces"]["未了的事"] is False)
    s.check("直接问「未了的事」不算（仍是 2/7）",
            codex.reveal(PERSON, {"未了的事"}, MEMS)["faces"]["未了的事"] is False
            and codex.reveal(PERSON, {"未了的事"}, MEMS)["progress"] == 2 / 7)
    s.check("无全知：别人记着的 kept 不算", codex.reveal({"id": "P0003"}, {"记"}, MEMS)["faces"]["未了的事"] is False)

    # 4/5 纪念物
    ks = codex.keepsakes(PERSON, MEMS, 60)
    ids = [k["memory_id"] for k in ks]
    s.check("lost 不成纪念物（断了的东西摆不出来）", "M0003" not in ids)
    s.check("只有 kept/given 成物", "M0004" not in ids and {k["kind"] for k in ks} == {"kept", "given"}
            and sorted(ids) == ["M0001", "M0002", "M0009"])
    s.check("按 day 新→旧，同一天按编号", ids == ["M0002", "M0009", "M0001"], str(ids))
    s.check("kind 原样带出", [k["kind"] for k in ks] == ["given", "given", "kept"])
    s.check("title = 记忆文本前 16 字", [k["title"] for k in ks] == [m["text"][:16] for m in (MEMS[1], MEMS[4], MEMS[0])])
    s.check("每件四键，placed=False", all(set(k) == {"memory_id", "kind", "title", "placed"} and k["placed"] is False for k in ks))
    long = mem("M0100", "kept", 99, "一二三四五六七八九十一二三四五六七八九十一二三四五六七八九十")
    s.check("超过 16 字截到 16 字（%d 字原文 → %d 字）" % (len(long["text"]), len(long["text"][:16])),
            len(long["text"]) == 30 and codex.keepsakes(PERSON, [long], 100) == [
                {"memory_id": "M0100", "kind": "kept", "title": "一二三四五六七八九十一二三四五六", "placed": False}])
    s.check("没有 kept/given → 空", codex.keepsakes(PERSON, [MEMS[2], MEMS[3]], 60) == [])
    s.check("无全知：别人的记忆不成他的纪念物", "M0005" not in ids)
    s.check("没写 person_id 的记忆当作本人的", [k["memory_id"] for k in codex.keepsakes(PERSON, [mem("M7", "kept", 1)], 2)] == ["M7"])

    # 6 确定性 / 纯函数
    dumps = lambda x: json.dumps(x, ensure_ascii=False, sort_keys=True)  # noqa: E731
    s.check("同输入两次 reveal / keepsakes 完全相同",
            dumps(codex.reveal(PERSON, ASK4 | {"记"}, MEMS)) == dumps(codex.reveal(PERSON, ASK4 | {"记"}, MEMS))
            and dumps(codex.keepsakes(PERSON, MEMS, 60)) == dumps(codex.keepsakes(PERSON, MEMS, 60)))
    shuffled = list(MEMS)
    random.Random(3).shuffle(shuffled)
    s.check("纪念物与输入顺序无关", codex.keepsakes(PERSON, shuffled, 60) == ks)
    p0, m0, a0 = copy.deepcopy(PERSON), copy.deepcopy(MEMS), set(ASK4)
    codex.reveal(PERSON, a0, MEMS)
    codex.keepsakes(PERSON, MEMS, 60)
    codex.codex_progress([PERSON], {"P0001": a0})
    s.check("不改任何入参", PERSON == p0 and MEMS == m0 and a0 == ASK4)

    # 7 全图鉴完成度
    p2 = dict(PERSON, id="P0002", called="试人乙")
    people = [PERSON, p2]
    s.check("没人 → 0.0", codex.codex_progress([], {}) == 0.0 and codex.codex_progress({}, None) == 0.0)
    s.check("全图鉴开局 = 2/7", codex.codex_progress(people, {}) == 2 / 7)
    s.check("一人全揭一人开局 = (7+2)/14", codex.codex_progress(people, {"P0001": FULL}) == 9 / 14)
    s.check("全揭 = 1.0", codex.codex_progress(people, {"P0001": FULL, "P0002": FULL}) == 1.0)
    s.check("people 给 {id: 人} 也行", codex.codex_progress({p["id"]: p for p in people}, {"P0001": FULL, "P0002": FULL}) == 1.0)
    rv = codex.reveal(PERSON, {"族源", "宿主"}, MEMS)
    s.check("revealed_map 认 面名集合 / {面: 布尔} / reveal() 的返回（三者等价，4/7）",
            codex.codex_progress([PERSON], {"P0001": {"族源", "宿主"}}) == 4 / 7
            == codex.codex_progress([PERSON], {"P0001": rv["faces"]}) == codex.codex_progress([PERSON], {"P0001": rv})
            and codex.codex_progress([PERSON], {"P0001": ["宿主", "族源"]}) == 4 / 7)
    s.check("「记」不是面不计数；不在 people 里的人忽略",
            codex.codex_progress([PERSON], {"P0001": {"记"}, "P9999": FULL}) == 2 / 7)

    # 图鉴文字（只对已揭面取；空值不炸）
    s.check("图鉴文字：族源 / 职能 / 体征 / 需求",
            codex.face_value(PERSON, "族源") == "silicon · 本城 · 第3代"
            and codex.face_value(PERSON, "职能") == "解歧义 · 译言 · 开源基金会"
            and codex.face_value(PERSON, "体征") == "感知 / 协作" and codex.face_value(PERSON, "需求") == "温度 / 算力")
    s.check("图鉴文字：缺字段 →（未录）", codex.face_value({"id": "X"}, "需求") == "（未录）")

    # 8 真实数据：P0101 可打印，且 CLI 只读
    with open(os.path.join(MOD, "data", "memory.json"), encoding="utf-8-sig") as f:
        real = json.load(f)["memories"]
    mine = [m for m in real if m.get("person_id") == "P0101" and m.get("kind") in ("kept", "given")]
    mine.sort(key=lambda m: (-int(m.get("day") or 0), m["id"]))
    expected = [{"memory_id": m["id"], "kind": m["kind"], "title": str(m.get("text") or "")[:16], "placed": False} for m in mine]

    def snap():
        out = {}
        for root, _, files in os.walk(os.path.join(MOD, "data")):
            for fn in files:
                st = os.stat(os.path.join(root, fn))
                out[os.path.join(root, fn)] = (st.st_size, st.st_mtime_ns)
        return out

    def run(*args):
        return subprocess.run([sys.executable, CLI] + list(args), cwd=MOD, capture_output=True,
                              text=True, encoding="utf-8", errors="replace")

    before = snap()
    p = run("P0101")
    p_ok = p.returncode == 0 and "P0101" in p.stdout and "已揭 2/7" in p.stdout
    s.check("CLI P0101 rc=0，打印图鉴（开局 2/7）", p_ok, "" if p_ok else (p.stdout or p.stderr)[-160:])
    s.check("真实纪念物 = 独立重算（%d 件），标题都在输出里" % len(expected),
            ("纪念物 %d 件" % len(expected)) in p.stdout and all(e["title"] in p.stdout for e in expected))
    s.check("没揭的面不泄露内容（族源/未了的事仍是「未揭」）",
            "○ 族源" in p.stdout and "● 族源" not in p.stdout and "○ 未了的事" in p.stdout)
    pj = run("P0101", "--json")
    try:
        view = json.loads(pj.stdout)
    except ValueError:
        view = {}
    s.check("--json rc=0 可解析：七面只揭两面、progress=2/7、values 只含已揭面",
            pj.returncode == 0 and list(view.get("faces", {})) == list(codex.FACES) and sum(view.get("faces", {}).values()) == 2
            and view.get("progress") == 2 / 7 and set(view.get("values", {})) == {"职能", "体征"})
    s.check("--json 纪念物 = 独立重算", view.get("keepsakes") == expected)
    pa = run("P0101", "--asked", "族源,记", "--day", "5")
    s.check("--asked 族源,记 → 族源揭开；--day 覆盖为第 5 天", pa.returncode == 0 and "● 族源" in pa.stdout and "第 5 天" in pa.stdout)
    s.check("无此人 rc=1", run("P9999999").returncode == 1)
    s.check("缺参数 rc=2（打印用法）", run().returncode == 2)
    s.check("只读：data/ 下每个文件的大小与修改时间都没变", snap() == before)
    return s.done()


if __name__ == "__main__":
    sys.exit(main())
