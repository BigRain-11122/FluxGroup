# -*- coding: utf-8 -*-
"""m-b3-archive · 保管自检（rc 0/1）

覆盖（≥9 项）：
  1  存-取回一致      条目逐条相等，行序不变，manifest 计数正确
  2  sha256            名册里的 sha 等于对 .jsonl 原始字节独立重算的值
  3  篡改 → CORRUPT    改动一个字节后 find 报 CORRUPT 且不返回内容
  4  前缀唯一匹配      "week-812" → week-812-818
  5  前缀多匹配        返回 AMBIGUOUS + 候选列表，不瞎猜、不给内容
  6  名字非法          大写/中文/空格/太短/太长/以符号开头都被拒
  7  空集合拒绝        [] 与空生成器都不建卷
  8  list 排序确定     按名字升序，sha8 为 sha256 前 8 位
  9  同名覆盖留 .bak   旧 .jsonl 原样在 .bak 里，新内容生效
  10 verify            能指出被篡改的卷
  11 CLI               save --from-events / list / find / verify 全程 rc 0
  12 只读世界          存档前后 events.jsonl 字节与 mtime 不变

用法：python modules/m-b3-archive/tests/test_archive.py
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, MODULE)

import archive  # noqa: E402

ARCHIVE_PY = os.path.join(MODULE, "archive.py")


def events(n, day0=1):
    return [{"id": "E%04d" % (i + 1), "day": day0 + i, "region_id": "R01",
             "type": "help", "text": "第%d天：有人把断掉的记忆接了回去。" % (day0 + i),
             "actors": ["P0001", "P0002"], "causes": []}
            for i in range(n)]


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def _save(self, name, items, meta=None):
        return archive.save(name, items, meta, data_dir=self.dir)

    # 1
    def test_roundtrip_is_identical(self):
        items = events(3) + [{"note": "中文也要一字不差", "n": [1, 2.5, None]}]
        self._save("week-812-818", items)
        r = archive.find("week-812-818", data_dir=self.dir)
        self.assertEqual(r["status"], "OK")
        self.assertEqual(r["items"], items)
        self.assertEqual(r["manifest"]["count"], len(items))

    # 2
    def test_manifest_sha_matches_raw_bytes(self):
        self._save("vol-a", events(2))
        path = os.path.join(self.dir, "vol-a.jsonl")
        with open(path, "rb") as f:
            blob = f.read()
        actual = hashlib.sha256(blob).hexdigest()
        with open(os.path.join(self.dir, "vol-a.manifest.json"), encoding="utf-8") as f:
            m = json.load(f)
        self.assertEqual(m["sha256"], actual)
        self.assertEqual(m["bytes"], len(blob))
        self.assertEqual(m["name"], "vol-a")

    # 3
    def test_tampered_volume_reports_corrupt_without_content(self):
        self._save("vol-b", events(2))
        path = os.path.join(self.dir, "vol-b.jsonl")
        with open(path, "rb") as f:
            blob = f.read()
        with open(path, "wb") as f:
            f.write(blob.replace("第1天".encode("utf-8"), "第9天".encode("utf-8")))
        r = archive.find("vol-b", data_dir=self.dir)
        self.assertEqual(r["status"], "CORRUPT")
        self.assertNotIn("items", r)
        self.assertEqual(r["name"], "vol-b")

    # 4
    def test_unique_prefix_resolves(self):
        self._save("week-812-818", events(1))
        self._save("other-vol", events(1))
        r = archive.find("week-812", data_dir=self.dir)
        self.assertEqual(r["status"], "OK")
        self.assertEqual(r["name"], "week-812-818")

    # 5
    def test_ambiguous_prefix_returns_candidates(self):
        self._save("week-812-818", events(1))
        self._save("week-819-825", events(1))
        r = archive.find("week", data_dir=self.dir)
        self.assertEqual(r["status"], "AMBIGUOUS")
        self.assertEqual(r["candidates"], ["week-812-818", "week-819-825"])
        self.assertNotIn("items", r)

    # 6
    def test_invalid_names_are_rejected(self):
        bad = ["Week-1", "第812天", "has space", "ab", "a" * 49, "-lead", ".dot", ""]
        for name in bad:
            with self.assertRaises(archive.ArchiveError, msg=name):
                self._save(name, events(1))
        with self.assertRaises(archive.ArchiveError):
            archive.find("Bad/Name", data_dir=self.dir)

    # 7
    def test_empty_collection_is_rejected(self):
        with self.assertRaises(archive.ArchiveError):
            self._save("empty-one", [])
        with self.assertRaises(archive.ArchiveError):
            archive.save("empty-two", (x for x in []), data_dir=self.dir)
        self.assertEqual(archive.list_archives(self.dir), [])

    # 8
    def test_list_is_sorted_and_sha8(self):
        self._save("zeta-vol", events(1))
        self._save("alpha-vol", events(2))
        self._save("mid-vol", events(3))
        rows = archive.list_archives(self.dir)
        self.assertEqual([r["name"] for r in rows], ["alpha-vol", "mid-vol", "zeta-vol"])
        for r in rows:
            self.assertEqual(r["sha8"], r["sha256"][:8])
        self.assertEqual([r["count"] for r in rows], [2, 3, 1])

    # 9
    def test_same_name_save_keeps_bak(self):
        self._save("vol-c", events(1))
        with open(os.path.join(self.dir, "vol-c.manifest.json"), encoding="utf-8") as f:
            old = json.load(f)
        m2 = self._save("vol-c", events(2))
        self.assertTrue(m2["_backed_up"])
        bak = os.path.join(self.dir, "vol-c.jsonl.bak")
        self.assertTrue(os.path.exists(bak))
        with open(bak, "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), old["sha256"])
        r = archive.find("vol-c", data_dir=self.dir)
        self.assertEqual(r["manifest"]["count"], 2)
        self.assertEqual(len(r["items"]), 2)

    # 10
    def test_verify_names_corrupt_volume(self):
        self._save("good-vol", events(1))
        self._save("bad-vol", events(1))
        with open(os.path.join(self.dir, "bad-vol.jsonl"), "ab") as f:
            f.write(b"garbage\n")
        rows = {x["name"]: x["status"] for x in archive.verify(self.dir)}
        self.assertEqual(rows["good-vol"], "OK")
        self.assertEqual(rows["bad-vol"], "CORRUPT")

    # 11
    def test_cli_end_to_end(self):
        ev_path = os.path.join(self.dir, "events.jsonl")
        with open(ev_path, "w", encoding="utf-8", newline="\n") as f:
            for e in events(5, day0=10):
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
        with open(ev_path, "rb") as f:
            before = f.read()
        mtime = os.path.getmtime(ev_path)

        def run(*args):
            return subprocess.run([sys.executable, ARCHIVE_PY, "--data-dir", self.dir] + list(args),
                                  capture_output=True, text=True, encoding="utf-8")

        p = run("save", "--name", "cli-week", "--from-events", "11", "13",
                "--events", ev_path, "--display-name", "第十一到十三天")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("cli-week", p.stdout)

        p = run("list")
        self.assertEqual(p.returncode, 0)
        self.assertIn("cli-week", p.stdout)

        p = run("find", "--name", "cli")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("3 条", p.stdout)

        p = run("verify")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("1 卷完好", p.stdout)

        # 12 世界文件只读：字节与 mtime 不变
        with open(ev_path, "rb") as f:
            self.assertEqual(f.read(), before)
        self.assertEqual(os.path.getmtime(ev_path), mtime)

        r = archive.find("cli-week", data_dir=self.dir)
        self.assertEqual(r["manifest"]["created_day"], 13)
        self.assertEqual(r["manifest"]["display_name"], "第十一到十三天")
        self.assertTrue(r["manifest"]["source"].startswith("events days 11-13"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
