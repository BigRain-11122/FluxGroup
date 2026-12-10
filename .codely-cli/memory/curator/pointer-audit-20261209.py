# -*- coding: utf-8 -*-
"""记忆面指针审计 v2（2026-12-09）：机械核验 memory/CODELY 里引用的路径是否还在盘上。
只读，不改任何文件。用法：python pointer-audit-20261209.py
判据：只认 ①反引号内 ②Windows 绝对路径；且必须含扩展名或落在已知根前缀下，避免把
「A/B」「帮/问/记/建」「12m/384px」这类比例与词串误判成路径。
"""
import json
import re
from pathlib import Path

ROOT = Path(r"D:\FluxGroup")
GIM = ROOT / "gaming" / "MiniGame" / "09_吸嘟嘟_GimmeAll_CAR" / "GimmeAll"
ENG = ROOT / "silicon-earth" / "engine"
MEMTOP = ROOT / ".codely-cli" / "memory" / "topics"
HOME = Path(r"C:\Users\sjs20")
GTOP = HOME / ".codely-cli" / "memory" / "topics"
DESK = HOME / "Desktop"

BASES = [
    ("ROOT", ROOT),
    ("GIM", GIM),
    ("GIM/subsidiaries/cph4/tools/pv", GIM / "Tools" / "pv"),
    ("ENG", ENG),
    ("MEMTOP", MEMTOP),
    ("HOME", HOME),
    ("GTOP", GTOP),
    ("DESK", DESK),
]

FILES = {
    "proj-memory": ROOT / ".codely-cli" / "memory.md",
    "proj-CODELY": ROOT / "CODELY.md",
    "glob-CODELY": HOME / ".codely-cli" / "CODELY.md",
    "glob-memory": HOME / ".codely-cli" / "memory.md",
}

EXT = {"md", "py", "json", "jsonl", "jpg", "jpeg", "png", "mp4", "wav", "asset",
       "prefab", "unity", "cs", "shader", "hlsl", "txt", "ps1", "cmd", "vbs",
       "tsv", "html", "xml", "yaml", "yml", "csv", "log", "mp3", "aac", "fbx",
       "glb", "sbs", "sbsar", "unitypackage", "pdf", "docx", "xlsx", "zip", "tar",
       "mat", "anim", "controller", "uss", "uxml", "asmdef", "meta", "svg", "gif"}

PREFIX = ("tools", "docs", "storyboard", "build", "engine", "silicon-earth", "cph4",
          ".codely-cli", "design", "assets", "topics", "media", "modules", "src",
          "tests", "data", "gaming", "life", "domain", "knowledge", "research",
          "state", "reports", "contracts", "specs", "logs", "packages", "resources",
          "editor", "_project", "_reference", "_archive", "_core", "scripts",
          "projectsettings", "siliconearth", "worldsim", "f2.progression", "app",
          "kernel", "ui kit", "uikit", "probe3d", "thirdparty")

WIN_ABS = re.compile(r"[A-Za-z]:[\\/][^\s`\"'（）()【】\[\]，,；;、]+")
BACKTICK = re.compile(r"`([^`]{3,240})`")
BAD = ("*", "<", ">", "…", "..", "http", "=", "|", "→", "＋")


def is_pathlike(tok: str) -> bool:
    t = tok.strip()
    if len(t) < 4 or any(b in t for b in BAD):
        return False
    if re.match(r"^[A-Za-z]:[\\/]", t):
        return True
    if "\\" not in t and "/" not in t:
        return t.rsplit(".", 1)[-1].lower() in EXT if "." in t else False
    segs = re.split(r"[\\/]", t)
    if any("." in s for s in segs):
        return True
    return segs[0].lower() in PREFIX


def resolve(tok: str):
    t = tok.strip().rstrip(".,;:)）】'\"").replace("/", "\\")
    tried = []
    if re.match(r"^[A-Za-z]:\\", t):
        p = Path(t)
        return (p if p.exists() else None), [str(p)]
    for name, base in BASES:
        p = base / t
        tried.append(f"{name}:{p}")
        if p.exists():
            return p, tried
    return None, tried


def audit(path: Path):
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    entries = [i + 1 for i, ln in enumerate(lines) if ln.startswith("- [")]
    missing, seen, ok = [], set(), 0
    for lineno, ln in enumerate(lines, 1):
        toks = {m.group(1).strip() for m in BACKTICK.finditer(ln)}
        toks |= {m.group(0) for m in WIN_ABS.finditer(ln)}
        for tok in toks:
            if not is_pathlike(tok):
                continue
            key = tok.lower()
            if key in seen:
                continue
            seen.add(key)
            found, tried = resolve(tok)
            if found is None:
                missing.append({"line": lineno, "token": tok,
                                "head": ln[:70].replace("\t", " ")})
            else:
                ok += 1
    retired = [i + 1 for i, ln in enumerate(lines)
               if ln.startswith("- [") and re.search(r"已作废|仅存档|已停止|已覆盖|已清退|勘正|取代", ln)]
    return {"file": str(path), "bytes": path.stat().st_size, "lines": len(lines),
            "entries": len(entries), "ptr_ok": ok, "ptr_missing": len(missing),
            "missing": missing, "retired_marked_lines": retired}


def topic_index_check():
    """主题覆盖判据（2026-12-09 修正）：
    旧口径=主题名是否逐条列在两个 CODELY.md 的索引块里。
    新口径=主题名是否列在 topics/_INDEX.md（注入面只留一行指针指向它）。
    同时保留 injected 计数，用于观察注入面是否还残留逐条列名。"""
    res = {"indexed": 0, "in_proj": [], "in_glob": [], "nowhere": [],
           "proj_files": 0, "glob_files": 0,
           "proj_not_indexed": [], "glob_not_indexed": [],
           "injected_names": 0, "index_file": None}
    names = []
    idx_file = MEMTOP / "_INDEX.md"
    if idx_file.exists():
        t = idx_file.read_text(encoding="utf-8", errors="replace")
        names += re.findall(r"\|\s*([\w\-.]+\.md)\s*\|", t)
        res["index_file"] = str(idx_file)
    injected = []
    for f in (ROOT / "CODELY.md", HOME / ".codely-cli" / "CODELY.md"):
        if not f.exists():
            continue
        t = f.read_text(encoding="utf-8", errors="replace")
        injected += re.findall(r"([\w\-.]+\.md)（", t)
    res["injected_names"] = len(set(injected))
    names = sorted(set(names))
    res["indexed"] = len(names)
    proj = {p.name for p in MEMTOP.glob("*.md") if p.name != "_INDEX.md"}
    glob = {p.name for p in GTOP.glob("*.md")}
    res["proj_files"], res["glob_files"] = len(proj), len(glob)
    for n in names:
        if n in proj:
            res["in_proj"].append(n)
        elif n in glob:
            res["in_glob"].append(n)
        else:
            res["nowhere"].append(n)
    res["proj_not_indexed"] = sorted(proj - set(names))
    res["glob_not_indexed"] = sorted(glob - set(names))
    return res


def main():
    out = {"files": {}, "topics": topic_index_check()}
    for label, p in FILES.items():
        out["files"][label] = audit(p) if p.exists() else {"file": str(p), "missing_file": True}
    dst = Path(__file__).with_name("pointer-audit-20261209.json")
    dst.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for label, r in out["files"].items():
        if r.get("missing_file"):
            print(f"[{label}] FILE MISSING")
            continue
        print(f"[{label}] {r['bytes']/1024:.1f}KB lines={r['lines']} entries={r['entries']} "
              f"ptr_ok={r['ptr_ok']} ptr_missing={r['ptr_missing']} retired_marked={len(r['retired_marked_lines'])}")
    t = out["topics"]
    print(f"[topics] indexed={t['indexed']} proj={t['proj_files']} glob={t['glob_files']} "
          f"nowhere={len(t['nowhere'])} proj_not_indexed={len(t['proj_not_indexed'])} "
          f"glob_not_indexed={len(t['glob_not_indexed'])} injected_names={t['injected_names']}")
    print(f"json -> {dst}")
    import sys
    if "--show" in sys.argv:
        for label, r in out["files"].items():
            if r.get("missing_file"):
                continue
            print(f"\n=== {label} missing ({r['ptr_missing']}) ===")
            for m in r["missing"]:
                print(f"L{m['line']}\t{m['token']}")
        t = out["topics"]
        print(f"\n=== topics nowhere ({len(t['nowhere'])}) ===")
        for n in t["nowhere"]:
            print(n)
        print(f"\n=== proj topics not indexed ({len(t['proj_not_indexed'])}) ===")
        for n in t["proj_not_indexed"]:
            print(n)


if __name__ == "__main__":
    main()
