# -*- coding: utf-8 -*-
"""ugc_manifest · UGC 源包清单生成与漂移检查（P0-4 产线第一步）

扫 <root>/world/ugc 下所有 package.json，逐个调用 tools/ugc_package_check.py 的校验函数判合格
（契约 CONTRACTS/ugc-package.schema.json v1.1，含 deps 跨检），不合格的包不进清单并逐条报原因；
合格的包按"包目录内全部文件"算 sha256 与 content_hash，产出 world/build/ugc-manifest.json 给引擎批处理消费。

用法：
  python tools/ugc_manifest.py                  生成清单（默认写 <root>/world/build/ugc-manifest.json）
  python tools/ugc_manifest.py --check          只校验：已有清单与磁盘是否一致（不写文件）
  python tools/ugc_manifest.py --json           机器可读输出（stdout 一个 JSON 对象）
  python tools/ugc_manifest.py --root <dir> --out <path>

rc：0 全合格 / 1 有不合格包或 manifest 漂移 / 2 参数或环境错误

清单格式（api=ugc-manifest/v1）：
  {"api","generated_at","root",
   "packages":[{"id","version","region"?,"source_dir","files":[{"path","sha256","bytes"}],"content_hash"}]}
  · source_dir  = 仓库相对路径（--root 起算），POSIX 分隔符；
  · files[].path = 包目录内的相对路径；
  · content_hash = sha256("path\\0bytes\\0sha256\\n" 逐文件按 path 排序拼接)；
  · region 只在包清单里有该字段时出现。
"""
import argparse
import datetime
import hashlib
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TOOLS = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = os.path.abspath(os.path.join(TOOLS, ".."))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import ugc_package_check as upc  # noqa: E402  复用契约校验，不重写规则

SCHEMA_PATH = upc.SCHEMA
API = "ugc-manifest/v1"
UGC_SUBDIR = os.path.join("world", "ugc")
DEFAULT_OUT_REL = os.path.join("world", "build", "ugc-manifest.json")

_chunk = 1 << 20


def sha256_file(path):
    h = hashlib.sha256()
    total = 0
    with open(path, "rb") as f:
        while True:
            block = f.read(_chunk)
            if not block:
                break
            total += len(block)
            h.update(block)
    return h.hexdigest(), total


def collect_files(pkg_dir):
    """包目录内全部普通文件（跳过 . 开头项与目录），按 path 排序。"""
    files = []
    for dirpath, dirnames, filenames in os.walk(pkg_dir):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for name in sorted(filenames):
            if name.startswith("."):
                continue
            full = os.path.join(dirpath, name)
            if not os.path.isfile(full):
                continue
            rel = os.path.relpath(full, pkg_dir).replace(os.sep, "/")
            digest, size = sha256_file(full)
            files.append({"path": rel, "sha256": digest, "bytes": size})
    files.sort(key=lambda f: f["path"])
    return files


def content_hash(files):
    h = hashlib.sha256()
    for f in files:
        h.update(f["path"].encode("utf-8"))
        h.update(b"\0")
        h.update(str(f["bytes"]).encode("ascii"))
        h.update(b"\0")
        h.update(f["sha256"].encode("ascii"))
        h.update(b"\n")
    return h.hexdigest()


def find_packages(ugc_root):
    found = []
    for dirpath, dirnames, filenames in os.walk(ugc_root):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        if "package.json" in filenames:
            found.append(os.path.join(dirpath, "package.json"))
    found.sort()
    return found


def validate_one(pkg_path, known, root, schema):
    """用 ugc_package_check 的规则判一个包：返回 (pkg|None, errs)。"""
    errs = []
    try:
        pkg = upc.load(pkg_path)
    except Exception as e:  # noqa: BLE001 坏文件也要逐条报原因
        errs.append("读取失败 %s: %s" % (type(e).__name__, e))
        return None, errs
    upc.check_value(schema, pkg, upc.rel(pkg_path, root), errs)
    if not errs:
        upc.check_deps(pkg, known, upc.rel(pkg_path, root), errs)
    return pkg, errs


def build_manifest(root, ugc_root, schema):
    """返回 (manifest|None, invalid[list], rc)。"""
    pkg_paths = find_packages(ugc_root)
    if not pkg_paths:
        return None, [], 2
    known = upc.index_packages(pkg_paths)

    packages = []
    invalid = []
    seen = {}
    for p in pkg_paths:
        pkg, errs = validate_one(p, known, root, schema)
        if pkg is not None and not errs:
            pid, ver = pkg.get("id"), pkg.get("version")
            key = "%s@%s" % (pid, ver)
            if key in seen:
                errs = ["重复 id/version：%s 与 %s 同名（清单只保留一份）" % (upc.rel(p, root), seen[key])]
            else:
                seen[key] = upc.rel(p, root)
        if errs:
            invalid.append({"package": upc.rel(p, root), "errors": errs})
            continue
        pkg_dir = os.path.dirname(p)
        files = collect_files(pkg_dir)
        entry = {
            "id": pkg["id"],
            "version": pkg["version"],
        }
        if pkg.get("region"):
            entry["region"] = pkg["region"]
        entry["source_dir"] = upc.rel(pkg_dir, root).replace(os.sep, "/")
        entry["files"] = files
        entry["content_hash"] = content_hash(files)
        packages.append(entry)

    packages.sort(key=lambda e: (e["id"], e["version"]))
    manifest = {
        "api": API,
        "generated_at": None,  # 由调用方填（--check 比对时忽略）
        "root": upc.rel(root, root).replace(os.sep, "/") or ".",
        "packages": packages,
    }
    return manifest, invalid, 0


def canonical(manifest):
    """比对用的规范化视图：忽略 generated_at，其余逐字段。"""
    if not isinstance(manifest, dict):
        return None
    pkgs = []
    for e in manifest.get("packages") or []:
        if not isinstance(e, dict):
            return None
        item = {
            "id": e.get("id"),
            "version": e.get("version"),
            "source_dir": e.get("source_dir"),
            "files": e.get("files"),
            "content_hash": e.get("content_hash"),
        }
        if e.get("region"):
            item["region"] = e["region"]
        pkgs.append(item)
    pkgs.sort(key=lambda x: (str(x["id"]), str(x["version"])))
    return {"api": manifest.get("api"), "root": manifest.get("root"), "packages": pkgs}


def diff_manifests(old, new):
    """返回漂移描述列表；空列表=一致。"""
    if old is None:
        return ["已有 manifest 不是合法对象"]
    o = canonical(old)
    n = canonical(new)
    if o is None or n is None:
        return ["manifest 结构无法解析"]
    drifts = []
    if o["api"] != n["api"]:
        drifts.append("api 变化：%r -> %r" % (o["api"], n["api"]))
    if o["root"] != n["root"]:
        drifts.append("root 变化：%r -> %r" % (o["root"], n["root"]))
    om = {(p["id"], p["version"]): p for p in o["packages"]}
    nm = {(p["id"], p["version"]): p for p in n["packages"]}
    for key in sorted(set(om) - set(nm)):
        drifts.append("新增包 %s@%s（磁盘有、清单无）" % key)
    for key in sorted(set(nm) - set(om)):
        drifts.append("消失包 %s@%s（清单有、磁盘无）" % key)
    for key in sorted(set(om) & set(nm)):
        if om[key] != nm[key]:
            drifts.append("包 %s@%s 内容变化（content_hash %s -> %s）"
                          % (key[0], key[1], str(om[key].get("content_hash"))[:12],
                             str(nm[key].get("content_hash"))[:12]))
    return drifts


def human_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return ("%d %s" % (n, unit)) if unit == "B" else ("%.1f %s" % (n, unit))
        n /= 1024.0
    return "%d B" % n


def main(argv):
    ap = argparse.ArgumentParser(add_help=True, description="UGC 源包清单生成 / 漂移检查（P0-4）")
    ap.add_argument("--root", default=DEFAULT_ROOT, help="仓库根（silicon-earth），默认本脚本上级目录")
    ap.add_argument("--out", default=None, help="清单输出路径，默认 <root>/world/build/ugc-manifest.json")
    ap.add_argument("--check", action="store_true", help="只校验：已有清单与磁盘是否一致，不写文件")
    ap.add_argument("--json", action="store_true", help="机器可读输出")
    args = ap.parse_args(argv)

    root = os.path.abspath(args.root)
    out = os.path.abspath(args.out) if args.out else os.path.join(root, DEFAULT_OUT_REL)
    ugc_root = os.path.join(root, UGC_SUBDIR)

    def env_error(msg):
        if args.json:
            print(json.dumps({"ok": False, "rc": 2, "error": msg}, ensure_ascii=False, indent=2))
        else:
            print("✗ " + msg)
        return 2

    if not os.path.isdir(root):
        return env_error("--root 不是目录：" + root)
    if not os.path.isdir(ugc_root):
        return env_error("找不到 UGC 源目录：" + ugc_root)
    if not os.path.exists(SCHEMA_PATH):
        return env_error("契约缺失：" + SCHEMA_PATH)
    try:
        schema = upc.load(SCHEMA_PATH)
    except Exception as e:  # noqa: BLE001
        return env_error("契约读取失败 %s: %s" % (type(e).__name__, e))

    try:
        manifest, invalid, rc = build_manifest(root, ugc_root, schema)
    except Exception as e:  # noqa: BLE001
        return env_error("扫描失败 %s: %s" % (type(e).__name__, e))
    if rc == 2 or manifest is None:
        return env_error("world/ugc 下没有 package.json：" + ugc_root)

    manifest["generated_at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # ── 人类可读的逐包结果 ─────────────────────────────
    lines = []
    for e in manifest["packages"]:
        total = sum(f["bytes"] for f in e["files"])
        lines.append("✓ %s %s · %d 文件 · %s · content_hash %s"
                     % (e["id"], e["version"], len(e["files"]), human_size(total), e["content_hash"][:16]))
    for bad in invalid:
        lines.append("✗ " + bad["package"])
        for msg in bad["errors"][:6]:
            lines.append("   - " + msg)

    drift = []
    if args.check:
        if invalid:
            lines.append("跳过漂移比对：有不合格包，先修包再比")
            drift = ["有 %d 个不合格包" % len(invalid)]
        elif not os.path.exists(out):
            drift = ["清单不存在：" + out]
        else:
            try:
                with open(out, encoding="utf-8-sig") as f:
                    old = json.load(f)
            except Exception as e:  # noqa: BLE001
                drift = ["清单读取失败 %s: %s" % (type(e).__name__, e)]
            else:
                drift = diff_manifests(old, manifest)
                for d in drift:
                    lines.append("✗ 漂移 " + d)
                if not drift:
                    lines.append("✓ 清单与磁盘一致：" + out)

    final_rc = 0 if (not invalid and not drift) else 1

    if args.json:
        payload = {
            "ok": final_rc == 0,
            "rc": final_rc,
            "check": bool(args.check),
            "root": manifest["root"],
            "manifest": out,
            "packages": manifest["packages"],
            "invalid": invalid,
            "drift": drift,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return final_rc

    for line in lines:
        print(line)
    print("结果：%d 个包 · 不合格 %d · 漂移 %s%s"
          % (len(manifest["packages"]), len(invalid),
             "%d 处" % len(drift) if args.check else "未检查",
             " · 未写文件（--check）" if args.check else " · 已写 " + out))

    if not args.check:
        try:
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "w", encoding="utf-8", newline="\n") as f:
                json.dump(manifest, f, ensure_ascii=False, indent=2)
                f.write("\n")
        except Exception as e:  # noqa: BLE001
            print("✗ 写清单失败 %s: %s" % (type(e).__name__, e))
            return 2

    return final_rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
