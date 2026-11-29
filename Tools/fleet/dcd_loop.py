#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""懂车帝线（dongchedi）：一拍一件事，判据只认产出。

为什么单独一条线（而不是复用 gzh/bili）：
  · 平台形态不同——懂车帝是汽车垂类图文，读者来看车型与设计，不看人生感悟；
  · 全站内容页有登录墙（2026-11-29 实测：article/news/rank/community/搜索页
    全部弹「手机验证码登录」，只有首页壳与首屏 XHR 免登录）。这与知乎
    「能搜能采、只是问题页拦」完全不同，所以不能共用一套采集段；
  · 它用独立 profile（browser-dcd），不与 bili/gzh/抖音 抢同一个上下文。

复用而不复制：
  · 两道内容闸（具体物 / 数字出处）直接从 zhihu_loop 导入——同一把尺，
    两套副本迟早漂移；
  · 事实库共用 DESIGN-FACTS.jsonl，但**只取 domain=auto**并滤掉手机评测
    （该库里 ui 类混进了 Palm Pre 手机参数，对汽车内容是答非所问）。

纪律：
  · 未登录 → NEED-LOGIN，不硬凑内容、不猜着写；
  · 每拍必落台账（含 SKIP），否则健康线会被判 STALE；
  · 出稿只进人审队列，发布权在 CEO。
"""
import json
import os
import re
import sys
import time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SOCIAL = os.path.join(ROOT, "cph4", "fleet", "social")
DATA = os.path.join(SOCIAL, "dongchedi")
STATE = os.path.join(DATA, "state.json")
LEDGER = os.path.join(DATA, "LOOP-LEDGER.jsonl")
HOT = os.path.join(DATA, "HOT.jsonl")
TOPICS = os.path.join(DATA, "TOPICS.jsonl")
DRAFTS = os.path.join(DATA, "drafts")
FACTS = os.path.join(SOCIAL, "zhihu", "DESIGN-FACTS.jsonl")
# 补料请求队列：与 zhihu_loop.CAR_REQUESTS 指向同一个文件（约定，不 import）。
CAR_REQUESTS = os.path.join(SOCIAL, "zhihu", "CAR-REQUESTS.jsonl")

PROFILE = os.path.expanduser("~/.fluxgroup/browser-dcd")
CHROME = os.path.expanduser(
    "~/.fluxgroup/chrome/chrome-mac-arm64/Google Chrome for Testing.app"
    "/Contents/MacOS/Google Chrome for Testing")
VENV_PY = os.path.join(ROOT, ".venv-housing", "bin", "python")
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

HOME = "https://www.dongchedi.com/"
# 内容页探针：资讯/文章列表是发布与阅读的主通道，实测它比首页更早暴露登录墙。
CONTENT_PROBE = "https://www.dongchedi.com/news"
PAGE_WAIT_S = 4.0


def _ensure_pw():
    """playwright 只装在 .venv-housing；换解释器重跑（带哨兵防递归）。"""
    try:
        import playwright  # noqa: F401
        return
    except Exception:
        pass
    if os.environ.get("DCD_REEXEC") == "1" or not os.path.exists(VENV_PY):
        raise SystemExit("playwright 不可用，且无法换解释器（%s）" % VENV_PY)
    os.environ["DCD_REEXEC"] = "1"
    os.execv(VENV_PY, [VENV_PY, os.path.abspath(__file__)] + sys.argv[1:])


def iso():
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def _rows(p):
    out = []
    try:
        with open(p, encoding="utf-8") as f:
            for ln in f:
                ln = ln.strip()
                if ln:
                    try:
                        out.append(json.loads(ln))
                    except Exception:
                        pass
    except FileNotFoundError:
        pass
    return out


def _append(p, rec):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def load_state():
    try:
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(d):
    os.makedirs(DATA, exist_ok=True)
    d["ts"] = iso()
    d["ts_epoch"] = time.time()
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, STATE)


# ---------------------------------------------------------------- 登录态判定
# 懂车帝未登录时，任何内容页正文只有登录框（body 长度 ~46 字符）。
# 这是实测出来的强信号：不用猜 cookie 名，只看正文是否被登录框顶替。
LOGIN_WALL_MARKS = ("手机验证码登录", "登录即表示你同意", "未注册手机号验证通过后将自动注册")


def classify(login_wall, body_len, reachable=True, hard_block=False):
    """三态：OK / NEED-LOGIN / BLOCKED / DOWN。给不出证据就当 NEED-LOGIN，不假装 OK。"""
    if not reachable:
        return {"status": "DOWN", "why": "懂车帝不可达"}
    if hard_block:
        return {"status": "BLOCKED", "why": "接口返回风控/异常，整拍退避"}
    if login_wall:
        return {"status": "NEED-LOGIN", "why": "内容页被登录墙顶替（需 CEO 手机验证码登录一次）"}
    if body_len < 200:
        return {"status": "NEED-LOGIN", "why": "正文过短(%d)，疑似登录墙的另一种形态" % body_len}
    return {"status": "OK", "why": "首页正文可见"}


def probe(log=print):
    """开两页：首页判可达+抓热搜，内容页判登录墙。

    为什么必须分两页：首页免登录也能看到车名和热搜（正文几千字），
    只看首页会把状态判成 OK；而内容页/发布入口全被登录墙顶替。
    把这两件事合成一个判据，就会出现「状态绿、发布永远做不到」——
    最典型的假绿（2026-11-29 实测：首页 OK，article/news/rank/community 全弹登录框）。
    """
    _ensure_pw()
    from playwright.sync_api import sync_playwright
    hot = []
    body_len = {"v": 0}
    wall = {"home": False, "content": False}

    def on_resp(r):
        try:
            u = r.url
            if "searchpage/launcher/main" in u:
                j = json.loads(r.text())
                for board in (j.get("data") or {}).get("rank_board") or []:
                    if board.get("rank_name") != "热搜榜":
                        continue
                    for t in board.get("tops") or []:
                        kw = (t.get("title") or "").strip()
                        if kw:
                            hot.append({"keyword": kw, "ts": iso()})
        except BaseException:
            pass

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            PROFILE, headless=True, executable_path=CHROME,
            user_agent=UA, locale="zh-CN", viewport={"width": 1440, "height": 900})
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.on("response", on_resp)
            page.goto(HOME, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(int(PAGE_WAIT_S * 1000))
            t0 = page.inner_text("body") or ""
            body_len["v"] = len(t0)
            wall["home"] = any(m in t0 for m in LOGIN_WALL_MARKS)
            # 内容页：资讯列表与正文是发布/阅读的主通道，它的状态才是"能不能发"
            page.goto(CONTENT_PROBE, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(int(PAGE_WAIT_S * 1000))
            t1 = page.inner_text("body") or ""
            wall["content"] = (any(m in t1 for m in LOGIN_WALL_MARKS)
                               or len(t1) < 200)
        finally:
            ctx.close()
    v = classify(wall["content"] or wall["home"], body_len["v"])
    v["home_ok"] = not wall["home"] and body_len["v"] > 200
    return v, hot


# ---------------------------------------------------------------- 选题
# 手机评测混进设计事实库（Palm Pre 的 3.1 英寸屏挂在 domain=ui）：对汽车内容
# 是答非所问。词表与过滤判据都从 zhihu_loop 取**同一份正身**，不在本文件另存一套
# ——两套副本迟早漂移，一处改了另一处不知道。
# 一篇 250-400 字的车友圈贴，用 3 条同车事实就够；原先拍 4 条会把能写的题挡住。
# 门槛低不等于质量低：真正的护栏是"同车 + 每个数字带出处"，不是条数。
MIN_FACTS = 3
CAR_KWS = ("屏", "中控", "仪表", "HUD", "座舱", "车机", "方向盘", "座椅",
           "轴距", "轮毂", "大灯", "内饰", "续航", "电池", "智驾", "悬架")

# 题目里这些词不是"主体"，抽主体时要剔掉，否则"上市/配置"会把所有事实都算命中。
GENERIC_TOPIC_WORDS = {"上市", "全新", "配置", "车型", "销量", "曝光", "命名",
                       "回应", "工厂", "停产", "概念车", "分析", "首周", "信息",
                       "到底", "怎么样", "这车", "新车", "谍照", "挑战", "实测"}
# 领域通用词：这些词**每条车机事实都会出现**，留着它们等于没有主体过滤。
# 实锚：题目「小鹏 G9L 座舱屏幕」曾命中冠道那条，只因它以「智能座舱」结尾。
DOMAIN_COMMON = {"座舱", "屏幕", "中控", "仪表", "车机", "方向盘", "座椅",
                 "内饰", "续航", "电池", "智驾", "悬架", "轮毂", "大灯",
                 "轴距", "界面", "交互", "设计", "体验", "尺寸", "系统",
                 "抬头", "显示", "液晶", "智能", "功能", "芯片", "大屏",
                 "座舱屏", "舱屏幕", "座舱屏幕",
                 # 单位与通用搭配：它们出现在几乎每条事实里，留着等于没过滤
                 # （实锚：「五屏联动」曾因 Lafa5 那句「三屏联动」而误命中）
                 "英寸", "毫米", "像素", "联动", "屏联", "屏联动", "三屏",
                 "双屏", "多屏", "全系", "标配", "搭载", "支持", "采用"}


# 品牌与两字车型：两字车名（冠道/问界/泰山/海豹）必须能过闸，
# 否则「命中≥3 字」这条规则会把它们全部误杀（2026-11-29 复盘实锚：
# car_facts("冠道") 返回 0 条，而库里明明有「全新冠道…」那条）。
BRANDS = {
    "比亚迪", "小鹏", "理想", "蔚来", "问界", "极氪", "特斯拉", "丰田", "本田",
    "日产", "大众", "奥迪", "宝马", "奔驰", "奇瑞", "长安", "吉利", "领克",
    "深蓝", "阿维塔", "智己", "传祺", "荣威", "五菱", "长城", "哈弗", "魏牌",
    "坦克", "捷途", "星途", "红旗", "沃尔沃", "雷克萨斯", "凯迪拉克", "林肯",
    "福特", "雪佛兰", "别克", "现代", "起亚", "马自达", "斯柯达", "标致",
    "雪铁龙", "三菱", "铃木", "保时捷", "路虎", "捷豹", "英菲尼迪",
    # 两字车型（会随事实库增长而补充）
    "冠道", "海豹", "泰山", "亚洲龙", "凯美瑞", "雅阁", "天籁", "帕萨特",
    "迈腾", "速腾", "思域", "轩逸", "朗逸", "途观", "探岳", "汉兰达",
    "星越", "博越", "坦克", "哈弗", "飞度", "缤智", "皓影", "奇骏",
    "极光", "揽胜", "发现", "锐界", "蒙迪欧", "君威", "君越", "昂科威",
}
_CAR_NAMES_CACHE = {"ts": 0, "names": None}


def _car_names():
    """已知车名集合：品牌表 + 事实库学到的 + 含数字的字母型号。

    字母型号只认"含数字"的（Lafa5/G9L/NX7/QQ3），
    这样 AR-HUD / W-HUD / SA8295P / LED 这类通用缩写不会混进来
    ——它们在 11 条事实里都有，放进来等于没有主体过滤。
    """
    now = time.time()
    if _CAR_NAMES_CACHE["names"] is not None and now - _CAR_NAMES_CACHE["ts"] < 300:
        return _CAR_NAMES_CACHE["names"]
    names = set(BRANDS)
    for r in _rows(FACTS):
        if r.get("domain") != "auto":
            continue
        c = r.get("claim") or ""
        for m in re.finditer(r"全新\s*([\u4e00-\u9fa5]{2,4})", c):
            names.add(m.group(1))
        for m in re.finditer(r"[A-Za-z][A-Za-z0-9\.\-]{1,11}", c):
            t = m.group(0)
            if any(ch.isdigit() for ch in t):     # 含数字才当型号
                names.add(t)
    _CAR_NAMES_CACHE.update(ts=now, names=names)
    return names


def _subject_hit(claim, toks):
    """claim 是否属于题目里那台车。

    规则：命中至少 2 个主体词，或命中 1 个长度≥3 的词，或命中的是已知车名。
    为什么需要前两条：滑动窗口会产出「外观」「三屏」这类 2 字通用词，
    只要有一条事实碰巧写到「外观上，QQ 啡车…」就会被算成"同一台车"，
    于是稿子里混进别的车（2026-11-29 实锚，Lafa5 的稿子里出现了 QQ 啡车）。
    为什么需要第三条：只有前两条的话，两字车名（冠道/问界/泰山）会被全部误杀，
    car_facts 报"0 条"，让人以为没料（复盘时发现的真 bug）。
    """
    hits = [t for t in toks if t and t in claim]
    if not hits:
        return False
    if len(hits) >= 2:
        return True
    names = _car_names()
    return any(len(t) >= 3 or t in names for t in hits)


def _subject_tokens(topic):
    """从题目里抽"这台车是谁"的候选词。

    为什么需要：事实库是**全车型混合**的。只按"界面词命中数"取前 8 条，
    会把冠道的 15.4 英寸屏 + Lafa5 的 17.3 英寸屏 + 另一个品牌的下放策略
    拼成一台"比亚迪海豹"——数字全有出处，主体全错。这种稿比编数字更危险：
    闸查得出"没出处"，查不出"张冠李戴"（2026-11-29 实锚，第一稿就是这样）。
    """
    import re as _re
    toks = set()
    # 中文必须用滑动窗口：贪婪匹配 `[\u4e00-\u9fa5]{2,4}` 会把「比亚迪海豹」
    # 切成「比亚迪海」，「海豹」这个真正的车名反而抽不出来（自检当场抓到）。
    for seg in _re.findall(r"[\u4e00-\u9fa5]+", topic or ""):
        for n in (2, 3, 4):
            for i in range(len(seg) - n + 1):
                toks.add(seg[i:i + n])
    toks |= set(_re.findall(r"[A-Za-z][A-Za-z0-9\-\.]{1,11}", topic or ""))
    drop = GENERIC_TOPIC_WORDS | DOMAIN_COMMON
    return {t for t in toks if t not in drop}


def car_facts(topic=None, limit=8):
    """懂车帝专用事实清单：只认 domain=auto，且过手机过滤 + 出处分级。

    给了 topic 就再做一层**主体过滤**：只要 claim 里出现题目主体词的那些条。
    过滤后不足 limit 条就如实返回不足——调用方应当报缺料，不许拿别车的事实凑数。
    """
    try:
        import zhihu_loop as Z
    except Exception:
        return []
    rows = [r for r in _rows(FACTS) if (r.get("domain") == "auto")]
    toks = _subject_tokens(topic) if topic else set()
    # 题目里抽不出任何主体（车型/品牌/型号）时，不能放行全库——那正是张冠李戴的入口。
    # 这种情况下"没有该车材料"就是唯一诚实的答案。
    if topic and not toks:
        return []
    scored = []
    # 两步判主体：先用 claim 自己认车，再把"同一篇文章"里的兄弟句子算进来。
    # 为什么需要第二步：一篇文章的第二条事实常常不再重复车名（「后排则配了一块
    # 21.4 英寸 3K 娱乐吸顶屏」），只看 claim 会把它丢掉（2026-11-29 实锚：
    # 岚图泰山 3 条事实只认得出 1 条）。为什么按 url 而不是按标题：标题兜底会串车
    # ——「比亚迪海豹」撞上标题写着「比亚迪大汉」的文章（同品牌不同车），负控当场抓到。
    # 按 url 归属的前提是**同一篇里已经有一句点名这台车**，多车对比稿也因此不会漏料。
    def usable(r):
        c = (r.get("claim") or "").strip()
        if not c or not Z._keep_fact(c, is_car=True) or not Z._real_source(r):
            return None
        sc = sum(1 for k in CAR_KWS if k in c)
        return (sc, c, Z._real_source(r)) if sc else None

    titled = {}      # url -> 这篇文章里已经点名本车的事实条数
    cand = []
    for r in rows:
        u = usable(r)
        if not u:
            continue
        cand.append((r, u))
        if toks and _subject_hit(u[1], toks):
            titled[r.get("url") or ""] = titled.get(r.get("url") or "", 0) + 1
    for r, (sc, c, src) in cand:
        if toks and not _subject_hit(c, toks) and not titled.get(r.get("url") or ""):
            continue      # 主体不符，而且同篇没有一句点名本车 → 别的车的事实
        scored.append((sc, c, src))
    scored.sort(key=lambda t: -t[0])
    out, seen = [], set()
    for _, c, src in scored:
        if c in seen:
            continue
        seen.add(c)
        out.append({"claim": c, "source": src})
        if len(out) >= limit:
            break
    return out


# 禁用选题词：2026-11-23 懂车帝按《网络测评活动规范》收紧创作者规则，
# 不再开放多车对比、公开测试需资质（财联社/凤凰网报道+官方回应）。
# 我们没有测试资质也没有测试条件，写"实测"就是双重违规。
# 这是**选题入口**的红线，不是出稿时才拦——省下来的算力比拦下来的更值。
BANNED_TOPIC_KWS = ("对比", "横评", "PK", "谁更强", "哪个好", "实测",
                    "拆解", "测试", "挑战赛")
# 行业事件类热搜：这些题**天生没有可引用的配置事实**，采多少料都写不了。
# 实锚（2026-11-29）：给「全新斯柯达速派谍照曝光」「奇瑞新SUV命名舒享家」定向采了
# 21 条卡片，事实库一条没增——谍照/命名/停产这类新闻里没有屏幕尺寸、没有座椅布局。
# 与其采完才发现写不了，不如在入口就拦掉，把采集额度留给能写的车。
INDUSTRY_EVENT_KWS = ("销量", "停产", "回应", "下线", "命名", "谍照", "曝光",
                      "降价", "涨价", "召回", "财报", "股价", "人事", "裁员",
                      "工厂", "产能", "融资", "合作", "签约", "投诉")


def _topic_banned(title):
    t = title or ""
    return any(k in t for k in BANNED_TOPIC_KWS)


def _is_industry_event(title):
    """行业事件类：写不了"看得见摸得着"的车，只写得了新闻。"""
    t = title or ""
    return any(k in t for k in INDUSTRY_EVENT_KWS)


def add_topics(hot, log=print):
    """热搜词 → 选题。懂车帝读者搜的是具体车型/具体事，所以选题要求是个可写的具体题。"""
    if not hot:
        return 0
    # 去重按 keyword 判，不能按 title：短热搜词会被补成「X，这车到底怎么样」，
    # 拿 title 比就会每次都判成新词（自检当场抓到过）。
    have = {(t.get("keyword") or "").strip() for t in _rows(TOPICS)}
    have |= {(t.get("title") or "").strip() for t in _rows(TOPICS)}
    n = skipped = industry = 0
    for h in hot:
        kw = h["keyword"].strip()
        if not kw or kw in have:
            continue
        if _topic_banned(kw):
            skipped += 1
            continue
        if _is_industry_event(kw) or _is_industry_event(kw + "，这车到底怎么样"):
            # 行业事件类不进池：不是"暂时缺料"，是**这类题本质上写不了**。
            # 记下来（不静默丢）便于回看哪些热搜被挡、为什么。
            _append(TOPICS, {"title": kw, "keyword": kw, "platform": "dongchedi",
                             "ts": iso(), "status": "industry-event",
                             "why": "行业事件类：无配置事实可引用，不写"})
            have.add(kw)
            industry += 1
            continue
        # 热搜词本身往往就是题目；太短的（<8 字）补成可写的题
        title = kw if len(kw) >= 8 else kw + "，这车到底怎么样"
        _append(TOPICS, {"title": title, "keyword": kw, "platform": "dongchedi",
                         "ts": iso(), "status": "open"})
        have.add(kw)
        n += 1
    log("[dcd] 新增选题 %d 条（热搜 %d，按规禁 %d，行业事件 %d）"
        % (n, len(hot), skipped, industry))
    return n


def pick_topic(exclude=()):
    rows = [r for r in _rows(TOPICS)
            if r.get("status") == "open" and r.get("title") not in set(exclude or ())]
    if not rows:
        return None
    return rows[-1]


def _topic_car(topic_title):
    """从题目里认出"是哪台车"，用于向采集侧要料。"""
    toks = _subject_tokens(topic_title or "")
    names = _car_names()
    for t in sorted(toks, key=len, reverse=True):
        if t in names:
            return t
    return None


def request_material(car, log=print):
    """把缺料车型投给知乎线的补料队列（文件解耦，不抢它的 profile）。

    为什么这么做：缺料时停在这里等，等于把"采集通道明明通着"这个条件浪费掉。
    投一行请求，知乎线下拍就会优先搜这台车，事实自动回流。

    但必须去重：每拍都无条件追加，队列会每小时长一行同样两台车（2026-11-29 实测
    6 小时 14 行、零产出），把"已请求"变成一句自己对自己说的空话。

    返回值只表示"这一拍真的投出了请求"。台账拿它写「已请求补料」——冷却期内没投
    却照样写"已请求"，就是台账自证（2026-11-29 实测抓到）。
    """
    if not car:
        return False
    try:
        now = time.time()
        for r in _rows(CAR_REQUESTS)[-20:]:
            if (r.get("car") or "") != car:
                continue
            ts = (r.get("ts") or "")[:19]
            try:
                age_h = (now - time.mktime(time.strptime(ts, "%Y-%m-%dT%H:%M:%S"))) / 3600
            except Exception:
                age_h = 99
            if age_h < 6:
                log("[dcd] 补料请求已在队列（%s，%.1f 小时前），本轮不重复投" % (car, age_h))
                return False
        _append(CAR_REQUESTS, {"car": car, "from": "dongchedi", "ts": iso()})
        log("[dcd] 已向采集侧请求补料：%s" % car)
        return True
    except Exception:
        return False


def mark_no_material(topic, got, log=print):
    """把"这题我们没材料"写进选题库。

    为什么不静默跳过：缺料是**补料的指令**，不是要藏起来的失败。
    下轮补料脚本读这个标记就知道该去找哪台车的资料。
    """
    rows = _rows(TOPICS)
    for r in rows:
        if (r.get("title") or "") == (topic.get("title") or "") and r.get("status") == "open":
            r["status"] = "no-material"
            r["no_material_at"] = iso()
            r["facts_found"] = got
    with open(TOPICS, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    log("[dcd] 标记缺料：%s（只有 %d 条同主体事实）" % (topic.get("title"), got))
    request_material(_topic_car(topic.get("title")), log=log)


def mark_status(topic, status, why="", log=print):
    """改选题状态（written / dropped 等）。"""
    rows = _rows(TOPICS)
    for r in rows:
        if (r.get("title") or "") == (topic.get("title") or "") and r.get("status") == "open":
            r["status"] = status
            r["marked_at"] = iso()
            if why:
                r["why"] = why[:120]
    with open(TOPICS, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    log("[dcd] 选题标记 %s：%s" % (status, topic.get("title")))


# ---------------------------------------------------------------- 出稿
def write_draft(login="UNKNOWN", log=print):
    """汽车图文：本地 4B + 只许引用 auto 事实 + 具体物/数字出处两闸。

    不做「结构闸」——那是按公众号长文标定的（段落中位 78 字/8-10 图），
    拿它判汽车短图文会把正常稿判死；懂车帝侧的结构判据还没标定，先不假装有。

    关键一步：事实必须与题目**同一台车**。第一稿就是反面教材——
    题目是比亚迪海豹，正文用了冠道的 15.4 英寸屏和 Lafa5 的 17.3 英寸屏，
    数字全有出处却张冠李戴。所以没材料就换题，换完还是没料就报缺料。
    """
    tried = []
    for _ in range(3):
        topic = pick_topic(exclude=tried)
        if not topic:
            # 两种"没题"必须分开说：一种是池子空（该去采热搜），
            # 一种是池子里的题全缺料（该去补事实）。混成一句会指错方向。
            n_all = len(_rows(TOPICS))
            n_nm = len([r for r in _rows(TOPICS) if r.get("status") == "no-material"])
            if n_nm:
                return 6, "选题 %d 条里 %d 条缺该车事实——需补料，不是需采热搜" % (n_all, n_nm)
            return 6, "选题库空（%d 条），先采热搜" % n_all
        title = topic["title"]
        tried.append(title)
        facts = car_facts(title, limit=8)
        if len(facts) < MIN_FACTS:
            mark_no_material(topic, len(facts), log=log)
            continue
        rc, why = _write_one(title, facts, login=login, log=log)
        if rc == 0:
            # 出完必须标记，否则下一拍照样选这道题、重新生成、覆盖同一个文件——
            # 白烧算力，还会把人工改过的稿子盖掉（2026-11-29 复盘实锤：
            # 台账里连着两条 OK 指向同一个 2026-11-29.md）。
            mark_status(topic, "written", why=why, log=log)
            return rc, why
        if rc == 5:
            return rc, why
        # 模型排队等软失败不换题，直接返回（换题也还是没模型）
        if rc in (1, 4, 6):
            return rc, why
    return 6, "试过 %d 题，都没有该车材料：%s" % (len(tried), "、".join(tried[:3]))


def _write_one(title, facts, login="UNKNOWN", log=print):
    try:
        import llm_client as L
    except Exception as e:
        return 1, "llm_client 不可用：%s" % str(e)[:40]
    fact_block = "\n".join("- %s（出处：%s）" % (f["claim"], f["source"]) for f in facts)
    # 样本比形容词有效：4B 不会因为看到「要有逻辑」就写得有逻辑，它会照抄样本的结构。
    # 所以 prompt 里放一整篇短文，而不是一串"要生动/不要罗列"的形容词。
    # 规格与病因见 cph4/fleet/social/WRITING-SPEC-v1.md。
    SAMPLE = (
        "三块屏，最难的不是做大。\n\n"
        "坐进这台车最先注意到的不是那块 17.3 英寸 3K 屏（据 ifanr.com），"
        "是它和 8.8 英寸仪表、50 英寸 AR-HUD 之间的分工。\n\n"
        "三屏联动听着像堆料。真正决定好不好用的，是谁该显示什么："
        "仪表管速度和限速，HUD 管导航箭头，中控才轮到娱乐。分工错了，屏幕再大也是干扰源。\n\n"
        "这套组合取向很清楚——把「看得远」交给 HUD，把「用得细」留给中控。"
        "配合 1880mm 宽体和无框车门（据 ifanr.com），车的性格是往「显眼」走的，不是往「克制」走的。\n\n"
        "所以它适合愿意为视觉体验付费的人。如果你开车只想快点到，这套东西对你是负担——"
        "多一块屏，就多一处要忽略的地方。"
    )
    prompt = (
        "你在懂车帝写一条汽车图文给正在选车的人看。他们刷信息流，给你三秒。\n\n"
        "【样本｜照这个结构和语感写，只学结构，不要照抄内容】\n%s\n\n"
        "题目：%s\n\n"
        "【可用事实｜全部属于这一台车；数字只能从这里来，用一条写一条出处】\n%s\n\n"
        "硬要求：\n"
        "1. 第一句必须是**一个判断或一个具体场景**，不能是「XX 配备 XX」。\n"
        "2. 中间必须有一个「为什么」：这套东西解决了什么问题、代价是什么。\n"
        "   只夸不写代价，读者不信。\n"
        "3. 数字跟着观点走：先给判断，再用数字印证，不许反过来罗列参数。\n"
        "4. 全文 250-400 字。**每段不超过三句**，手机上三行就是屏。\n"
        "5. 每个数字后面必须紧跟「（据 出处）」，照抄样本这个格式；不写就不用那个数字。\n"
        "6. 结尾落到具体的人：什么情况下这车不适合你。\n"
        "   禁止写「适合追求科技感的用户」「不适合预算敏感的消费者」这种谁都能用的话。\n"
        "7. 不许编试驾里程/价格/「我提了这台车」；不许做多车对比；不许写实测。\n"
        "只输出正文。\n" % (SAMPLE, title, fact_block))
    r = L.generate(prompt, cls="resident", keep_alive="10m", num_predict=700,
                   timeout=300, think=False)
    if not r.get("ok"):
        # llm_client 的 rc：3=缺令牌(缺料) 4=熔断 5=训练独占 1=真故障。
        # 训练独占、模型被别的线占着，都是**排队**不是故障——记成 FAIL 会让人
        # 去查浏览器和代码，实际只要等。这三种必须走 DEFER（rc 6）。
        if r.get("rc") in (3, 4, 5):
            return 6, "模型排队/缺料（rc=%s）：%s" % (r.get("rc"), str(r.get("why"))[:60])
        return 1, "模型失败：%s" % str(r.get("why"))[:60]
    text = (r.get("text") or "").strip()
    try:
        import zhihu_loop as Z
    except Exception as e:
        return 1, "闸不可用：%s" % str(e)[:40]
    items = Z.concrete_items(text)
    if len(items) < 3:
        r2 = L.generate(prompt + "\n补充：上一版缺可核验数字。这次必须出现至少 3 个上面事实里的具体数字。\n",
                        cls="resident", keep_alive="10m", num_predict=700,
                        timeout=300, think=False)
        t2 = ((r2.get("text") or "").strip() if r2.get("ok") else "")
        if len(Z.concrete_items(t2)) > len(items):
            text, items = t2, Z.concrete_items(t2)
    if len(text) < 150:
        return 1, "稿子过短（%d 字）" % len(text)
    if len(items) < 3:
        return 5, "具体物不足（%d 个：%s）——按纪律不出稿" % (
            len(items), "/".join(sorted(items))[:40])
    bad = Z.unsourced_numbers(text)
    if bad:
        # 漏写出处是"模型没照格式写"，不是"内容错"，所以先带提示重写一次再判。
        r3 = L.generate(prompt + (
            "\n补充：上一版里有 %d 个数字后面没写括号出处（%s）。"
            "这一次每个数字后面都必须紧跟「（据 出处）」，否则不要用这个数字。\n"
            % (len(bad), "/".join(bad[:4]))),
            cls="resident", keep_alive="10m", num_predict=700, timeout=300, think=False)
        t3 = ((r3.get("text") or "").strip() if r3.get("ok") else "")
        if t3 and not Z.unsourced_numbers(t3) and len(Z.concrete_items(t3)) >= 3:
            text = t3
            items = Z.concrete_items(t3)
            bad = []
    if bad:
        return 5, "数字无出处（%d 个：%s）——按纪律不出稿" % (len(bad), "/".join(bad[:5]))
    os.makedirs(DRAFTS, exist_ok=True)
    day = datetime.now().strftime("%Y-%m-%d")
    p = os.path.join(DRAFTS, day + ".md")
    # 未登录时风格未标定：把这件事写在稿子头上，人审时才知道该按什么标准看它。
    tag = "STYLE-UNCALIBRATED" if login == "NEED-LOGIN" else "STYLE-CALIBRATED"
    # 4B 目前写不出"文章"（2026-11-29 三种打法实测全不合格，见
    # cph4/fleet/social/dongchedi/SAMPLE-HUMAN-20261129.md）。所以落盘时文件名带
    # .4b-low、状态标 DRAFT-4B-LOW —— 它是素材不是成品，不许冒充 NEEDS-HUMAN。
    low = True
    p = os.path.join(DRAFTS, day + (".4b-low.md" if low else ".md"))
    with open(p, "w", encoding="utf-8") as f:
        f.write("<!-- 懂车帝｜题目：%s\n"
                "     席位：resident/4B；状态 %s；%s\n"
                "     注意：4B 稿只作素材。结构/逻辑/是否编造都需人改写，"
                "对照标准见 SAMPLE-HUMAN-20261129.md -->\n\n"
                % (title, "DRAFT-4B-LOW" if low else "NEEDS-HUMAN", tag))
        f.write(text + "\n")
    man = {"date": day, "topic": title, "chars": len(text),
           "status": "DRAFT-4B-LOW" if low else "NEEDS-HUMAN",
           "style": tag, "facts_used": len(facts), "concrete": sorted(items)[:8]}
    json.dump(man, open(os.path.join(DRAFTS, day + (".4b-low.json" if low else ".json")),
                        "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    # 记已写，避免同一题反复出
    for t in _rows(TOPICS):
        pass
    log("[dcd] 草稿 %d 字 → %s（具体物 %d，事实 %d）" % (len(text), p, len(items), len(facts)))
    # 返回值必须带产物路径：台账里只写「草稿已出」时，没人能核验它是否真存在，
    # 于是 OK 变成一个不可查的宣称（2026-11-29 复盘时正是这么发现的）。
    return 0, "4B 素材稿（DRAFT-4B-LOW，需人改写）：%s" % p


# ---------------------------------------------------------------- 一拍
def decide(st=None):
    st = st if st is not None else load_state()
    rows = _rows(TOPICS)
    opens = [r for r in rows if r.get("status") == "open"]
    n_open = len(opens)
    n_nm = len([r for r in rows if r.get("status") == "no-material"])
    # 真正的判据是"有没有**有料**的题"，不是题数。
    # 只看题数会让一条完全够料的题被"总数不足 5"挡住（2026-11-29 实锚：
    # Lafa5 有 4 条事实可写，却因为 open 只有 4 条被判"需补料"而不出稿）。
    writable = [r for r in opens
                if len(car_facts(r.get("title") or "", limit=8)) >= MIN_FACTS]
    if not writable:
        if n_nm >= 5 or n_open >= 3:
            # 池子里有题但都缺料：去采热搜是白跑（馆藏热搜就那 10 条，
            # 反复采只会新增 0 条然后记 OK——这是"采到 0 条也算成功"的假绿）。
            return {"phase": "need-material",
                    "why": "有料的可写题 0 条（缺料 %d / 待写 %d）——需补料" % (n_nm, n_open)}
        return {"phase": "collect", "why": "选题不足（缺料 %d），先采热搜" % n_nm}
    if st.get("login") == "NEED-LOGIN":
        return {"phase": "write",
                "why": "未登录：只出稿不发布（有料可写 %d 条）" % len(writable)}
    return {"phase": "write", "why": "有料可写 %d 条，出一稿" % len(writable)}


def once(dry=False, log=print):
    os.makedirs(DATA, exist_ok=True)
    t0 = time.time()
    v, hot = probe(log=log)
    st = load_state()
    st["login"] = v["status"]
    save_state(st)
    if hot:
        _append(HOT, {"ts": iso(), "items": hot})
    d = decide(st)
    res = {"ts": iso(), "ts_epoch": time.time(), "probe": v["status"],
           "hot": len(hot), "phase": d["phase"]}
    try:
        if d["phase"] == "collect":
            n = add_topics(hot, log=log)
            # 采到 0 条不能记 OK：热搜就那 10 条，反复采必然 0 新增，
            # 记 OK 就是"采到 0 条也算成功"的假绿。0 新增 → EMPTY。
            if n > 0:
                res.update(status="OK", why="%s；新增选题 %d" % (d["why"], n))
            else:
                res.update(status="EMPTY", why="%s；热搜无新增（池子已满）" % d["why"])
        elif d["phase"] == "need-material":
            # 明确挂在缺料上，而不是伪装成"在采"。
            # 同时把缺料车型投给采集侧：停在这里等人催，等于把"搜索通道明明通着"
            # 这个条件浪费掉。投一行请求，知乎线下拍就会优先搜这台车。
            opens = [r for r in _rows(TOPICS) if r.get("status") == "open"]
            asked, inflight = [], []
            for r in opens[:3]:
                t = r.get("title") or ""
                if len(car_facts(t, limit=8)) < MIN_FACTS:
                    car = _topic_car(t)
                    if car:
                        if request_material(car, log=log):
                            asked.append(car)
                        elif car not in inflight:
                            inflight.append(car)
            tag = ""
            if asked:
                tag = "；新投补料：" + "/".join(asked)
            if inflight:
                tag += "；补料在途（未重复投）：" + "/".join(inflight)
            res.update(status="DEFER", why=d["why"] + tag)
        elif d["phase"] == "write":
            # 写稿前顺手把当拍热搜入册：不采就一直吃旧题，池子会干。
            add_topics(hot, log=log)
            rc, why = write_draft(login=v["status"], log=log)
            # rc 语义见 main()：1=故障、5=按纪律不出稿、6=缺料。
            # 6 判 DEFER（补料后能重试），不能判 FAIL——那是把"缺料"报成"坏了"。
            if rc == 0:
                stt = "OK"
            elif rc == 5:
                stt = "BLOCKED"
            elif rc == 6:
                stt = "DEFER"
            else:
                stt = "FAIL"
            res.update(status=stt, rc=rc, why=why)
        else:
            res.update(status="DEFER", why=d["why"])
    except BaseException as e:
        res.update(status="FAIL", why="%s: %s" % (type(e).__name__, str(e)[:80]))
    res["dur_s"] = round(time.time() - t0, 1)
    _append(LEDGER, res)
    log("[dcd] %s | %s" % (res.get("status"), str(res.get("why"))[:100]))
    return res


# ---------------------------------------------------------------- 自检
def self_test():
    cases = []

    def chk(name, cond):
        cases.append((name, bool(cond)))

    # 登录墙三态：这是本线最关键的判据——判错会把"写不出稿"归因成"模型不行"
    chk("登录墙 → NEED-LOGIN",
        classify(True, 46)["status"] == "NEED-LOGIN")
    # 必须单独钉住 login_wall 这一条判据：上面那个用例 body_len=46 会被
    # 「正文过短」那条兜住，把 login_wall 判据改坏也照样绿（负控当场抓到过）。
    chk("登录墙 + 长正文（只靠 login_wall 判据）→ NEED-LOGIN",
        classify(True, 3000)["status"] == "NEED-LOGIN")
    chk("首页正文可见 → OK",
        classify(False, 2000)["status"] == "OK")
    chk("正文过短（登录墙变体）→ NEED-LOGIN",
        classify(False, 120)["status"] == "NEED-LOGIN")
    chk("不可达 → DOWN", classify(False, 0, reachable=False)["status"] == "DOWN")
    chk("硬风控 → BLOCKED", classify(False, 900, hard_block=True)["status"] == "BLOCKED")

    # 出处分级：generic 不许当出处
    chk("generic 退到 url host",
        __import__("zhihu_loop")._real_source(
            {"sources": ["generic"], "url": "https://www.ifanr.com/x"}) == "ifanr.com")
    chk("无 url 无真源 → None",
        __import__("zhihu_loop")._real_source({"sources": ["generic"]}) is None)
    chk("真源优先",
        __import__("zhihu_loop")._real_source(
            {"sources": ["gasgoo"], "url": "https://x.com"}) == "gasgoo")

    # 汽车事实过滤：手机评测必须被排除（Palm Pre 实锚）
    p = sys.path.insert(0, HERE)
    try:
        cf = car_facts(limit=30)
        chk("汽车事实不为空", len(cf) > 0)
        _Z = __import__("zhihu_loop")
        chk("无手机专属词",
            not any(any(w in f["claim"] for w in _Z.PHONE_ONLY_WORDS) for f in cf))
        chk("每条都有真出处",
            all(f["source"] and f["source"] != "generic" for f in cf))
    finally:
        if p == 0 or True:
            try:
                sys.path.remove(HERE)
            except ValueError:
                pass

    # 主体归属：句子自己点名，或同篇已有一句点名（url 归属）。
    _tk = _subject_tokens("岚图泰山")
    chk("句中不带车名 → 单看句子判不符",
        not _subject_hit("后排则配了一块 21.4 英寸 3K 娱乐吸顶屏", _tk))
    chk("句子点名 → 认这台车",
        _subject_hit("43.99 万元，只有一个配置，岚图泰山纯电版带来了三腔空悬", _tk))
    chk("别的车 → 判不符（负控）",
        not _subject_hit("问界内饰搭载鸿蒙座舱 5.0 系统", _tk))
    chk("只有通用词 → 不认（负控）",
        not _subject_hit("外观上，QQ 啡车采用了奶油白和阳光橘的双拼色设计",
                         _subject_tokens("Lafa5")))
    chk("同品牌不同车不许串（负控：标题兜底已撤）",
        not _subject_hit("大汉定位 D 级纯电旗舰轿车", _subject_tokens("比亚迪海豹")))

    # 选题：短热搜词要补成可写的题
    tmp = TOPICS
    globals()["TOPICS"] = os.path.join(DATA, "__st-topics.jsonl")
    try:
        if os.path.exists(globals()["TOPICS"]):
            os.remove(globals()["TOPICS"])
        n = add_topics([{"keyword": "新能源"}, {"keyword": "全新斯柯达速派谍照曝光"}], log=lambda *_: None)
        rows = _rows(globals()["TOPICS"])
        # 「谍照曝光」是行业事件类，现在会在入口被挡，所以只新增 1 条。
        chk("新增 1 条选题（谍照被挡）", n == 1)
        chk("短词被补成问句", any("到底怎么样" in r["title"] for r in rows))
        chk("行业事件不入可写池",
            not any(r.get("status") == "open" and "谍照" in (r.get("keyword") or "")
                    for r in rows))
        n2 = add_topics([{"keyword": "新能源"}], log=lambda *_: None)
        chk("重复热搜不重复入册", n2 == 0)
        # 红线：对比/测试类选题必须挡在入口（2026-11-23 平台规则）
        n3 = add_topics([{"keyword": "比亚迪海豹对比Model 3哪个好"},
                         {"keyword": "某车越野实测挑战赛"},
                         {"keyword": "奥迪Activesphere概念车亮相"}], log=lambda *_: None)
        rows2 = _rows(globals()["TOPICS"])
        chk("对比/实测类热搜被挡", n3 == 1)
        chk("被挡的词不进册",
            not any("对比" in (r.get("keyword") or "") or "实测" in (r.get("keyword") or "")
                    for r in rows2))
        chk("_topic_banned 正控", _topic_banned("A 对比 B") is True)
        chk("_topic_banned 负控（正常题不误杀）",
            _topic_banned("全新斯柯达速派谍照曝光") is False)

        # 主体过滤：第一稿张冠李戴（题目海豹、正文用冠道+Lafa5 的屏）就是因为没有这一层
        toks = _subject_tokens("比亚迪海豹DM-i上市")
        chk("主体词含车名", "海豹" in toks)
        chk("主体词剔除通用词（上市）", "上市" not in toks)
        chk("库里没有海豹 → 取 0 条（不许拿别车凑）",
            len(car_facts("比亚迪海豹DM-i上市", limit=8)) == 0)
        chk("库里有 Lafa5 → 取得到", len(car_facts("Lafa5 座舱配置", limit=8)) > 0)
        # 负控：不给题目时是全库混合取，所以一定比给题目时多——证明过滤确实生效
        chk("负控：不给题目时取到的更多（证明过滤在起作用）",
            len(car_facts(None, limit=8)) > len(car_facts("比亚迪海豹DM-i上市", limit=8)))
        # 领域通用词必须被剔：否则「座舱」会让每条事实都算命中
        t2 = _subject_tokens("小鹏 G9L 座舱屏幕")
        chk("领域通用词被剔除（座舱/屏幕）", "座舱" not in t2 and "屏幕" not in t2)
        chk("品牌与型号保留", "小鹏" in t2 and "G9L" in t2)
        chk("单位词被剔除（英寸）", "英寸" not in _subject_tokens("天际屏 30英寸"))
        # 题目抽不出主体时不许放行全库——那正是张冠李戴的入口
        chk("无可识别主体 → 0 条（不放行全库）",
            len(car_facts("9月首周新能源销量分析", limit=8)) == 0)
    finally:
        try:
            os.remove(globals()["TOPICS"])
        except Exception:
            pass
        globals()["TOPICS"] = tmp

    ok = sum(1 for _, c in cases if c)
    for name, c in cases:
        print(("  [PASS] " if c else "  [FAIL] ") + name)
    print("[dcd] self-test %d/%d %s" % (ok, len(cases), "PASS" if ok == len(cases) else "FAIL"))
    return 0 if ok == len(cases) else 1


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--facts", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.facts:
        for f in car_facts(12):
            print("-", f["source"], "|", f["claim"][:80])
        return 0
    if a.probe:
        v, hot = probe()
        print(json.dumps({"verdict": v, "hot": len(hot),
                          "sample": [h["keyword"] for h in hot[:8]]},
                         ensure_ascii=False, indent=1))
        return 0
    if a.once:
        r = once()
        # 返回码必须能区分五种结局，否则 line_runner 只能把它们压成二值：
        #   0 OK / 2 NEED-LOGIN（待 CEO 登录，不是故障）/ 3 EMPTY（采到 0）
        #   4 DEFER（资源排队：训练独占等）/ 5 BLOCKED（按纪律不出稿）/ 1 FAIL
        # NEED-LOGIN 单独一个码是关键：它既不是故障也不是成功，
        # 混进 FAIL 会让人去查浏览器，混进 OK 会让人以为能发内容。
        s = r.get("status")
        return {"OK": 0, "NEED-LOGIN": 2, "EMPTY": 3, "DEFER": 4,
                "BLOCKED": 5}.get(s, 1)
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
