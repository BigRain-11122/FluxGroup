# -*- coding: utf-8 -*-
"""势力剖面 schema 闸（FAC-13）：五类机检 + 五类坏样本全拒 + 负控自证。

跑法：python modules/m-p1-resident/tools/verify_profiles.py
只读 modules/m-p1-resident/spec/ 下两个 JSON，不碰 data/，不写盘。
"""
import copy
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
SPEC = os.path.join(MODULE, "spec")
SCHEMA_PATH = os.path.join(SPEC, "faction-profiles.schema.json")
DATA_PATH = os.path.join(SPEC, "faction-profiles.json")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate(doc, schema):
    """返回错误字符串列表；空=通过。

    五类机检：缺势力／权重越界／未知 salience 键／street_base 越界／default 缺失。
    错误文案带类别关键字，便于负控确认打在正确的规则上，而非被别的错误顺带拒掉。
    """
    errs = []
    defs = schema.get("definitions", {})
    w = defs["weight_value"]
    s = defs["salience_value"]
    b = defs["street_base_value"]
    wmin, wmax = w["minimum"], w["maximum"]
    smin, smax = s["minimum"], s["maximum"]
    bmin, bmax = b["minimum"], b["maximum"]
    allowed_sal = set(defs["salience"]["properties"].keys())
    required_weights = defs["weights"]["required"]
    factions = schema.get("constraints", {}).get("factions", [])

    profiles = doc.get("profiles")
    if not isinstance(profiles, dict):
        errs.append("profiles 非对象")
        profiles = {}

    # 机检①：九势力齐全
    for f in factions:
        if f not in profiles:
            errs.append("缺势力:%s" % f)

    def check_profile(label, prof):
        if not isinstance(prof, dict):
            errs.append("%s 非对象" % label)
            return
        weights = prof.get("weights")
        if not isinstance(weights, dict):
            errs.append("%s 权重越界:weights 非对象" % label)
        else:
            for k in required_weights:
                if k not in weights:
                    errs.append("%s 权重越界:缺 %s" % (label, k))
            for k, v in weights.items():
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not (wmin <= v <= wmax):
                    errs.append("%s 权重越界:%s=%r" % (label, k, v))
        sal = prof.get("salience")
        if not isinstance(sal, dict):
            errs.append("%s salience 非对象" % label)
        else:
            for k in sal:
                if k not in allowed_sal:
                    errs.append("%s 未知 salience 键:%s" % (label, k))
            for k, v in sal.items():
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not (smin <= v <= smax):
                    errs.append("%s salience 值越界:%s=%r" % (label, k, v))
        if "street_base" in prof:
            v = prof["street_base"]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not (bmin <= v <= bmax):
                errs.append("%s street_base 越界:%r" % (label, v))

    for name, prof in profiles.items():
        check_profile(name, prof)

    # 机检⑤：default 兜底
    default = doc.get("default")
    if not isinstance(default, dict):
        errs.append("default 缺失")
    else:
        check_profile("default", default)
    return errs


def bad_samples(base):
    """五类坏样本，每类只破坏一条规则，其余保持合法。"""
    out = []

    d = copy.deepcopy(base)
    del d["profiles"]["裂谷派系"]
    out.append(("缺势力", ["缺势力"], d))

    d = copy.deepcopy(base)
    d["profiles"]["协议方"]["weights"]["goal"] = 5.0
    out.append(("权重越界", ["权重越界"], d))

    d = copy.deepcopy(base)
    d["profiles"]["产能方"]["salience"]["fake_event"] = 1.2
    out.append(("未知 salience 键", ["未知 salience 键"], d))

    d = copy.deepcopy(base)
    d["profiles"]["能量方"]["street_base"] = 1.5
    out.append(("street_base 越界", ["street_base 越界"], d))

    d = copy.deepcopy(base)
    del d["default"]
    out.append(("default 缺失", ["default 缺失"], d))

    return out


def leaky(doc, schema):
    """放水校验器：恒返回空错误，用于证明坏样本不是「怎么都会错」。"""
    return []


def main():
    schema = load(SCHEMA_PATH)
    doc = load(DATA_PATH)
    fails = []
    count = [0]

    def check(name, ok, detail=""):
        count[0] += 1
        print(("  ✓ " if ok else "  ✗ ") + name + (("  · " + detail) if detail else ""))
        if not ok:
            fails.append(name)

    print("势力剖面 schema 闸（FAC-13）\n")
    check("契约与剖面均 JSON 合法", bool(schema.get("definitions")) and bool(doc.get("profiles")))

    errs = validate(doc, schema)
    check("现行 9 势力 + default 全部通过", not errs,
          "; ".join(errs[:4]) if errs else "9+1 全绿")
    names = schema.get("constraints", {}).get("factions", [])
    check("九势力名与契约一致",
          len(names) == 9 and all(n in doc.get("profiles", {}) for n in names),
          "契约 %d 势力" % len(names))

    samples = bad_samples(doc)
    for label, keywords, bad in samples:
        e = validate(bad, schema)
        hit = any(any(k in x for k in keywords) for x in e)
        check("负控·%s 被打红" % label, hit,
              "; ".join(e[:2]) if e else "未拒！")

    leak_hits = sum(1 for _, _, bad in samples if leaky(bad, schema))
    check("元负控：放水器对 5 类坏样本 0 拒", leak_hits == 0,
          "放水器拒了 %d/5（>0 说明坏样本本身有问题）" % leak_hits)

    print("\n结果：" + ("全部通过（%d 项）" % count[0] if not fails else "失败：" + "、".join(fails)))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
