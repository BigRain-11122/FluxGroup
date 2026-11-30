#!/bin/bash
# ai-check.sh — AI 环境体检
# 用法: bash ~/ai-lab/scripts/ai-check.sh

set -u

G='\033[0;32m'; R='\033[0;31m'; Y='\033[1;33m'; B='\033[1;34m'; N='\033[0m'
ok()   { echo -e "  ${G}✓${N} $1"; }
fail() { echo -e "  ${R}✗${N} $1"; }
warn() { echo -e "  ${Y}!${N} $1"; }
head_(){ echo -e "\n${B}── $1 ──${N}"; }

echo -e "${B}╔══════════════════════════════════════════╗${N}"
echo -e "${B}║      AI 环境体检 · MacBook Pro M1 Pro    ║${N}"
echo -e "${B}╚══════════════════════════════════════════╝${N}"

# ---------- 1. 硬件 ----------
head_ "硬件"
CHIP=$(sysctl -n machdep.cpu.brand_string 2>/dev/null || echo "未知")
CORES=$(sysctl -n hw.ncpu 2>/dev/null)
MEM_GB=$(($(sysctl -n hw.memsize 2>/dev/null) / 1024 / 1024 / 1024))
DISK_AVAIL=$(df -h / 2>/dev/null | tail -1 | awk '{print $4}')
ok "芯片: ${CHIP}"
ok "CPU 核心: ${CORES}  |  内存: ${MEM_GB} GB"
if [ -n "$DISK_AVAIL" ]; then
  ok "磁盘可用: ${DISK_AVAIL}"
else
  warn "无法读取磁盘容量"
fi

MEM_PCT=$(memory_pressure 2>/dev/null | awk '/free percentage/{gsub(/%/,"",$NF); print $NF}')
if [ -n "$MEM_PCT" ]; then
  if [ "$MEM_PCT" -lt 20 ]; then
    warn "内存吃紧（剩余 ${MEM_PCT}%），大模型可能变慢或换页"
  else
    ok "内存充裕（剩余 ${MEM_PCT}%）"
  fi
fi

# ---------- 2. GPU 加速 ----------
head_ "GPU 加速（Metal）"
DEV_PY="$HOME/ai-lab/dev/.venv/bin/python"
if [ -x "$DEV_PY" ]; then
  MLX_OK=$("$DEV_PY" -c "
import mlx.core as mx
a=mx.random.uniform(shape=(1024,1024)); b=mx.random.uniform(shape=(1024,1024))
mx.eval(a@b); print(str(mx.default_device()))
" 2>/dev/null)
  if echo "$MLX_OK" | grep -q gpu; then
    ok "MLX 已启用 GPU 加速（Metal 后端正常）"
  else
    fail "MLX GPU 不可用，会退回 CPU，速度大幅下降"
  fi
else
  warn "开发环境尚未创建: $HOME/ai-lab/dev"
fi

# ---------- 3. Ollama 服务 ----------
head_ "本地模型服务"
HOST="${OLLAMA_HOST:-127.0.0.1:11434}"
URL="http://${HOST}/api"
VER=$(curl -s --max-time 5 "${URL}/version" 2>/dev/null)
if [ -n "$VER" ]; then
  ok "Ollama 运行中 (${HOST}) — ${VER}"
  MODEL_COUNT=$(curl -s --max-time 10 "${URL}/tags" 2>/dev/null \
    | python3 -c "import sys,json; print(len(json.load(sys.stdin).get('models',[])))" 2>/dev/null)
  if [ "${MODEL_COUNT:-0}" -gt 0 ]; then
    ok "已下载模型 ${MODEL_COUNT} 个:"
    curl -s --max-time 10 "${URL}/tags" 2>/dev/null | python3 -c "
import sys, json
for m in json.load(sys.stdin).get('models', []):
    gb = m.get('size',0)/1024**3
    caps = ','.join(m.get('capabilities',[]))
    print(f\"      · {m['name']:<24} {gb:>6.1f} GB  [{caps}]\")
" 2>/dev/null
  else
    warn "还没有本地模型。建议: ollama pull qwen3:30b-a3b"
  fi
else
  fail "Ollama 未运行。打开 Ollama 应用，或执行: ollama serve"
fi

# ---------- 4. Python 环境 ----------
head_ "Python 环境"
if command -v uv >/dev/null 2>&1; then
  ok "uv $(uv --version 2>/dev/null | awk '{print $2}')"
elif [ -x "$HOME/.local/bin/uv" ]; then
  ok "uv $($HOME/.local/bin/uv --version 2>/dev/null | awk '{print $2}')"
  warn "uv 不在 PATH 中，请在 ~/.zshrc 加入: export PATH=\"\$HOME/.local/bin:\$PATH\""
else
  fail "uv 未安装"
fi

if [ -x "$DEV_PY" ]; then
  ok "开发环境 ai-lab/dev （Python $("$DEV_PY" -c 'import sys;print(".".join(map(str,sys.version_info[:3])))' 2>/dev/null)）"
  MISSING=""
  for pkg in langchain chromadb openai fastapi mlx mlx_lm pandas; do
    "$DEV_PY" -c "import ${pkg}" 2>/dev/null || MISSING="$MISSING $pkg"
  done
  if [ -z "$MISSING" ]; then
    ok "RAG / Agent / 向量库 / Web 服务 依赖齐全"
  else
    fail "缺少依赖:${MISSING}"
  fi
else
  warn "开发环境未创建（若正在安装请忽略）"
fi

IMG_PY="$HOME/ai-lab/image/.venv/bin/python"
if [ -x "$IMG_PY" ]; then
  if "$IMG_PY" -c "import mflux" 2>/dev/null; then
    ok "图像环境 ai-lab/image （mflux 已就绪）"
  else
    warn "图像环境存在但 mflux 未装好"
  fi
else
  warn "图像生成环境未创建（运行 image-env-setup.sh 安装）"
fi

# ---------- 5. 磁盘占用 ----------
head_ "占用"
for d in "$HOME/.ollama/models" "$HOME/.cache/uv" "$HOME/.cache/huggingface" "$HOME/ai-lab"; do
  if [ -d "$d" ]; then
    printf "  %-42s %s\n" "$(echo "$d" | sed "s|$HOME|~|")" "$(du -sh "$d" 2>/dev/null | awk '{print $1}')"
  fi
done

echo -e "\n${B}体检完成${N}\n"
