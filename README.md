<div align="center">

<img src="assets/banner.svg" alt="hetong-archiver — 合同文件自动归档与统一命名流水线" width="100%">

<p>
  <a href="https://github.com/xuezhihaoyun/hetong-archiver/commits/main"><img src="https://img.shields.io/badge/version-v1.1.3-153152?style=flat-square" alt="version"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B%20Zero%20Deps-1E6F50?style=flat-square" alt="python">
  <img src="https://img.shields.io/badge/storage-Local%20%7C%20Cloud%20Drive-2B5B84?style=flat-square" alt="storage">
  <img src="https://img.shields.io/badge/mode-Dry--Run%20First-B7791F?style=flat-square" alt="mode">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0-4A5568?style=flat-square" alt="license"></a>
</p>

<p>
  <strong>简体中文</strong> &nbsp;·&nbsp; <a href="./README.en.md">English</a>
</p>

<p>
  <a href="#工作流程">工作流程</a> &nbsp;·&nbsp;
  <a href="#内置-python-脚本">Python 脚本</a> &nbsp;·&nbsp;
  <a href="#通用目录与存储方式差异">目录与网盘差异</a> &nbsp;·&nbsp;
  <a href="#快速开始">快速开始</a> &nbsp;·&nbsp;
  <a href="#判定顺位与统一命名">规则说明</a> &nbsp;·&nbsp;
  <a href="#作者与授权">作者与授权</a>
</p>

</div>

---

> **English Summary**: `hetong-archiver` is a zero-dependency Python 3 contract archiving and standardized naming pipeline for legal practice. It extracts contract parties (with Word `<w:del>` tracked-deletion stripping), matches clients via a six-tier confidence waterfall, renames files cleanly with CSV audit logs, and runs either standalone from the CLI or as a Skill for Claude Code / Codex / pi. Works with any local folder or cloud sync drive (iCloud, Nutstore, OneDrive, Dropbox). See the full [English README](./README.en.md).

---

## 简介

`hetong-archiver` 用于处理审完待归档的合同文件：把 `中转/` 里的合同按**当事人主体**识别归属客户，统一改名后移入 `00.已经处理/<客户>/`。判不出客户或存在冲突的件留在原处出清单，从不删除文件，从不覆盖已有文件。

底层是一组零第三方依赖的 Python 3 脚本，既可以挂给 Claude Code / Codex / pi 当 Agent Skill 使用，也可以脱离 AI 直接在终端运行。

## 工作流程

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'primaryColor': '#153152', 'primaryTextColor': '#FFFFFF', 'primaryBorderColor': '#1E436E', 'lineColor': '#64748B', 'secondaryColor': '#F1F5F9', 'tertiaryColor': '#FEF3C7', 'fontSize': '14px'}}}%%
flowchart LR
    A["中转/ 待归档合同"] --> B["rename.py<br/>统一改名 + CSV 台账"]
    B --> C["dispatch.py<br/>主体优先六级判定"]
    C --> D{"高置信度命中？"}
    D -- "命中客户" --> E["00.已经处理/客户/"]
    D -- "空白模板" --> F["其他/模板库/"]
    D -- "未识别 / 冲突" --> G["留在 中转/ 原地<br/>输出待确认清单"]
    E --> H["写入归档日志"]
    F --> H
    G --> H

    style A fill:#0F243D,stroke:#1E436E,color:#FFFFFF
    style E fill:#14532D,stroke:#166534,color:#FFFFFF
    style F fill:#1E3A5F,stroke:#2B6CB0,color:#FFFFFF
    style G fill:#78350F,stroke:#B45309,color:#FFFBEB
```

### 演练输出预览

默认永远先跑演练，不动任何文件，核对无误加 `--apply` 才真正改名和移动：

```text
待归档共 3 份：可自动分派 2 份，需人工确认 1 份

【自动分派】

  ▸ 2026年云帆科技/
      云帆科技-技术服务合同-审核回复-V2-20261129.docx   (当事人 甲方「云帆科技有限公司」)

  ▸ 模板库/
      保密协议标准版.docx                                (空白模板/标准版)

【需人工确认，暂不移动】
      场地服务合同-关于恒信商贸项目-20261129.docx       (当事人与文件名冲突：当事人 甲方「云帆科技」 vs 文件名含「恒信商贸」)

（演练模式，未移动任何文件。确认无误后加 --apply 执行）
```

## 内置 Python 脚本

全部脚本仅依赖 **Python 3.9+ 标准库**，无需 `pip install`，不联网上传合同：

| 脚本 | 核心职责 | 独立运行示例 |
| :--- | :--- | :--- |
| `scripts/init_config.py` | 扫描 `00.已经处理/` 生成本机 `local.json` 与共享 `config.json`（保留已有别名与规则，缺子夹自动建） | `python3 scripts/init_config.py --root "$HOME/Documents/合同管理"` |
| `scripts/parties.py` | 首尾双扫（前 6000 字＋尾 3000 字覆盖落款盖章区）抽取甲乙方等主体，兼容英文括注逗号与空白过滤 | 供 `dispatch.py`、`rename.py` 调用 |
| `scripts/rename.py` | 按固定规则统一改名、状态词归一化（如 `修改稿 → 修订版`），每次输出可回退的 CSV 台账 | `python3 scripts/rename.py "<中转路径>" [--apply]` |
| `scripts/dispatch.py` | 读 `.docx`（剥离 `<w:del>` 修订删除块＋读页眉＋保留换行）与 `.pdf`（优先 `pdftotext`），按顺位分派；有待定件时自动在中转生成 `_待定清单.md`，清零后自动消失 | `python3 scripts/dispatch.py [--apply] [--fallback]` |
| `scripts/auto_archive.py` | macOS 后台监听入口：等文件稳定 4 秒 → iCloud 按需 `brctl download` → 改名归档 → 弹通知 | `python3 scripts/auto_archive.py` |
| `scripts/cfg.py` | 两层配置加载与 `is_icloud_path()` 判定，非 iCloud 目录静默跳过 iCloud 检查 | 公共配置模块 |
| `scripts/test_archiver.py` | 标准库 `unittest` 回归测试（修订删除剔除、冲突拦截、特殊规则过滤、状态映射） | `python3 scripts/test_archiver.py` |

## 通用目录与存储方式差异

不绑定 iCloud，也不绑定固定文件夹名。指向任意普通本地目录即可单机使用，放在云同步盘内即可多机共用同一份规则表：

```text
<你的合同根目录>/                  # 通过 --root 指定任意路径
├── 中转/                          # 审完待归档的合同放这里
├── 00.已经处理/                   # 按客户分夹归档
│   ├── 2026年云帆科技/
│   ├── 2026年恒信商贸/
│   └── 其他/模板库/               # 自动归入的空白模板
└── .合同归档/
    └── config.json                # 客户别名与固定规则表（不进 git）
```

| 存储方式 | 多机共用规则 | 实际区别与避坑 |
| :--- | :---: | :--- |
| **纯本地目录**（如 `~/Documents/合同管理`） | 否（单机） | 无占位符、无冲突副本、速度最快；换机时手动拷贝 `.合同归档/config.json` 即可 |
| **iCloud Drive**（macOS） | 是 | 可能出现未下载占位符；脚本自动检测并在监听时调 `brctl download`。装后台监听须给真实 Python 授一次「完全磁盘访问权限」 |
| **坚果云（Nutstore）** | 是 | 用**普通完整同步文件夹**即可，体验同本地目录；不要用纯云桥/按需模式，否则读不到未落盘正文 |
| **OneDrive / Dropbox / Google Drive** | 是 | 默认常开启“仅在线 / 按需下载”，请右键把合同根目录（至少 `中转/` 与 `.合同归档/`）设为 **“始终保留在此设备上”** |

> [!WARNING]
> **多台电脑共用同一个同步盘时，只在一台主力机安装 `install_watcher.sh` 自动监听**，其余电脑保持手工模式，避免同步刚落盘时两台电脑抢着改名移动产生冲突副本。两台路径不同无妨，各自跑一次 `bash install.sh --root "<本机路径>"` 即可。

## 快速开始

### 1. 克隆并初始化

```bash
git clone https://github.com/xuezhihaoyun/hetong-archiver.git ~/skills/hetong-archiver
cd ~/skills/hetong-archiver

# 指定任意本地目录或同步盘目录（缺少 中转/ 与 00.已经处理/ 会自动创建）
bash install.sh --root "$HOME/Documents/合同管理"
```

- 只在终端跑 Python 脚本、不建 Agent 软链，加 `--no-link`。
- 初始化只扫描 `00.已经处理/` 下真实存在的客户目录，不会把 `config.example.json` 里的虚拟客户写入你的规则表。
- 也可以把整包发给 AI，让它按 [INSTALL-FOR-AI.md](./INSTALL-FOR-AI.md) 自动部署。

### 2. 手工模式（通用默认）

```bash
cd ~/skills/hetong-archiver/scripts

python3 rename.py "<你的合同根目录>/中转"           # 命名演练
python3 dispatch.py                                # 归档演练

python3 rename.py "<你的合同根目录>/中转" --apply   # 确认后改名
python3 dispatch.py --apply                        # 确认后归档
```

在 Claude Code / Codex / pi 中直接说「归档合同」或「整理中转」，Agent 会按演练、确认、执行、沉淀规则五步跑完。

### 3. 自动监听模式（仅 macOS，可选）

```bash
bash install_watcher.sh              # 安装 launchd 监听，丢进 中转/ 自动改名归档并弹通知
bash install_watcher.sh --uninstall  # 卸载，回到手工模式
```

目录位于 iCloud Drive、桌面或文稿时，需为真实 Python 二进制授一次「完全磁盘访问权限」，步骤见 [自动归档.md](./自动归档.md)。

## 判定顺位与统一命名

### 判定顺序（人工显式指定最高优先）

客户指委托方，不等于合同里的甲方或乙方；如果合同正文里根本没有客户名字（或正文写了另一家已知客户），直接在**文件名最开头加 `<客户名>-` / `【<客户名>】`**，或把文件放进 **`中转/<客户名>/` 子夹**，即可第 0 顺位直接归类：

| 顺序 | 判定依据 | 置信度 | 自动移动 |
| :---: | :--- | :---: | :---: |
| 0 | **人工显式指定**：放进 `中转/<客户名>/` 子夹，或文件名最开头写 `<客户名>-` / `【<客户名>】`（直接覆盖正文） | 最高 | 是 |
| 1 | **合同当事人主体**：抽甲方/乙方/委托方/发包方比对别名（若文件名中间偶然命中另一已知客户，仍判冲突进待定） | 高 | 是 |
| 2 | **文件名非开头命中**客户别名 | 高 | 是 |
| 3 | **正文关键词**（仅别名 ≥ 3 字参与匹配，防短词误伤） | 中 | 是 |
| 4 | **固定规则 `file_rules`**（人工确认沉淀的关键词 → 客户 / `__TEMPLATE__` / `__OTHER__`） | 高 | 是 |
| 5 | **空白模板**（无主体，且文件名含模板字样或正文前 800 字含 ≥ 3 处 `____`） | 自动 | 是（进 `其他/模板库`） |
| 6 | **未命中或冲突** → 留在 `中转/` 原地；实际执行时在中转自动生成 `_待定清单.md`（列出抽到的甲乙方与处理提示），待定清零后该清单自动消失 | — | 否 |

`weak: true` 的弱别名只作提示，不触发自动移动。

### 统一命名格式

```text
客户-合同名（标的/对方）（客户标记）-状态-版本-YYYYMMDD.扩展名
```

- 示例：`云帆科技-技术服务合同（华南机房项目）（双审）-审核回复-V2-20261128.docx`
- 状态词固定七个：`拟定稿-P`、`草稿`、`修订版`、`审核回复`、`批注版`、`定稿`、`签署版`（`修改稿 / 修订稿` 自动归一为 `修订版`）。
- 合同名照原文保留；查不出日期不写，不猜。

## 配置分层与安全红线

| 层级 | 位置 | 说明 |
| :--- | :--- | :--- |
| 代码与通用文档 | 本仓库（Git） | Python 脚本、规则说明与脱敏示例 `config.example.json` |
| 本机目录指针 | `<skill目录>/local.json`（已忽略） | 每台电脑独立一份，只存合同根目录路径 |
| 客户规则表 | `<你的合同根目录>/.合同归档/config.json` | 真实客户别名与固定规则，绝不进 Git |

四条红线：从不删除文件、重名自动加后缀不覆盖、默认演练加 `--apply` 才动文件、判不出留原地不猜客户。一句话：**能判就归，判不出就问人，问不出就留原地。宁可多问一句，不可归错一处。**

<details>
<summary>完整文档与文件索引</summary>

| 文件 | 用途 |
| :--- | :--- |
| [README.en.md](./README.en.md) | English documentation |
| [SKILL.md](./SKILL.md) | Agent 入口与五步工作流红线 |
| [INSTALL-FOR-AI.md](./INSTALL-FOR-AI.md) | 交给 AI 自动部署的操作说明 |
| [config.example.json](./config.example.json) | 脱敏虚拟配置示例 |
| [使用说明.md](./使用说明.md) | 日常用法、新增客户与沉淀规则 |
| [自动归档.md](./自动归档.md) | macOS launchd 监听安装、FDA 授权与排查 |
| [换机安装.md](./换机安装.md) | 多机同步与不同网盘注意事项 |
| [排错.md](./排错.md) | 常见异常、台账回退与同步盘排查 |
| [references/命名规则.md](./references/命名规则.md) | 文件名各段确切口径 |
| [references/归档规则.md](./references/归档规则.md) | 判定顺序、主体抽取与四个去向 |
| [变更记录.md](./变更记录.md) | 版本沿革与修复记录 |

</details>

---

## 作者与授权

<div align="center">

**叶薛之律师**（广东淳锋律师事务所）

欢迎同行与开发者扫码交流

<img src="assets/wechat-qrcode.png" alt="微信二维码" width="160">

</div>

本仓库采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh) 协议授权：欢迎自由分享与改编，须署名、不得用于商业目的、衍生作品须以相同协议共享。全文见 [LICENSE](./LICENSE)。
