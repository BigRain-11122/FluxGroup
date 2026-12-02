#!/bin/bash
# image-env-setup.sh — 安装图像生成环境（MLX 原生 Flux）
# 用法: bash ~/ai-lab/scripts/image-env-setup.sh
#
# 说明：
#   1. 创建独立的 image 虚拟环境，与 dev 环境隔离
#   2. 安装 mflux（MLX 原生 Flux 实现，Apple Silicon 上最快）
#   3. 首次生成时会自动下载模型权重（约 6-12GB，取决于量化级别）

set -e

G='\033[0;32m'; R='\033[0;31m'; Y='\033[1;33m'; B='\033[1;34m'; N='\033[0m'
say()  { echo -e "${B}▸${N} $1"; }
ok()   { echo -e "${G}✓${N} $1"; }
err()  { echo -e "${R}✗${N} $1"; }
warn() { echo -e "${Y}!${N} $1"; }

IMAGE_DIR="$HOME/ai-lab/image"

say "检查 uv"
if command -v uv >/dev/null 2>&1; then
  UV="uv"
elif [ -x "$HOME/.local/bin/uv" ]; then
  UV="$HOME/.local/bin/uv"
  warn "uv 不在 PATH 中，本次使用完整路径"
else
  err "未找到 uv，请先安装：curl -LsSf https://astral.sh/uv/install.sh | sh"
  exit 1
fi
ok "uv $($UV --version | awk '{print $2}')"

say "检查磁盘空间（模型权重需要 10GB 以上）"
AVAIL_KB=$(df -k "$HOME" | tail -1 | awk '{print $4}')
AVAIL_GB=$((AVAIL_KB / 1024 / 1024))
if [ "$AVAIL_GB" -lt 10 ]; then
  warn "可用空间仅 ${AVAIL_GB}GB，可能不足以下载模型权重"
else
  ok "可用空间 ${AVAIL_GB}GB"
fi

say "创建图像环境目录"
mkdir -p "$IMAGE_DIR"
cd "$IMAGE_DIR"

if [ ! -f pyproject.toml ]; then
  cat > pyproject.toml <<'TOML'
[project]
name = "ai-image"
version = "0.1.0"
description = "图像生成环境：MLX 原生 Flux，专为 Apple Silicon GPU 优化"
requires-python = ">=3.11,<3.13"
dependencies = [
    "mflux>=0.6.0",
    "mlx>=0.24.0",
    "pillow>=11.0.0",
    "numpy>=1.26.0",
    "rich>=13.9.0",
    "typer>=0.13.0",
]

[dependency-groups]
dev = ["ipython>=8.0.0"]

[tool.uv]
package = false
TOML
  ok "已写入 pyproject.toml"
else
  ok "pyproject.toml 已存在，复用"
fi

say "安装依赖（首次较慢，需要下载并编译）"
$UV sync --group dev 2>&1 | tail -20

say "验证安装"
PY="$IMAGE_DIR/.venv/bin/python"
if [ ! -x "$PY" ]; then
  err "虚拟环境创建失败"
  exit 1
fi

$PY - <<'EOF' 2>&1
import sys
print(f"  Python {sys.version.split()[0]}")
import mlx.core as mx
a = mx.random.uniform(shape=(1024, 1024))
b = mx.random.uniform(shape=(1024, 1024))
mx.eval(a @ b)
print(f"  MLX 计算设备: {mx.default_device()}")
try:
    import mflux
    print(f"  mflux 已就绪")
except ImportError as e:
    print(f"  mflux 导入失败: {e}")
EOF

echo
ok "图像环境安装完成"
echo
echo -e "${B}使用方法：${N}"
echo "  cd ~/ai-lab/image"
echo
echo "  # 生成一张图（首次运行会自动下载模型权重，请耐心等待）"
echo "  uv run mflux-generate \"一只戴着宇航头盔的柴犬，赛博朋克风格\" \\"
echo "      --model schnell --quantize 4 --width 768 --height 768"
echo
echo "  # 更快但质量略低（适合试prompt）"
echo "  uv run mflux-generate \"极简风格的山景\" --model schnell --quantize 4 \\"
echo "      --width 512 --height 512 --steps 4"
echo
echo -e "${B}M1 Pro 实际预期：${N}"
echo "  schnell + 4bit + 768²  ≈ 40-90 秒/张"
echo "  dev 模型质量更高，但约需 3-8 分钟/张"
echo
echo -e "${B}提示：${N}"
echo "  · 首次下载权重后缓存在 ~/.cache/huggingface，之后不重复下载"
echo "  · 生成大尺寸图时请关闭浏览器等大内存应用"
echo "  · 显存不足报错时，降低 --width/--height 或提高 --quantize 到 8"
echo
