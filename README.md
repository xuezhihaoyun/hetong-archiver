<div align="center">

# 🗂️ hetong-archiver

**合同文件自动归档与统一命名 Skill**

*当事人主体识别 · 六级置信度分派 · 统一标准命名 · 演练优先零覆盖 · 支持任意本地目录与云同步盘*

<p>
  <img src="https://img.shields.io/badge/version-v1.1.0-1E3A5F?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/python-3.9%2B%20零%20pip%20依赖-2F855A?style=flat-square" alt="python">
  <img src="https://img.shields.io/badge/storage-本地目录%20%7C%20iCloud%20%7C%20坚果云%20%7C%20OneDrive-2B6CB0?style=flat-square" alt="storage">
  <img src="https://img.shields.io/badge/mode-演练优先%20·%20不删不覆盖-B7791F?style=flat-square" alt="mode">
  <img src="https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0-4A5568?style=flat-square" alt="license">
</p>

[工作流程](#工作流程) · [通用目录说明](#通用目录说明) · [快速开始](#快速开始) · [六级判定规则](#六级判定规则) · [统一命名格式](#统一命名格式) · [配置与多机同步](#配置与多机同步) · [作者与授权](#作者与授权)

</div>

---

> [!IMPORTANT]
> **核心原则**：**能判就归，判不出就问人，问不出就留原地。** 默认永远先出「演练清单」不改任何文件，显式传 `--apply` 才执行；从不删除文件，重名自动加后缀防覆盖。

---

## 工作流程

```mermaid
flowchart LR
    A["📥 合同放入 中转/"] --> B["📝 rename.py<br/>统一标准命名"]
    B --> C["🔎 dispatch.py<br/>六级主体识别"]
    C --> D{"高置信度判出客户？"}
    D -- "是" --> E["📁 归入 00.已经处理/客户/"]
    D -- "空白模板" --> F["📑 归入 其他/模板库/"]
    D -- "否 / 冲突" --> G["⏸️ 留在 中转/ 原地<br/>输出待人工确认清单"]
    E --> H["📊 写台账与日志"]
    F --> H
    G --> H
```

---

## 通用目录说明

> [!TIP]
> **不绑定 iCloud，也不绑定特定文件夹名！**
> 你可以指向电脑上的**任意普通本地文件夹**（如 `~/Documents/合同管理`），也可以放在 **iCloud Drive / 坚果云 / OneDrive / Dropbox** 中实现多台电脑自动同步。

你只需要准备一个合同根目录，工具会自动识别或创建以下结构：

```text
<你的合同根目录>/                  # 任意路径，通过 --root 指定
├── 中转/                          # 审完待归档的合同放这里（可改名）
├── 00.已经处理/                   # 按客户分夹归档（首次运行自动扫描客户名单）
│   ├── 2026年星海科技/
│   ├── 2026年明德中学/
│   └── 其他/模板库/               # 自动归入的空白模板
└── .合同归档/
    └── config.json                # 客户别名与固定规则表（随目录同步，不进 git）
```

### 不同存储方式的区别与避坑提示

本工具不绑死任何云盘，但不同存储方式在**同步机制、按需下载和权限**上有细微差别，选型与避坑看下表：

| 存储方式 | 多机共用规则 | 离线/按需下载差异 | 推荐做法与避坑 |
| :--- | :---: | :--- | :--- |
| **纯本地目录**<br/>（如 `~/Documents/合同管理`） | ❌ 仅单机 | 无占位符，读写最快最稳 | 最省心；换电脑时手动拷贝 `.合同归档/config.json` 即可，记得配合 Time Machine 等做好本机备份 |
| **iCloud Drive**（macOS） | ✅ 自动共用 | 可能生成未下载占位符 | 代码已自动检测占位符并在自动监听时调用 `brctl download`；后台自动监听需给真实 Python 授一次「完全磁盘访问权限」 |
| **坚果云（Nutstore）** | ✅ 自动共用 | 完整同步无占位符；**云桥/按需模式**会读不到正文 | 务必将合同根目录设为**普通本地同步文件夹**（不要用纯云桥模式）；如出现含“冲突”字样副本，先核对内容再处理 |
| **OneDrive / Dropbox / Google Drive** | ✅ 自动共用 | 默认常开启“按需下载 / 仅在线” | 右键合同根目录（至少 `中转/` 与 `.合同归档/`）设为 **“始终保留在此设备上（离线可用）”**，否则正文抽取易失效 |

> [!WARNING]
> **多台电脑共用同一个同步盘时的两条关键提示**：
> 1. **两台路径不同也没关系**：每台电脑用各自的 `local.json` 记录本机路径，分别跑一次 `bash install.sh --root "<本机路径>"` 即可共用同一份 `<合同根目录>/.合同归档/config.json`。
> 2. **只在一台主力机开自动监听**：不要在两台同时同步的电脑上都装 `install_watcher.sh`，否则同步刚落盘时两台电脑可能抢着改名/移动同一份合同，引发同步盘冲突副本；备机保持手工模式最稳妥。

### 平台与功能兼容边界

| 功能模块 | 支持环境 | 说明 |
| :--- | :--- | :--- |
| **手工模式**（`rename.py` + `dispatch.py` + Agent 触发） | macOS / Linux（Python 3.9+ 标准库，**零 pip 依赖**） | `.docx` 原生解压解析；`.doc` 在 macOS 自动调用 `textutil`、`.pdf` 在 macOS 可借 Spotlight 提取文本 |
| **全自动监听**（`install_watcher.sh` + `auto_archive.py`） | **仅 macOS**（依赖 `launchd` 与系统通知） | 往 `中转/` 丢文件即自动改名归档并弹通知；首次需为真实 Python 解释器授一次「完全磁盘访问权限」 |
| **iCloud 专属保护**（`brctl` 下载占位符 + 冲突副本提醒） | **仅当根目录位于 iCloud Drive 时自动开启** | 非 iCloud 目录（本地文件夹、坚果云、OneDrive 等）自动跳过，不报错、不依赖 iCloud |

---

## 快速开始

### 1. 克隆并初始化（指定你自己的合同目录）

```bash
git clone https://github.com/xuezhihaoyun/hetong-archiver.git ~/skills/hetong-archiver
cd ~/skills/hetong-archiver

# 指定任意本地目录或网盘目录（若目录内尚无 中转/ 和 00.已经处理/，脚本会自动创建）
bash install.sh --root "$HOME/Documents/合同管理"
```

- 如果不想自动建四端（Claude Code / Codex / pi / Agents）软链，加 `--no-link`：`bash install.sh --root "$HOME/Documents/合同管理" --no-link`；
- 也可以把整包丢给你的 AI Agent，让它按 [INSTALL-FOR-AI.md](./INSTALL-FOR-AI.md) 自动部署。

### 2. 手工模式（最稳妥，推荐先试跑）

```bash
cd ~/skills/hetong-archiver/scripts

# 1. 演练（默认不动任何文件，只打印计划）
python3 rename.py "<你的合同根目录>/中转"
python3 dispatch.py

# 2. 确认无误后执行
python3 rename.py "<你的合同根目录>/中转" --apply
python3 dispatch.py --apply

# 3. 若想把待定件一并收进「其他/」，加 --fallback
python3 dispatch.py --apply --fallback
```

在 Claude Code / Codex / pi 对话里，直接说 **「归档合同」** 或 **「整理中转」**，Agent 会自动按演练 → 确认 → 执行 → 沉淀新规则的五步流程跑完。

### 3. 全自动监听模式（macOS 可选）

```bash
bash install_watcher.sh              # 安装 launchd 监听：落文件即自动改名归档并弹通知
bash install_watcher.sh --uninstall  # 随时卸载，回到手工模式
```

> [!NOTE]
> 如果监听的目录位于 iCloud Drive / 桌面 / 文稿等受 macOS 隐私保护的位置，首次安装后需给真实 Python 二进制授一次「完全磁盘访问权限（FDA）」，步骤见 [自动归档.md](./自动归档.md)。

---

## 六级判定规则

核心原则：**客户 = 委托我们的人，不等于合同里的甲方或乙方**。代码按以下顺序判定，不可跳过：

| 顺序 | 判定依据 | 置信度 | 自动移动 |
| :---: | :--- | :---: | :---: |
| **1** | **合同当事人主体**（抽取甲方/乙方/委托方/承租方/发包方等后比对客户别名） | 高 | ✅ |
| **2** | **文件名 / 所在子夹名**命中客户别名 | 高 | ✅ |
| **3** | **正文关键词**（仅别名 ≥ 3 字参与匹配，防止短词子串误伤） | 中 | ✅ |
| **4** | **固定规则 `file_rules`**（人工确认后沉淀的关键词 → 客户 / `__TEMPLATE__` / `__OTHER__`） | 高 | ✅ |
| **5** | **空白模板判定**（抽不出当事人，且文件名含模板字样或正文前 800 字含 ≥ 3 处 `____`） | 自动 | ✅（进 `其他/模板库`） |
| **6** | **以上均未命中 / 两个主体冲突** → 留在 `中转/` 原地并输出待人工确认清单 | — | ❌（不猜） |

`weak: true` 的别名（例如长期相对方或常见供应商）只给提示，绝不触发自动移动。

---

## 统一命名格式

```text
客户-合同名（标的/对方）（客户标记）-状态-版本-YYYYMMDD.扩展名
```

示例：`星海科技-技术服务合同（华南机房项目）（双审）-审核回复-V2-20261128.docx`

- **客户**：与 `00.已经处理/` 下的客户文件夹同名，统一简体；
- **合同名**：照合同原文保留，不缩写、不删字；
- **状态**：`拟定稿-P` ｜ `草稿` ｜ `修订版` ｜ `审核回复` ｜ `批注版` ｜ `定稿` ｜ `签署版`；
- **版本 / 日期**：同状态多稿才写 `V1 / V2`；日期查不出就不写，绝不瞎猜。

---

## 配置与多机同步

配置与代码分离为三层，确保隐私数据绝不进入 Git：

| 数据层级 | 存放位置 | 说明 |
| :--- | :--- | :--- |
| **脚本与通用规则** | 本仓库（Git 管理） | 代码、通用文档与脱敏示例 `config.example.json` |
| **本机根目录指针** | `<skill目录>/local.json`（已 `.gitignore`） | 每台电脑各自一份，只记录合同根目录在哪 |
| **你的客户规则表** | `<你的合同根目录>/.合同归档/config.json` | 真实客户别名、固定规则与模板设置；若根目录放同步盘，多台电脑天然共用一份 |

首次运行 `init_config.py` 会自动扫描 `00.已经处理/` 下已有的客户文件夹反推初始客户表，**绝不会把 `config.example.json` 里的虚拟示例客户灌进你的真实目录**。

---

<details>
<summary><strong>📂 文档与脚本索引（点击展开）</strong></summary>

| 文件 | 用途 |
| :--- | :--- |
| [SKILL.md](./SKILL.md) | Agent 入口与五步工作流红线 |
| [INSTALL-FOR-AI.md](./INSTALL-FOR-AI.md) | 丢给 AI 自动部署的极简指令 |
| [config.example.json](./config.example.json) | 脱敏虚拟配置示例（字段说明参考） |
| [使用说明.md](./使用说明.md) | 日常用法、新增客户与沉淀规则 |
| [自动归档.md](./自动归档.md) | macOS launchd 自动监听安装、授权与排查 |
| [换机安装.md](./换机安装.md) | 手工步骤与多机共用配置说明 |
| [排错.md](./排错.md) | 常见异常、判错复盘与同步盘排查 |
| [references/命名规则.md](./references/命名规则.md) | 文件名各段精确口径 |
| [references/归档规则.md](./references/归档规则.md) | 六级判定、主体抽取与四个去向 |
| [变更记录.md](./变更记录.md) | 版本沿革与修复记录 |

</details>

---

## 红线

1. **从不删除文件**；目标重名不覆盖，自动追加后缀。
2. **演练是默认模式**，传 `--apply` 才真正移动/改名。
3. **判不出就留原地**，绝不强塞进「其他」或瞎猜客户。
4. **客户隐私不入库**：真实合同、客户规则表、运行日志与台账全部排除在 Git 之外。

---

## 作者与授权

**叶薛之律师**（广东淳锋律师事务所）

微信交流：扫码添加

<div align="center">
  <img src="assets/wechat-qrcode.png" alt="微信二维码" width="160">
</div>

本仓库采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh) 授权：欢迎自由学习、分享与改编，须保留署名、不得用于商业目的、衍生作品须以相同协议共享。全文见 [LICENSE](./LICENSE)。
