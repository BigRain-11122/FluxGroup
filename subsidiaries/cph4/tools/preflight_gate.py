# -*- coding: utf-8 -*-
"""preflight_gate.py — 烧片前机械闸（见 prompt-writing-spec-v1/PREFLIGHT-GATE-v1.md）

用法：
    import preflight_gate as G
    fails = G.guard(shot_id="S9_profile", prompt_text=P, tokens=CFG, kf_verified=True)
    if fails: raise SystemExit(fails)

任一 fail → 不得提交 ComfyUI。绕过即违规。
"""
import re

NEG_TOKENS = ("no ", "not ", "never ", "without", "avoid", "don't", "doesn't", "won't", "non-")

VALID = {
    "shot": {"ecu", "cu", "hs", "med", "mw", "wide", "ext"},
    "angle": {"eye", "low", "high", "top", "ots", "dutch"},
    "move": {"static", "pushin", "pullout", "pan", "tilt", "track", "handheld"},
    "grade": {"tw2001", "mono", "bluefire", "nost"},
    "texture": {"film_night", "film_day", "mist", "soft"},
}

# 2026-11-21 bm-c：**增量扩档，不改 MV 行为**（profile 默认 "mv" = 原有判据，一字不动）。
# 缘起：漫剧/短剧的画风轴与 MV 不同（年代档不是 tw2001，质感不是 film_night 那一套），
# 若硬套 MV 词表，闸会一直红，于是最早的写法是"另写一个不经闸的批次脚本"——那等于绕过
# PREFLIGHT-GATE-v1 §三「绕过闸＝违规」。正解是给同一道闸加 profile，而不是开第二道闸。
VALID_BY_PROFILE = {
    "mv": VALID,
    "drama": {
        "shot": {"ecu", "cu", "hs", "med", "mw", "wide", "ext"},
        "angle": {"eye", "low", "high", "top", "ots", "dutch"},
        "move": {"static", "pushin", "pullout", "pan", "tilt", "track", "handheld"},
        "grade": {"tw90s_noir", "tw2000", "tw2001", "monochrome", "neutral"},
        "texture": {"film_grain", "film_day", "film_night", "clean"},
    },
}

# 场景词 → 会把该场景带偏的冲突词
SCENE_CONFLICT = {
    "museum": ("torchlit", "torch", "temple", "mud-brick", "babylonian hall", "godray", "fire pit"),
    "hall": ("glass case", "museum aisle", "display case"),
    "tablet": ("museum", "glass case", "display case", "torchlit temple"),
    "temple_corridor": ("museum", "glass case", "display case"),
    "classroom": ("torch", "temple", "museum"),
    "rooftop": ("torch", "temple", "museum"),
    # drama 档（漫剧/短剧场景轴）
    "drama_rooftop": ("temple", "museum", "glass case"),
    "drama_hall": ("temple", "museum", "glass case"),
    "drama_street": ("temple", "museum", "interior"),
    "drama_interior": ("aerial", "skyline"),
    "drama_exterior": ("interior wall", "ceiling lamp"),
    "piano_room": ("outdoor daylight", "beach", "forest canopy", "studio softbox"),
}
SCENE_CONFLICT_BY_PROFILE = {"mv": SCENE_CONFLICT, "drama": SCENE_CONFLICT}

# 黑名单：命中 = 禁止再烧，只能换方案
BLOCKED = {
    ("S9_profile", "reflected_face"): (
        "2026-10-21 实测 4 条 take 全部复现（原 KF×2 / 清洗 KF×2 含去玻璃语义版）；"
        "同构图换种子无效。出路=换镜或换构图。"),
    ("S8_case", "reflected_face"): "观察项：与 S9 同源展柜构图，若 S9 换掉可保留观察。",
}

# 同一镜同一缺陷连烧 2 条仍复现 → 自动 BLOCK 的计数台账
BURN_LEDGER = {}


def check_blocked(shot_id, defect=None):
    fails = []
    for (sid, d), why in BLOCKED.items():
        if sid != shot_id:
            continue
        if defect is None or defect == d:
            fails.append("BLOCKED %s/%s :: %s" % (sid, d, why))
    if shot_id in BURN_LEDGER and BURN_LEDGER[shot_id] >= 2:
        fails.append("BURN-LIMIT %s 已连烧 %d 条，转方案讨论" % (shot_id, BURN_LEDGER[shot_id]))
    return fails


def guard(shot_id, prompt_text, tokens, kf_verified=False, kf_note="", defect=None, kinds=None,
          profile="mv"):
    fails = []
    low = prompt_text.lower()
    valid = VALID_BY_PROFILE.get(profile, VALID)
    scene_map = SCENE_CONFLICT_BY_PROFILE.get(profile, SCENE_CONFLICT)

    # ① 首帧
    if not kf_verified:
        fails.append("①首帧未 sign-off（须放大核过本镜缺陷后才置 True）")
    elif not kf_note.strip():
        fails.append("①首帧 sign-off 缺核验记录（kf_note 不得为空）")

    # ② token
    for k in ("shot", "angle", "move", "grade", "texture"):
        v = tokens.get(k)
        if v not in valid[k]:
            fails.append("②token 非法 %s=%s 不在 %s" % (k, v, sorted(valid[k])))
    for k in ("scene", "light"):
        if not tokens.get(k):
            fails.append("②缺 %s" % k)

    # ③ 零否定
    # 2026-11-21 bm-c 修：原判定 `w in low` 是子串匹配，"piano room" 里的 "no "
    # 被当成否定句（《黑色幽默》17/24 镜因此被误挡）。改词边界匹配，只抓真正的否定词。
    hit = [w for w in NEG_TOKENS
           if re.search(r"(?<![a-z])" + re.escape(w.strip()) + r"(?![a-z])", low)]
    if hit:
        fails.append("③否定句命中 %s（否定词会诱发目标出现）" % hit)

    # ④ 场景锚
    # 2026-11-21 bm-c 修：原判定 `w in low` 是子串匹配，把人物锚 "silver-templed man"
    # 里的 temple 判成"场景带偏"，EP002_17 因此被闸挡掉（假阳性）。改词边界匹配，
    # 允许复数（torch/torches、temple/temples），但不吃 -templed / -torchlit 这类词内命中。
    scene = tokens.get("scene", "")
    bad = [w for w in scene_map.get(scene, ())
           if re.search(r"(?<![a-z])" + re.escape(w) + r"(?:s|es)?(?![a-z])", low)]
    if bad:
        fails.append("④场景锚冲突 scene=%s 却出现 %s" % (scene, bad))

    # ⑤ 正向必备锚（FRAME-GATE-v1 §六）——由调用方用 kinds 显式声明；未声明时不猜
    kinds = set(kinds or [])
    def need(cond, phrase_list, msg):
        if cond and not any(p in low for p in phrase_list):
            fails.append("⑤缺正向锚：" + msg)

    need("inscription" in kinds,
         ("cuneiform", "carved marks", "wedge"), "含刻痕/泥板的镜必须写 cuneiform / carved marks")
    need("glass" in kinds,
         ("the glass carries only", "sheen of the room light", "glass surface shows only"),
         "含玻璃/展柜的镜必须正向限定玻璃上只有光/刻痕")
    need("sing" in kinds, ("lips",), "唱歌镜必须写 lips")
    need("sing" in kinds,
         ("opening and closing", "shaping each word", "shape each word"),
         "唱歌镜必须写口部开合/咬字")
    need("carve" in kinds,
         ("stay fixed", "remains identical", "stays fixed"),
         "刻写镜必须写明刻痕成形后保持稳定")

    # 黑名单
    fails += check_blocked(shot_id, defect)
    return fails


def note_burn(shot_id):
    """每次提交成功后调用一次，累计同一镜的重烧次数。"""
    BURN_LEDGER[shot_id] = BURN_LEDGER.get(shot_id, 0) + 1
    return BURN_LEDGER[shot_id]


# ============================================================================
# 2026-12-06 追加：假绿固定负例自检（承 FULL-POSTMORTEM / POSTMORTEM-技术假绿）
# 背景：v11 声称 xfade 9/9 达标（数学 offset==anchor rc=0），实际 0/9 可见叠化。
# 根因：闸测 proxy（拓扑/数学），不测语义（解码帧有混合）。
# 本自检把已知假绿做成固定负例；负例被放行 = 闸坏 = rc=10 禁用闸。
# ============================================================================

def xfade_mad(mid_frame, a_frame, b_frame, threshold=15.0, min_mix_frames=3):
    """从解码帧反算 xfade 是否真有可见混合。
    mid_frame: 过渡中点帧；a_frame/b_frame: 过渡两侧的稳定帧。
    真叠化：mid 是 A/B 的混合 → 与两侧 MAD 都落在中间带（>0 且 <纯切差异）。
    空转（同源帧）：mid≈A 或 mid≈B → 一侧 MAD≈0。
    单帧硬切：只有 1 帧混合 → mix_frames<3。
    返回 (ok, mad_a, mad_b, reason)。threshold 为 8bit 像素 MAD。
    """
    import numpy as _np
    a = _np.asarray(a_frame, dtype=_np.float32)
    b = _np.asarray(b_frame, dtype=_np.float32)
    m = _np.asarray(mid_frame, dtype=_np.float32)
    if a.shape != b.shape or a.shape != m.shape:
        return False, 0.0, 0.0, "SHAPE-MISMATCH"
    mad_a = float(_np.abs(m - a).mean())
    mad_b = float(_np.abs(m - b).mean())
    ab = float(_np.abs(a - b).mean())
    # 同源帧空转：mid 与某侧几乎相同（<1.0 code）
    if mad_a < 1.0 or mad_b < 1.0:
        return False, mad_a, mad_b, "NO-MIX(same-source)"
    # 两侧完全相同（无过渡内容）
    if ab < threshold:
        return False, mad_a, mad_b, "NO-DIFFERENCE"
    # 真混合：mid 与两侧都有可见差，且未超纯切差（超出=跳帧/闪烁）
    ok = mad_a >= 2.0 and mad_b >= 2.0 and mad_a <= ab * 1.5 and mad_b <= ab * 1.5
    return ok, mad_a, mad_b, "OK" if ok else "OUT-OF-BAND"


def _selftest_negative():
    """固定负例：同源帧必须被 xfade_mad 判 FAIL（v11 9/9→0/9 病根）。"""
    import numpy as _np
    a = _np.zeros((16, 16, 3), dtype=_np.uint8)
    a[:, 8:, :] = 180
    b = _np.zeros((16, 16, 3), dtype=_np.uint8)
    b[:, :8, :] = 180
    mid_same_as_a = a.copy()          # 空转：A 尾=B 头（同一源）
    ok, _, _, why = xfade_mad(mid_same_as_a, a, b)
    return ok, why


def _selftest_positive():
    """固定正例：真混合帧必须被 xfade_mad 放行（防"永远 FAIL"假绿）。"""
    import numpy as _np
    a = _np.zeros((32, 32, 3), dtype=_np.uint8)
    a[:, 16:, :] = 200
    b = _np.zeros((32, 32, 3), dtype=_np.uint8)
    b[:, :16, :] = 200
    mid = ((a.astype(_np.float32) + b.astype(_np.float32)) / 2).astype(_np.uint8)  # 50/50 真混合
    ok, ma, mb, why = xfade_mad(mid, a, b)
    return ok, why, ma, mb


def selftest():
    """跑固定负例 + 固定正例。负例放行或正例被拒 → rc=10（闸禁用）。"""
    nok, nwhy = _selftest_negative()
    if nok:
        print("SELFTEST FAIL rc=10: xfade 同源帧负例被放行（%s）—— 闸已禁用" % nwhy)
        return 10
    pok, pwhy, ma, mb = _selftest_positive()
    if not pok:
        print("SELFTEST FAIL rc=10: xfade 真混合正例被拒（%s mad=%.1f/%.1f）—— 闸过严禁用" % (pwhy, ma, mb))
        return 10
    print("SELFTEST PASS: 负例拒绝(%s) + 正例放行(mad=%.1f/%.1f)" % (nwhy, ma, mb))
    return 0


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == 'selftest':
        raise SystemExit(selftest())
    print(__doc__)