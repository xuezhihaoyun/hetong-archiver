# hetong-archiver

![version](https://img.shields.io/badge/version-v1.1.1-1E3A5F?style=flat-square) ![python](https://img.shields.io/badge/python-3.9%2B%20零%20pip%20依赖-2F855A?style=flat-square) ![storage](https://img.shields.io/badge/storage-本地目录%20%7C%20iCloud%20%7C%20坚果云%20%7C%20OneDrive-2B6CB0?style=flat-square) ![mode](https://img.shields.io/badge/mode-演练优先%20·%20不删不覆盖-B7791F?style=flat-square) ![license](https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0-4A5568?style=flat-square)

合同归档与统一命名工具。把 `中转/` 里审完的合同按当事人主体识别客户，归入 `00.已经处理/<客户>/`，按固定格式改名。判不出客户的件留在原处出清单，从不删除文件，从不覆盖已有文件。

底层是一组零外部依赖的 Python 3 脚本，既可以挂给 Claude Code / Codex / pi 当 Skill 用，也可以脱离 AI 直接在终端跑命令行。

## 工作流程

```mermaid
flowchart LR
    A["合同放入 中转/"] --> B["rename.py<br/>统一改名并记台账"]
    B --> C["dispatch.py<br/>当事人优先六级判定"]
    C --> D{"高置信度命中客户？"}
    D -- "是" --> E["移入 00.已经处理/客户/"]
    D -- "空白模板" --> F["移入 其他/模板库/"]
    D -- "否或冲突" --> G["留在 中转/ 原地<br/>输出待人工确认清单"]
    E --> H["写入归档日志"]
    F --> H
    G --> H
```

## 内置 Python 脚本（核心能力，不依赖 AI 也能单独跑）

全部脚本只用 Python 3.9+ 标准库，不需要 `pip install`，也不联网上传合同。每个脚本都可以独立运行，默认演练、加 `--apply` 才改文件：

| 脚本 | 作用 | 常用命令 |
| :--- | :--- | :--- |
| `scripts/init_config.py` | 扫描 `00.已经处理/` 反推客户目录，生成或更新本机 `local.json` 与规则表 `<根目录>/.合同归档/config.json`（保留已有别名与规则，缺少 `中转/` 和 `00.已经处理/` 时自动建夹） | `python3 scripts/init_config.py --root "$HOME/Documents/合同管理"` |
| `scripts/parties.py` | 从合同正文中抽取甲方、乙方、委托方、发包方等主体名称，处理英文名括号内逗号截断，过滤空白占位符 | 由 `dispatch.py` / `rename.py` 调用 |
| `scripts/rename.py` | 按 `客户-合同名（标的/对方）（标记）-状态-版本-YYYYMMDD` 统一改名，状态词自动归一化（如 `修改稿 → 修订版`），每次输出可反查回退的 CSV 改名台账 | `python3 scripts/rename.py "<中转路径>"`（加 `--apply` 执行） |
| `scripts/dispatch.py` | 读取 `.docx`（自动剔除 Word `<w:del>` 修订删除块并保留换行）、`.doc`（macOS `textutil`）、`.pdf`（优先 `pdftotext`，回退 macOS Spotlight），按六级规则分派，文件名与主体矛盾时直接拦进待定 | `python3 scripts/dispatch.py`（加 `--apply` 执行，`--fallback` 把待定件收进 `其他/`） |
| `scripts/auto_archive.py` | 后台自动归档入口（供 macOS `launchd` 调用）：等文件大小稳定 4 秒 → 若在 iCloud 目录则调 `brctl download` → 依次跑 `rename.py --apply` 和 `dispatch.py --apply` → 弹系统通知并记日志 | `python3 scripts/auto_archive.py` |
| `scripts/cfg.py` | 两层配置加载与 `is_icloud_path()` 路径判定，让非 iCloud 目录静默跳过 iCloud 专属检查 | 公共配置模块 |
| `scripts/test_archiver.py` | 标准库 `unittest` 回归测试，覆盖修订删除剔除、英文括注截断、特殊规则前缀过滤与状态归一化 | `python3 scripts/test_archiver.py` |

## 通用目录与存储方式差异

工具不绑死 iCloud，也不绑死文件夹名。你可以指向任意本地普通文件夹，也可以放在同步盘里让多台电脑共用同一份规则表：

```text
<你的合同根目录>/                  # 通过 --root 指定任意路径
├── 中转/                          # 审完待归档的合同放这里
├── 00.已经处理/                   # 按客户分夹归档
│   ├── 2026年星海科技/
│   ├── 2026年明德中学/
│   └── 其他/模板库/               # 自动归入的空白模板
└── .合同归档/
    └── config.json                # 客户别名与固定规则表（不进 git）
```

不同存储方式的实际区别如下：

| 存储方式 | 多机共用规则 | 使用上的区别与注意点 |
| :--- | :---: | :--- |
| **纯本地目录**（如 `~/Documents/合同管理`） | 否（单机） | 无占位符、无同步冲突、速度最快；换电脑时手动拷贝 `.合同归档/config.json` 即可 |
| **iCloud Drive**（macOS） | 是 | 可能生成未下载占位符；脚本会自动检测并在监听模式调 `brctl download`。开启后台自动监听时，须给真实 Python 二进制授一次「完全磁盘访问权限」 |
| **坚果云（Nutstore）** | 是 | 设为**普通完整本地同步**即可，和本地文件夹体验接近；不要用纯云桥/按需模式，否则脚本读不到未落盘的正文 |
| **OneDrive / Dropbox / Google Drive** | 是 | 默认常开启“仅在线 / 按需下载”。请右键将合同根目录（至少 `中转/` 和 `.合同归档/`）设为 **“始终保留在此设备上”**，避免正文提取失效 |

> [!WARNING]
> **多台电脑共用同一个同步盘时，只在一台主力机上安装 `install_watcher.sh` 自动监听**，其余电脑保持手工模式。两台电脑同时开监听，同步刚落盘时容易抢着改名或移动同一份合同，产生冲突副本。两台电脑路径不同没关系，各自跑一次 `bash install.sh --root "<本机路径>"` 即可。

## 快速开始

### 1. 下载并初始化

```bash
git clone https://github.com/xuezhihaoyun/hetong-archiver.git ~/skills/hetong-archiver
cd ~/skills/hetong-archiver

# 指向你自己的合同目录（缺少 中转/ 和 00.已经处理/ 会自动创建）
bash install.sh --root "$HOME/Documents/合同管理"
```

- 只想在终端用 Python 脚本、不建 Agent 软链，加 `--no-link`：`bash install.sh --root "$HOME/Documents/合同管理" --no-link`。
- 首次初始化只会扫描 `00.已经处理/` 里真实存在的客户目录，不会把 `config.example.json` 里的虚拟示例客户写进你的规则表。
- 也可以把整包交给 AI，按 [INSTALL-FOR-AI.md](./INSTALL-FOR-AI.md) 自动部署。

### 2. 手工模式（通用默认）

```bash
cd ~/skills/hetong-archiver/scripts

# 演练（不动任何文件）
python3 rename.py "<你的合同根目录>/中转"
python3 dispatch.py

# 核对无误后执行
python3 rename.py "<你的合同根目录>/中转" --apply
python3 dispatch.py --apply
```

在 Claude Code / Codex / pi 中直接说「归档合同」或「整理中转」，Agent 会按演练、确认、执行、沉淀新规则的顺序跑完。

### 3. 自动监听模式（仅 macOS，可选）

```bash
bash install_watcher.sh              # 安装 launchd 监听，丢进 中转/ 自动改名归档并弹通知
bash install_watcher.sh --uninstall  # 随时卸载，回到手工模式
```

若合同根目录位于 iCloud Drive、桌面或文稿等受 macOS 隐私保护的位置，后台任务需要为真实 Python 解释器授一次「完全磁盘访问权限」，详见 [自动归档.md](./自动归档.md)。

## 六级判定规则

客户指委托方，不等于合同里的甲方或乙方。代码按以下顺序判定：

| 顺序 | 判定依据 | 置信度 | 自动移动 |
| :---: | :--- | :---: | :---: |
| 1 | 合同当事人主体（抽取甲方/乙方/委托方/发包方等后比对客户别名；若与文件名指向不同客户，直接判冲突进待定） | 高 | 是 |
| 2 | 文件名或所在子文件夹名命中客户别名 | 高 | 是 |
| 3 | 正文关键词（仅别名 ≥ 3 字参与匹配，防短词子串误伤） | 中 | 是 |
| 4 | 固定规则 `file_rules`（人工确认后沉淀的关键词 → 客户 / `__TEMPLATE__` / `__OTHER__`） | 高 | 是 |
| 5 | 空白模板判定（抽不出主体，且文件名含模板字样或正文前 800 字含 ≥ 3 处 `____`） | 自动 | 是（进 `其他/模板库`） |
| 6 | 以上均未命中或存在冲突 → 留在 `中转/` 原地，输出待人工确认清单 | — | 否 |

`weak: true` 的弱别名（例如常见相对方或供应商）只给提示，不触发自动移动。

## 统一命名格式

```text
客户-合同名（标的/对方）（客户标记）-状态-版本-YYYYMMDD.扩展名
```

示例：`星海科技-技术服务合同（华南机房项目）（双审）-审核回复-V2-20261128.docx`

- **客户**：与 `00.已经处理/` 下的客户文件夹同名，统一简体。
- **合同名**：照合同原文保留，不缩写、不漏字。
- **状态**：固定七个值——`拟定稿-P`、`草稿`、`修订版`、`审核回复`、`批注版`、`定稿`、`签署版`。
- **版本与日期**：同状态多稿才写 `V1`、`V2`；查不出日期就不写，不猜。

## 配置分层

| 层级 | 位置 | 说明 |
| :--- | :--- | :--- |
| 代码与通用文档 | 本仓库（Git） | Python 脚本、规则文档与脱敏示例 `config.example.json` |
| 本机目录指针 | `<skill目录>/local.json`（已忽略） | 每台电脑各自一份，只记录合同根目录路径 |
| 你的客户规则表 | `<你的合同根目录>/.合同归档/config.json` | 真实客户别名、固定规则与模板设置，绝不进 Git |

<details>
<summary>文档与脚本清单</summary>

| 文件 | 用途 |
| :--- | :--- |
| [SKILL.md](./SKILL.md) | Agent 入口与五步工作流红线 |
| [INSTALL-FOR-AI.md](./INSTALL-FOR-AI.md) | 交给 AI 自动部署的操作说明 |
| [config.example.json](./config.example.json) | 脱敏虚拟配置示例（字段对照参考） |
| [使用说明.md](./使用说明.md) | 日常用法、新增客户与沉淀规则 |
| [自动归档.md](./自动归档.md) | macOS launchd 监听安装、FDA 授权与排查 |
| [换机安装.md](./换机安装.md) | 多机同步与不同网盘注意事项 |
| [排错.md](./排错.md) | 常见异常、台账回退与同步盘排查 |
| [references/命名规则.md](./references/命名规则.md) | 文件名各段确切口径 |
| [references/归档规则.md](./references/归档规则.md) | 判定顺序、主体抽取与四个去向 |
| [变更记录.md](./变更记录.md) | 版本沿革与修复记录 |

</details>

## 红线

1. 从不删除文件；重名不覆盖，自动追加后缀。
2. 演练是默认模式，显式传 `--apply` 才移动或改名。
3. 判不出的件留在 `中转/`，不强塞进「其他」，不猜客户。
4. 真实合同、客户规则表、台账与运行日志均不进 Git。

一句话原则：**能判就归，判不出就问人，问不出就留原地。宁可多问一句，不可归错一处。**

## 作者与授权

**叶薛之律师**（广东淳锋律师事务所）

微信交流：扫码添加

<div align="center">
  <img src="assets/wechat-qrcode.png" alt="微信二维码" width="160">
</div>

本仓库采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh) 授权：他人可自由分享与改编，但须署名、不得用于商业目的、衍生作品须以相同协议共享。全文见 [LICENSE](./LICENSE)。
