#!/bin/bash
# hetong-archiver 一键部署
# 用法：
#   bash install.sh --root "<你的合同目录>"          指定任意本地或同步盘目录（推荐）
#   bash install.sh                                  自动探测已配置或常见合同目录
#   bash install.sh --root "<路径>" --no-link        只建配置，不装四端软链
set -uo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ok()   { printf "  \033[32m✓\033[0m %s\n" "$1"; }
warn() { printf "  \033[33m!\033[0m %s\n" "$1"; }
die()  { printf "  \033[31m✗\033[0m %s\n" "$1"; exit 1; }

NO_LINK=0
ROOT_ARG=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --no-link)
      NO_LINK=1
      shift
      ;;
    --root)
      [[ $# -ge 2 ]] || die "--root 后面需要跟合同目录路径"
      ROOT_ARG="$2"
      shift 2
      ;;
    -h|--help)
      echo "用法：bash install.sh [--root \"<你的合同目录>\"] [--no-link]"
      echo "示例：bash install.sh --root \"\$HOME/Documents/合同管理\""
      exit 0
      ;;
    *)
      die "未知参数：$1（用 --help 查看用法）"
      ;;
  esac
done

echo "== hetong-archiver 部署 =="
echo "本体目录：$DIR"

# 1. python3
command -v python3 >/dev/null 2>&1 || die "找不到 python3（macOS 可装 Xcode 命令行工具：xcode-select --install）"
PYV=$(python3 -c 'import sys;print("%d.%d"%sys.version_info[:2])')
ok "python3 $PYV"

# 2. 软链到各 harness 的 skills 目录
if [[ "$NO_LINK" -eq 0 ]]; then
  for d in "$HOME/.claude/skills" "$HOME/.agents/skills" "$HOME/.codex/skills" "$HOME/.pi/agent/skills"; do
    mkdir -p "$d"
    ln -sfn "$DIR" "$d/hetong-archiver"
  done
  ok "已软链到 claude / agents / codex / pi 四个 skills 目录"
fi

# 3. 生成配置
cd "$DIR/scripts" || die "进不去 $DIR/scripts"
if [[ -n "$ROOT_ARG" ]]; then
  OUT=$(python3 init_config.py --root "$ROOT_ARG" 2>&1) || { echo "$OUT"; die "init_config 失败"; }
else
  OUT=$(python3 init_config.py 2>&1) || {
    echo "$OUT"
    echo
    echo "  提示：支持任意本地文件夹、iCloud、坚果云、OneDrive 或 Dropbox，显式传入路径即可："
    echo "    bash install.sh --root \"\$HOME/Documents/合同管理\""
    die "未自动探测到合同目录，请使用 --root 指定路径重试"
  }
fi
echo "$OUT" | sed 's/^/    /'
ok "配置已生成"

# 4. 冒烟测试（只演练，绝不动文件）
echo
echo "== 冒烟测试（演练模式，不改任何文件）=="
python3 dispatch.py 2>&1 | head -8 | sed 's/^/    /'
echo
INBOX_ABS=$(python3 -c "import os, cfg; c = cfg.load(require_root=True); print(os.path.join(c['root'], c['inbox']))")
python3 rename.py "$INBOX_ABS" 2>&1 | head -4 | sed 's/^/    /'

echo
echo "== 完成 =="
echo "  以后把合同丢进「中转」，对 AI 说「归档」，它会先出演练表，你点头再执行。"
echo "  规则表（客户别名/固定规则）：$(python3 -c "import cfg;print(cfg.load(require_root=True)['_shared'])")"
