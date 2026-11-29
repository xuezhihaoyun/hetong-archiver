# 给 AI 的部署说明（直接把整包丢给它，让它照做）

你手上是一个合同归档与统一命名 Skill：`hetong-archiver`。
目标：把它装到用户当前电脑上，让 Claude Code / Codex / pi / Agents 都能调用，并把用户指定的合同根目录中 `中转/` 里的合同按客户自动归档、按统一规则改名。

> **重要**：本 Skill **不强制依赖 iCloud**，支持任意本地文件夹、iCloud Drive、坚果云、OneDrive 或 Dropbox。部署前先向用户确认他的合同存放目录路径（例如 `~/Documents/合同管理`）。

## 第一步：获取代码并部署

```bash
git clone https://github.com/xuezhihaoyun/hetong-archiver.git ~/skills/hetong-archiver
cd ~/skills/hetong-archiver
bash install.sh --root "<用户的合同根目录>"
```

若用户已下载压缩包离线部署，进入解压目录后执行 `bash install.sh --root "<用户的合同根目录>"` 即可。

脚本会依次完成四件事，任何一步失败都会打印原因并退出：

1. 检查 `python3`（Python 3.9+ 标准库即可，**零 pip 依赖**）
2. 把本体软链到 `~/.claude/skills`、`~/.agents/skills`、`~/.codex/skills`、`~/.pi/agent/skills`（加 `--no-link` 可跳过）
3. 生成两份配置（若目录下尚无 `中转/` 和 `00.已经处理/` 会自动创建）：
   - `local.json`（本机，只记合同根目录在哪）
   - `<合同根目录>/.合同归档/config.json`（客户别名与固定规则表）
4. 跑一遍演练模式冒烟测试（绝不动任何文件）

## 第二步（可选，仅 macOS）：安装全自动监听

如果用户希望「往 `中转/` 一丢文件就自动改名归档并弹通知」，运行：

```bash
bash install_watcher.sh
```

随后检查是否需要给真实 Python 解释器授「完全磁盘访问权限（FDA）」（当合同目录在 iCloud Drive / 桌面 / 文稿时必须授权，步骤见 `自动归档.md`）。

## 校验标准

部署成功后，对 AI 说「归档合同」或运行 `python3 scripts/dispatch.py`，能正常输出演练结果即告完成。之后按用户实际业务，在 `<合同根目录>/.合同归档/config.json` 中补充客户别名和 `file_rules` 即可。
