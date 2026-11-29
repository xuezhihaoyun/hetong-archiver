#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""配置加载：分两层，不绑定特定云盘。

  local.json                     每台机器一份（只存 root 路径），放 skill 目录下
  <root>/.合同归档/config.json   规则表（客户别名、固定规则、模板目录），放合同根目录内；
                                 若合同根目录位于 iCloud / 坚果云 / OneDrive / Dropbox 等同步盘，
                                 规则表天然随目录多机共用
"""

import json
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL = os.path.join(BASE, "local.json")
SHARED_DIRNAME = ".合同归档"
PENDING_FILENAME = "_待定清单.md"

COMMON_ROOT_CANDIDATES = (
    "~/Library/Mobile Documents/com~apple~CloudDocs/📚合同审查",
    "~/Library/Mobile Documents/com~apple~CloudDocs/合同审查",
    "~/Library/Mobile Documents/com~apple~CloudDocs/合同管理",
    "~/Documents/合同审查",
    "~/Documents/合同管理",
)

DEFAULTS = {
    "inbox": "中转",
    "archive": "00.已经处理",
    "review_dir": "中转/_待定",
    "fallback_dir": "其他",
    "template_dir": "其他/模板库",
    "template_patterns": ["模板", "标准版", "甲方版"],
    "min_content_alias_len": 3,
    "ignore": [".DS_Store", "~$", ".tmp", ".crdownload", "_待定清单.md"],
    "file_rules": [],
    "clients": [],
}


def is_icloud_path(path):
    """判断目录是否位于 macOS iCloud Drive 内。"""
    if not path:
        return False
    norm = os.path.abspath(os.path.expanduser(path))
    return "Mobile Documents" in norm or "com~apple~CloudDocs" in norm


def find_root():
    env = os.environ.get("HETONG_ROOT")
    if env and os.path.isdir(os.path.expanduser(env)):
        return os.path.abspath(os.path.expanduser(env))
    if os.path.exists(LOCAL):
        with open(LOCAL, encoding="utf-8") as f:
            r = json.load(f).get("root")
        if r and os.path.isdir(os.path.expanduser(r)):
            return os.path.abspath(os.path.expanduser(r))
    for cand in COMMON_ROOT_CANDIDATES:
        p = os.path.expanduser(cand)
        if os.path.isdir(p):
            return p
    icloud_base = os.path.expanduser("~/Library/Mobile Documents/com~apple~CloudDocs")
    if os.path.isdir(icloud_base):
        for d in sorted(os.listdir(icloud_base)):
            if "合同审查" in d or "合同归档" in d:
                full = os.path.join(icloud_base, d)
                if os.path.isdir(full):
                    return full
    return ""


def shared_path(root):
    return os.path.join(root, SHARED_DIRNAME, "config.json")


def load(require_root=False):
    root = find_root()
    if require_root and not root:
        raise SystemExit(
            '找不到合同根目录。请先初始化：\n'
            '  bash install.sh --root "<你的合同目录>"\n'
            '或：\n'
            '  python3 scripts/init_config.py --root "<你的合同目录>"'
        )
    cfg = dict(DEFAULTS)
    sp = shared_path(root) if root else ""
    if sp and os.path.exists(sp):
        with open(sp, encoding="utf-8") as f:
            cfg.update(json.load(f))
    cfg["root"] = root
    cfg["_shared"] = sp
    cfg["_is_icloud"] = is_icloud_path(root)
    return cfg


def save_shared(cfg, root=None):
    root = root or cfg["root"]
    sp = shared_path(root)
    os.makedirs(os.path.dirname(sp), exist_ok=True)
    out = {k: v for k, v in cfg.items() if not k.startswith("_") and k != "root"}
    with open(sp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    return sp


def save_local(root):
    with open(LOCAL, "w", encoding="utf-8") as f:
        json.dump({"root": root}, f, ensure_ascii=False, indent=2)
    return LOCAL
