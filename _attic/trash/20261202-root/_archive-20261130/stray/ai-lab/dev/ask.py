#!/usr/bin/env python3
"""
ask.py — 和本地大模型对话（M1 Pro 优化版）

用法:
    python ask.py "解释一下 Transformer 的注意力机制"
    python ask.py                          # 进入交互模式
    python ask.py -m qwen3:30b-a3b "..."   # 指定模型
    python ask.py --think "..."            # 开启深度思考模式
    python ask.py --no-think "..."         # 关闭思考（更快）
    echo "长文本" | python ask.py "总结这段内容"   # 管道输入

环境变量:
    OLLAMA_MODEL   默认模型
    OLLAMA_HOST    服务地址
"""

import argparse
import os
import sys
from pathlib import Path

try:
    import httpx
    import rich.console
    import rich.markdown
except ImportError:
    sys.exit("缺少依赖。请在 ai-lab/dev 目录下运行: uv sync")

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

console = Console()

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")

# 质量优先配置（用户指定：先保证聪明与可靠，再谈效率）
# 默认用 qwen3.5:35b-a3b（nvfp4 + MLX，Ollama 官方最优组合，质量≈满血96%）
# 8B 仅作为显式指定的轻量备用
DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:35b-a3b")
HEAVY_MODEL = os.getenv("OLLAMA_HEAVY_MODEL", "qwen3.5:35b-a3b")
HISTORY_FILE = Path(__file__).parent / ".ask_history.json"
# M1 Pro 32GB 质量优先参数：
# num_ctx 32768：35B 原生支持 262K，32K 已覆盖绝大多数文档，且内存可承受
# temperature 0.6：略降温度，输出更稳、幻觉更少（质量优先）
# presence_penalty 0.7：抑制量化模型常见的重复输出
DEFAULT_OPTIONS = {
    "num_ctx": int(os.getenv("OLLAMA_NUM_CTX", "32768")),
    "temperature": 0.6,
    "top_p": 0.8,
    "repeat_penalty": 1.05,
    "presence_penalty": 0.7,
}


def check_server() -> bool:
    """确认本地模型服务在运行，否则给出明确的操作指引。"""
    try:
        r = httpx.get(f"{OLLAMA_HOST}/api/version", timeout=5)
        r.raise_for_status()
        return True
    except Exception:
        console.print(Panel(
            f"[red bold]连不上本地模型服务[/red bold]\n\n"
            f"地址: {OLLAMA_HOST}\n\n"
            f"请打开 Ollama 桌面应用，或运行:\n"
            f"    [cyan]ollama serve[/cyan]",
            title="服务未启动",
            border_style="red",
        ))
        return False


def list_models() -> None:
    """列出本机已下载的模型。"""
    try:
        r = httpx.get(f"{OLLAMA_HOST}/api/tags", timeout=10)
        models = r.json().get("models", [])
        if not models:
            console.print("[yellow]本机还没有模型。下载一个:[/yellow]")
            console.print("  [cyan]ollama pull qwen3:30b-a3b[/cyan]")
            return
        console.print("\n[bold]本机已下载的模型:[/bold]\n")
        for m in models:
            size_gb = m.get("size", 0) / 1024**3
            caps = ", ".join(m.get("capabilities", []))
            console.print(f"  [green]{m['name']}[/green]  "
                          f"[dim]{size_gb:.1f} GB | {caps}[/dim]")
        console.print()
    except Exception as e:
        console.print(f"[red]获取模型列表失败: {e}[/red]")


def autopick(prompt: str, model: str) -> str:
    """质量优先：默认稳定使用 35B（qwen3.5 nvfp4+MLX，最聪明可靠）。
    仅当用户显式 -m 指定时才换用其他模型（如 -m qwen3:8b 要更快）。"""
    if model:                      # 用户显式指定则尊重
        return model
    return DEFAULT_MODEL


def chat_stream(prompt: str, model: str, system: str | None,
                history: list[dict]) -> str:
    """流式对话，边生成边输出。返回完整回复文本。"""
    router_model = autopick(prompt, model)
    messages = list(history)
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": router_model,
        "messages": messages,
        "stream": True,
        "options": DEFAULT_OPTIONS,
    }

    collected: list[str] = []
    first_token = True

    with httpx.stream("POST", f"{OLLAMA_HOST}/api/chat",
                      json=payload, timeout=None) as r:
        if r.status_code != 200:
            err = r.read().decode(errors="replace")
            console.print(f"[red]请求失败 ({r.status_code}): {err}[/red]")
            return ""

        for line in r.iter_lines():
            if not line:
                continue
            import json
            try:
                chunk = json.loads(line)
            except json.JSONDecodeError:
                continue

            if chunk.get("error"):
                console.print(f"[red]模型报错: {chunk['error']}[/red]")
                return ""

            piece = chunk.get("message", {}).get("content", "")
            if piece:
                if first_token:
                    first_token = False
                collected.append(piece)
                sys.stdout.write(piece)
                sys.stdout.flush()

            if chunk.get("done"):
                eval_count = chunk.get("eval_count", 0)
                eval_ns = chunk.get("eval_duration", 0) or 1
                tps = eval_count / (eval_ns / 1e9) if eval_count else 0
                if tps:
                    sys.stdout.write(f"\n\n[dim]{tps:.1f} tokens/s[/dim]\n")
                sys.stdout.flush()

    return "".join(collected)


def interactive(model: str, system: str | None) -> None:
    """多轮交互模式，保留上下文。"""
    console.print(Panel(
        f"模型: [green]{model}[/green]  |  上下文: {DEFAULT_OPTIONS['num_ctx']}\n"
        f"[dim]输入 /models 看模型列表，/clear 清上下文，/exit 退出[/dim]",
        title="本地 AI 对话",
        border_style="cyan",
    ))

    history: list[dict] = []
    while True:
        try:
            user = console.input("\n[bold cyan]你 ›[/bold cyan] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]再见[/dim]")
            break

        if not user:
            continue
        if user in ("/exit", "/quit", "/q"):
            break
        if user == "/clear":
            history.clear()
            console.print("[dim]上下文已清空[/dim]")
            continue
        if user == "/models":
            list_models()
            continue

        console.print("[bold magenta]AI ›[/bold magenta] ", end="")
        reply = chat_stream(user, model, system, history)
        if reply:
            history.append({"role": "user", "content": user})
            history.append({"role": "assistant", "content": reply})


def main() -> None:
    p = argparse.ArgumentParser(
        description="和本地大模型对话（Apple Silicon 优化）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("prompt", nargs="?", help="提问内容；省略则进入交互模式")
    p.add_argument("-m", "--model", default=None, help="模型名称；留空则自动分流")
    p.add_argument("-s", "--system", default=None, help="系统提示词")
    p.add_argument("--think", action="store_true", help="开启深度思考")
    p.add_argument("--no-think", action="store_true", help="关闭思考，响应更快")
    p.add_argument("--list", action="store_true", help="列出本机已有模型")
    args = p.parse_args()

    if not check_server():
        sys.exit(1)

    if args.list:
        list_models()
        return

    prompt = args.prompt
    if not prompt and not sys.stdin.isatty():
        piped = sys.stdin.read().strip()
        if piped:
            prompt = f"{prompt}\n\n```\n{piped}\n```" if prompt else piped

    if not prompt:
        console.print(f"[dim]默认模型 {DEFAULT_MODEL}（质量优先；-m 可换模型，如 qwen3:8b 加速）[/dim]")
        interactive(args.model, args.system)
        return

    if args.think:
        prompt = f"<think>{prompt}</think>"
    elif args.no_think:
        prompt = f"{prompt} /no_think"

    used = autopick(prompt, args.model)
    console.print(f"[dim]模型 {used}[/dim]\n")
    chat_stream(prompt, args.model, args.system, history=[])


if __name__ == "__main__":
    main()
