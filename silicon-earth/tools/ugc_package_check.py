# -*- coding: utf-8 -*-
"""ugc_package_check · UGC 包清单校验（契约 CONTRACTS/ugc-package.schema.json v1.1，D18）

不依赖第三方 jsonschema：按契约的 required / additionalProperties / const / enum / pattern / 类型 / 嵌套对象逐项校验。
v1.1 新增的可选字段 derived_from（数组 ≤8 项、元素匹配包 id 正则）与 attribution_note（≤200 字）由同一套通用规则校验，
2026-12-04 再加的可选 region（枚举 R01–R09，B27 step 1）同理——规则只以 schema 文件为准，改契约不用改本脚本。
跨检：可采用（沙箱过＋已审）的包，其 deps 引用的已知包也必须可采用（防"已审包靠依赖把未审包带进世界"）；
deps 指向样例里没有的包时不判（本脚本无法判定它在别处是否存在）。
用法：python tools/ugc_package_check.py [目录或 package.json...]   默认扫 ugc-samples/ 下全部 package.json
      python tools/ugc_package_check.py --selftest               负控自测：坏 api / 版本不一致 / 引用未审包 + region 放行/越界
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
SCHEMA = os.path.join(ROOT, "CONTRACTS", "ugc-package.schema.json")


def load(p):
    # utf-8-sig：Windows 记事本/PowerShell 写出的 package.json 常带 BOM，utf-8 会直接 JSONDecodeError
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def rel(p, root=ROOT):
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
    elif t == "number":
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            errs.append("%s 应为数字" % path)
    elif t == "boolean":
        if not isinstance(v, bool):
            errs.append("%s 应为布尔" % path)


def adoptable(pkg):
    return bool(pkg.get("sandbox", {}).get("passed")) and pkg.get("moderation", {}).get("status") == "approved"


def index_packages(paths):
    """包索引 id → 清单。读不了的跳过（它自己那一行会报读取失败）；同 id 多份时取先到的。"""
    idx = {}
    for p in paths:
        try:
            pkg = load(p)
        except Exception:
            continue
        pid = pkg.get("id") if isinstance(pkg, dict) else None
        if isinstance(pid, str) and pid not in idx:
            idx[pid] = pkg
    return idx


def check_deps(pkg, known, path, errs):
    """可采用包的 deps 必须也可采用：已审包不能靠依赖把未审/沙箱未过的包带进世界。deps 不在已知包里时不判。"""
    if not adoptable(pkg):
        return
    for d in pkg.get("deps") or []:
        dep = known.get(d)
        if dep is not None and not adoptable(dep):
            errs.append("%s.deps 引用了不可采用的包 %s（沙箱未过或待审）" % (path, d))


def run(argv, root=ROOT, schema_path=SCHEMA, out=None):
    say = out.append if out is not None else print
    if not os.path.exists(schema_path):
        say("✗ 契约缺失 " + schema_path)
        return 2
    schema = load(schema_path)
    samples = os.path.join(root, "ugc-samples")
    targets = []
    for a in argv:
        if os.path.isdir(a):
            targets += sorted(glob.glob(os.path.join(a, "**", "package.json"), recursive=True))
        elif a.endswith(".json"):
            targets.append(a)
    if not targets:
        targets = sorted(glob.glob(os.path.join(samples, "**", "package.json"), recursive=True))
    seen = set()
    targets = [t for t in targets if not (t in seen or seen.add(t))]
    known_paths = sorted(set(glob.glob(os.path.join(samples, "**", "package.json"), recursive=True)) | set(targets))
    known = index_packages(known_paths)
    bad = 0
    for p in targets:
        errs = []
        pkg = None
        try:
            pkg = load(p)
            check_value(schema, pkg, rel(p, root), errs)
        except Exception as e:
            errs.append("读取失败 " + type(e).__name__)
        if not errs:
            check_deps(pkg, known, rel(p, root), errs)
        if errs:
            bad += 1
            say("✗ %s" % rel(p, root))
            for e in errs[:6]:
                say("   - " + e)
        else:
            region = pkg.get("region")
            say("✓ %s · %s %s · %s%s · %s" % (rel(p, root), pkg.get("id"), pkg.get("version"), pkg.get("type"),
                                              (" · 区 " + region) if region else "",
                                              "可采用" if adoptable(pkg) else "未达可采用（沙箱未过或待审）"))
    say("结果：%d 个包 · 不合格 %d" % (len(targets), bad))
    return 1 if bad else 0


def selftest():
    """负控自测：在临时目录里造包，逐条确认该红的红、该绿的绿。rc=0 全过。"""
    ok = True
    tmp = tempfile.mkdtemp(prefix="ugc-package-check-")

    def c(cond, msg):
        nonlocal ok
        print(("PASS  " if cond else "FAIL  ") + msg)
        ok = ok and cond

    def put(name, pkg):
        p = os.path.join(tmp, "ugc-samples", name, "package.json")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(pkg, f, ensure_ascii=False, indent=2)
        return p

    def rc(argv):
        buf = []
        r = run(argv, root=tmp, schema_path=SCHEMA, out=buf)
        return r, buf

    def expect(path, want, label):
        r, buf = rc([path])
        c(r == want, "%s（rc=%d）" % (label, want) + ("" if r == want else "  · " + " / ".join(buf)))

    try:
        good = {"api": "silicon-earth/world/ugc/1", "id": "selftest-tool-001", "version": "1.0.0", "type": "tool",
                "title": "自测包", "author": "selftest", "entry": "Assets/UGC/Packages/selftest-tool-001/x.prefab",
                "deps": [], "affects": {}, "sandbox": {"passed": True, "evidence": "selftest"},
                "moderation": {"status": "approved"}}
        expect(put("good", good), 0, "合格清单放行（正控，不带 region）")
        expect(put("bad-api", dict(good, api="silicon-earth/world/ugc/2")), 1, "坏 api 判红")
        expect(put("bad-version", dict(good, id="bad-version-001", version="1.0")), 1, "版本不一致判红（非 x.y.z）")
        pending = put("pending", dict(good, id="pending-tool-001", moderation={"status": "pending"}))
        expect(put("refs-pending", dict(good, id="refs-pending-001", deps=["pending-tool-001"])), 1, "引用未审包判红（已审包 deps→待审包）")
        expect(pending, 0, "待审包本身不判红（未达可采用≠不合格）")
        expect(put("region-ok", dict(good, id="region-ok-001", region="R09")), 0, "region 合法放行（R09）")
        expect(put("region-bad", dict(good, id="region-bad-001", region="R10")), 1, "region 越界判红（R10）")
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
