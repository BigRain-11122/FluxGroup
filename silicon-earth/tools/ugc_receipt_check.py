# -*- coding: utf-8 -*-
"""ugc_receipt_check · UGC 构建回执校验（P0-4 产线出口闸）

判据：没有 rc=0 且哈希对得上的回执，就不许进包。
逐包核对 <out>/<id>/<version>/receipt.json：
  1) 字段齐全（package_id / version / content_hash / unity_version / built_at_utc / bundles / rc）；
  2) 回执 rc=0；
  3) bundles[].file 文件存在、bytes 与 sha256 与回执一致；
  4) content_hash 与 world/build/ugc-manifest.json 中同 id+version 的 content_hash 完全一致。

用法：
  python tools/ugc_receipt_check.py                       默认根 = <silicon-earth>
  python tools/ugc_receipt_check.py --check               同上（显式写法，便于流水线统一）
  python tools/ugc_receipt_check.py --json                机器可读输出
  python tools/ugc_receipt_check.py --out <dir> --manifest <ugc-manifest.json>

rc：0 全过 / 1 有缺包或哈希不符 / 2 无回执目录（或清单/参数缺失）

输出：逐包一行 OK|MISSING|MISMATCH id version 细节
"""
import argparse
import hashlib
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TOOLS = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = os.path.abspath(os.path.join(TOOLS, ".."))
DEFAULT_OUT = os.path.join(DEFAULT_ROOT, "engine", "Assets", "StreamingAssets", "ugc")
DEFAULT_MANIFEST = os.path.join(DEFAULT_ROOT, "world", "build", "ugc-manifest.json")

REQUIRED = ("package_id", "version", "content_hash", "unity_version", "built_at_utc", "bundles", "rc")
_chunk = 1 << 20


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            block = f.read(_chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def load_json(path):
    # utf-8-sig：Windows 侧写出的 JSON 可能带 BOM
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def check_one(entry, out_root):
    """返回 (status, detail)。status ∈ OK / MISSING / MISMATCH。"""
    pid = str(entry.get("id") or "")
    ver = str(entry.get("version") or "")
    receipt = os.path.join(out_root, pid, ver, "receipt.json")
    if not os.path.isfile(receipt):
        return "MISSING", "回执不存在：" + receipt

    try:
        rec = load_json(receipt)
    except Exception as e:  # noqa: BLE001
        return "MISMATCH", "回执读取失败 %s: %s" % (type(e).__name__, e)
    if not isinstance(rec, dict):
        return "MISMATCH", "回执不是 JSON 对象"

    missing = [k for k in REQUIRED if k not in rec]
    if missing:
        return "MISMATCH", "回执缺字段 " + ",".join(missing)
    if rec.get("package_id") != entry.get("id") or rec.get("version") != entry.get("version"):
        return "MISMATCH", "回执 id/version 不符：%r %r != %r %r" % (
            rec.get("package_id"), rec.get("version"), entry.get("id"), entry.get("version"))
    if rec.get("rc") != 0:
        return "MISMATCH", "回执 rc=%r（构建未成功）%s" % (
            rec.get("rc"), (" · " + str(rec.get("error"))) if rec.get("error") else "")
    if rec.get("content_hash") != entry.get("content_hash"):
        return "MISMATCH", "content_hash 不符：回执 %s ≠ 清单 %s" % (
            str(rec.get("content_hash"))[:16], str(entry.get("content_hash"))[:16])

    bundles = rec.get("bundles")
    if not isinstance(bundles, list) or not bundles:
        return "MISMATCH", "回执 bundles 为空"

    base = os.path.dirname(receipt)
    for i, b in enumerate(bundles):
        if not isinstance(b, dict) or "file" not in b or "bytes" not in b or "sha256" not in b:
            return "MISMATCH", "bundles[%d] 字段不全" % i
        fname = str(b["file"]).replace("/", os.sep)
        full = os.path.normpath(os.path.join(base, fname))
        if not os.path.isfile(full):
            return "MISMATCH", "bundle 文件不存在：" + full
        size = os.path.getsize(full)
        if size != b["bytes"]:
            return "MISMATCH", "%s 大小不符：磁盘 %d ≠ 回执 %r" % (b["file"], size, b["bytes"])
        digest = sha256_file(full)
        if digest != b["sha256"]:
            return "MISMATCH", "%s sha256 不符：磁盘 %s ≠ 回执 %s" % (b["file"], digest[:16], str(b["sha256"])[:16])

    return "OK", "%d 个 bundle · content_hash %s · unity %s" % (
        len(bundles), str(rec.get("content_hash"))[:16], rec.get("unity_version"))


def orphan_receipts(out_root, known):
    """回执目录里有、清单里没有的包（只提示，不影响 rc）。"""
    extras = []
    if not os.path.isdir(out_root):
        return extras
    for pid in sorted(os.listdir(out_root)):
        pdir = os.path.join(out_root, pid)
        if not os.path.isdir(pdir):
            continue
        for ver in sorted(os.listdir(pdir)):
            if os.path.isfile(os.path.join(pdir, ver, "receipt.json")) and (pid, ver) not in known:
                extras.append("%s@%s" % (pid, ver))
    return extras


def main(argv):
    ap = argparse.ArgumentParser(add_help=True, description="UGC 构建回执校验（P0-4）")
    ap.add_argument("--root", default=DEFAULT_ROOT, help="仓库根（silicon-earth）")
    ap.add_argument("--out", default=None, help="bundle 根目录，默认 <root>/engine/Assets/StreamingAssets/ugc")
    ap.add_argument("--manifest", default=None, help="ugc-manifest.json，默认 <root>/world/build/ugc-manifest.json")
    ap.add_argument("--check", action="store_true", help="校验（默认行为；显式写法）")
    ap.add_argument("--json", action="store_true", help="机器可读输出")
    args = ap.parse_args(argv)

    root = os.path.abspath(args.root)
    out_root = os.path.abspath(args.out) if args.out else os.path.join(
        root, "engine", "Assets", "StreamingAssets", "ugc")
    manifest_path = os.path.abspath(args.manifest) if args.manifest else os.path.join(
        root, "world", "build", "ugc-manifest.json")

    def env_error(msg):
        if args.json:
            print(json.dumps({"ok": False, "rc": 2, "error": msg}, ensure_ascii=False, indent=2))
        else:
            print("✗ " + msg)
        return 2

    if not os.path.isdir(out_root):
        return env_error("无回执目录：" + out_root)
    if not os.path.isfile(manifest_path):
        return env_error("找不到 ugc-manifest.json：" + manifest_path)
    try:
        manifest = load_json(manifest_path)
        packages = manifest.get("packages") if isinstance(manifest, dict) else None
        if not isinstance(packages, list):
            raise ValueError("清单没有 packages 数组")
    except Exception as e:  # noqa: BLE001
        return env_error("清单读取失败 %s: %s" % (type(e).__name__, e))

    rows = []
    for entry in packages:
        if not isinstance(entry, dict):
            rows.append(("MISMATCH", "", "", "清单条目不是对象"))
            continue
        status, detail = check_one(entry, out_root)
        rows.append((status, str(entry.get("id") or ""), str(entry.get("version") or ""), detail))

    known = {(r[1], r[2]) for r in rows}
    extras = orphan_receipts(out_root, known)
    bad = sum(1 for r in rows if r[0] != "OK")
    rc = 0 if bad == 0 else 1

    if args.json:
        print(json.dumps({
            "ok": rc == 0,
            "rc": rc,
            "out": out_root,
            "manifest": manifest_path,
            "packages": [{"status": s, "id": i, "version": v, "detail": d} for (s, i, v, d) in rows],
            "orphan_receipts": extras,
        }, ensure_ascii=False, indent=2))
        return rc

    for (status, pid, ver, detail) in rows:
        print("%-8s %s %s %s" % (status, pid, ver, detail))
    for extra in extras:
        print("INFO     回执未在清单中：%s" % extra)
    print("结果：%d 个包 · OK %d · 失败 %d · 回执目录 %s"
          % (len(rows), len(rows) - bad, bad, out_root))
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
