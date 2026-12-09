# -*- coding: utf-8 -*-
"""
deliver · 唯一交付出口（v2）

v2 按群审修四个洞：
  1 零工作量交付 —— 本分支必须真的改动过该任务模块 writes 内的文件
  2 手改派生内容 —— check_state 从源头重算比对（含 day 与区域完整性）
  3 state 过期 —— 先跑 world_ops validate
  4 并发覆盖 —— 写回前重读任务板，租约变了就作废（CAS）

用法：
  python tools/deliver.py T03 agent-你的名字   # 交付
  python tools/deliver.py selftest             # 自检（捕获口径回归）

捕获口径（B25）：子进程输出一律 encoding="utf-8", errors="replace"。
不传 encoding 时，text=True 会退回 locale（中文 Windows 是 cp936/GBK），
读线程遇到 ✓/emoji 等非 GBK 字符会抛 UnicodeDecodeError——结果 rc 是对的，
但线程里报错、输出被吞。所有捕获都必须走 run_capture，别再手写 subprocess.run。
"""
import ast
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PY = sys.executable


def say(m):
    print(m, flush=True)


def run_capture(cmd, **kw):
    """子进程捕获的唯一入口：UTF-8 解码，坏字节替换，绝不因编码抛异常。"""
    kw.setdefault("cwd", ROOT)
    kw.setdefault("capture_output", True)
    kw.setdefault("text", True)
    kw["encoding"] = "utf-8"
    kw["errors"] = "replace"
    return subprocess.run(cmd, **kw)


def main(task_id, agent):
    tp = os.environ.get("SILICON_BOARD") or os.path.join(ROOT, "TASKS.json")
    with open(tp, encoding="utf-8") as f:
        data = json.load(f)

    for t in data["tasks"]:
        if t["id"] != task_id:
            continue

        holder = t.get("claimed_by")
        if holder != agent:
            say(f"✗ {task_id} 由 {holder or '无人'} 持有，{agent} 不能交付")
            return 1

        if int(t.get("lease_until") or 0) <= time.time():
            say(f"✗ {task_id} 的租约已到期，请重新领取")
            return 1

        # 1 零工作量：必须真的改过本模块 writes 内的文件
        if t.get("module_at_claim") and t["module_at_claim"] != t.get("module"):
            say("✗ 任务的 module 字段在领取后被改过，拒绝交付")
            return 1
        mj = os.path.join(ROOT, "modules", t["module"], "module.json")
        meta = json.load(open(mj, encoding="utf-8"))
        from agent_ops import changed_paths, in_writes

        writes = meta.get("writes", [])
        try:
            paths = changed_paths(ROOT, [t["base_sha"]] if t.get("base_sha") else [])
        except ValueError as exc:
            say(f"✗ {exc}")
            return 1
        touched = [path for path in paths if in_writes(path, writes)]
        if not touched:
            say(f"✗ 没有任何改动落在 {t['module']} 的 writes 内：无改动不算交付")
            say(f"  应写：{', '.join(writes) or '（该模块未声明 writes）'}")
            return 1

        # 2 越界
        g = run_capture([PY, os.path.join(ROOT, "tools", "agent_ops.py"),
                         "guard", "--root", ROOT, "--agent", agent])
        if g.returncode != 0:
            say("✗ guard 未通过：有越界改动，先撤回再交付")
            say((g.stdout or "")[-300:])
            return 1

        # 3 契约与新鲜度
        v = run_capture([PY, os.path.join(ROOT, "tools", "world_ops.py"), "validate"])
        if v.returncode != 0:
            say("✗ validate 未通过（可能是 state 过期或数据不一致）")
            say((v.stdout or "")[-300:])
            return 1

        # 4 派生内容与重算一致
        c = run_capture([PY, os.path.join(ROOT, "tools", "check_state.py")])
        if c.returncode != 0:
            say("✗ 派生数据与重算不一致：手改不算交付")
            say((c.stdout or "")[-300:])
            return 1

        # 5 verify：命令来自 CONTRACTS/verify.json（总控所有），不认任务板里的可改文本
        vp = os.path.join(ROOT, "CONTRACTS", "verify.json")
        try:
            with open(vp, encoding="utf-8") as f:
                vmap = json.load(f).get("verify", {})
        except Exception:
            say("✗ 缺 CONTRACTS/verify.json：没有权威验收命令，不许交付")
            return 1
        cmd = (vmap.get(task_id) or "").strip()
        if not cmd:
            say(f"✗ {task_id} 在 CONTRACTS/verify.json 里没有验收命令")
            return 1
        if (t.get("verify") or "").strip() and t["verify"].strip() != cmd:
            say("· 注意：任务板里的 verify 与权威命令不一致，按权威命令执行")
        p = run_capture(cmd.split())
        if p.returncode != 0:
            say(f"✗ verify 未通过 rc={p.returncode}，不算交付")
            say((p.stdout or "")[-400:])
            return 1

        # 6 CAS：写回前重读，租约被别人动过就作废
        with open(tp, encoding="utf-8") as f:
            fresh = json.load(f)
        ft = next((x for x in fresh["tasks"] if x["id"] == task_id), None)
        if not ft or ft.get("claimed_by") != agent or ft.get("lease_until") != t.get("lease_until"):
            say("✗ 交付期间任务板被改动（租约变化），本次作废，请重试")
            return 1

        ft.setdefault("deliveries", []).append({
            "by": agent, "verify": cmd, "rc": 0,
            "files": touched, "at": int(time.time())
        })
        ft["claimed_by"] = None
        ft["claimed_at"] = None
        ft["lease_until"] = None
        ft["status"] = "done"
        tmp = tp + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(fresh, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, tp)
        # 交付即交接：刷新交接页，让下一台机器/下一个 AI 读到的是当前事实
        try:
            run_capture([PY, os.path.join(ROOT, "tools", "handoff.py")])
        except Exception:
            pass
        say(f"✓ {task_id} 交付通过：改动 {len(touched)} 个文件，verify rc=0，状态 done")
        return 0

    say(f"✗ 没有任务 {task_id}")
    return 1


# ---------------- selftest ----------------
# 故意包含 GBK 无法编码的字符（✓ U+2713、😀）+ 中文 + 俄文，复现 B25 的字节流。
SELFTEST_SAMPLE = "中文 ✓ 😀 Русский"
SELFTEST_LITERAL = "".join(
    "\\u%04x" % ord(ch) if ord(ch) <= 0xFFFF else "\\U%08x" % ord(ch)
    for ch in SELFTEST_SAMPLE
)
# 子进程以 UTF-8 字节写 stdout（与 handoff.py 的 utf-8 口径一致），不受子进程 locale 影响。
SELFTEST_CHILD = (
    "import sys;"
    "sys.stdout.buffer.write('%s'.encode('utf-8'));"
    "sys.stdout.buffer.flush()"
) % SELFTEST_LITERAL

_MISSING = object()


def _const_kw(node, name):
    for k in node.keywords:
        if k.arg == name and isinstance(k.value, ast.Constant):
            return k.value.value
    return _MISSING


def _bare_capture_calls(path):
    """静态回归：deliver.py 里任何 subprocess 捕获若不在 run_capture 内、
    既没写 encoding 又不是 bytes 模式，就是 B25 复发。返回行号列表。"""
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    enclosing = {}
    for fn in [n for n in ast.walk(tree)
               if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        for sub in ast.walk(fn):
            enclosing.setdefault(id(sub), fn.name)
    bad = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        fn = node.func
        if not (isinstance(fn.value, ast.Name) and fn.value.id == "subprocess"):
            continue
        if fn.attr not in ("run", "call", "check_call", "check_output", "Popen"):
            continue
        if enclosing.get(id(node)) == "run_capture":
            continue
        if _const_kw(node, "encoding") is not _MISSING:
            continue
        if _const_kw(node, "text") is False or _const_kw(node, "universal_newlines") is False:
            continue          # bytes 模式：根本不解码，不会抛 UnicodeDecodeError
        bad.append(node.lineno)
    return bad


def selftest():
    ok_all = True

    def check(name, ok, detail=""):
        nonlocal ok_all
        ok_all = ok_all and ok
        say(("PASS  " if ok else "FAIL  ") + name + (("  · " + detail) if detail else ""))

    # 1 负控：同一段字节用 cp936(GBK) 严格解码必然失败 —— 这正是 B25 读线程报错的根因
    raw = subprocess.run([PY, "-c", SELFTEST_CHILD], cwd=ROOT,
                         capture_output=True, text=False)
    try:
        raw.stdout.decode("cp936", errors="strict")
        check("负控 cp936 严格解码应失败", False, "样本居然全可 GBK 解码，负控失效")
    except UnicodeDecodeError as exc:
        check("负控 cp936 严格解码应失败", True, str(exc)[:56])

    # 2 正控：走 run_capture 不抛异常，非 GBK 字符原样保留（替换字符不算失败）
    try:
        p = run_capture([PY, "-c", SELFTEST_CHILD])
        out = p.stdout or ""
        missing = [ch for ch in ("中文", "✓", "😀", "Русский") if ch not in out]
        check("run_capture 不抛异常且 rc=0", p.returncode == 0, "rc=%s" % p.returncode)
        check("run_capture 保留非 GBK 内容", not missing,
              ("丢了 " + " ".join(missing)) if missing else "4/4 段保留")
    except Exception as exc:  # noqa: BLE001
        check("run_capture 不抛异常且 rc=0", False, "%s: %s" % (type(exc).__name__, exc))
        check("run_capture 保留非 GBK 内容", False, "捕获本身已抛异常")

    # 3 静态回归：deliver.py 自己不许再出现裸捕获
    try:
        bad = _bare_capture_calls(os.path.abspath(__file__))
    except Exception as exc:  # noqa: BLE001
        bad = ["<解析失败 %s>" % exc]
    check("无裸 subprocess 捕获（全走 run_capture）", not bad,
          ("第 %s 行" % "、".join(str(x) for x in bad)) if bad else "0 处")

    say("")
    say("结果：" + ("全部通过" if ok_all else "有失败"))
    return 0 if ok_all else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) >= 2 and sys.argv[1] in ("selftest", "--selftest"):
        sys.exit(selftest())
    if len(sys.argv) < 3:
        say("用法: python tools/deliver.py <task-id> <agent> | python tools/deliver.py selftest")
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
