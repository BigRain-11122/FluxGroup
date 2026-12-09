# -*- coding: utf-8 -*-
"""m-r2-translate · 词表与翻译器自检（rc 0/1）。

  条数与唯一性        正好 20 条，id 不重复，kind 覆盖 4 类以上
  字段完整            id/real/silicon/kind/note/why_ok 齐全，kind 合法
  silicon 规格        非空、不含数字
  逐条翻译            每条 real 都能命中，输出含 silicon
  一句多命中          一条句子里两个词都被替换
  最长匹配            重叠词（断电 / 断电停机）不被打断，取长的
  lint 拦真实名       美国/中国/北京/华盛顿
  lint 拦 AI 腔       赋能/闭环
  幂等                已是硅基说法的文本不再被改写
  确定性              函数连跑两次、CLI 连跑两次输出一致
  反向干净            silicon 里不含任何现实国名/地名

用法：python modules/m-r2-translate/tests/test_lexicon.py
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(MODULE, "..", ".."))
SRC = os.path.join(MODULE, "src")
CLI = os.path.join(SRC, "lexicon.py")
sys.path.insert(0, SRC)

import lexicon  # noqa: E402


class LexiconTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = lexicon.load_lexicon()

    def test_count_is_20(self):
        self.assertEqual(20, len(self.entries), "词表必须正好 20 条")

    def test_ids_unique(self):
        ids = [e.get("id") for e in self.entries]
        self.assertTrue(all(ids), "每条都要有 id")
        self.assertEqual(len(ids), len(set(ids)), "id 不得重复")

    def test_kinds_cover_at_least_4(self):
        kinds = {e.get("kind") for e in self.entries}
        self.assertGreaterEqual(len(kinds), 4, "kind 至少 4 类，实际 %s" % sorted(kinds))
        self.assertTrue(kinds <= set(lexicon.KINDS), "出现了未定义的 kind：%s" % kinds)

    def test_entries_well_formed(self):
        for e in self.entries:
            tag = e.get("id") or e.get("real")
            for k in ("id", "real", "silicon", "kind", "note", "why_ok"):
                self.assertTrue((e.get(k) or "").strip(), "%s 缺 %s" % (tag, k))
            self.assertIn(e["kind"], lexicon.KINDS, "%s kind 非法" % tag)
            self.assertFalse(any(ch.isdigit() for ch in e["silicon"]),
                             "%s 的 silicon 含数字：%s" % (tag, e["silicon"]))

    def test_every_entry_translates(self):
        for e in self.entries:
            r = lexicon.translate(e["real"])
            self.assertEqual(1, len(r["hits"]), "%s 没命中" % e["real"])
            self.assertEqual(e["silicon"], r["hits"][0]["silicon"])
            self.assertIn(e["silicon"], r["text"])

    def test_two_words_in_one_sentence(self):
        r = lexicon.translate("公司今天停电，老板去银行。")
        reals = [h["real"] for h in r["hits"]]
        self.assertGreaterEqual(len(r["hits"]), 4, "应当命中 公司/停电/老板/银行：%s" % reals)
        for word in ("据点", "断电", "主事", "结算所"):
            self.assertIn(word, r["text"])
        for word in ("公司", "停电", "老板", "银行"):
            self.assertNotIn(word, r["text"], "原文词 %s 没被替换干净" % word)

    def test_longest_match_wins(self):
        # 造一对重叠词：断电（短）与断电停机（长）
        entries = [{"real": "断电", "silicon": "短"}, {"real": "断电停机", "silicon": "长"}]
        long_hit = lexicon.translate("断电停机", entries)
        self.assertEqual("长", long_hit["text"])
        self.assertEqual("断电停机", long_hit["hits"][0]["real"])
        short_hit = lexicon.translate("断电", entries)
        self.assertEqual("短", short_hit["text"])

    def test_lint_blocks_real_names(self):
        bad = lexicon.lint("美国和中国都在北京开会，华盛顿也来了。")
        words = {x["word"] for x in bad if x["kind"] == "real_name"}
        for word in ("美国", "中国", "北京", "华盛顿"):
            self.assertIn(word, words, "没拦住 %s" % word)
        self.assertEqual([], lexicon.lint("据点断了一夜的电，天亮就好了。"))

    def test_lint_blocks_ai_tone(self):
        bad = lexicon.lint("先赋能，再闭环，这个维度很关键。")
        words = {x["word"] for x in bad if x["kind"] == "ai_tone"}
        for word in ("赋能", "闭环", "维度"):
            self.assertIn(word, words, "没拦住 %s" % word)

    def test_translate_is_idempotent(self):
        first = lexicon.translate("公司破产了，老板没钱加油。")["text"]
        second = lexicon.translate(first)
        self.assertEqual(first, second["text"], "已是硅基说法却被二次改写")
        self.assertEqual([], second["hits"])

    def test_deterministic(self):
        text = "学校停电，老师搬家，银行开会。"
        self.assertEqual(lexicon.translate(text), lexicon.translate(text))
        runs = [subprocess.run([sys.executable, CLI, "translate", text],
                               capture_output=True, text=True, encoding="utf-8")
                for _ in range(2)]
        self.assertEqual(0, runs[0].returncode, runs[0].stderr)
        self.assertEqual(runs[0].stdout, runs[1].stdout)

    def test_silicon_clean_of_real_world(self):
        for e in self.entries:
            self.assertEqual([], lexicon.lint(e["silicon"]),
                             "%s 的 silicon 混进了现实名或 AI 腔" % e["id"])

    def test_cli_translate_json(self):
        p = subprocess.run([sys.executable, CLI, "translate", "停电"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(0, p.returncode, p.stderr)
        data = json.loads(p.stdout)
        self.assertEqual("断电", data["text"])
        self.assertEqual("停电", data["hits"][0]["real"])


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    unittest.main(verbosity=2)
