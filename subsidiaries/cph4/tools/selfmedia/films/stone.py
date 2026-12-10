# -*- coding: utf-8 -*-
"""films/stone.py - 《石刻之约》的唯一 authored 源：世界（资产与锁定词面）+ 十场 + 镜头表。

运行：python subsidiaries/cph4/tools/selfsubsidiaries/media/films/stone.py [--scenes sc01,sc02]
  -> subsidiaries/cph4/fleet/mv-album-001-original/ASSET-SPECS-v2.json   （asset_lock.py build 登记板、目检后 sign）
  -> subsidiaries/cph4/fleet/mv-album-001-original/SHOTLIST-stone-v4.json （引擎补货用；每个镜头只引用资产 id）
  -> subsidiaries/cph4/fleet/mv-album-001-original/SCENES-stone-v1.json   （十场卡：地点/人物/道具/灯光键/时窗/存在用意）

规矩（MV-SOP-v3）：
  - 镜头文本只写"这一镜发生什么"；角色/场景/道具/灯光的词面取自已签资产卡的 look（引擎拼接），世界只说一遍
  - 每条文本过 prompt_lexicon 三名单闸（零否定/零模糊/零概念词）+ lint_shot_text（表演不字面化/不直视镜头/无年代错位）
  - 取材自《石刻之约-MASTER-叙事分镜总档-v1》（导演席 PASS + 十席过线）：镜头取景/切点在装配站按 EDL 取用
"""
import argparse, io, json, os, re, sys, importlib.util as _il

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
JAY = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "mv-album-001-jay")
P2 = "subsidiaries/media/mv-album-001-jay/asset-build-p2/"
CANON_P = "subsidiaries/cph4/fleet/mv-album-001-jay/ASSET-CANON/plates/"

_lex = _il.spec_from_file_location("prompt_lexicon", os.path.join(
    ROOT, "cph4", "fleet", "mv0001-handover", "outbound", "krea2", "prompt-writing-spec-v1", "prompt_lexicon.py"))
lex = _il.module_from_spec(_lex); _lex.loader.exec_module(lex)
_lint = _il.spec_from_file_location("lint_shot_text", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "lint_shot_text.py"))
lst = _il.module_from_spec(_lint); _lint.loader.exec_module(lst)

# 这一片的收尾句（按故事线）：古代=火光暖、现代=柜灯冷白；都压死黑
STYLE = {
    "ancient": "Shot on 35mm film with visible grain and halation on the flame, warm amber against deep crushed blacks, 16:9 frame.",
    "modern": "Shot on 35mm film with fine visible grain and soft halation on the case light, cool white against deep crushed blacks, 16:9 frame.",
    "": "Shot on 35mm film with visible grain, deep crushed blacks, 16:9 frame.",
}

# ---------------------------------------------------------------- 世界
# 选中的板（目检后定；换板只改这里，asset_lock 会因内容哈希变化让旧签名作废）
PLATE = {
    # 2026-12-03 21:05–22:00 导演席逐张目检定板（A/B 种子二选一、返工轮取合格版；记录见 MV-SOP-v3 的"定板记录"）
    "char-him": {"main": P2 + "him-front_ancient-v3.png",
                 "threequarter": P2 + "him-threequarter_ancient-v4.png", "profile": P2 + "him-profile_ancient-v3.png",
                 "wardrobe_ancient": P2 + "him-wardrobe_ancient_full-v2.png", "wardrobe_modern": P2 + "him-fullbody_modern-v3.png"},
    "char-her": {"main": P2 + "her-front_modern-v3.png",
                 "back_ancient": P2 + "her-back_ancient-v3.png", "fullbody_modern": P2 + "her-fullbody_modern-v2.png"},
    "loc-museum-hall": P2 + "loc-museum-hall-v2b.png",
    "loc-restoration-table": P2 + "loc-restoration-table-v1.png",
    "loc-scribe-desk": P2 + "loc-scribe-desk-v3.png",
    "loc-scribe-shed": P2 + "loc-scribe-shed-v2b.png",
    "loc-cuneiform-wall": P2 + "loc-cuneiform-wall-v3.png",
    "loc-relief-interior": P2 + "loc-relief-interior-v2.png",
    "loc-river-night": CANON_P + "loc-river-night-v1.png",
    "prop-stele-black": P2 + "prop-stele-black-v3.png",
    "prop-stele-face": P2 + "prop-stele-face-v1.png",
    "prop-tablet-clay": P2 + "prop-tablet-clay-v4.png",
    "prop-chisel": P2 + "prop-chisel-v4b.png",
    "prop-oil-lamp": CANON_P + "prop-oil-lamp-v1.png",
    "prop-glass-case": P2 + "prop-glass-case-v2.png",
    "prop-fire-bowl": P2 + "prop-fire-bowl-v3.png",
    "prop-brush": P2 + "prop-brush-v2.png",
    "prop-silver-hoop-earring": P2 + "prop-silver-hoop-earring-v2.png",
    "prop-goddess-statue": P2 + "prop-goddess-statue-v3.png",
}

HIM_LOOK = "jman, a young East Asian man in his early twenties, clean-shaven, with a heavy square jaw, thick straight black fringe and calm heavy-lidded tired eyes"
HER_LOOK = "ljher, a young woman in her early twenties with long dark hair parted in the middle and quiet composed eyes"

WORLD = [
    # id, type, name, line, look, wardrobe/by-line clause
    ("char-him", "character", "男主：古代刻字人 / 现代看字人（同一人）", "ancient", HIM_LOOK,
     {"ancient": "wearing only a simple ecru linen tunic with short sleeves and a coarse visible weave, worn next to the skin, belted with a thin woven cord",
      "modern": "wearing a washed denim jacket over a plain white tee and loose straight jeans"}),
    ("char-her", "character", "女主：现代看碑人（古代同貌，正片只出背影与手）", "modern", HER_LOOK,
     {"ancient": "wearing an undyed off-white linen dress with a cloth tie at the waist and a coiled bronze arm ring on her upper arm",
      "modern": "wearing a cream cable-knit sweater and a long dark skirt"}),
    ("loc-museum-hall", "location", "闭馆展厅（回环锚）", "modern",
     "the dark museum gallery after closing hours, one tall black basalt stele inside a single glass case under one narrow cool-white spotlight, "
     "polished dark floor, the hall beyond in pure black", {}),
    ("loc-restoration-table", "location", "博物馆修复台", "modern",
     "a museum restoration table at night, a black basalt fragment on a padded grey cloth, one cool-white desk lamp from the right as the only light", {}),
    ("loc-scribe-desk", "location", "书吏内室（立碑处）", "ancient",
     "a narrow mud-brick chamber with ochre brick courses, a tall black basalt stele with a rounded top against the far wall, one small wick flame in "
     "a shallow clay dish of oil on the floor at frame left as the only light", {}),
    ("loc-scribe-shed", "location", "书吏工棚（夜·疲倦）", "ancient",
     "a work shed at night with walls woven from reed bundles and a low wooden table, one small wick flame in a shallow clay dish of oil at frame "
     "left as the only light", {}),
    ("loc-cuneiform-wall", "location", "楔文墙", "ancient",
     "a mud-plaster wall inscribed with eight lines of cuneiform signs between thin rule lines, a course of sun-dried bricks along its top edge", {}),
    ("loc-relief-interior", "location", "碑面浮雕内部（王与行列）", "ancient",
     "a black basalt relief carving, warm raking light from off frame left bringing the carved edges out of pure black", {}),
    ("loc-river-night", "location", "底格里斯河·夜", "",
     "the black surface of a wide river at night with one narrow amber glint far across the water", {}),
    ("prop-stele-black", "prop", "玄武岩碑（物质线主锚）", "ancient",
     "a tall rectangular black basalt stele, dense fine-grained dark stone covered in rows of wedge-shaped cuneiform with pale grey cut edges", {}),
    ("prop-stele-face", "prop", "碑面刻字特写（字是主体的镜）", "ancient",
     "the carved face of a black basalt stele filling the frame, rows of wedge-shaped cuneiform signs cut into coarse dark stone, the cut edges pale", {}),
    ("prop-tablet-clay", "prop", "泥板", "ancient",
     "a small rectangular unbaked clay tablet inscribed with four lines of cuneiform signs between thin rule lines, a thin crack at one corner", {}),
    ("prop-chisel", "prop", "青铜凿", "ancient",
     "an ancient copper chisel with a dark worn wooden handle, the copper head dull and hammered with a green-brown patina, only the cutting edge polished pale", {}),
    ("prop-oil-lamp", "prop", "陶油盏", "ancient",
     "a shallow pinch-made terracotta dish of oil with one small wick flame", {}),
    ("prop-glass-case", "prop", "玻璃展柜", "modern",
     "a museum glass display case with a thin dark metal frame, cool-white light from a strip inside its top", {}),
    ("prop-fire-bowl", "prop", "火盆", "ancient",
     "a shallow terracotta fire bowl with one small quiet flame and a half-burnt reed stick", {}),
    ("prop-brush", "prop", "考古刷", "modern",
     "a fine soft brush with a wooden handle sweeping sand from a black basalt fragment on a padded grey cloth", {}),
    ("prop-silver-hoop-earring", "prop", "银圈耳环（唯一跨时空物证）", "modern",
     "a thin silver hoop earring at her ear, worn smooth with age", {}),
    ("prop-goddess-statue", "prop", "苏美女神像", "modern",
     "a small ancient Sumerian bronze goddess with clasped hands and a tall horned headdress, standing in a museum case", {}),
]

# 灯光键（MASTER 四道闸：色温差 >=2300K；每镜单光源）
LIGHT = {
    "L1": "one small wick flame in a shallow clay dish of oil as the only light, warm amber at 2000K, most of the frame in pure black",
    "L2": "warm raking light from off frame left as the only light, the carved edges catching it, the rest in pure black",
    "L3": "cool-white light from the case as the only light at 5400K, the hall beyond in pure black",
    "L4": "one cool-white desk lamp from the right as the only light, the room beyond in pure black",
    "L5": "one narrow amber glint far across black water, the only light",
    "L2m": "a narrow beam of white light moving across the wall as the only light, the rest in pure black",   # 现代射灯扫墙
}

# 字形层（真实楔文，Segoe UI Historic 渲染·glyph_layer.py）：字是主体的镜头，关键帧落盘后由引擎按四点把真字压回去
# （图像模型写不出真字——整墙只会是重复符号）。quad = 底板像素坐标里的字区四角（左上/左下/右下/右上），1344x768 画幅。
GLYPH_DIR = "subsidiaries/cph4/fleet/mv-album-001-jay/glyph-layers/"
WALL_GLYPH = {"layer": GLYPH_DIR + "wall-v1.png", "quad": [62, 168, 52, 748, 972, 748, 982, 152], "depth": 0.45, "rim": 0.22, "light": "ll"}
# 碑面特写（prop-stele-face，2026-12-03 22:1x 网格读点）：字是主体的镜（S008/S013/D03/C04/D05/C09）用它当底图，低重绘保构图，落盘后回压真字
STELE_GLYPH = {"layer": GLYPH_DIR + "stele-face-v1.png", "quad": [250, 170, 280, 690, 990, 690, 975, 170], "depth": 0.72, "rim": 0.42, "light": "ul"}

# ---------------------------------------------------------------- 十场（MASTER §3.2 原样落地：时窗/空间/动作/存在用意）
# (id, 名, 时窗, 地点, 人物, 道具, 动作, 存在用意, 现代线灯光键, 古代线灯光键)
SCENES = [
    ("sc01-stele-king-carving", "碑·王·刻痕", "0:00–0:46", ["loc-museum-hall", "loc-relief-interior"], [], ["prop-stele-black", "prop-glass-case", "prop-chisel"],
     "全黑→单灯亮→缓推碑面→浮雕里王眼浮出→法典·凿·石屑→石面叠化为玻璃", "回环锚与「光=时间」规则（结构件）", "L3", "L2"),
    ("sc02-showcase-crowd-wish", "橱窗·人潮·许愿", "0:46–1:17 + 1:48–2:06", ["loc-museum-hall"], ["char-her", "char-him"],
     ["prop-glass-case", "prop-stele-black", "prop-silver-hoop-earring", "prop-goddess-statue"],
     "她侧影读碑→抬眼→人群推散只剩她→经女神像、光渐暗（许愿留在画外）", "句8 峰、注视链起点、情感起点", "L3", "L2"),
    ("sc03-river", "河", "2:00–2:06", ["loc-river-night", "loc-relief-interior"], [], [],
     "河纹浮雕→水波叠化，水面只有光斑石纹", "副歌前唯一的跨时空系带（时空桥）", "L5", "L5"),
    ("sc04-cuneiform-wall", "文字墙", "1:02–1:17（首）/ 2:06–2:22（复）", ["loc-cuneiform-wall"], [], ["prop-oil-lamp"],
     "满墙楔形文字、射灯扫过→火光里文字发亮、尘埃浮游", "「文字活得比人久」的对立（立意前提）", "L2m", "L1"),
    ("sc05-carve-and-bury", "刻字与埋藏", "1:17–1:48", ["loc-scribe-desk", "loc-scribe-shed"], ["char-him"],
     ["prop-chisel", "prop-stele-black", "prop-tablet-clay", "prop-oil-lamp"],
     "凿落「爱」第一笔、火光唯一光源→俯拍沙土盖过泥板", "副歌主体动作；「第一笔」与「最后一凿」对位", "L4", "L1"),
    ("sc06-unearth", "出土", "2:22–2:32", ["loc-restoration-table"], [], ["prop-brush", "prop-stele-black"],
     "刷子扫土、字迹浮现、最后一字停住", "刻痕的现代端接口（缝合件）：最浪漫的动作", "L4", "L1"),
    ("sc07-last-chisel", "最后一凿", "2:32–2:40", ["loc-scribe-desk"], ["char-him"], ["prop-chisel", "prop-stele-black"],
     "与场六同一处刻痕：最后一凿定住、火星落下", "「永远」被刻完的那一秒", "L4", "L1"),
    ("sc08-weather-and-replay", "风化与重演", "2:40–3:40", ["loc-museum-hall", "loc-scribe-desk"], ["char-him", "char-her"],
     ["prop-stele-black", "prop-glass-case", "prop-goddess-statue"],
     "风化颗粒→刻痕不动、光从火光换成柜灯→回 0:02 同构图灯亮→灯暗", "回环闭合：观众意识到一直是同一块石头（结构件）", "L3", "L2"),
    ("sc09-night-fatigue", "夜·疲倦", "2:52–3:07", ["loc-scribe-shed"], ["char-him"], ["prop-oil-lamp", "prop-fire-bowl"],
     "塌肩垂头、火将熄→抬眼望黑暗、眼里有火", "全片情感落点（回不去）", "L3", "L1"),
    ("sc10-tail-words-remain", "尾·字存", "3:40–3:54", ["loc-museum-hall"], ["char-her"], ["prop-glass-case"],
     "她走远、展厅熄灯、黑暗中一行金色字符留存", "「往后看」的收束（收束件）；金色字符=装配站用真实楔文字形渲染", "L3", "L1"),
]

TAKES = []


def world_text(refs, line):
    out = []
    for aid in refs:
        if aid.startswith("sc"):
            out.append(LIGHT[dict((s[0], s) for s in SCENES)[aid][8 if line == "modern" else 9]])
            continue
        for a in WORLD:
            if a[0] == aid:
                w = a[4]
                if line in a[5]:
                    w = w + ", " + a[5][line]
                out.append(w)
                break
        else:
            raise SystemExit("unknown asset id in a take: " + aid)
    return ", ".join(out)


def T(id, scene, lyric, line, dur, kfA, kfB, motion, refs, char=None, init="auto", denoise=None, gate="light",
      src_s=None, size="full", edl="", move="static", denoise_b=None, crowd=False, glyph=None):
    """一个 take（一条可烧的素材）。kfA/kfB 只写这一镜发生什么；世界词面由引擎从已签资产卡拼接。
    denoise_b 留空=引擎默认 0.30（尾帧从首帧低重绘，同构图只改变化量）；变化大的 take 才显式抬高。"""
    rec = {"id": id, "scene": scene, "lyric": lyric, "line": line, "dur": dur, "kfA": kfA, "kfB": kfB, "motion": motion,
           "refs": list(refs) + [scene], "char": char, "init": init, "denoise": denoise, "denoise_b": denoise_b, "gate": gate,
           "src_s": src_s if src_s is not None else (dur if dur >= 3.0 else 3.75), "size": size, "edl": edl, "move": move, "crowd": bool(crowd), "glyph": glyph}
    TAKES.append(rec)
    return rec


def lint_all():
    """出表前的闸：每条关键帧文本（世界词面 + 镜头文本 + 收尾句）与运镜文本都要过三名单 + 表演/年代 lint。"""
    bad = 0
    ids = [t["id"] for t in TAKES]
    assert len(ids) == len(set(ids)), "duplicate take ids"
    for t in TAKES:
        world = world_text(t["refs"], t["line"])
        for k in ("kfA", "kfB"):
            text = (world + ". " if world else "") + t[k] + " " + STYLE[t["line"]]
            hits = lex.lint(text) + ["[SHOT]" + h[0] + ":" + h[1] for h in lst.scan_text(t[k])]
            if hits:
                bad += 1
                print("LINT %s.%s %s\n   %s" % (t["id"], k, hits, text[:260]))
        mv = t["motion"] + ". Single continuous take at 24fps, 16:9."
        hits = lex.lint(mv, mode="video") + ["[SHOT]" + h[0] + ":" + h[1] for h in lst.scan_text(t["motion"])]
        if hits:
            bad += 1
            print("LINT %s.motion %s\n   %s" % (t["id"], hits, mv[:260]))
        n = len(t["motion"].split())
        if n > 60:
            bad += 1
            print("LINT %s.motion %d words (>60)" % (t["id"], n))
    print("lint: %d takes, %d text fields with hits" % (len(TAKES), bad))
    return bad

# ---------------------------------------------------------------- 第一场 碑·王·刻痕（前奏 + 句1–4）
T("S001", "sc01-stele-king-carving", "（前奏）", "modern", 13.4,
  "Wide shot across the dark gallery, the stele in its glass case a black shape at the centre of the frame, one narrow spotlight above it just waking, the first thin band of light on the top of the stone, its face covered in rows of carved cuneiform signs",
  "The same wide framing under exactly the same light, the case and the floor as bright as before, a thin drift of dust suspended across the beam above the case",
  "The camera holds a locked-off tripod frame; nothing changes in the light or on the stone, only fine dust drifting slowly through the beam above the case",
  ["loc-museum-hall", "prop-stele-black", "prop-glass-case"], denoise=0.42, denoise_b=0.06, gate="place", src_s=8.0,
  edl="S001 full 13.4s（8.0s 源×0.6 慢放）+ S002 punch + S111 回环锚 B（取 3.6s 段倒放×0.55：同机位复用，零额外烧制）")
T("S003", "sc01-stele-king-carving", "（前奏）", "modern", 3.6,
  "Wide shot down the length of the dark gallery, rows of display cases dark, one strip of light waking at the far end of the hall",
  "The same gallery with the case lights now lit one after another along the hall, long reflections on the polished floor, the hall standing empty",
  "The camera holds still as the case lights wake one after another down the length of the hall, each pool of cold white light arriving a beat after the last",
  ["loc-museum-hall"], denoise=0.60, gate="place", edl="S003 3.6s；S053 展厅段 1.6s 复用")
T("S008", "sc01-stele-king-carving", "古巴比伦王颁布了汉摩拉比法典", "ancient", 8.0,
  "Close view of the carved face of the black basalt stele, a band of warm raking light waking across the wedge-shaped marks, the pale cut edges catching it",
  "The same carved face, the warm band having travelled down to the lower rows, the upper rows returned to darkness",
  "The camera holds a locked-off tripod frame while a band of warm raking light travels slowly down the carved rows, each wedge throwing a small shadow as the light passes, the stone's own tone staying the same and only the band of light moving",
  ["prop-stele-face"], init="prop-stele-face", denoise=0.38, gate="macro", glyph=STELE_GLYPH, src_s=8.0, edl="S008 8.0s fade1.0（火光过处字明暗）")
T("S009", "sc01-stele-king-carving", "刻在黑色的玄武岩", "ancient", 4.6,
  "Lateral view along the carved stone, a dark column soft in the near foreground, the raised relief of an Assyrian king in profile, a curled square beard and a horned crown half in shadow",
  "The same lateral view arrived at the king's eye and the band of his horned crown standing in relief inside the warm raking light",
  "The camera pans right in one slow unbroken sweep along the stone, the dark column sliding past in the foreground, easing out as the carved eye and crown come into the light",
  ["loc-relief-interior", "prop-stele-black"], init="loc-relief-interior", denoise=0.55, gate="place", src_s=5.17, edl="S009 横移穿场 4.6s（全片唯一大场面运动调度）", move="panr")
T("S011", "sc01-stele-king-carving", "刻在黑色的玄武岩", "ancient", 1.0,
  "Extreme close-up of a bronze chisel tip resting on black basalt, a pale chip beginning to lift at the cut",
  "The same chisel a few millimetres deeper in the stone, stone crumbs in the air around the cut",
  "The camera holds a locked-off tripod frame; the chisel presses in and stone crumbs leap from the cut",
  ["prop-chisel", "prop-stele-black"], init="prop-chisel", denoise=0.60, gate="macro", edl="S011 1.0s；D06 凿尖特写复用")
T("S012", "sc01-stele-king-carving", "距今已经三千七百多年", "modern", 2.8,
  "Wide shot of the dark gallery from a distance, the single lit case small in the frame, everything around it black",
  "The same wide framing with the light steady and dust drifting through the beam above the case",
  "The camera holds a locked-off long-lens frame; dust drifts through the beam above the case and the light stays steady",
  ["loc-museum-hall"], denoise=0.45, gate="place", edl="S010 柱廊 2.8s / S012 厅堂回气 2.8s 复用")
T("S013", "sc01-stele-king-carving", "距今已经三千七百多年", "", 1.2,
  "Macro view of rows of wedge-shaped marks carved in black basalt under warm raking light, the cut edges pale and crisp",
  "The same rows of marks seen as a cold white reflection sliding across dark glass, the stone turned into the surface of a display case",
  "The camera holds a locked-off tripod frame while the warm light on the carved stone cools to white and the stone surface turns to glass, the carved rows staying in the same places",
  ["prop-stele-face", "prop-glass-case"], init="prop-stele-face", denoise=0.40, denoise_b=0.62, gate="macro", glyph=STELE_GLYPH,
  edl="S013 石→玻璃叠化 1.2s fade0.4（T2 物质锚·全片唯一原设定叠化点）")

# ---------------------------------------------------------------- 第二场 橱窗·人潮·许愿（前奏人像 + 句5–8 + 句11–14）
T("S004", "sc02-showcase-crowd-wish", "（前奏）", "modern", 2.2,
  "Wide shot of the dark gallery, the young woman entering from the left edge of the frame, seen small from the side, the lit case ahead of her, her feet on the polished stone floor outside the glass",
  "The same framing, she has come a few steps nearer, her silhouette reaching the edge of the light pool",
  "The camera holds a locked-off tripod frame as she walks in from the left edge of the frame toward the lit case, a few unhurried steps",
  ["char-her", "loc-museum-hall"], char="ljher", denoise=0.80, edl="S004 2.2s（她入画·侧远）")
T("S005", "sc02-showcase-crowd-wish", "（前奏）", "modern", 2.2,
  "Close view of the glass of the display case at a slight angle, its surface carrying the reflections of the lit cases across the hall, the stele dimly visible through the glass",
  "The same glass, the reflected lights having slid a little across its surface",
  "The camera tracks slowly past the case at shoulder height, the reflected lights sliding across the glass while the stele stays fixed inside",
  ["prop-glass-case", "prop-stele-black", "loc-museum-hall"], init="prop-glass-case", denoise=0.40, gate="place", edl="S005 2.2s（玻璃只反物）", move="track")
T("S006", "sc02-showcase-crowd-wish", "（前奏）", "modern", 2.2,
  "Medium-wide shot from behind the young woman as she stops one step away from the lit case, standing on the stone floor outside the glass, her back and hair edged by the cold white light",
  "The same framing, her head lowered a little toward the carved face of the stone",
  "The camera eases in from almost still on a slow floor dolly and settles as she comes to a stop before the case, her shoulders settling",
  ["char-her", "loc-museum-hall", "prop-glass-case"], char="ljher", denoise=0.80, edl="S006 2.2s + S007 punch 1.54s", move="pushin")
T("S014", "sc02-showcase-crowd-wish", "你在橱窗前", "modern", 2.6,
  "Front view of the lit case, the young woman standing on the stone floor in front of it, outside the glass, in profile, the cold white light on her face and on the stele",
  "The same framing, her head turned a few degrees toward the glass",
  "The camera holds a locked-off tripod frame while she stands reading, her head turning a few degrees toward the glass",
  ["char-her", "loc-museum-hall", "prop-glass-case"], char="ljher", denoise=0.80, edl="S014 2.6s")
T("S015", "sc02-showcase-crowd-wish", "凝视碑文的字眼", "modern", 2.4,
  "Close-up in profile of the young woman, one thin round silver hoop earring, a plain unbroken round of polished silver, at her ear catching the light, the dark hall behind her soft and out of focus, one narrow cool white edge of light at the frame edge",
  "The same close-up, her eyes having moved down one carved row",
  "The camera holds a locked-off tripod frame; her eyes travel along one carved row and stop",
  ["char-her", "prop-stele-black", "prop-silver-hoop-earring"], char="ljher", denoise=0.50, gate="face",
  edl="S015 2.4s（银圈耳环第一现·MP 系列）")
T("S016", "sc02-showcase-crowd-wish", "我却在旁静静欣赏", "modern", 1.0,
  "Over-the-shoulder view from behind the young man in the denim jacket, his shoulder and hair soft in the near foreground at frame right, the woman reading at the lit case further away",
  "The same framing, his head angled a little more toward her",
  "The camera holds still; he leans in a little from the right edge, his shoulder soft in the foreground, while she stays with the stone",
  ["char-him", "char-her", "loc-museum-hall"], char="jman", denoise=0.80, edl="S016 1.0s punch（「他看她」第一次落到画面）")
T("S017", "sc02-showcase-crowd-wish", "你那张我深爱的脸", "modern", 4.44,
  "Medium close-up of the young woman turned in three-quarter profile toward frame left, her eyes lowered toward the stone out of frame, the cold white light from off frame right on her cheek only, the dark hall behind her",
  "The same close-up, her eyes lifted toward something off frame left, her head following",
  "The camera holds a locked-off tripod frame; she blinks once, slowly, then her eyes lift toward something off frame left, her head following a beat later",
  ["char-her"], char="ljher", denoise=0.50, gate="face", src_s=4.46,
  edl="S017 4.44s 长脸镜（句8 峰·直拍不借玻璃·收尾抬眼接 T3）")
T("S019", "sc02-showcase-crowd-wish", "喜欢在人潮中你只属于我的那画面", "modern", 2.6,
  "The young woman reading at the lit case, standing on the stone floor outside the glass with soft out-of-focus visitors passing in the foreground, blurred shapes crossing the light",
  "The same framing with the passers-by gone, she and the case alone in the light",
  "The camera eases in on a slow dolly as blurred visitors drift across the foreground and thin out, settling on her alone with the case",
  ["char-her", "loc-museum-hall"], char="ljher", denoise=0.80, edl="S019 2.6s（人群全部虚焦）", move="pushin", crowd=True)
T("S020", "sc02-showcase-crowd-wish", "经过苏美女神身边 我以女神之名许愿", "modern", 2.7,
  "The small bronze goddess with clasped hands on her plinth inside the lit case, the young woman standing on the stone floor beside it, outside the glass, the cold light at full",
  "The same framing as the light above the statue has dimmed to half, the bronze darkening",
  "The camera holds still while the light above the statue dims slowly and she stands with her hands at her sides",
  ["char-her", "prop-goddess-statue", "loc-museum-hall"], char="ljher", init="prop-goddess-statue", denoise=0.55,
  edl="S020 2.6s + S048 2.7s 复用（许愿留在画外）")
T("S046", "sc02-showcase-crowd-wish", "祭司 神殿 征战 弓箭 是谁的从前", "ancient", 5.6,
  "A black basalt relief of a file of archers in profile marching in raised carving, warm raking light from the left on the first of them",
  "The same relief with the light arrived at the arrowheads, the nearest heads sharp and the file behind them soft",
  "The camera pans right in one slow unbroken sweep along the carved file of archers, the raking light sliding with it",
  ["loc-relief-interior"], denoise=0.60, gate="place", src_s=5.88, edl="S018 3.0s（首遍）+ S046 5.6s（重复遍）", move="panr")
T("S047", "sc02-showcase-crowd-wish", "你只属于我的那画面", "modern", 6.6,
  "Medium close-up of the young woman in the dark hall, her face in profile toward the lit stone off frame left",
  "The same framing, she has turned toward the hall, her eyes resting on something off frame right",
  "The camera holds a locked-off tripod frame; she turns from the case toward the hall, unhurried, blinking once midway, and her eyes come to rest off frame right",
  ["char-her", "loc-museum-hall"], char="ljher", denoise=0.50, gate="face", src_s=6.58,
  edl="S047 6.6s 长脸镜（第二次看见）")
T("S049", "sc02-showcase-crowd-wish", "思念像底格里斯河般的漫延", "modern", 2.0,
  "View from behind her shoulder: a relief of wavy water lines carved in dark stone in a side case at the left, her shoulder soft in the right foreground",
  "The same framing, her head lifted, her eyes on a wall further down the hall",
  "The camera holds still as she lifts her head from the carved water lines toward the far wall",
  ["char-her", "loc-relief-interior"], char="ljher", init="loc-relief-interior", denoise=0.60, edl="S049 2.0s（T7 视线锚）")

# ---------------------------------------------------------------- 第三场 河（句15·时空桥）
T("S021", "sc03-river", "思念像底格里斯河般的漫延", "", 1.8,
  "Close view of wavy water lines carved in relief across dark stone, the carved ridges standing up in the light",
  "The same rows of lines having turned into the black surface of a wide river, each ridge now a low ripple of water carrying a piece of the amber glint",
  "The camera holds a locked-off tripod frame; the carved water lines turn into real water and low ripples cross the amber glint",
  ["loc-relief-interior", "loc-river-night"], init="loc-relief-interior", denoise=0.60, denoise_b=0.70, gate="light",
  edl="S021 1.8s（R04 河纹→水波·表面只有光斑石纹·无人脸）；S049 尾复用")
T("P05", "sc03-river", "思念像底格里斯河般的漫延", "", 1.0,
  "Close view of the black water surface, small ripples crossing the narrow amber glint, the glint broken into short moving pieces",
  "The same water, the ripples having crossed, the pieces of light joined back into one narrow line",
  "The camera holds a locked-off tripod frame; small ripples cross the water and the amber glint breaks into short pieces that drift and join again",
  ["loc-river-night"], init="loc-river-night", denoise=0.55, gate="macro",
  edl="P05 水面微波（采购#5·严禁人脸倒影）：S068 1.0s / S075 punch / S071 备选")

# ---------------------------------------------------------------- 第四场 文字墙（句16–17·首遍古代火光 / 复遍现代射灯）
T("S022", "sc04-cuneiform-wall", "当古文明只剩下难解的语言", "", 1.8,
  "Wide view of the wall pressed with neat rows of wedge-shaped marks, a narrow beam of white light on the leftmost rows, the rest of the wall black",
  "The same wall, the beam having moved to the rows at the right, the marks inside it standing out in relief",
  "The camera holds a locked-off tripod frame; a narrow beam of white light travels across the wall from left to right, the marks standing out in relief as it passes",
  ["loc-cuneiform-wall"], denoise=0.45, gate="place", glyph=WALL_GLYPH, edl="S022 1.8s（N05 满墙楔文·射灯扫过·真字形层）")
T("S023", "sc04-cuneiform-wall", "传说就成了永垂不朽的诗篇", "ancient", 1.8,
  "Close view of the wall of wedge-shaped marks at the edge of one small flame's light, the marks nearest the flame catching it, fine dust drifting in the lit air",
  "The same wall, the flame's light having swelled a little, more of the marks lit, the dust still drifting",
  "The camera holds a locked-off tripod frame; the flame's light swells on the wall of marks and fine dust drifts through it",
  ["loc-cuneiform-wall", "prop-oil-lamp"], denoise=0.50, gate="light", glyph=WALL_GLYPH, edl="S023 1.8s（N06 火光里文字发亮·尘埃浮游·真字形层）")
T("S055", "sc04-cuneiform-wall", "（预副歌2·冲副歌）", "ancient", 1.0,
  "Close view of a shallow terracotta fire bowl with one small flame and a half-burnt reed stick, black around it",
  "The same bowl, the flame taller and leaned toward the camera, its light reaching further into the black",
  "The camera pushes in slowly on the flame as it stands up taller, the black closing in around it",
  ["prop-fire-bowl"], init="prop-fire-bowl", denoise=0.55, gate="macro", move="pushin",
  edl="S055 1.0s + S056 punch（R07 火焰·火回归·冲进副歌2）")

# ---------------------------------------------------------------- 第五场 刻字与埋藏（句18–19·阶梯第 1 级·手）
T("C01", "sc05-carve-and-bury", "我给你的爱写在西元前", "ancient", 2.2,
  "Medium shot in profile of the young man at the stele, the bronze chisel held to the stone at shoulder height, his other hand steady on it, the small flame at frame left",
  "The same framing, the chisel a little further along the row, his head following it",
  "The camera holds a locked-off tripod frame; he draws the chisel along the row and his head follows it",
  ["char-him", "loc-scribe-desk", "prop-chisel"], char="jman", denoise=0.72, gate="light",
  edl="C01：S025 full 2.2s + S027 punch（句18 宣告·古代空间建立镜）")
T("C02", "sc05-carve-and-bury", "深埋在美索不达米亚平原", "ancient", 2.2,
  "Top-down view of a small clay tablet with rows of wedge-shaped marks on dark sand, the first thin stream of sand arriving at its upper edge",
  "The same tablet under the same top-down frame, sand having covered its upper third, the lower rows of marks still clear",
  "The camera holds a locked-off top-down frame; a thin stream of sand arrives at the top edge of the tablet and spreads down over it",
  ["prop-tablet-clay"], init="prop-tablet-clay", denoise=0.65, gate="macro",
  edl="C02：S026 full + S030 punch（副歌1 句19）+ S096 punch（副歌3 重演）")
T("C05", "sc05-carve-and-bury", "我给你的爱写在西元前（二唱）", "ancient", 1.8,
  "Close view of one small wick flame in a shallow clay dish of oil, the flame upright, black around it",
  "The same flame bent to one side, its tip thinned, the dish's rim lit a little more on that side",
  "The camera holds a locked-off tripod frame; the flame bends to one side and stands back up",
  ["prop-oil-lamp"], init="prop-oil-lamp", denoise=0.55, gate="macro",
  edl="C05：S032 full 1.8s + S036 punch（句18 二唱·火=唯一光源确认）")
T("C07", "sc05-carve-and-bury", "深埋在美索不达米亚平原（二唱）", "ancient", 1.4,
  "Wide shot of the tall black basalt stele standing in the dark chamber, its base on the floor, the small flame at frame left",
  "The same stele in the same frame, its lower quarter sunk into the floor, the floor line higher on the stone",
  "The camera holds a locked-off tripod frame; the stele sinks slowly into the floor, the floor line climbing its base",
  ["loc-scribe-desk"], denoise=0.55, denoise_b=0.45, gate="place",
  edl="C07：S035 full 1.4s + S041 punch（句19 二唱）+ S108（副歌4 句23 终遍）")
T("P04", "sc05-carve-and-bury", "深埋在美索不达米亚平原", "ancient", 1.0,
  "Close view of a small clay tablet with rows of wedge-shaped marks at the edge of a small flame's light, the marks lit from one side",
  "The same tablet, the light on it a little brighter, the shadows of the marks a touch shorter",
  "The camera holds a locked-off tripod frame; the flame's light on the tablet swells and shrinks by a tenth, the shadows of the marks following",
  ["prop-tablet-clay", "prop-oil-lamp"], init="prop-tablet-clay", denoise=0.60, gate="macro",
  edl="P04 泥板+火光呼吸（采购#4·无手无脸）：S061 punch / S065")
T("D03", "sc05-carve-and-bury", "深埋在美索不达米亚平原（尾）", "", 1.0,
  "Macro view of rows of wedge-shaped marks carved in black basalt, warm raking light from the left, the cut edges pale",
  "The same rows in the same place on the stone, the light now a flat cool white from above, the stone surface carrying a thin reflection as if under glass",
  "The camera holds a locked-off tripod frame; the warm light on the carved row cools to white and a thin reflection crosses the stone",
  ["prop-stele-face"], init="prop-stele-face", denoise=0.40, denoise_b=0.55, gate="macro", glyph=STELE_GLYPH,
  edl="D03 双世界对照：S062 full 0.7s + S065 punch（他刻的那处=她读的那处·同一秒两时空）")
T("P07", "sc05-carve-and-bury", "深埋在美索不达米亚平原（二唱）", "ancient", 1.4,
  "Close view of a small clay tablet on dark sand, coarse sand grains falling in one diagonal direction through the warm light, each grain separate and sharp",
  "The same tablet, its lower half buried under the fallen sand, grains still arriving at the same rate",
  "The camera holds a locked-off tripod frame; coarse sand grains fall in one diagonal direction at an even rate and gather over the tablet",
  ["prop-tablet-clay"], init="prop-tablet-clay", denoise=0.70, denoise_b=0.50, gate="macro",
  edl="P07 沙雨斜落（采购#7·沙粒可数·落速一致）：S071 full / S072 punch")
T("R1", "sc05-carve-and-bury", "我给你的爱写在西元前（终遍）", "ancient", 1.0,
  "Medium shot of the young man at the stele, the bronze chisel raised in his right hand, his face turned three-quarters to the camera, head lifted",
  "The same framing, the chisel come down to the stone, his head bent to the row",
  "The camera holds a locked-off tripod frame; he brings the raised chisel down to the stone and his head bends to the row",
  ["char-him", "loc-scribe-desk", "prop-chisel"], char="jman", denoise=0.72, gate="light",
  edl="R1 他执凿：S087 full 0.91s + S088 punch（句18 终遍·S4 锚 188.17）；口型=装配站对歌")
T("R3", "sc05-carve-and-bury", "我给你的爱写在西元前（终遍·第一笔）", "ancient", 1.0,
  "Extreme close-up of the bronze chisel tip set on a blank patch of black basalt beside a finished row, the stone bare around the tip",
  "The same tip having drawn one short wedge-shaped stroke, its triangular head clean and pale in the stone",
  "The camera holds a locked-off tripod frame; the chisel tip draws one short wedge-shaped stroke across the bare stone and stops",
  ["prop-chisel", "prop-stele-black"], init="prop-chisel", denoise=0.60, gate="macro",
  edl="R3 第一笔：S091 full 0.76s + S092 punch（句18·S4 锚 191.60·干净首帧）")
T("R2", "sc05-carve-and-bury", "我给你的爱写在西元前（终遍·唱）", "ancient", 1.5,
  "Medium close-up of the young man at the stele, the chisel resting in his hand against the stone, his face to the front, chin level",
  "The same framing, his mouth open on a word, his head tipped forward a fraction",
  "The camera holds a locked-off tripod frame; he sings one phrase to the front, his head tipping forward a fraction on the last word",
  ["char-him", "loc-scribe-desk", "prop-chisel"], char="jman", denoise=0.55, gate="face",
  edl="R2 唱段镜：S097 1.5s + S098 punch 0.5s（A 档硬指标·单镜 >=1.5s 连续演唱·S4 锚 197.00）；口型=装配站对歌")

# ---------------------------------------------------------------- 第六场 出土（句20–21·现代端接口）
T("C03", "sc06-unearth", "几十个世纪后出土发现", "modern", 1.8,
  "Close view of the soft brush sweeping across a black basalt fragment on padded grey cloth, the first wedge-shaped mark coming out of the sand under the brush",
  "The same fragment, three marks now clear of the sand, the brush resting at the end of the third",
  "The camera holds a locked-off tripod frame; the brush sweeps across the fragment and the marks come out of the sand one after another",
  ["prop-brush", "prop-stele-black"], init="prop-brush", denoise=0.60, gate="macro",
  edl="C03 刷土·字迹浮现：S028 full 1.8s + S031 punch（副歌1 句20）+ S095 punch（副歌3 重演）")
T("C04", "sc06-unearth", "泥板上的字迹依然清晰可见", "modern", 1.8,
  "Extreme close-up of a short row of wedge-shaped marks on black basalt, cool white light from the right, grains of sand in the cuts",
  "The same row of marks, the sand gone from the cuts, the pale edges clean",
  "The camera holds a locked-off tripod frame; the last grains of sand leave the cuts and the three marks stand clean",
  ["prop-stele-face"], init="prop-stele-face", denoise=0.45, gate="macro", glyph=STELE_GLYPH,
  edl="C04 字迹特写：S029 full 1.8s + S034 punch（句21·高难镜·帧间字形稳定=判据）")
T("D05", "sc06-unearth", "泥板上的字迹依然清晰可见（古代端）", "ancient", 1.0,
  "Extreme close-up of a short row of wedge-shaped marks carved in black basalt, one small flame's light on them from the left, the cut edges pale and warm",
  "The same row of marks, the light on them a little fuller, the shadows in the cuts a touch shorter",
  "The camera holds a locked-off tripod frame; the flame's light swells a little on the carved marks and settles",
  ["prop-stele-face", "prop-oil-lamp"], init="prop-stele-face", denoise=0.45, gate="macro", glyph=STELE_GLYPH,
  edl="D05 字迹暖光：S066 full 1.0s + S067 punch（句21·暖光=被读到的温度）")

# ---------------------------------------------------------------- 第七场 最后一凿（句22·「永远」被刻完的那一秒）
T("C06", "sc07-last-chisel", "用楔形文字刻下了永远", "ancient", 1.8,
  "Medium close-up of the young man's hands at the stele, the bronze chisel set at the end of a carved row, his head bent to it, the small flame at frame left",
  "The same framing, the chisel struck once and held still at the end of the row, his head lifted a little",
  "The camera holds a locked-off tripod frame; he strikes the chisel once and holds it still at the end of the row, his head lifting a little",
  ["char-him", "loc-scribe-desk", "prop-chisel"], char="jman", denoise=0.72, gate="light",
  edl="C06 最后一凿：S033 full 1.8s + S039 punch（副歌1 句22）+ S101 punch（副歌3 重演）")
T("C08", "sc07-last-chisel", "用楔形文字刻下了永远（强调）", "ancient", 1.4,
  "Extreme close-up of the bronze chisel tip at the end of a carved row on black basalt, the tip touching the stone",
  "The same tip a hair deeper, a few bright orange sparks in the air above the cut, each spark a short streak",
  "The camera holds a locked-off tripod frame; the chisel tip bites into the stone and a few bright sparks jump from the cut",
  ["prop-chisel", "prop-stele-black"], init="prop-chisel", denoise=0.60, denoise_b=0.40, gate="macro",
  edl="C08 凿击爆发·火星：S037 full 1.4s + S043 punch（句22 强调·爆发力靠火星）+ S109 punch（副歌4）")
T("C09", "sc07-last-chisel", "那已风化千年的誓言", "ancient", 0.9,
  "Extreme close-up of a row of wedge-shaped marks carved in black basalt, warm raking light from the left, the edges of the cuts sharp",
  "The same row, fine stone dust coming away from the cut edges, a few grains drifting through the light",
  "The camera holds a locked-off tripod frame; fine stone dust comes away from the cut edges and a few grains drift through the light",
  ["prop-stele-face"], init="prop-stele-face", denoise=0.45, denoise_b=0.35, gate="macro", glyph=STELE_GLYPH,
  edl="C09 誓言风化颗粒：S040 full 0.9s + S044 punch 1.48s（句23 首现·收束）+ S103 punch（副歌3 收束）")

# ---------------------------------------------------------------- 第八场 风化与重演（句23–24·阶梯第 4 级·光）
T("D08", "sc08-weather-and-replay", "一切又重演", "", 1.6,
  "Wide view of the dark gallery with the lit case at its centre, a small flame's warm light entering from frame left",
  "The same framing, the case light gone and the warm light of the flame now the only light on the stele",
  "The camera holds a locked-off tripod frame; the cold case light fades and a warm flame's light takes its place on the stele",
  ["loc-museum-hall", "prop-stele-black", "prop-glass-case"], denoise=0.55, denoise_b=0.55, gate="light",
  edl="D08 世界翻转：S078 full 1.6s + S079 punch（句24·双时空开始互相渗透·T10 光变由 S104–S111 承接）")
T("P08", "sc08-weather-and-replay", "一切又重演", "modern", 1.6,
  "Long-lens view of the dark gallery from far down the hall, the lit case small and compressed among dark cases, a thin strip of light along the ceiling",
  "The same framing, the ceiling strip at half its brightness for a beat, then back",
  "The camera holds a locked-off long-lens frame; the thin strip of light along the ceiling flickers once and holds",
  ["loc-museum-hall"], denoise=0.50, gate="place",
  edl="P08 空展厅·灯带微闪（采购#8·长焦压缩·构图为「空」）：S080 full 1.6s + S081 punch 1.2s")
T("E03a", "sc08-weather-and-replay", "一切又重演（对望·他）", "ancient", 1.22,
  "Close-up of the young man at the stele, his head lifted, his eyes on something off frame right beyond the flame",
  "The same close-up, his eyes having come to rest there, the flame's light steady in them",
  "The camera holds a locked-off tripod frame; he lifts his head and his eyes come to rest on something off frame right, the flame's light steady in them",
  ["char-him", "loc-scribe-desk"], char="jman", denoise=0.50, gate="face",
  edl="E03 对望（他侧）：S102 前半（句24 前一拍·注视链终点反转）")
T("E03b", "sc08-weather-and-replay", "一切又重演（对望·她）", "modern", 1.22,
  "Close-up of the young woman at the case, her head turned from the stone toward the hall, her eyes on something off frame left",
  "The same close-up, her eyes resting there, the cold light steady on her cheek",
  "The camera holds a locked-off tripod frame; she turns her head from the stone toward the hall and her eyes come to rest on something off frame left",
  ["char-her", "loc-museum-hall"], char="ljher", denoise=0.50, gate="face",
  edl="E03 对望（她侧）：S102 后半（与 E03a 对切=跨时空对望·全片她第一次看向他）")
T("P06", "sc08-weather-and-replay", "那已风化千年的誓言", "modern", 1.6,
  "Close view of the small bronze goddess in its case, a narrow light behind it, fine gold-coloured grains of dust coming off its skirt and falling",
  "The same goddess, the grains having fallen a little further, still arriving from the skirt at the same rate",
  "The camera holds a locked-off tripod frame; fine gold-coloured grains come off the goddess's skirt and fall at an even rate through the light behind it",
  ["prop-goddess-statue"], init="prop-goddess-statue", denoise=0.55, gate="macro",
  edl="P06 女神金粉飘落（采购#6·逆光·方向一致速度均匀）：S076 full 1.6s + S077 punch")

# ---------------------------------------------------------------- 第九场 夜·疲倦（句25–26·全片情感落点·最慢）
T("B01", "sc09-night-fatigue", "我感到很疲倦", "ancient", 8.6,
  "Medium shot of the young man at the low wooden table, his shoulders rounded forward, his head lowered over his work, the small flame at frame left low",
  "The same framing, his shoulders having sunk a little further, the flame lower",
  "The camera holds a locked-off tripod frame; his shoulders sink a little further and the small flame burns lower",
  ["char-him", "loc-scribe-shed", "prop-oil-lamp"], char="jman", denoise=0.72, gate="light", src_s=5.17,
  edl="B01：S083 8.6s（源 5.17s×0.60 慢放·minterpolate 48fps·全片最慢一镜·桥段不得加刀）")
T("B02", "sc09-night-fatigue", "离家乡还是很远", "ancient", 4.4,
  "Medium shot of the young man at the table, his head raised, his eyes on the dark beyond the flame",
  "The same framing, his head turned a little further into the dark, the flame unchanged",
  "The camera holds a locked-off tripod frame; he raises his head and turns it slowly toward the dark beyond the flame",
  ["char-him", "loc-scribe-shed", "prop-oil-lamp"], char="jman", denoise=0.72, gate="light", src_s=5.18,
  edl="B02：S084 4.4s（源 5.18s×0.85·距离感用黑暗纵深给·同人物禁叠）")
T("B03", "sc09-night-fatigue", "害怕再也不能回到你身边", "ancient", 1.76,
  "Close-up of the young man's face, his head lowered, the flame's light at frame left on his cheek",
  "The same close-up, his eyes lifted first and his head following a beat later, the flame's light caught in his eyes",
  "The camera holds a locked-off tripod frame; his chin sinks a little, then his eyes lift first and his head follows a beat later and holds still, the flame's light caught in his eyes",
  ["char-him", "loc-scribe-shed", "prop-oil-lamp"], char="jman", denoise=0.50, gate="face",
  edl="B03 抬眼：S085 1.76s（三段式·MP16 一级记忆点·T9 视线锚：抬眼所看=火）")
T("B04", "sc09-night-fatigue", "（副歌3 入口）", "ancient", 0.91,
  "Extreme close-up of the low flame in the clay dish, a few orange sparks rising from the wick",
  "The same flame, the sparks having risen higher and thinned out",
  "The camera holds a locked-off tripod frame; a few orange sparks rise from the low flame and thin out",
  ["prop-oil-lamp"], init="prop-oil-lamp", denoise=0.55, gate="macro",
  edl="B04 火星特写：S086 0.91s（重演从火开始）")

# ---------------------------------------------------------------- 第十场 尾·字存（句27·收束件）
T("Z02", "sc10-tail-words-remain", "石刻之约", "modern", 2.5,
  "Wide shot from behind the young woman as she walks away down the dark gallery, the lit case behind her growing smaller in the frame",
  "The same wide framing, she has walked further, smaller, the case light dimmer",
  "The camera holds a locked-off tripod frame as she walks away down the gallery and the case light dims behind her",
  ["char-her", "loc-museum-hall"], char="ljher", denoise=0.80, gate="place",
  edl="Z02 她走远：S113 2.5s fade0.4（人退场·不同主体可叠）；S114 灯暗 / S115 金色字符=装配站图件（真实楔文字形）")

# EDL 里有、但不由本表出 take 的镜码（装配站产/复用/倒放），写在这里是为了不悄悄丢项
GAPS = [
    ("R05/S050–S051", "金线/金纹流动 8.6s", "金色楔文字形=真实字形渲染（装配站图件·禁 AI 造字）；本表不出 KF"),
    ("S052", "金色字符满墙 2.2s", "同上（采购#3）"),
    ("Z01/S112 · Z04/S115", "字符独行 / 黑暗中金色字符留存", "同上·片尾字存（文字席：金色字符必须与全部楔文同源）"),
    ("Z03/S114", "展厅熄灯 3.4s", "复用 S001 源片倒放（灯暗=灯亮的逆过程）"),
    ("S111", "回环锚 B 6.54s", "复用 S001 源片倒放×0.55（同机位同构图零额外烧制·MASTER §六）"),
    ("S010/S012/S003/S053", "柱廊/厅堂回气/灯带次第亮", "S003/S012 两条 take 互为复用"),
    ("S002/S007", "前奏 punch", "S001/S006 源片中心 1.34x 裁切（装配站）"),
]

# ---------------------------------------------------------------- 导出
PREFIX_BEAT = {"S": 1, "C": 2, "P": 3, "D": 4, "R": 5, "B": 6, "Z": 7, "E": 8}
PALETTE_REF = P2 + "PALETTE-stone-v1.json"
SCENE_BY_ID = dict((s[0], s) for s in SCENES)
POLICY = ("资产先行（CEO 2026-12-03 令）：镜头只引用已签资产 id；世界词面由引擎从资产卡 look/wardrobe 拼接，"
          "镜头文本只写这一镜发生什么；每镜过 prompt_lexicon 三名单 + lint_shot_text。源=subsidiaries/cph4/tools/selfsubsidiaries/media/films/stone.py")


def beat_of(tid):
    """镜头的稳定整数序号（只跟 id 走，不跟排列顺序走）：前缀字母分段的 6 位数。"""
    m = re.match(r"([A-Z]+)(\d+)([a-z]?)$", tid)
    sub = (ord(m.group(3)) - ord("a") + 1) if m.group(3) else 0
    return PREFIX_BEAT[m.group(1)] * 100000 + int(m.group(2)) * 10 + sub


def plate_paths(plate):
    return [plate["main"]] + [v for k, v in plate.items() if k != "main"] if isinstance(plate, dict) else [plate]


def world_assets():
    out = []
    for aid, typ, name, line, look, wd in WORLD:
        plate = PLATE[aid]
        main = plate_paths(plate)[0]
        m = re.search(r"-v(\d+)[a-z]?\.png$", main)
        rec = {"id": aid, "type": typ, "name": name, "line": line, "look": look, "wardrobe": dict(wd),
               "palette": PALETTE_REF, "plate": main, "version": int(m.group(1)) if m else 1}
        if isinstance(plate, dict):
            rec["plates"] = dict((k, v) for k, v in plate.items() if k != "main")
        if typ == "location":
            keys = []
            for s in SCENES:
                if aid in s[3]:
                    for k in (s[8], s[9]):
                        if k not in keys:
                            keys.append(k)
            rec["light"] = " / ".join("%s: %s" % (k, LIGHT[k]) for k in keys)
        out.append(rec)
    return out


def scene_assets():
    """场次卡=纯文本卡（无板）：存在用意/时窗/资产清单/分线灯光句；灯光句借 wardrobe[线] 这个按线取值的槽，引擎拼接时自动带上。"""
    return [{"id": s[0], "type": "scene", "name": s[1], "line": "", "look": "", "palette": PALETTE_REF,
             "window": s[2], "locations": list(s[3]), "characters": list(s[4]), "props": list(s[5]),
             "action": s[6], "purpose": s[7], "light_key": {"modern": s[8], "ancient": s[9]},
             "wardrobe": {"modern": LIGHT[s[8]], "ancient": LIGHT[s[9]], "": LIGHT[s[9]]}} for s in SCENES]


def export_shots(only):
    shots = []
    for t in TAKES:
        if only and not any(t["scene"].startswith(o) for o in only):
            continue
        tail = STYLE[t["line"]]
        shots.append({"id": t["id"], "beat": beat_of(t["id"]), "lyric": t["lyric"],
                      "engine": "lora" if t["char"] else "qwen", "char": t["char"], "dur": t["dur"], "move": t["move"],
                      "kfA": t["kfA"] + " " + tail, "kfB": t["kfB"] + " " + tail, "motion": t["motion"],
                      "scene": t["scene"], "asset_refs": list(t["refs"]), "gate_type": t["gate"],
                      "init": ("text" if (t["init"] in (None, "auto") and t["gate"] == "face")
                               else (None if t["init"] in (None, "auto") else t["init"])),
                      "denoise": t["denoise"], "denoise_b": t["denoise_b"], "line": t["line"], "src_s": t["src_s"],
                      "size": t["size"], "edl": t["edl"], "crowd": t["crowd"], "glyph": t["glyph"]})
    return shots


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenes", default="sc01,sc02", help="只把这些场的 take 写进镜头表（all=全部；其余场等前面的幕出片后再载入）")
    ap.add_argument("--check", action="store_true", help="只跑 lint 与板在位自检，不写任何文件")
    a = ap.parse_args()
    bad = lint_all()
    beats = [beat_of(t["id"]) for t in TAKES]
    assert len(beats) == len(set(beats)), "beat collision"
    for aid in PLATE:
        for p in plate_paths(PLATE[aid]):
            if not os.path.exists(os.path.join(ROOT, p)):
                bad += 1
                print("PLATE missing %s: %s" % (aid, p))
    for t in TAKES:
        if t["glyph"] and not os.path.exists(os.path.join(ROOT, t["glyph"]["layer"])):
            bad += 1
            print("GLYPH layer missing %s: %s" % (t["id"], t["glyph"]["layer"]))
    only = None if a.scenes == "all" else [x.strip() for x in a.scenes.split(",") if x.strip()]
    shots = export_shots(only)
    print("takes %d | exporting %d shots for scenes %s | per-scene %s" % (
        len(TAKES), len(shots), a.scenes, " ".join("%s=%d" % (s[0][:4], sum(1 for t in TAKES if t["scene"] == s[0])) for s in SCENES)))
    print("edl gaps (assembly-side, no take here): %d" % len(GAPS))
    if a.check or bad:
        if bad and not a.check:
            print("NOT WRITTEN: fix the hits above first")
        return 1 if bad else 0
    outs = [("ASSET-SPECS-v2.json", {"film": "stone", "policy": POLICY, "assets": world_assets() + scene_assets()}),
            ("SHOTLIST-stone-v4.json", {"film": "stone", "policy": POLICY, "scenes_loaded": only or ["all"], "shots": shots,
                                       "gaps": [{"edl": g[0], "what": g[1], "where": g[2]} for g in GAPS]}),
            ("SCENES-stone-v1.json", {"film": "stone", "source": POLICY, "scenes": [
                {"id": s[0], "name": s[1], "window": s[2], "locations": list(s[3]), "characters": list(s[4]), "props": list(s[5]),
                 "action": s[6], "purpose": s[7], "light_key": {"modern": s[8], "ancient": s[9]},
                 "light": {"modern": LIGHT[s[8]], "ancient": LIGHT[s[9]]},
                 "takes": [t["id"] for t in TAKES if t["scene"] == s[0]]} for s in SCENES]})]
    for name, data in outs:
        p = os.path.join(JAY, name)
        io.open(p, "w", encoding="utf-8").write(json.dumps(data, ensure_ascii=False, indent=1))
        print("wrote %s" % os.path.relpath(p, ROOT).replace("\\", "/"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
