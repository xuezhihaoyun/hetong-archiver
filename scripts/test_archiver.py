#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hetong-archiver 回归测试（Python 3 标准库，零外部依赖）。

运行方式：
  python3 scripts/test_archiver.py
"""

import os
import sys
import tempfile
import unittest
import zipfile

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS)

import cfg as cfgmod
import dispatch
import parties
import rename


def make_docx(path, body_xml):
    xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body_xml}</w:body></w:document>"
    )
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", xml.encode("utf-8"))


class TestHetongArchiver(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = {
            "clients": [
                {"name": "星海科技", "aliases": ["星海科技", "星海智能"], "dir": "2026年星海科技"},
                {"name": "明德中学", "aliases": ["明德中学", "明德学校"], "dir": "2026年明德中学"},
                {"name": "某供应商", "aliases": ["某供应商"], "dir": "2026年明德中学", "weak": True},
            ],
            "file_rules": [
                {"pattern": "廉洁承诺书", "client": "__OTHER__"},
                {"pattern": "保密协议模板", "client": "__TEMPLATE__"},
            ],
        }

    def tearDown(self):
        self.tmp.cleanup()

    def test_docx_strips_word_deletions_and_keeps_paragraphs(self):
        p = os.path.join(self.tmp.name, "sample.docx")
        body = (
            "<w:p><w:r><w:t>甲方：</w:t></w:r>"
            "<w:del><w:r><w:delText>明德中学</w:delText></w:r></w:del>"
            "<w:ins><w:r><w:t>星海科技有限公司</w:t></w:r></w:ins></w:p>"
            "<w:p><w:r><w:t>乙方：某某科技股份有限公司</w:t></w:r></w:p>"
        )
        make_docx(p, body)
        txt = dispatch.sniff_text(p)
        self.assertNotIn("明德中学", txt)
        self.assertIn("星海科技有限公司", txt)
        got = parties.extract_parties(txt)
        self.assertEqual(got.get("甲方"), "星海科技有限公司")
        self.assertEqual(got.get("乙方"), "某某科技股份有限公司")

    def test_english_parenthetical_comma_preserved(self):
        txt = "甲方：星海科技股份有限公司（STARSEA TECH CO., LTD.）\n乙方：明德学校\n"
        got = parties.extract_parties(txt)
        self.assertEqual(got.get("甲方"), "星海科技股份有限公司")

    def test_rename_ignores_special_rule_targets(self):
        p = os.path.join(self.tmp.name, "廉洁承诺书-20261128.docx")
        make_docx(p, "<w:p><w:r><w:t>承诺书正文</w:t></w:r></w:p>")
        new_name, _ = rename.build(os.path.basename(p), p, self.cfg)
        self.assertFalse(new_name.startswith("__OTHER__"))
        self.assertEqual(new_name, "廉洁承诺书-20261128.docx")

    def test_rename_status_normalization_and_contract_workbench_format(self):
        p1 = os.path.join(self.tmp.name, "星海科技-技术服务合同-修改稿-20261128.docx")
        make_docx(p1, "<w:p><w:r><w:t>甲方：星海科技有限公司</w:t></w:r></w:p>")
        new1, _ = rename.build(os.path.basename(p1), p1, self.cfg)
        self.assertEqual(new1, "星海科技-技术服务合同-修订版-20261128.docx")

        p2 = os.path.join(self.tmp.name, "技术服务合同-20261129-审核回复-v2.docx")
        make_docx(p2, "<w:p><w:r><w:t>甲方：星海科技有限公司</w:t></w:r></w:p>")
        new2, _ = rename.build(os.path.basename(p2), p2, self.cfg)
        self.assertEqual(new2, "星海科技-技术服务合同-审核回复-V2-20261129.docx")

    def test_is_icloud_path(self):
        self.assertTrue(cfgmod.is_icloud_path("~/Library/Mobile Documents/com~apple~CloudDocs/合同"))
        self.assertFalse(cfgmod.is_icloud_path("~/Documents/合同管理"))

    def test_dispatch_explicit_prefix_and_subfolder_override_and_middle_conflict(self):
        root = os.path.join(self.tmp.name, "root")
        inbox = os.path.join(root, "中转")
        archive = os.path.join(root, "00.已经处理")
        os.makedirs(os.path.join(inbox, "明德中学"))
        os.makedirs(archive)
        cfgmod.save_shared(self.cfg, root)

        # 1) 人工前缀指定（明德中学-开头），即使正文甲方是星海科技，仍以人工前缀为准归明德中学
        p1 = os.path.join(inbox, "明德中学-委托审阅合同-20261129.docx")
        make_docx(p1, "<w:p><w:r><w:t>甲方：星海科技有限公司</w:t></w:r></w:p>")

        # 2) 人工方括号前缀指定（【明德中学】开头）
        p2 = os.path.join(inbox, "【明德中学】合作协议-20261129.docx")
        make_docx(p2, "<w:p><w:r><w:t>甲方：星海科技有限公司</w:t></w:r></w:p>")

        # 3) 人工子夹指定（中转/明德中学/）
        p3 = os.path.join(inbox, "明德中学", "第三方采购合同-20261129.docx")
        make_docx(p3, "<w:p><w:r><w:t>甲方：星海科技有限公司</w:t></w:r></w:p>")

        # 4) 文件名中间偶然含另一客户名（非开头前缀），与正文主体矛盾 → 必须继续拦进待人工确认
        p4 = os.path.join(inbox, "场地服务合同-关于明德中学项目-20261129.docx")
        make_docx(p4, "<w:p><w:r><w:t>甲方：星海科技有限公司</w:t></w:r></w:p>")

        old_env = os.environ.get("HETONG_ROOT")
        os.environ["HETONG_ROOT"] = root
        try:
            import io
            from contextlib import redirect_stdout
            buf = io.StringIO()
            old_argv = sys.argv
            sys.argv = ["dispatch.py"]
            try:
                with redirect_stdout(buf):
                    dispatch.main()
            finally:
                sys.argv = old_argv
            out = buf.getvalue()
            self.assertIn("可自动分派 3 份，需人工确认 1 份", out)
            self.assertIn("人工前缀指定「明德中学」", out)
            self.assertIn("人工子夹指定「明德中学」", out)
            self.assertIn("当事人与文件名冲突", out)
        finally:
            if old_env is None:
                os.environ.pop("HETONG_ROOT", None)
            else:
                os.environ["HETONG_ROOT"] = old_env

    def test_rename_handles_bracket_client_prefix(self):
        p = os.path.join(self.tmp.name, "【星海科技】技术服务合同-20261129.docx")
        make_docx(p, "<w:p><w:r><w:t>无主体正文</w:t></w:r></w:p>")
        new_name, _ = rename.build(os.path.basename(p), p, self.cfg)
        self.assertEqual(new_name, "星海科技-技术服务合同-20261129.docx")

    def test_rename_does_not_promote_middle_conflict_to_prefix(self):
        # 文件名中间含明德中学，但正文甲方是星海科技：rename 绝不能误加「明德中学-」前缀骗过 dispatch
        p = os.path.join(self.tmp.name, "场地服务合同-关于明德中学项目-20261129.docx")
        make_docx(p, "<w:p><w:r><w:t>甲方：星海科技有限公司</w:t></w:r></w:p>")
        new_name, info = rename.build(os.path.basename(p), p, self.cfg)
        self.assertEqual(info["client"], "")
        self.assertFalse(new_name.startswith("明德中学-"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
