#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""初始化 / 重建配置（首次安装、换机器、新增客户文件夹后跑一次）。

产物两个：
  local.json                     每台机器一份，只记合同根目录在哪
  <root>/.合同归档/config.json   规则表（客户别名、固定规则），放合同根目录内；
                                 目录放本地即可单机使用，放 iCloud/坚果云/OneDrive 等同步盘即多机共用

用法：
  python3 init_config.py --root "<你的合同目录>"   # 指定任意本地或同步盘目录（推荐）
  python3 init_config.py                          # 自动探测已配置或常见合同目录
  python3 init_config.py --print                  # 只看生成结果，不写入文件
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cfg as cfgmod

BASE = cfgmod.BASE
DROP_PREFIX = re.compile(r"^(?:\d{4}年|🔥|【[^】]*】)+")


def guess_client(folder):
    name = DROP_PREFIX.sub("", folder)
    for suf in ("审核回复过的合同", "审核回复"):
        if name.endswith(suf) and len(name) > len(suf):
            name = name[: -len(suf)]
    return name or folder


def build(root, old, auto_mkdir=True):
    inbox_name = old.get("inbox", cfgmod.DEFAULTS["inbox"])
    archive_name = old.get("archive", cfgmod.DEFAULTS["archive"])
    inbox = os.path.join(root, inbox_name)
    archive = os.path.join(root, archive_name)
    created = []
    if auto_mkdir:
        for p in (inbox, archive):
            if not os.path.isdir(p):
                os.makedirs(p, exist_ok=True)
                created.append(p)
    if not os.path.isdir(archive):
        raise SystemExit(f"找不到归档目录：{archive}")

    old_by_name = {c["name"]: c for c in old.get("clients", [])}
    clients, have = [], set()
    for folder in sorted(os.listdir(archive)):
        p = os.path.join(archive, folder)
        if not os.path.isdir(p) or folder.startswith(".") or folder == "其他":
            continue
        name = guess_client(folder)
        prev = old_by_name.get(name, {})
        aliases = list(prev.get("aliases") or [name])
        if folder not in aliases and folder != name:
            aliases.append(folder)
        entry = {"name": name, "aliases": aliases, "dir": folder}
        if prev.get("weak"):
            entry["weak"] = True
        clients.append(entry)
        have.add(name)

    # 没有独立文件夹、但指向已有文件夹的客户（弱别名，如某供应商 → 对应委托客户目录）
    for name, prev in old_by_name.items():
        if name in have:
            continue
        d = prev.get("dir")
        if d and os.path.isdir(os.path.join(archive, d)):
            clients.append(prev)

    out = {k: old.get(k, v) for k, v in cfgmod.DEFAULTS.items() if k != "clients"}
    out["clients"] = clients
    return out, created


def main():
    dry_print = "--print" in sys.argv
    if "--root" in sys.argv:
        idx = sys.argv.index("--root")
        if idx + 1 >= len(sys.argv):
            sys.exit('缺少路径参数，请用：python3 init_config.py --root "<你的合同目录>"')
        root = os.path.abspath(os.path.expanduser(sys.argv[idx + 1]))
        if not os.path.isdir(root):
            if dry_print:
                sys.exit(f"目录不存在：{root}")
            os.makedirs(root, exist_ok=True)
    else:
        root = cfgmod.find_root()

    if not root:
        sys.exit(
            '找不到合同目录。请指定任意本地文件夹或同步盘路径：\n'
            '  python3 init_config.py --root "~/Documents/合同管理"'
        )

    # 优先沿用已有共享配置（<root>/.合同归档/config.json），其次兼容旧版 skill 内 config.json；
    # 不把 config.example.json 中的虚拟示例客户注入真实业务目录
    old = {}
    for src in (os.path.join(BASE, "config.json"), cfgmod.shared_path(root)):
        if not os.path.exists(src):
            continue
        with open(src, encoding="utf-8") as f:
            cur = json.load(f)
        by_name = {c["name"]: c for c in old.get("clients", [])}
        for c in cur.get("clients", []):
            by_name[c["name"]] = {**by_name.get(c["name"], {}), **c}
        old.update({k: v for k, v in cur.items() if k != "clients"})
        old["clients"] = list(by_name.values())

    shared, created = build(root, old, auto_mkdir=not dry_print)

    if dry_print:
        shared["root"] = root
        print(json.dumps(shared, ensure_ascii=False, indent=2))
        return

    cfgmod.save_local(root)
    sp = cfgmod.save_shared(shared, root)
    print(f"根目录：{root}")
    if created:
        print("已自动创建工作子夹：" + "、".join(os.path.relpath(p, root) for p in created))
    if shared["clients"]:
        print(f"客户 {len(shared['clients'])} 个：" + "、".join(c["name"] for c in shared["clients"]))
    else:
        print("客户 0 个：在「00.已经处理/」下新建客户子夹后重跑本脚本，或直接编辑下方 config.json 添加客户别名。")
    print(f"固定规则 {len(shared['file_rules'])} 条")
    print(f"本机配置：{cfgmod.LOCAL}")
    if cfgmod.is_icloud_path(root):
        print(f"共享规则：{sp}（位于 iCloud Drive，可多台 Mac 自动共用）")
    else:
        print(f"规则表：{sp}（本地目录单机可用；放在坚果云/OneDrive/Dropbox/iCloud 等同步盘内即可多机共用）")
    print("别名与规则以后直接编辑规则表 config.json，或在对话里让 AI 帮你更新。")


if __name__ == "__main__":
    main()
