#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""玩法闭环 24h 自动化薄适配层（发现 -> 论证 -> 研发 -> 测试 -> 交主控席上传）。

安全边界（写死，不随数据变化）：
  1. 不对外：不调用 git / push / 网络 / 上传接口；uploaded 阶段永不自动推进，交主控席。
  2. 不花钱：不调用任何付费或生成 API，只用本机 Python 3 stdlib 与本地脚本。
  3. 不自封人判：机器只判"证据文件是否真实存在 / gate 是否真返回 0"；
     设计取舍、验收签字、上传决定不机器自封。
  4. 不改别人分片：只读 backlog / 正典 / 规格 / 资产；唯一写入是经
     gameplay_loop.py advance 追加玩法台账 GAMEPLAY-LOOP.jsonl（append-only，复用其校验）。
  5. 绝不伪造 PASS / 产物 / 截图：证据缺失一律 blocked，并写明原因与 resume 目标；
     未实现的契约项即使设计文档已覆盖，impl/test 也必 blocked。

判据期望值在本文件独立写死，不从被测文件反推。阶段 -> 所需证据：
  idea     backlog 项存在 + source 指向的正典文件及行号真实存在
  design   PLAY-EXPANSION-v1.md 存在 + id/faction 原串/分项/去括号主干/name 系统标题
           任一 token 原样精确出现（大小写/中文原样，不做模糊归一化）
  spec     gameplay-systems-spec-v1.json 可 json.load + 相关系统存在
           （系统 id 精确命中 / 势力精确命中 / AD 资产交集）
  impl     SiToonPlaySlices.cs（切片玩法）或对应系统实现 .cs 真实存在；无则 blocked
  test     gameplay_gate.py subprocess rc=0；切片另需 slice_X.png 存在且 >50KB
  uploaded 永不自动推进（skip，交主控席）

用法：
  python subsidiaries/cph4/tools/gameplay_autodrive.py --once
  python subsidiaries/cph4/tools/gameplay_autodrive.py --loop 900        # 默认 900 秒，Ctrl+C 停
  python subsidiaries/cph4/tools/gameplay_autodrive.py --self-test       # 负控，临时目录，不碰真实台账
  python subsidiaries/cph4/tools/gameplay_autodrive.py --help
"""
import argparse
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent
LOOP_PY = ENGINE / "Tools" / "gameplay_loop.py"

# ---- 写死的期望值（独立真相） --------------------------------------------
STAGES = ("idea", "design", "spec", "impl", "test", "uploaded")
BLOCKED = "blocked"
BACKLOG_OPEN = ("todo", "blocked")
CONTRACT_MARKERS = ("契约后", "尚未实现", "未实现", "需契约", "未闭环")
MIN_SLICE_BYTES = 50 * 1024          # >50KB，防纯色假绿
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
SLICE_ID_RE = re.compile(r"^SLICE-([ABC])(?:-|$)")
SOURCE_RE = re.compile(r"^(?P<path>.+?):(?P<start>\d+)(?:-(?P<end>\d+))?$")
AD_RE = re.compile(r"AD-\d{3}")
FACTION_SPLIT_RE = re.compile(r"[/／]")
PAREN_SUFFIX_RE = re.compile(r"[（(][^）)]*[）)]\s*$")
NAME_HEAD_RE = re.compile(r"[：:]")
NAME_PART_RE = re.compile(r"[·・]")
STAGE_REQUIREMENTS = {
    "idea": ("backlog_item", "canonical_source_line"),
    "design": ("play_expansion_doc", "id_or_faction_exact"),
    "spec": ("spec_json_load", "related_system_exists"),
    "impl": ("impl_file_exists", "no_contract_marker"),
    "test": ("gate_pass", "slice_png_size"),
    "uploaded": ("never_auto",),
}
BACKLOG_FIELDS = ("id", "name", "faction", "ad_assets", "source", "status", "why")

FAKE_GATE = '''import sys
from pathlib import Path
try:
    rc = int(Path(__file__).with_name("gate.rc").read_text(encoding="utf-8").strip())
except Exception:
    rc = 1
print("FAKE_GATE rc=%d" % rc)
sys.exit(rc)
'''


class Context:
    """所有路径从一个 engine 根推导；self-test 传临时根，绝不碰真实工程。"""

    def __init__(self, engine):
        self.engine = Path(engine).resolve()
        tools = self.engine / "Tools"
        self.loop_py = tools / "gameplay_loop.py"
        self.gate_py = tools / "gameplay_gate.py"
        design = self.engine / "SiliconEarth" / "DESIGN"
        self.backlog = design / "GAMEPLAY-BACKLOG.jsonl"
        self.ledger = design / "GAMEPLAY-LOOP.jsonl"
        self.design_doc = design / "PLAY-EXPANSION-v1.md"
        self.spec = design / "spec" / "gameplay-systems-spec-v1.json"
        self.slice_script = self.engine / "Assets" / "Editor" / "SiToonPlaySlices.cs"
        self.slice_dir = self.engine / "Assets" / "SiliconToon" / "Showcase" / "Slices"
        self.impl_root = self.engine / "Assets" / "SiliconToon" / "Scripts" / "Gameplay"
        self.gate_cache = None      # (rc, stdout, stderr)，每轮最多跑一次 gate


class Evidence:
    __slots__ = ("ok", "path", "reason", "detail")

    def __init__(self, ok, path=None, reason="", detail=""):
        self.ok = bool(ok)
        self.path = path
        self.reason = reason
        self.detail = detail


# ---- 只读数据访问 --------------------------------------------------------
def read_jsonl(path, missing_ok=True):
    p = Path(path)
    if not p.is_file():
        if missing_ok:
            return []
        raise ValueError("jsonl_missing: %s" % p)
    rows = []
    with p.open("r", encoding="utf-8", errors="replace") as fh:
        for lineno, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError("jsonl_bad_json line=%d: %s" % (lineno, exc)) from exc
            if not isinstance(obj, dict):
                raise ValueError("jsonl_bad_row line=%d" % lineno)
            rows.append(obj)
    return rows


def read_backlog(ctx):
    rows = read_jsonl(ctx.backlog, missing_ok=False)
    for idx, obj in enumerate(rows, 1):
        missing = [k for k in BACKLOG_FIELDS if k not in obj]
        if missing:
            raise ValueError("backlog_missing_fields line=%d: %s" % (idx, ",".join(missing)))
    return rows


def success_index(rows, item_id):
    """与 gameplay_loop.successful_index 同口径：只认 rc=0 的合法阶段，取最大下标。"""
    idx = -1
    for row in rows:
        if row.get("id") == item_id and row.get("rc") == 0 and row.get("stage") in STAGES:
            idx = max(idx, STAGES.index(row["stage"]))
    return idx


def latest_for(ctx, item_id):
    for row in reversed(read_jsonl(ctx.ledger, missing_ok=True)):
        if row.get("id") == item_id:
            return row
    return None


def count_rows(ctx, item_id, stage=None, rc=None):
    out = 0
    for row in read_jsonl(ctx.ledger, missing_ok=True):
        if row.get("id") != item_id:
            continue
        if stage is not None and row.get("stage") != stage:
            continue
        if rc is not None and row.get("rc") != rc:
            continue
        out += 1
    return out


def source_path(item, ctx):
    raw = str(item.get("source") or "")
    match = SOURCE_RE.match(raw)
    rel = match.group("path") if match else raw
    p = Path(rel)
    return p if p.is_absolute() else ctx.engine / p


def factions_of(item):
    raw = str(item.get("faction") or "")
    parts = [raw] + [x.strip() for x in FACTION_SPLIT_RE.split(raw) if x.strip()]
    return [x for x in dict.fromkeys(parts) if x]


def design_tokens(item):
    """设计证据匹配的 token 集：id + faction 原串/分项/去括号主干 + name 系统关键词。

    仍是原样中文精确子串匹配，不做拼音/别名/模糊归一化；括号只去末尾的后缀。
    """
    tokens = [str(item.get("id") or "")]
    for faction in factions_of(item):
        tokens.append(faction)
        stem = PAREN_SUFFIX_RE.sub("", faction).strip()
        if stem:
            tokens.append(stem)
    name = str(item.get("name") or "")
    head = NAME_HEAD_RE.split(name)[0].strip()
    tokens.append(head)
    for part in NAME_PART_RE.split(head):
        part = part.strip()
        if part:
            tokens.append(part)
    return [t for t in dict.fromkeys(tokens) if t]


def slice_letter(item):
    match = SLICE_ID_RE.match(str(item.get("id") or ""))
    return match.group(1) if match else None


def load_spec(ctx):
    with ctx.spec.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def systems_of(doc):
    raw = doc.get("systems", doc.get("gameplay_systems")) if isinstance(doc, dict) else None
    if isinstance(raw, dict):
        out = []
        for key, value in raw.items():
            if isinstance(value, dict):
                item = dict(value)
                item.setdefault("id", key)
                out.append(item)
        return out
    if isinstance(raw, list):
        return [x for x in raw if isinstance(x, dict)]
    return []


def related_system_ids(item, doc):
    """相关 = 系统 id 精确 / 势力精确（含复合势力分项）/ AD 资产有交集。"""
    wanted_id = str(item.get("id") or "")
    wanted_ads = set(AD_RE.findall(str(item.get("ad_assets") or "")))
    wanted_factions = set(factions_of(item))
    hits = []
    for system in systems_of(doc):
        sid = str(system.get("id") or system.get("name") or "")
        sfaction = str(system.get("faction") or "")
        sads = set(AD_RE.findall(json.dumps(system, ensure_ascii=False)))
        if sid == wanted_id or (sfaction and sfaction in wanted_factions) or (wanted_ads and wanted_ads & sads):
            hits.append(sid)
    return hits


def impl_paths(item, ctx, system_ids=()):
    if slice_letter(item):
        return [ctx.slice_script]
    names = [str(item.get("id") or "")] + list(system_ids)
    return [ctx.impl_root / (name + ".cs") for name in dict.fromkeys(names) if name]


def fallback_artifact(item, ctx):
    """blocked 也要传一个真实存在的 artifact，绝不造。"""
    for path in (source_path(item, ctx), ctx.design_doc, ctx.spec, ctx.backlog):
        if path.is_file():
            return path.resolve()
    return ctx.backlog.resolve()


def safe_text(text):
    """Windows 控制台可能是 GBK：不可编码字符降级，绝不因打印而中断自动化。"""
    enc = getattr(sys.stdout, "encoding", None) or "utf-8"
    return str(text).encode(enc, "replace").decode(enc, "replace")


def run_script(ctx, script, args=(), timeout=300):
    cmd = [sys.executable, str(script)] + [str(a) for a in args]
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"     # 子进程固定 UTF-8，避免 GBK 字节被 replace 解码成 U+FFFD
    try:
        proc = subprocess.run(cmd, cwd=str(ctx.engine), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=timeout, env=env)
    except Exception as exc:                       # noqa: BLE001 - 子进程异常也算证据失败
        return 99, "", str(exc)
    return (proc.returncode,
            proc.stdout.decode("utf-8", "replace").strip(),
            proc.stderr.decode("utf-8", "replace").strip())


def call_advance(ctx, item_id, target, artifact, rc, reason=""):
    path = Path(artifact) if artifact else fallback_artifact(None, ctx)
    if not path.is_file():
        path = ctx.backlog
    args = ["advance", item_id, "--status", target,
            "--artifact", str(path.resolve()), "--rc", str(rc)]
    if rc == 1:
        args += ["--reason", reason]
    return run_script(ctx, ctx.loop_py, args, timeout=120)


def ensure_gate(ctx):
    if ctx.gate_cache is None:
        ctx.gate_cache = run_script(ctx, ctx.gate_py)
    return ctx.gate_cache


# ---- 阶段证据判定（写死期望，独立真相） ----------------------------------
def evaluate(target, item, ctx):
    if target not in STAGE_REQUIREMENTS:
        return Evidence(False, reason="unknown_stage:%s" % target)
    if target == "uploaded":
        return Evidence(False, reason="uploaded_never_auto; 交主控席")

    markers = [m for m in CONTRACT_MARKERS if m in str(item.get("why") or "")]
    if target in ("impl", "test") and markers:
        return Evidence(False, fallback_artifact(item, ctx),
                        "contract_pending markers=%s" % ",".join(markers))

    if target == "idea":
        src = str(item.get("source") or "")
        match = SOURCE_RE.match(src)
        path = source_path(item, ctx)
        if not path.is_file():
            return Evidence(False, fallback_artifact(item, ctx),
                            "source_missing: %s" % src)
        if match:
            start = int(match.group("start"))
            end = int(match.group("end") or start)
            if start < 1 or end < start:
                return Evidence(False, path, "source_bad_range: %s" % src)
            try:
                nlines = len(path.read_text(encoding="utf-8", errors="replace").splitlines())
            except OSError as exc:
                return Evidence(False, path, "source_unreadable: %s" % exc)
            if end > nlines:
                return Evidence(False, path,
                                "source_line_out_of_range: %s lines=%d" % (src, nlines))
            return Evidence(True, path, detail="source=%s lines=%d-%d" % (path.name, start, end))
        return Evidence(True, path, detail="source=%s" % path.name)

    if target == "design":
        if not ctx.design_doc.is_file():
            return Evidence(False, fallback_artifact(item, ctx), "design_doc_missing")
        text = ctx.design_doc.read_text(encoding="utf-8", errors="replace")
        # 多 token OR 精确匹配：原样大小写、原样中文，不做模糊/归一化。
        hits = [t for t in design_tokens(item) if t in text]
        if not hits:
            return Evidence(False, ctx.design_doc,
                            "design_evidence_missing id=%s faction=%s" %
                            (item.get("id"), item.get("faction")))
        return Evidence(True, ctx.design_doc, detail="matched=%s" % hits[0])

    if target == "spec":
        try:
            doc = load_spec(ctx)
        except (OSError, ValueError) as exc:
            return Evidence(False, fallback_artifact(item, ctx), "spec_load_fail: %s" % exc)
        try:
            hits = related_system_ids(item, doc)
        except (TypeError, ValueError) as exc:
            return Evidence(False, ctx.spec, "spec_structure_fail: %s" % exc)
        if not hits:
            return Evidence(False, ctx.spec,
                            "spec_system_missing id=%s faction=%s" %
                            (item.get("id"), item.get("faction")))
        return Evidence(True, ctx.spec, detail="systems=%s" % ",".join(hits))

    if target == "impl":
        system_ids = []
        if ctx.spec.is_file():
            try:
                system_ids = related_system_ids(item, load_spec(ctx))
            except (OSError, ValueError, TypeError):
                system_ids = []
        candidates = impl_paths(item, ctx, system_ids)
        for path in candidates:
            if path.is_file():
                return Evidence(True, path.resolve(),
                                detail="impl=%s" % path.relative_to(ctx.engine))
        return Evidence(False, fallback_artifact(item, ctx),
                        "impl_file_missing candidates=%s" %
                        ",".join(str(p.relative_to(ctx.engine)) for p in candidates))

    if target == "test":
        gate_rc, _gate_out, gate_err = ensure_gate(ctx)
        if gate_rc != 0:
            return Evidence(False, ctx.gate_py,
                            "gate_fail rc=%d detail=%s" % (gate_rc, (gate_err or "see gate output")[:160]))
        letter = slice_letter(item)
        if letter:
            png = ctx.slice_dir / ("slice_%s.png" % letter)
            if not png.is_file():
                return Evidence(False, ctx.gate_py, "slice_png_missing: %s" % png.name)
            size = png.stat().st_size
            if size <= MIN_SLICE_BYTES:
                return Evidence(False, png,
                                "slice_png_too_small bytes=%d threshold=%d" % (size, MIN_SLICE_BYTES))
            with png.open("rb") as fh:
                if fh.read(8) != PNG_MAGIC:
                    return Evidence(False, png, "slice_png_bad_signature")
            return Evidence(True, png, detail="gate=PASS png_bytes=%d" % size)
        system_ids = []
        if ctx.spec.is_file():
            try:
                system_ids = related_system_ids(item, load_spec(ctx))
            except (OSError, ValueError, TypeError):
                system_ids = []
        impls = [p for p in impl_paths(item, ctx, system_ids) if p.is_file()]
        if not impls:
            return Evidence(False, ctx.gate_py, "impl_file_missing_for_test_artifact")
        return Evidence(True, impls[0].resolve(),
                        detail="gate=PASS impl=%s" % impls[0].relative_to(ctx.engine))

    return Evidence(False, reason="unreachable")


# ---- 一轮驱动 -------------------------------------------------------------
def run_once(ctx):
    backlog = read_backlog(ctx)
    # advance=本轮有净推进的项数（即便其后在下一阶段 blocked，也算推进）；
    # blocked=本轮发生 blocked 的项数；两者非互斥，skipped 单独计。
    counts = {"advance": 0, "blocked": 0, "skip": 0, "blocked_at": {}, "uploaded": 0}
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    emit = lambda text: print(safe_text(text))
    emit("== AUTODRIVE ROUND %s ==" % stamp)
    for item in backlog:
        item_id = str(item["id"])
        if str(item.get("status") or "") not in BACKLOG_OPEN:
            emit("[skip] %s | reason=backlog_status_not_open status=%s" %
                 (item_id, item.get("status")))
            counts["skip"] += 1
            continue

        advanced = []
        blocked_reason = ""
        blocked_stage = ""
        note = ""
        for _step in range(len(STAGES) + 1):
            rows = read_jsonl(ctx.ledger, missing_ok=True)   # 每步以台账真值为准
            cur = success_index(rows, item_id)
            if cur >= len(STAGES) - 1:
                note = "already_uploaded; never_auto"
                break
            target = STAGES[cur + 1]
            if target == "uploaded":
                note = "uploaded_never_auto; 交主控席"
                break

            evidence = evaluate(target, item, ctx)
            rc = 0 if evidence.ok else 1
            reason = evidence.reason
            code, out, err = call_advance(ctx, item_id, target,
                                          evidence.path or fallback_artifact(item, ctx),
                                          rc, reason)
            if code != 0:
                blocked_reason = "ledger_write_error rc=%d out=%s err=%s" % (code, out[:120], err[:120])
                break
            if rc == 1:
                blocked_stage = target
                blocked_reason = "%s | resume=%s" % (reason, target)
                for line in out.splitlines():
                    emit("  - ledger: %s" % line)
                break
            advanced.append(target)
            note = "evidence=%s" % evidence.detail
            for line in out.splitlines():
                emit("  - ledger: %s" % line)

        if advanced:
            counts["advance"] += 1
            if "uploaded" in advanced:
                counts["uploaded"] += 1
        if blocked_reason:
            counts["blocked"] += 1
            if blocked_stage:
                counts["blocked_at"][blocked_stage] = counts["blocked_at"].get(blocked_stage, 0) + 1
        if not advanced and not blocked_reason:
            counts["skip"] += 1
        tag = "blocked" if blocked_reason else ("advance" if advanced else "skip")
        emit("[%s] %s | advanced=%s | progress=%d blocked_at=%s | %s" %
             (tag, item_id, ",".join(advanced) or "-", len(advanced),
              blocked_stage or "-", blocked_reason or note))

    emit("SUMMARY advanced=%d blocked=%d skipped=%d items_with_progress=%d "
         "blocked_at_idea=%d blocked_at_design=%d blocked_at_spec=%d "
         "blocked_at_impl=%d blocked_at_test=%d uploaded=%d" %
         (counts["advance"], counts["blocked"], counts["skip"], counts["advance"],
          counts["blocked_at"].get("idea", 0), counts["blocked_at"].get("design", 0),
          counts["blocked_at"].get("spec", 0), counts["blocked_at"].get("impl", 0),
          counts["blocked_at"].get("test", 0), counts["uploaded"]))
    return counts


# ---- 负控自测 -------------------------------------------------------------
def run_self_test():
    checks = []

    def check(name, passed, detail=""):
        checks.append((name, bool(passed), detail))

    with tempfile.TemporaryDirectory(prefix="gameplay-autodrive-selftest-") as tmp:
        engine = Path(tmp) / "engine"
        tools = engine / "Tools"
        design = engine / "SiliconEarth" / "DESIGN"
        (design / "spec").mkdir(parents=True)
        tools.mkdir(parents=True, exist_ok=True)
        slice_dir = engine / "Assets" / "SiliconToon" / "Showcase" / "Slices"
        slice_dir.mkdir(parents=True)
        impl_root = engine / "Assets" / "SiliconToon" / "Scripts" / "Gameplay"
        impl_root.mkdir(parents=True)
        (engine / "Assets" / "Editor").mkdir(parents=True)

        # 临时拷贝被测工具，advance 只写临时台账；假 gate 只按 gate.rc 返回。
        shutil.copy2(Path(__file__).resolve(), tools / "gameplay_autodrive.py")
        shutil.copy2(LOOP_PY, tools / "gameplay_loop.py")
        (tools / "gameplay_gate.py").write_text(FAKE_GATE, encoding="utf-8")
        (tools / "gate.rc").write_text("0\n", encoding="utf-8")
        ctx = Context(engine)

        (design / "CANON.md").write_text("line1\nline2\nline3\n", encoding="utf-8")
        (design / "PLAY-EXPANSION-v1.md").write_text(
            "# test\n测试势力 在正文中出现。\n"
            "## 跨势力连锁\n### F02 产能方｜F04 资本方\n"
            "## 系统1·在场\n", encoding="utf-8")
        fake_ids = ("ST-OK", "ST-MISSING", "SLICE-A-FULL", "SLICE-B-SMALL",
                    "ST-UPLOADED", "ST-CONTRACT", "ST-GATEFAIL")
        sys_rows = [{"id": iid, "name": iid, "faction": "测试势力",
                     "polygon_assets": [{"ad": "AD-%03d" % (idx + 1)}]}
                    for idx, iid in enumerate(fake_ids)]
        (ctx.spec).write_text(json.dumps({"systems": sys_rows}, ensure_ascii=False), encoding="utf-8")

        def row(iid, ad, source, why):
            return {"id": iid, "name": iid, "faction": "测试势力", "ad_assets": ad,
                    "source": source, "status": "todo", "why": why}

        canon = "SiliconEarth/DESIGN/CANON.md:1-2"
        backlog_rows = [
            row("ST-OK", "AD-001", canon, "自测：证据齐全"),
            row("ST-MISSING", "AD-002", "SiliconEarth/DESIGN/NO-SUCH-CANON.md:1", "自测：正典缺失"),
            row("SLICE-A-FULL", "AD-003", canon, "自测：大 PNG 可推进"),
            row("SLICE-B-SMALL", "AD-004", canon, "自测：小 PNG 不得通过"),
            row("ST-UPLOADED", "AD-005", canon, "自测：上传交主控席"),
            row("ST-CONTRACT", "AD-006", canon, "契约后补契约，尚未实现"),
        ]

        def row2(iid, faction, name):
            return {"id": iid, "name": name, "faction": faction, "ad_assets": "AD-090",
                    "source": canon, "status": "todo", "why": "自测：设计证据匹配"}

        # 新增用例：faction 括号主干 / 斜杠分项 / name 冒号前系统标题 / 匹配不到仍 blocked。
        backlog_rows += [
            row2("ST-FACTION-STEM", "跨势力（系统层）", "无关名字A"),
            row2("ST-FACTION-SLASH", "产能方/资本方", "无关名字B"),
            row2("ST-NAME-HEAD", "孤立势力Y", "系统1·在场：名字命中"),
            row2("ST-DESIGN-BLOCK", "陌生势力Z", "无关名字C"),
        ]
        with ctx.backlog.open("w", encoding="utf-8", newline="\n") as fh:
            for item in backlog_rows:
                fh.write(json.dumps(item, ensure_ascii=False) + "\n")

        ctx.slice_script.write_text("// fake slice tool\n", encoding="utf-8")
        for name in ("ST-OK", "ST-UPLOADED", "ST-CONTRACT"):
            (impl_root / (name + ".cs")).write_text("// fake impl\n", encoding="utf-8")
        (slice_dir / "slice_A.png").write_bytes(PNG_MAGIC + b"\x00" * (MIN_SLICE_BYTES + 16))
        (slice_dir / "slice_B.png").write_bytes(PNG_MAGIC + b"\x00" * 64)

        def seed(item_id, upto):
            for stage in STAGES[:STAGES.index(upto) + 1]:
                code, out, err = call_advance(ctx, item_id, stage, ctx.design_doc, 0, "")
                if code != 0:
                    return False, "seed %s->%s rc=%d out=%s err=%s" % (item_id, stage, code, out, err)
            return True, ""

        seed_ok, seed_detail = seed("SLICE-B-SMALL", "impl")
        check("seed_small_png_to_impl", seed_ok, seed_detail)
        seed_ok, seed_detail = seed("ST-UPLOADED", "uploaded")
        check("seed_uploaded", seed_ok, seed_detail)
        seed_ok, seed_detail = seed("ST-CONTRACT", "spec")
        check("seed_contract_to_spec", seed_ok, seed_detail)
        uploaded_rows_before = count_rows(ctx, "ST-UPLOADED")

        with contextlib.redirect_stdout(io.StringIO()) as round_out:
            run_once(ctx)
        round_text = round_out.getvalue()
        check("round_summary", "SUMMARY advanced=" in round_text)

        # 新增：设计证据多 token OR 精确匹配（faction 主干 / 斜杠分项 / name 系统标题）。
        check("design_faction_stem_match",
              count_rows(ctx, "ST-FACTION-STEM", "design", 0) == 1,
              str(latest_for(ctx, "ST-FACTION-STEM")))
        check("design_faction_slash_match",
              count_rows(ctx, "ST-FACTION-SLASH", "design", 0) == 1,
              str(latest_for(ctx, "ST-FACTION-SLASH")))
        check("design_name_head_match",
              count_rows(ctx, "ST-NAME-HEAD", "design", 0) == 1,
              str(latest_for(ctx, "ST-NAME-HEAD")))
        blocked_design = latest_for(ctx, "ST-DESIGN-BLOCK") or {}
        check("design_no_match_still_blocked",
              blocked_design.get("stage") == BLOCKED
              and "design_evidence_missing" in str(blocked_design.get("note"))
              and count_rows(ctx, "ST-DESIGN-BLOCK", "design", 0) == 0,
              str(blocked_design))

        # 新增：SUMMARY 如实报净推进——idea 已成功但仍 blocked at design 的项算 progress。
        summary_m = re.search(
            r"SUMMARY advanced=(\d+) blocked=(\d+) skipped=(\d+) items_with_progress=(\d+)"
            r" .*blocked_at_design=(\d+) .*uploaded=(\d+)", round_text)
        check("summary_reports_net_progress",
              bool(summary_m)
              and int(summary_m.group(4)) == int(summary_m.group(1))
              and int(summary_m.group(5)) >= 1
              and int(summary_m.group(6)) == 0
              and "[blocked] ST-DESIGN-BLOCK | advanced=idea | progress=1 blocked_at=design"
              in round_text,
              summary_m.group(0) if summary_m else "summary_missing")

        # NC1 证据缺失（正典文件不存在）必 blocked，绝不推进 idea。
        check("missing_evidence_blocked",
              (latest_for(ctx, "ST-MISSING") or {}).get("stage") == BLOCKED
              and count_rows(ctx, "ST-MISSING", "idea", 0) == 0,
              str(latest_for(ctx, "ST-MISSING")))

        # NC2 纯色小 PNG（<50KB）即使 gate PASS 也不得通过 test。
        small = latest_for(ctx, "SLICE-B-SMALL") or {}
        check("small_png_not_test_pass",
              small.get("stage") == BLOCKED
              and "slice_png_too_small" in str(small.get("note"))
              and count_rows(ctx, "SLICE-B-SMALL", "test", 0) == 0,
              str(small))

        # NC3 uploaded 永不自动推进（skip，且台账行数不变）。
        uploaded = latest_for(ctx, "ST-UPLOADED") or {}
        check("uploaded_never_auto",
              uploaded.get("stage") == "uploaded"
              and count_rows(ctx, "ST-UPLOADED") == uploaded_rows_before,
              str(uploaded))

        # NC4 契约后/尚未实现项：impl 必 blocked，即使实现文件存在。
        contract = latest_for(ctx, "ST-CONTRACT") or {}
        check("contract_marker_impl_blocked",
              contract.get("stage") == BLOCKED
              and "contract_pending" in str(contract.get("note"))
              and "resume=impl" in str(contract.get("note"))
              and count_rows(ctx, "ST-CONTRACT", "impl", 0) == 0,
              str(contract))

        # NC5 有完整证据的项能一路推进到 test，但停在 uploaded 之前。
        full = latest_for(ctx, "ST-OK") or {}
        check("full_evidence_advances",
              full.get("stage") == "test" and full.get("rc") == 0
              and count_rows(ctx, "ST-OK", "test", 0) == 1,
              str(full))
        big = latest_for(ctx, "SLICE-A-FULL") or {}
        check("big_png_slice_advances",
              big.get("stage") == "test" and big.get("rc") == 0,
              str(big))

        # NC6 gate 返回非 0 时 test 必 blocked；已到 test 的项也不得被推到 uploaded。
        (tools / "gate.rc").write_text("1\n", encoding="utf-8")
        ctx.gate_cache = None
        with ctx.backlog.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(row("ST-GATEFAIL", "AD-007", canon, "自测：gate 失败"),
                               ensure_ascii=False) + "\n")
        seed_ok, seed_detail = seed("ST-GATEFAIL", "impl")
        (impl_root / "ST-GATEFAIL.cs").write_text("// fake impl\n", encoding="utf-8")
        check("seed_gatefail_to_impl", seed_ok, seed_detail)
        with contextlib.redirect_stdout(io.StringIO()):
            run_once(ctx)
        gatefail = latest_for(ctx, "ST-GATEFAIL") or {}
        check("gate_fail_blocks_test",
              gatefail.get("stage") == BLOCKED and "gate_fail" in str(gatefail.get("note")),
              str(gatefail))
        check("no_auto_uploaded_ever",
              count_rows(ctx, "ST-OK", "uploaded", 0) == 0
              and count_rows(ctx, "SLICE-A-FULL", "uploaded", 0) == 0
              and (latest_for(ctx, "ST-OK") or {}).get("stage") == "test")

    failed = [name for name, ok, _detail in checks if not ok]
    for name, ok, detail in checks:
        print(safe_text("  %s %s %s" % ("OK  " if ok else "FAIL", name, detail)))
    print("checks=%d failed=%d" % (len(checks), len(failed)))
    print("SELFTEST=%s" % ("FAIL" if failed else "PASS"))
    return 1 if failed else 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="gameplay_autodrive.py",
        description="玩法闭环自动化薄适配层：证据真实才推进，uploaded 永不自动推进",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例:\n"
               "  python subsidiaries/cph4/tools/gameplay_autodrive.py --once\n"
               "  python subsidiaries/cph4/tools/gameplay_autodrive.py --loop 900\n"
               "  python subsidiaries/cph4/tools/gameplay_autodrive.py --self-test")
    parser.add_argument("--once", action="store_true", help="跑一轮并打印每项判定")
    parser.add_argument("--loop", type=int, nargs="?", const=900, default=None,
                        metavar="秒", help="常驻，每 N 秒一轮（默认 900），Ctrl+C 停")
    parser.add_argument("--self-test", action="store_true", help="负控自测（临时目录，不碰真实台账）")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.self_test:
        return run_self_test()
    ctx = Context(ENGINE)
    if args.loop is not None:
        if args.loop <= 0:
            print("ERROR=loop_seconds_must_be_positive", file=sys.stderr)
            return 2
        print("AUTODRIVE loop start interval=%ds (Ctrl+C to stop)" % args.loop, flush=True)
        try:
            while True:
                run_once(ctx)
                sys.stdout.flush()
                time.sleep(args.loop)
        except KeyboardInterrupt:
            print("\nAUTODRIVE stopped by user", flush=True)
            return 0
    if args.once:
        try:
            run_once(ctx)
        except (OSError, ValueError) as exc:
            print("ERROR=%s" % exc, file=sys.stderr)
            return 2
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
