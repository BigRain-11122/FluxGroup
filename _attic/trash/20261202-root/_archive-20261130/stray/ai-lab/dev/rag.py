#!/usr/bin/env python3
"""
rag.py — 本地私有知识库（数据不出本机）

把 PDF / Word / Markdown / TXT / 网页 灌入本地向量库，然后用自然语言提问，
回答会标注来源文件与页码。全程离线，敏感资料不会上传到任何云服务。

用法:
    python rag.py add ~/Documents/合同/*.pdf          # 导入文档
    python rag.py add ~/notes --recursive              # 递归导入整个目录
    python rag.py ask "这份合同的违约金条款是什么"      # 提问
    python rag.py list                                 # 查看已入库文档
    python rag.py stats                                # 知识库统计
    python rag.py clear                                # 清空知识库

环境变量:
    OLLAMA_MODEL  回答用的对话模型（默认 qwen3:30b-a3b）
    RAG_DB        向量库路径（默认 ~/ai-lab/data/rag_db）
"""

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

try:
    import chromadb
    import httpx
    from rich.console import Console
    from rich.markdown import Markdown
    from rich.panel import Panel
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
    from rich.table import Table
except ImportError as e:
    sys.exit(f"缺少依赖: {e}\n请在 ~/ai-lab/dev 下运行: uv sync --group dev")

console = Console()

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
ANSWER_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:30b-a3b")
EMBED_MODEL = os.getenv("RAG_EMBED_MODEL", "nomic-embed-text")
DB_PATH = Path(os.getenv("RAG_DB", Path.home() / "ai-lab" / "data" / "rag_db")).expanduser()

SUPPORTED = {".pdf", ".docx", ".doc", ".md", ".markdown", ".txt", ".html", ".htm",
             ".csv", ".json", ".py", ".js", ".ts", ".yaml", ".yml"}

CHUNK_SIZE = 1000        # 每块字符数，中文场景下 1000 字符 ≈ 700 token，召回精度较好
CHUNK_OVERLAP = 150      # 块间重叠，避免句子被切断导致语义丢失


# ───────────────────────── 文本提取 ─────────────────────────

def extract_text(path: Path) -> str:
    """按文件类型提取纯文本。任一解析器失败都降级为跳过，不中断整批导入。"""
    suffix = path.suffix.lower()
    try:
        if suffix == ".pdf":
            from pypdf import PdfReader
            reader = PdfReader(str(path))
            parts = []
            for i, page in enumerate(reader.pages, 1):
                text = page.extract_text() or ""
                if text.strip():
                    parts.append(f"\n[[第 {i} 页]]\n{text}")
            return "".join(parts)

        if suffix in (".docx", ".doc"):
            import docx
            d = docx.Document(str(path))
            parts = [p.text for p in d.paragraphs if p.text.strip()]
            for table in d.tables:
                for row in table.rows:
                    cells = [c.text.strip() for c in row.cells]
                    if any(cells):
                        parts.append(" | ".join(cells))
            return "\n".join(parts)

        if suffix in (".html", ".htm"):
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(path.read_bytes(), "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()
            return re.sub(r"\n{3,}", "\n\n", soup.get_text("\n"))

        if suffix == ".csv":
            import pandas as pd
            df = pd.read_csv(path, nrows=5000)
            return f"[CSV 表格 · {len(df)} 行 × {len(df.columns)} 列]\n" + df.to_markdown(index=False)

        # 纯文本类
        for enc in ("utf-8", "utf-8-sig", "gb18030", "latin-1"):
            try:
                return path.read_text(encoding=enc)
            except (UnicodeDecodeError, LookupError):
                continue
        return ""
    except Exception as e:
        console.print(f"  [yellow]跳过 {path.name}: {e}[/yellow]")
        return ""


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """优先按段落/句子边界切分，切不开再按长度硬切，保证语义完整。"""
    text = re.sub(r"\n{3,}", "\n\n", text.strip())
    if not text:
        return []

    paragraphs = re.split(r"\n\s*\n", text)
    chunks: list[str] = []
    buf = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        if len(buf) + len(para) + 1 <= size:
            buf = f"{buf}\n{para}" if buf else para
            continue

        if buf:
            chunks.append(buf)
            buf = ""

        if len(para) <= size:
            buf = para
            continue

        # 超长段落：按句末标点切
        sentences = re.split(r"(?<=[。！？.!?\n])", para)
        cur = ""
        for sent in sentences:
            if len(cur) + len(sent) <= size:
                cur += sent
            else:
                if cur:
                    chunks.append(cur.strip())
                if len(sent) > size:  # 单句仍超长，硬切
                    for i in range(0, len(sent), size - overlap):
                        piece = sent[i:i + size]
                        if piece.strip():
                            chunks.append(piece.strip())
                    cur = ""
                else:
                    cur = sent
        if cur.strip():
            buf = cur.strip()

    if buf.strip():
        chunks.append(buf.strip())

    # 补重叠：让相邻块共享尾部，缓解边界语义断裂
    if overlap > 0 and len(chunks) > 1:
        merged = [chunks[0]]
        for prev, cur in zip(chunks, chunks[1:]):
            tail = prev[-overlap:] if len(prev) > overlap else prev
            merged.append(f"{tail}{cur}")
        return merged
    return chunks


def file_hash(path: Path) -> str:
    """取文件指纹，用于跳过已入库且未修改的文件。"""
    h = hashlib.sha256()
    try:
        with path.open("rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
        return h.hexdigest()[:16]
    except OSError:
        return ""


# ───────────────────────── 向量化 ─────────────────────────

class Embedder:
    """用 Ollama 的本地 embedding 模型做向量化，全程离线。"""

    def __init__(self):
        if not self.server_alive():
            console.print(Panel(
                f"[red]连不上本地模型服务[/red]\n\n地址: {OLLAMA_HOST}\n"
                f"请打开 Ollama 桌面应用，或运行 [cyan]ollama serve[/cyan]",
                border_style="red"))
            sys.exit(1)
        if not self.model_present(EMBED_MODEL):
            console.print(f"[yellow]需要向量化模型 {EMBED_MODEL}，正在下载（约 270MB）...[/yellow]")
            os.system(f'{os.path.expanduser("~/bin/ollama")} pull {EMBED_MODEL}')
        self.dim = self._detect_dim()

    @staticmethod
    def server_alive() -> bool:
        try:
            httpx.get(f"{OLLAMA_HOST}/api/version", timeout=5).raise_for_status()
            return True
        except Exception:
            return False

    @staticmethod
    def model_present(name: str) -> bool:
        try:
            r = httpx.get(f"{OLLAMA_HOST}/api/tags", timeout=10)
            return any(m["name"].startswith(name) for m in r.json().get("models", []))
        except Exception:
            return False

    def embed(self, texts: list[str]) -> list[list[float]]:
        r = httpx.post(f"{OLLAMA_HOST}/api/embed",
                       json={"model": EMBED_MODEL, "input": texts}, timeout=300)
        r.raise_for_status()
        return r.json()["embeddings"]

    def _detect_dim(self) -> int:
        v = self.embed(["dimension probe"])[0]
        return len(v)


# ───────────────────────── 知识库 ─────────────────────────

def get_collection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(DB_PATH))
    dim = int(os.getenv("RAG_DIM", "0")) or None
    return client, client.get_or_create_collection(
        name=os.getenv("RAG_COLLECTION", "ai_lab"),
        metadata={"hnsw:space": "cosine"},
    )


def collect_files(targets: list[str], recursive: bool) -> list[Path]:
    files: list[Path] = []
    for t in targets:
        p = Path(t).expanduser()
        if p.is_file():
            files.append(p)
        elif p.is_dir():
            pat = "**/*" if recursive else "*"
            files.extend(f for f in sorted(p.glob(pat))
                         if f.is_file() and f.suffix.lower() in SUPPORTED
                         and not f.name.startswith("."))
        else:
            console.print(f"[yellow]找不到: {t}[/yellow]")

    seen, uniq = set(), []
    for f in files:
        rp = f.resolve()
        if rp not in seen:
            seen.add(rp)
            uniq.append(f)
    return uniq


def cmd_add(args) -> None:
    files = collect_files(args.paths, args.recursive)
    if not files:
        console.print("[red]没有匹配到可导入的文件[/red]")
        console.print(f"[dim]支持: {', '.join(sorted(SUPPORTED))}[/dim]")
        return

    console.print(f"[cyan]发现 {len(files)} 个文件，开始处理...[/cyan]\n")
    emb = Embedder()
    client, col = get_collection()

    existing = set()
    try:
        for meta in col.get(include=["metadatas"]).get("metadatas", []):
            fp = (meta or {}).get("file_hash")
            if fp:
                existing.add(fp)
    except Exception:
        pass

    total_chunks = skipped = failed = 0

    with Progress(SpinnerColumn(), TextColumn("[bold blue]{task.description}"),
                  BarColumn(), TextColumn("{task.completed}/{task.total}"),
                  console=console) as prog:
        task = prog.add_task("导入中", total=len(files))
        for f in files:
            prog.update(task, description=f.name[:38], advance=1)
            fh = file_hash(f)
            if fh and fh in existing:
                skipped += 1
                continue
            text = extract_text(f)
            if not text.strip():
                failed += 1
                continue
            chunks = chunk_text(text)
            if not chunks:
                failed += 1
                continue
            try:
                vectors = emb.embed(chunks)
                ids = [f"{fh or f.name}-{i}" for i in range(len(chunks))]
                col.upsert(
                    ids=ids,
                    embeddings=vectors,
                    documents=chunks,
                    metadatas=[{
                        "source": str(f.resolve()),
                        "name": f.name,
                        "file_hash": fh,
                        "chunk_index": i,
                        "total_chunks": len(chunks),
                        "chars": len(c),
                    } for i, c in enumerate(chunks)],
                )
                total_chunks += len(chunks)
            except Exception as e:
                console.print(f"  [red]向量化失败 {f.name}: {e}[/red]")
                failed += 1

    console.print()
    console.print(Panel(
        f"[green]新增分块[/green] {total_chunks}   "
        f"[dim]跳过(已入库)[/dim] {skipped}   "
        f"[yellow]失败/空文件[/yellow] {failed}\n"
        f"[dim]向量库: {DB_PATH}  |  总条目: {col.count()}[/dim]",
        title="导入完成", border_style="green"))


def cmd_ask(args) -> None:
    client, col = get_collection()
    if col.count() == 0:
        console.print("[yellow]知识库是空的。先导入文档:[/yellow]")
        console.print("  [cyan]python rag.py add ~/Documents/xxx.pdf[/cyan]")
        return

    question = args.question
    if not question and not sys.stdin.isatty():
        question = sys.stdin.read().strip()
    if not question:
        console.print("[red]请提供问题[/red]")
        return

    k = args.top_k
    console.print(f"[dim]检索中（top {k}）...[/dim]")

    try:
        qv = Embedder().embed([question])[0]
    except SystemExit:
        return

    res = col.query(query_embeddings=[qv], n_results=min(k, col.count()),
                    include=["documents", "metadatas", "distances"])

    docs = res.get("documents", [[]])[0]
    metas = res.get("metadatas", [[]])[0]
    dists = res.get("distances", [[]])[0]

    if not docs:
        console.print("[yellow]没有检索到相关内容[/yellow]")
        return

    context_parts, sources = [], {}
    for i, (d, m, dist) in enumerate(zip(docs, metas, dists), 1):
        m = m or {}
        name = m.get("name", "未知来源")
        score = max(0.0, 1 - (dist or 0))
        sources.setdefault(name, m.get("source", ""))
        page = ""
        pg = re.search(r"\[\[第 (\d+) 页\]\]", d or "")
        if pg:
            page = f" (第 {pg.group(1)} 页)"
        context_parts.append(
            f"[资料 {i}] 来源: {name}{page}  相关度: {score:.2f}\n{d}")

    context = "\n\n---\n\n".join(context_parts)
    system = (
        "你是严谨的知识库助手。规则：\n"
        "1. 只依据提供的【资料】回答，不要用你自己的先验知识补充。\n"
        "2. 每个结论后用 [资料 N] 标注出处，N 是资料编号。\n"
        "3. 资料不足以回答时，明确说明「知识库中没有相关信息」，并指出缺什么，"
        "绝不编造、绝不猜测。\n"
        "4. 引用原文时保持原样，不要改写数字、日期、金额、条款编号。\n"
        "5. 用中文回答，结构清晰，重点结论放在开头。"
    )
    prompt = (
        f"【资料】\n{context}\n\n"
        f"【问题】\n{question}\n\n"
        f"请依据上述资料回答，并标注 [资料 N] 出处。"
    )

    src_table = Table(title="命中的资料", show_lines=False, expand=False)
    src_table.add_column("编号", style="cyan", width=4)
    src_table.add_column("文件", style="green")
    src_table.add_column("相关度", justify="right")
    for i, (name, dist) in enumerate(zip([m.get("name", "?") for m in metas], dists), 1):
        src_table.add_row(str(i), name[:46], f"{max(0, 1 - (dist or 0)):.2f}")
    console.print(src_table)
    console.print()

    payload = {
        "model": ANSWER_MODEL, "stream": True,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": prompt}],
        "options": {"temperature": 0.2, "num_ctx": 16384},  # 低温度：RAG 要的是准确不是发散
    }

    console.print("[bold magenta]回答 ›[/bold magenta]\n")
    with httpx.stream("POST", f"{OLLAMA_HOST}/api/chat", json=payload, timeout=None) as r:
        if r.status_code != 200:
            console.print(f"[red]请求失败 ({r.status_code}): {r.read().decode(errors='replace')}[/red]")
            return
        for line in r.iter_lines():
            if not line:
                continue
            try:
                chunk = json.loads(line)
            except json.JSONDecodeError:
                continue
            if chunk.get("error"):
                console.print(f"[red]{chunk['error']}[/red]")
                return
            piece = chunk.get("message", {}).get("content", "")
            if piece:
                sys.stdout.write(piece)
                sys.stdout.flush()
            if chunk.get("done"):
                sys.stdout.write("\n")


def cmd_list(_args) -> None:
    client, col = get_collection()
    data = col.get(include=["metadatas"])
    metas = data.get("metadatas", []) or []
    if not metas:
        console.print("[yellow]知识库为空[/yellow]")
        return

    by_file: dict[str, dict] = {}
    for m in metas:
        m = m or {}
        key = m.get("name", "未知")
        e = by_file.setdefault(key, {"chunks": 0, "chars": 0, "source": m.get("source", "")})
        e["chunks"] += 1
        e["chars"] += m.get("chars", 0)

    t = Table(title=f"已入库文档（{len(by_file)} 个文件 / {col.count()} 个分块）")
    t.add_column("文件", style="green")
    t.add_column("分块", justify="right", style="cyan")
    t.add_column("字符数", justify="right", style="dim")
    t.add_column("路径", style="dim", overflow="fold")
    for name, e in sorted(by_file.items(), key=lambda x: -x[1]["chunks"]):
        t.add_row(name, str(e["chunks"]), f"{e['chars']:,}", str(e["source"]))
    console.print(t)


def cmd_stats(_args) -> None:
    client, col = get_collection()
    size_mb = sum(f.stat().st_size for f in DB_PATH.rglob("*") if f.is_file()) / 1024**2 if DB_PATH.exists() else 0
    metas = col.get(include=["metadatas"]).get("metadatas", []) or []
    files = len({(m or {}).get("name") for m in metas if m})
    console.print(Panel(
        f"文档数    [green]{files}[/green]\n"
        f"分块数    [green]{col.count()}[/green]\n"
        f"向量库    {DB_PATH}\n"
        f"占用      [cyan]{size_mb:.1f} MB[/cyan]\n"
        f"嵌入模型  {EMBED_MODEL}\n"
        f"回答模型  {ANSWER_MODEL}",
        title="知识库统计", border_style="cyan"))


def cmd_clear(args) -> None:
    client, col = get_collection()
    n = col.count()
    if n == 0:
        console.print("[dim]知识库本来就是空的[/dim]")
        return
    if not args.yes:
        if not console.input(f"[red]将删除 {n} 个分块，确认？(yes/no) [/red]").strip().lower() == "yes":
            console.print("[dim]已取消[/dim]")
            return
    client.delete_collection(col.name)
    console.print(f"[green]已清空 {n} 个分块[/green]")


def main() -> None:
    p = argparse.ArgumentParser(
        description="本地私有知识库（RAG），数据不出本机",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例:\n"
               "  python rag.py add ~/Documents/*.pdf\n"
               "  python rag.py add ~/notes --recursive\n"
               "  python rag.py ask \"第三份合同的付款条件\"\n")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add", help="导入文档")
    a.add_argument("paths", nargs="+", help="文件或目录")
    a.add_argument("-r", "--recursive", action="store_true", help="递归处理子目录")
    a.set_defaults(func=cmd_add)

    q = sub.add_parser("ask", help="提问")
    q.add_argument("question", nargs="?", help="问题内容")
    q.add_argument("-k", "--top-k", type=int, default=6, help="召回资料数（默认 6）")
    q.set_defaults(func=cmd_ask)

    sub.add_parser("list", help="列出已入库文档").set_defaults(func=cmd_list)
    sub.add_parser("stats", help="知识库统计").set_defaults(func=cmd_stats)

    c = sub.add_parser("clear", help="清空知识库")
    c.add_argument("-y", "--yes", action="store_true", help="跳过确认")
    c.set_defaults(func=cmd_clear)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
