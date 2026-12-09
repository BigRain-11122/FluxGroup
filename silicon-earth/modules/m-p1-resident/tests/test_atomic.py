# -*- coding: utf-8 -*-
"""原子写回归测试：多线程同时写同一路径，读者永远只能读到完整 JSON。

背景（2026-12-02 实测缺陷）：临时文件用固定名 `path + ".tmp"` 时，
两个派生进程并发会互相覆盖，读者会看到半截文件。
修法：mkstemp 唯一临时名 + os.replace。
本测试就是那条判例的回归门。

跑法：python modules/m-p1-resident/tests/test_atomic.py
"""
import json
import os
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from harness import Suite, cleanup, fresh_dir  # noqa: E402
from store import dump_json, load_json  # noqa: E402

WRITERS = 6
ROUNDS = 40
READS = 400


def main():
    s = Suite("原子写回归")
    tmp = fresh_dir("resident-atomic-")
    try:
        path = os.path.join(tmp, "memory.json")
        payloads = [{"version": "test", "writer": i,
                     "memories": [{"id": "M%05d" % k, "who": i} for k in range(300)]}
                    for i in range(WRITERS)]

        errors = []
        stop = threading.Event()

        def writer(idx):
            try:
                for _ in range(ROUNDS):
                    dump_json(path, payloads[idx], indent=2)
            except Exception as e:  # noqa: BLE001
                errors.append("writer %d: %s" % (idx, e))
            finally:
                stop.set()

        def reader():
            seen = 0
            while not stop.is_set() or seen < 50:
                if not os.path.exists(path):
                    time.sleep(0.001)
                    continue
                try:
                    obj = load_json(path, None)
                    ok = any(obj == p for p in payloads)
                    if not ok:
                        errors.append("读到了非完整内容（writer 匹配失败）")
                        return
                except Exception as e:  # noqa: BLE001
                    errors.append("读到坏 JSON: %s: %s" % (type(e).__name__, e))
                    return
                seen += 1
            return

        threads = [threading.Thread(target=writer, args=(i,)) for i in range(WRITERS)]
        readers = [threading.Thread(target=reader) for _ in range(3)]
        for t in threads + readers:
            t.start()
        for t in threads:
            t.join(timeout=20)
        stop.set()
        # 写完后读者可能仍在跑，等它们自己退出
        time.sleep(0.05)
        for r in readers:
            r.join(timeout=5)

        s.check("%d 写者 × %d 轮，无异常" % (WRITERS, ROUNDS), not errors,
                "；".join(errors[:3]))
        final = load_json(path, None)
        s.check("最终文件是某个完整写入（不是半截）", any(final == p for p in payloads))
        leftovers = [n for n in os.listdir(tmp) if n.endswith(".tmp")]
        s.check("没有遗留 .tmp 文件", not leftovers, "、".join(leftovers[:5]))

        # 单线程基本行为
        dump_json(path, {"a": 1})
        s.check("普通写入可读回", load_json(path) == {"a": 1})
    finally:
        cleanup(tmp)

    return s.done()


if __name__ == "__main__":
    sys.exit(main())
