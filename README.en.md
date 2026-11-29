<div align="center">

<img src="assets/banner.svg" alt="hetong-archiver — Party-aware Contract Archiving and Naming Pipeline" width="100%">

<p>
  <a href="https://github.com/xuezhihaoyun/hetong-archiver/commits/main"><img src="https://img.shields.io/badge/version-v1.1.3-153152?style=flat-square" alt="version"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B%20Zero%20Deps-1E6F50?style=flat-square" alt="python">
  <img src="https://img.shields.io/badge/storage-Local%20%7C%20Cloud%20Drive-2B5B84?style=flat-square" alt="storage">
  <img src="https://img.shields.io/badge/mode-Dry--Run%20First-B7791F?style=flat-square" alt="mode">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0-4A5568?style=flat-square" alt="license"></a>
</p>

<p>
  <a href="./README.md">简体中文</a> &nbsp;·&nbsp; <strong>English</strong>
</p>

<p>
  <a href="#workflow">Workflow</a> &nbsp;·&nbsp;
  <a href="#python-scripts">Python Scripts</a> &nbsp;·&nbsp;
  <a href="#directory-layout--storage-notes">Storage Notes</a> &nbsp;·&nbsp;
  <a href="#quick-start">Quick Start</a> &nbsp;·&nbsp;
  <a href="#classification--naming">Rules</a> &nbsp;·&nbsp;
  <a href="#author--license">Author &amp; License</a>
</p>

</div>

---

## Overview

`hetong-archiver` is a contract archiving and standardized naming pipeline built for legal practice. It reads reviewed contracts placed in an inbox folder (`中转/`), identifies the client by extracting actual contracting parties from the document text, normalizes the filename, and moves high-confidence matches into `00.已经处理/<client>/`.

Ambiguous or conflicting files stay untouched in the inbox and are listed for manual review. The tool never deletes files and never overwrites existing destinations.

Under the hood, it runs on a set of **zero-dependency Python 3 scripts** (standard library only). You can invoke it via Claude Code / Codex / pi as an Agent Skill, or run it directly from the command line without any AI client.

## Workflow

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'primaryColor': '#153152', 'primaryTextColor': '#FFFFFF', 'primaryBorderColor': '#1E436E', 'lineColor': '#64748B', 'secondaryColor': '#F1F5F9', 'tertiaryColor': '#FEF3C7', 'fontSize': '14px'}}}%%
flowchart LR
    A["Inbox Folder (中转/)"] --> B["rename.py<br/>Standardize Name + CSV Log"]
    B --> C["dispatch.py<br/>6-Tier Party-First Routing"]
    C --> D{"High-Confidence Match?"}
    D -- "Client Matched" --> E["00.已经处理/Client/"]
    D -- "Blank Template" --> F["其他/模板库/"]
    D -- "Unmatched / Conflict" --> G["Stay in Inbox<br/>Report for Review"]
    E --> H["Write Archive Report"]
    F --> H
    G --> H

    style A fill:#0F243D,stroke:#1E436E,color:#FFFFFF
    style E fill:#14532D,stroke:#166534,color:#FFFFFF
    style F fill:#1E3A5F,stroke:#2B6CB0,color:#FFFFFF
    style G fill:#78350F,stroke:#B45309,color:#FFFBEB
```

### Sample Dry-Run Output

Dry-run is always the default mode. No files are renamed or moved until `--apply` is explicitly passed:

```text
待归档共 3 份：可自动分派 2 份，需人工确认 1 份

【自动分派】
  ▸ 2026年云帆科技/
      云帆科技-技术服务合同-审核回复-V2-20261129.docx   (Party: Party A "云帆科技有限公司")
  ▸ 模板库/
      保密协议标准版.docx                                (Blank template)

【需人工确认，暂不移动】
      场地服务合同-关于恒信商贸项目-20261129.docx       (Conflict: party vs middle-of-filename mismatch)
```

## Python Scripts

All scripts rely solely on the **Python 3.9+ standard library** (`pip install` is not required, and contracts are never uploaded to external services):

| Script | Responsibility | Standalone CLI |
| :--- | :--- | :--- |
| `scripts/init_config.py` | Scans `00.已经处理/` to build/update `local.json` and `<root>/.合同归档/config.json` (preserves existing aliases/rules and auto-creates missing folders) | `python3 scripts/init_config.py --root "$HOME/Documents/contracts"` |
| `scripts/parties.py` | Head-and-tail dual scan (first 6,000 + last 3,000 chars for signature blocks) extracting Chinese contract party names | Imported by `dispatch.py` & `rename.py` |
| `scripts/rename.py` | Normalizes filenames to `Client-Title(Scope)(Tag)-Status-Version-YYYYMMDD.ext`, maps legacy status terms, writes a reversible CSV ledger | `python3 scripts/rename.py "<inbox_path>" [--apply]` |
| `scripts/dispatch.py` | Reads `.docx` (strips `<w:del>` deletions + reads headers + preserves paragraphs) & `.pdf` (`pdftotext` first); auto-creates `_待定清单.md` in inbox when items remain and auto-removes it once cleared | `python3 scripts/dispatch.py [--apply] [--fallback]` |
| `scripts/auto_archive.py` | Background runner for macOS `launchd`: waits 4s for write stability, triggers `brctl download` if on iCloud, runs rename + dispatch, posts a notification | `python3 scripts/auto_archive.py` |
| `scripts/cfg.py` | Two-layer config loader with `is_icloud_path()` detection so non-iCloud folders skip iCloud checks cleanly | Shared config helper |
| `scripts/test_archiver.py` | Standard-library `unittest` regression suite covering `<w:del>` stripping, party/filename conflicts, special rule targets, and status mapping | `python3 scripts/test_archiver.py` |

## Directory Layout & Storage Notes

`hetong-archiver` is **not tied to iCloud Drive** or any hardcoded folder name. Point `--root` to any local directory or cloud-synced folder:

```text
<your-contract-root>/              # Any path passed via --root
├── 中转/                          # Reviewed files waiting to be archived
├── 00.已经处理/                   # Per-client archive folders
│   ├── 2026年云帆科技/
│   ├── 2026年恒信商贸/
│   └── 其他/模板库/               # Auto-routed blank templates
└── .合同归档/
    └── config.json                # Client aliases & rules (kept out of git)
```

| Storage Backend | Multi-Machine Rule Sync | Differences & Practical Tips |
| :--- | :---: | :--- |
| **Local Folder** (e.g. `~/Documents/contracts`) | No (single machine) | Fastest, zero placeholders, zero sync conflicts. Copy `.合同归档/config.json` manually when migrating machines. |
| **iCloud Drive** (macOS) | Yes | May create un-downloaded stubs; the tool checks stubs automatically and runs `brctl download` in watcher mode. Background `launchd` requires granting macOS Full Disk Access to the real Python binary once. |
| **Nutstore (坚果云)** | Yes | Use a standard full-sync folder (avoid cloud-bridge / online-only mode so text extraction always reads local bytes). |
| **OneDrive / Dropbox / Google Drive** | Yes | Mark the contract root (at minimum `中转/` and `.合同归档/`) as **"Always keep on this device"** to prevent on-demand stubs from breaking party extraction. |

> [!WARNING]
> **Multi-machine cloud sync tip**: Enable the automatic `launchd` watcher (`install_watcher.sh`) on **only one primary Mac**. Running watchers simultaneously on two synced machines can cause both to rename/move the same file and create sync conflict copies. Keep secondary machines in manual mode.

## Quick Start

### 1. Clone and Initialize

```bash
git clone https://github.com/xuezhihaoyun/hetong-archiver.git ~/skills/hetong-archiver
cd ~/skills/hetong-archiver

# Point to any local or cloud-synced directory (missing inbox/archive subfolders are created automatically)
bash install.sh --root "$HOME/Documents/contracts"
```

- Pass `--no-link` if you only want the standalone Python CLI without linking into Claude Code / Codex / pi.
- Initialization scans only real client folders under `00.已经处理/`; synthetic samples in `config.example.json` are never injected into your production config.

### 2. Manual Mode (Default & Cross-Platform)

```bash
cd ~/skills/hetong-archiver/scripts

# Dry-run first (touches nothing)
python3 rename.py "<your-contract-root>/中转"
python3 dispatch.py

# Apply after reviewing the plan
python3 rename.py "<your-contract-root>/中转" --apply
python3 dispatch.py --apply
```

### 3. Automatic Folder Watcher (Optional, macOS Only)

```bash
bash install_watcher.sh              # Watch inbox via launchd and notify on completion
bash install_watcher.sh --uninstall  # Remove watcher and return to manual mode
```

## Classification & Naming

### Routing Waterfall (Explicit Override First)

In legal practice, the **client** is the instructing party, rather than automatically Party A or Party B. When a client's name does not appear inside the contract body (or another known client appears as counterparty), place the file inside `中转/<Client>/` or prepend `<Client>-` / `【<Client>】` at the very start of the filename to override routing directly:

| Tier | Signal | Confidence | Auto-Move |
| :---: | :--- | :---: | :---: |
| 0 | **Explicit user override**: subfolder `中转/<Client>/`, or leading filename prefix `<Client>-` / `【<Client>】` (overrides body text) | Highest | Yes |
| 1 | **Contracting parties** extracted from body text (if a non-prefix term in the middle of the filename points to another client, held as a conflict) | High | Yes |
| 2 | **Non-prefix filename match** against client aliases | High | Yes |
| 3 | **Body keyword fallback** (aliases ≥ 3 chars to avoid substring false positives) | Medium | Yes |
| 4 | **Explicit `file_rules`** (confirmed keyword → client / `__TEMPLATE__` / `__OTHER__`) | High | Yes |
| 5 | **Blank template detection** (no parties found + template keyword or ≥ 3 `____` in the first 800 chars) | Auto | Yes (`其他/模板库`) |
| 6 | **Unmatched or conflicting** → kept in inbox; `--apply` writes `_待定清单.md` showing extracted parties & hints, and automatically removes it once all pending items are resolved | — | No |

Aliases marked `"weak": true` (such as frequent counterparties) only produce hints and never trigger automatic moves.

### Standardized Filename Convention

```text
Client-ContractTitle(Scope/Counterparty)(ClientTag)-Status-Version-YYYYMMDD.ext
```

- Example: `云帆科技-技术服务合同（华南机房项目）（双审）-审核回复-V2-20261128.docx`
- Normalized status set: `拟定稿-P`, `草稿`, `修订版`, `审核回复`, `批注版`, `定稿`, `签署版`.
- Original contract titles are preserved verbatim; unknown dates are omitted rather than guessed.

## Safety Guardrails

1. Never deletes files; duplicate targets get a numeric suffix instead of overwriting.
2. Dry-run by default; `--apply` is required to make changes.
3. Unmatched or conflicting files stay in place and are never dumped into a catch-all folder.
4. Real contracts, client rule tables, ledgers, and runtime logs stay out of Git.

---

## Author & License

<div align="center">

**叶薛之** · 广东淳锋 Law Firm

Scan WeChat QR code to connect

<img src="assets/wechat-qrcode.png" alt="WeChat QR Code" width="160">

</div>

Licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): free to share and adapt with attribution for non-commercial purposes under the same license. See [LICENSE](./LICENSE) for details.
