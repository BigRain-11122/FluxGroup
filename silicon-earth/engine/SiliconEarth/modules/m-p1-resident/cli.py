#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""m-p1-resident · 唯一入口

  python modules/m-p1-resident/cli.py show P0101    看一个人（身份/记忆/关系/今天该做什么）
  python modules/m-p1-resident/cli.py next P0101    只输出今天最该做的一件事
  python modules/m-p1-resident/cli.py list [N]      列人（默认前 50；--all 看全量）
  python modules/m-p1-resident/cli.py stats         世界人口/记忆/关系总账

  python modules/m-p1-resident/cli.py derive        从事件流重建记忆
  python modules/m-p1-resident/cli.py behavior --day <day> [--out <文件.json>]
                                                    为全体居民产出当日 intent（派生，不进 git）
                                                    --out 指到临时目录可用于测试，默认写 data/behavior/
  python modules/m-p1-resident/cli.py bonds         从事件流重建关系
  python modules/m-p1-resident/cli.py merge         分区文件 → people.json
  python modules/m-p1-resident/cli.py split         people.json → 分区文件
  python modules/m-p1-resident/cli.py import [--apply]   接入 BigLife 户籍
  python modules/m-p1-resident/cli.py gen [--apply]      按规模补人
  python modules/m-p1-resident/cli.py wave2 [--apply]    世代/谱系/来历
  python modules/m-p1-resident/cli.py life [--apply]     硅基七面重塑
  python modules/m-p1-resident/cli.py powers [--apply]   编入势力
  python modules/m-p1-resident/cli.py coverage [--min 30]
  python modules/m-p1-resident/cli.py grow [--target 30] [--max-days 400]
  python modules/m-p1-resident/cli.py migrate-needs --ratio 0.10 [--plan-out 文件]
                                                    清空部分居民 needs 让兜底可达（T8）
                                                    默认预演不写盘；写盘要 --apply --yes（须人工批准）
  python modules/m-p1-resident/cli.py migrate-needs --revert
                                                    就地回滚：needs 从 needs_orig 恢复（同样默认预演）
  python modules/m-p1-resident/cli.py selftest      本模块自检（交付前必跑）
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))

import agent  # noqa: E402
import bonds as bonds_mod  # noqa: E402
import memory as memory_mod  # noqa: E402
import migrate_needs  # noqa: E402
from census import assign_powers, coverage, gen_residents, gen_silicon_life  # noqa: E402
from census import gen_wave2, grow, import_census, parts, rename_orgs  # noqa: E402

HELP = __doc__


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(HELP)
        return 0 if argv else 2

    cmd, rest = argv[0], argv[1:]

    if cmd == "show" and rest:
        return agent.show(rest[0])
    if cmd == "next" and rest:
        people, memories, bonds, _ = agent.load_all()
        person = agent._who(people, rest[0])
        if not person:
            print("✗ 没有这个人 %s" % rest[0])
            return 1
        print(agent.next_action(person, memories, bonds, people)["text"])
        return 0
    if cmd == "list":
        if "--all" in rest:
            return agent.list_people(all_people=True)
        n = [a for a in rest if a.isdigit()]
        return agent.list_people(int(n[0]) if n else agent.LIST_DEFAULT_LIMIT)
    if cmd == "stats":
        return agent.stats()
    if cmd == "derive":
        # --out X.json：记忆写 X.json，关系自动写 X.bonds.json（同一 --out 双写会互相覆盖）
        m_argv, b_argv = list(rest), list(rest)
        if "--out" in rest:
            base = rest[rest.index("--out") + 1]
            b_argv[rest.index("--out") + 1] = base[:-5] + ".bonds.json"
        rc1 = memory_mod.main(m_argv)
        rc2 = bonds_mod.main(b_argv)
        return rc1 or rc2
    if cmd == "behavior":
        import behavior as behavior_mod
        return behavior_mod.main(rest)
    if cmd == "bonds":
        return bonds_mod.main(rest)
    if cmd == "merge":
        return parts.merge(rest)
    if cmd == "split":
        return parts.split(rest)
    if cmd == "import":
        return import_census.run(rest)
    if cmd == "gen":
        return gen_residents.main(rest)
    if cmd == "wave2":
        return gen_wave2.main(rest)
    if cmd == "life":
        return gen_silicon_life.main(rest)
    if cmd == "powers":
        return assign_powers.run(rest)
    if cmd == "coverage":
        return coverage.run(rest)
    if cmd == "grow":
        return grow.run(rest)
    if cmd == "migrate-needs":
        return migrate_needs.run(rest)
    if cmd == "rename-orgs":
        return rename_orgs.run(rest)
    if cmd == "selftest":
        import runpy
        return runpy.run_path(os.path.join(HERE, "tests", "selftest.py"), run_name="__main__") or 0

    print("✗ 不认识的命令：%s\n" % cmd + HELP)
    return 2


if __name__ == "__main__":
    sys.exit(main())
