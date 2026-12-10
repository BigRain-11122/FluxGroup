# -*- coding: utf-8 -*-
"""adoption_check · UGC 采用记录校验（契约 CONTRACTS/adoption.schema.json v1，D18 / B27 step 1）

不依赖第三方 jsonschema，写法同 ugc_package_check：按契约的 required / additionalProperties / const / enum / pattern /
类型（含 integer+minimum）/ 嵌套对象逐项校验，规则只以 schema 文件为准——改契约不用改本脚本。

跨检（防"采用未审包"）——采用记录引用的包必须在样例里找得到、版本一致、且状态允许采用，任一不满足即判红：
  1 存在：package_id 能在 ugc-samples/**/package.json 里找到（显式传目录时，该目录下的 package.json 也算）
  2 版本一致：package_version 与该包清单 version 完全一致（B27：版本不符拒载）
  3 可采用：该包 sandbox.passed == true 且 moderation.status == "approved"

用法：python tools/adoption_check.py [目录或 adoption json...]   默认扫 ugc-samples/*.json 里以 adoption 开头的文件
      python tools/adoption_check.py --selftest                负控自测：坏 api / 版本不一致 / 引用未审包（+ 不存在 / 沙箱未过）
rc=0 全部合格 / 1 有不合格 / 2 契约缺失
"""
import glob
import json
import os
import re
import shutil
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SCHEMA = os.path.join(ROOT, "CONTRACTS", "adoption.schema.json")


def load(p):
    # utf-8-sig：Windows 记事本/PowerShell 写出的 json 常带 BOM，utf-8 会直接 JSONDecodeError
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def rel(p, root):
    """仓库相对路径。跨盘符（Windows：临时目录在 C:、仓库在 D:）时 os.path.relpath 会抛 ValueError，退回绝对路径。"""
    try:
        return os.path.relpath(p, root)
    except ValueError:
        return p


def check_value(schema, v, path, errs):
    t = schema.get("type")
    if "const" in schema and v != schema["const"]:
        errs.append("%s 必须为 %r" % (path, schema["const"]))
    if "enum" in schema and v not in schema["enum"]:
        errs.append("%s 不在枚举 %s" % (path, schema["enum"]))
    if t == "object":
        if not isinstance(v, dict):
            errs.append("%s 应为对象" % path)
            return
        props = schema.get("properties", {})
        for r in schema.get("required", []):
            if r not in v:
                errs.append("%s 缺必填 %s" % (path, r))
        if schema.get("additionalProperties") is False:
            for k in v:
                if k not in props:
                    errs.append("%s 多出字段 %s" % (path, k))
        for k, sub in props.items():
            if k in v:
                check_value(sub, v[k], "%s.%s" % (path, k), errs)
    elif t == "array":
        if not isinstance(v, list):
            errs.append("%s 应为数组" % path)
            return
        if "maxItems" in schema and len(v) > schema["maxItems"]:
            errs.append("%s 超过 %d 项" % (path, schema["maxItems"]))
        for i, item in enumerate(v):
            check_value(schema.get("items", {}), item, "%s[%d]" % (path, i), errs)
    elif t == "string":
        if not isinstance(v, str):
            errs.append("%s 应为字符串" % path)
            return
        if "minLength" in schema and len(v) < schema["minLength"]:
            errs.append("%s 过短" % path)
        if "maxLength" in schema and len(v) > schema["maxLength"]:
            errs.append("%s 过长" % path)
        if "pattern" in schema and not re.match(schema["pattern"] + "$", v):
            errs.append("%s 不匹配 %s" % (path, schema["pattern"]))
    elif t == "integer":
        # bool 是 int 的子类：True 不能冒充第 1 天
        if not isinstance(v, int) or isinstance(v, bool):
            errs.append("%s 应为整数" % path)
            return
        if "minimum" in schema and v < schema["minimum"]:
            errs.append("%s 小于 %s" % (path, schema["minimum"]))
    elif t == "number":
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            errs.append("%s 应为数字" % path)
    elif t == "boolean":
        if not isinstance(v, bool):
            errs.append("%s 应为布尔" % path)


def sub(pkg, k):
    """包清单里的嵌套对象；坏了就当空——跨检只信结构正确的 sandbox / moderation。"""
    v = pkg.get(k) if isinstance(pkg, dict) else None
    return v if isinstance(v, dict) else {}


def adoptable(pkg):
    return sub(pkg, "sandbox").get("passed") is True and sub(pkg, "moderation").get("status") == "approved"


def index_packages(dirs):
    """包索引 id → 清单。读不了的跳过（那是 ugc_package_check 的事）；同 id 多份时取先到的。"""
    idx = {}
    for d in dirs:
        for p in sorted(glob.glob(os.path.join(d, "**", "package.json"), recursive=True)):
            try:
                pkg = load(p)
            except Exception:
                continue
            pid = pkg.get("id") if isinstance(pkg, dict) else None
            if isinstance(pid, str) and pid not in idx:
                idx[pid] = pkg
    return idx


def cross_check(rec, known, path, errs):
    """采用记录 ↔ 包清单：存在 / 版本一致 / 可采用。schema 已判坏的字段不重复报。"""
    pid, ver = rec.get("package_id"), rec.get("package_version")
    if not isinstance(pid, str):
        return
    pkg = known.get(pid)
    if pkg is None:
        errs.append("%s.package_id 引用的包 %s 不存在（ugc-samples 下没有这个 package.json）" % (path, pid))
        return
    if isinstance(ver, str) and pkg.get("version") != ver:
        errs.append("%s.package_version 与包 %s 的清单 version 不一致（记录 %s · 清单 %s）"
                    % (path, pid, ver, pkg.get("version")))
    why = []
    if sub(pkg, "sandbox").get("passed") is not True:
        why.append("沙箱未过")
    if sub(pkg, "moderation").get("status") != "approved":
        why.append("待审/被拒")
    if why:
        errs.append("%s.package_id 引用了不可采用的包 %s（%s）" % (path, pid, "、".join(why)))


def run(argv, root=ROOT, schema_path=SCHEMA, out=None):
    say = out.append if out is not None else print
    if not os.path.exists(schema_path):
        say("✗ 契约缺失 " + schema_path)
        return 2
    schema = load(schema_path)
    samples = os.path.join(root, "ugc-samples")
    targets, pkg_dirs = [], [samples]
    for a in argv:
        if os.path.isdir(a):
            targets += sorted(glob.glob(os.path.join(a, "**", "adoption*.json"), recursive=True))
            pkg_dirs.append(a)
        elif a.endswith(".json"):
            targets.append(a)
    if not targets:
        targets = sorted(glob.glob(os.path.join(samples, "adoption*.json")))
    seen = set()
    targets = [t for t in targets if not (t in seen or seen.add(t))]
    known = index_packages(pkg_dirs)
    bad = 0
    for p in targets:
        errs, rec = [], None
        try:
            rec = load(p)
            check_value(schema, rec, rel(p, root), errs)
        except Exception as e:
            errs.append("读取失败 " + type(e).__name__)
        if not errs:
            cross_check(rec, known, rel(p, root), errs)
        if errs:
            bad += 1
            say("✗ %s" % rel(p, root))
            for e in errs[:6]:
                say("   - " + e)
        else:
            ad, sc = rec["adopter"], rec["scope"]
            say("✓ %s · %s@%s · %s %s · 区 %s · 第 %d 天 · %s" % (
                rel(p, root), rec["package_id"], rec["package_version"], ad["kind"], ad["id"],
                sc["region_id"], rec["day"], rec["source"]))
    say("结果：%d 条采用记录 · 不合格 %d" % (len(targets), bad))
    return 1 if bad else 0


def selftest():
    """负控自测：在临时目录里造包与记录，逐条确认该红的红、该绿的绿。rc=0 全过。"""
    ok = True
    tmp = tempfile.mkdtemp(prefix="adoption-check-")

    def c(cond, msg):
        nonlocal ok
        print(("PASS  " if cond else "FAIL  ") + msg)
        ok = ok and cond

    def write(path, obj):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
        return path

    def pkg(pid, passed, status):
        return {"api": "silicon-earth/world/ugc/1", "id": pid, "version": "1.0.0", "type": "tool", "title": "自测包",
                "author": "selftest", "entry": "Assets/UGC/Packages/%s/x.prefab" % pid, "deps": [], "affects": {},
                "sandbox": {"passed": passed, "evidence": "selftest"}, "moderation": {"status": status}}

    def rc(argv):
        buf = []
        r = run(argv, root=tmp, schema_path=SCHEMA, out=buf)
        return r, buf

    def red(path, label):
        r, buf = rc([path])
        c(r == 1, "%s 判红（rc=1）" % label + ("" if r == 1 else "  · " + " / ".join(buf)))

    try:
        samples, cases = os.path.join(tmp, "ugc-samples"), os.path.join(tmp, "cases")
        write(os.path.join(samples, "tool-ok", "package.json"), pkg("tool-ok-001", True, "approved"))
        write(os.path.join(samples, "tool-pending", "package.json"), pkg("tool-pending-001", True, "pending"))
        write(os.path.join(samples, "tool-nosandbox", "package.json"), pkg("tool-nosandbox-001", False, "approved"))
        base = {"api": "silicon-earth/ugc-adoption/1", "package_id": "tool-ok-001", "package_version": "1.0.0",
                "adopter": {"kind": "resident", "id": "P0001"}, "scope": {"region_id": "R02"}, "day": 1,
                "affects": {"cost": -0.1}, "evidence": "selftest", "source": "selftest"}
        write(os.path.join(samples, "adoption.sample.json"), base)
        r, buf = rc([])
        c(r == 0, "合格记录放行（正控，rc=0）" + ("" if r == 0 else "  · " + " / ".join(buf)))
        red(write(os.path.join(cases, "bad-api.json"), dict(base, api="silicon-earth/ugc-adoption/2")), "坏 api")
        red(write(os.path.join(cases, "version-mismatch.json"), dict(base, package_version="1.0.1")), "版本不一致")
        red(write(os.path.join(cases, "ghost.json"), dict(base, package_id="ghost-tool-001")), "引用不存在的包")
        red(write(os.path.join(cases, "unapproved.json"), dict(base, package_id="tool-pending-001")), "引用未审包")
        red(write(os.path.join(cases, "nosandbox.json"), dict(base, package_id="tool-nosandbox-001")), "引用沙箱未过的包")
        r, buf = rc([write(os.path.join(cases, "derived.json"), dict(base, derived_from=["tool-ok-001"]))])
        c(r == 0, "可选 derived_from 放行（rc=0）" + ("" if r == 0 else "  · " + " / ".join(buf)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(("PASS  " if ok else "FAIL  ") + "selftest " + ("全部通过" if ok else "有失败项"))
    return 0 if ok else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    return run(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
