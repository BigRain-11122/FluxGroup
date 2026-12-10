#!/bin/sh
# git-setup.sh - 新机 / 新克隆必须跑一次（幂等，POSIX：macOS / Linux）
# 背景：core.hooksPath 是每个克隆的本地配置，git 不会随仓库分发；
#       不装 = 体积门禁/路径门禁/本地目录门禁全部失效（2026-12-02 立）。
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT" || exit 2
FAIL=0

echo "== 1. 装钩子路径"
git config --local core.hooksPath subsidiaries/cph4/tools/hooks
HP=$(git config --local --get core.hooksPath)
if [ "$HP" = "subsidiaries/cph4/tools/hooks" ]; then echo "   OK core.hooksPath=subsidiaries/cph4/tools/hooks"
else echo "   FAIL 设置失败"; FAIL=$((FAIL+1)); fi

echo "== 2. 钩子文件存在、可执行、LF"
for h in subsidiaries/cph4/tools/hooks/pre-commit subsidiaries/cph4/tools/hooks/pre-push; do
  if [ ! -f "$h" ]; then echo "   FAIL 缺 $h"; FAIL=$((FAIL+1)); continue; fi
  chmod +x "$h" 2>/dev/null
  git update-index --chmod=+x "$h" 2>/dev/null
  if grep -q "$(printf '\r')" "$h" 2>/dev/null; then
    echo "   FAIL $h 含 CR（sh 会失效）"; FAIL=$((FAIL+1))
  else
    echo "   OK $h (LF, 已设可执行)"
  fi
done

echo "== 3. 行尾口径（只报不改）"
echo "   core.autocrlf=$(git config --get core.autocrlf || echo unset)"

echo "== 4. 新规则文件是否在本克隆里"
for f in subsidiaries/cph4/fleet/LINES-v1.json subsidiaries/cph4/fleet/FILE-MANAGEMENT-v1.md subsidiaries/cph4/fleet/FLEET-GIT-RULES-v1.md subsidiaries/cph4/fleet/NESTED-REPOS-v1.md; do
  if [ -f "$f" ]; then echo "   OK $f"; else echo "   FAIL 缺 $f（先 git pull）"; FAIL=$((FAIL+1)); fi
done

echo "== 5. 条线自洽 + 顶层归属"
if command -v python3 >/dev/null 2>&1; then
  python3 subsidiaries/cph4/tools/fleet/lines_check.py 2>&1 | tail -4 | sed 's/^/   /'
elif command -v python >/dev/null 2>&1; then
  python subsidiaries/cph4/tools/fleet/lines_check.py 2>&1 | tail -4 | sed 's/^/   /'
else
  echo "   SKIP 没有 python，跳过 lines_check"
fi

echo ""
if [ "$FAIL" -eq 0 ]; then echo "结论：本克隆已按集团规则配好"; exit 0; fi
echo "结论：有 $FAIL 项没通过，先修再干活"
exit 1
