#!/usr/bin/env python3
"""plan_check.py - 校验 PLAN.json（模块级并行计划）是否自洽。

只读不写。退出码：0 全绿；1 有告警；2 有错误（必须修）。

与 v1 的区别：v1 把多个模块捆成"分区"共用一个 owner，违背"一模块一 owner"；
v2 改为模块级，新增"在飞上限"与"机器必须在线"两条硬约束。

校验项：
  1. PLAN 覆盖且只覆盖 modules/m-*/ 实际存在的模块
  2. 同一模块不得登记两次
  3. 退役模块 owner 必须空、不得声明 writes；在役模块必须有 owner 与 machine
  4. 任意两个在役模块的写集不得相交（一个路径只能有一个写者）
  5. 在飞（in_flight）数量不得超过 limits.in_flight_max
  6. 在飞模块所在机器必须 online
  7. 同一台机器不得同时有两个在飞模块
  8. depends_on 必须存在、无环；在飞的模块其依赖必须已 usable/stable 或已退役

用法：python tools/plan_check.py
"""
import glob
import json
import os
import posixpath
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN = os.path.join(ROOT, 'PLAN.json')
MODDIR = os.path.join(ROOT, 'modules')

errors = []
warns = []


def load_modules():
    out = {}
    for md in sorted(glob.glob(os.path.join(MODDIR, 'm-*', 'module.json'))):
        mid = os.path.basename(os.path.dirname(md))
        try:
            with open(md, encoding='utf-8') as f:
                meta = json.load(f)
        except Exception as e:                                    # noqa: BLE001
            errors.append('%s: module.json 解析失败 %s' % (mid, e))
            continue
        out[mid] = {
            'status': meta.get('status') or 'empty',
            'writes': [w.replace('\\', '/') for w in (meta.get('writes') or [])],
        }
    return out


def overlap(a, b):
    a, b = (posixpath.normpath(path.replace('\\', '/')).casefold() for path in (a, b))
    return a == b or a.startswith(b + '/') or b.startswith(a + '/')


def has_cycle(nodes, deps):
    color = {}

    def dfs(n):
        color[n] = 1
        for d in deps.get(n, []):
            if color.get(d) == 1:
                return True
            if color.get(d) is None and d in nodes and dfs(d):
                return True
        color[n] = 2
        return False

    for n in nodes:
        if color.get(n) is None and dfs(n):
            return True
    return False


def selftest():
    """纯逻辑负控：路径重叠 2 条 + 依赖环 2 条。"""
    ok = True
    def expect(n, c):
        nonlocal ok
        if not c:
            ok = False
            print("  ✗ " + n)
    expect("父子路径应重叠", overlap("a", "a/b"))
    expect("兄弟路径不应重叠", not overlap("a", "b"))
    expect("依赖环必红", has_cycle(["a", "b"], {"a": ["b"], "b": ["a"]}))
    expect("无环应通过", not has_cycle(["a", "b"], {"a": ["b"], "b": []}))
    print("SELFTEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 2


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只取退出码")
    ap.add_argument("--selftest", action="store_true", help="纯逻辑负控")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if not os.path.exists(PLAN):
        print('缺少 PLAN.json')
        return 2
    with open(PLAN, encoding='utf-8') as f:
        plan = json.load(f)

    mods = load_modules()
    rows = plan.get('modules', [])
    machines = {m['name']: m for m in plan.get('machines', [])}
    limit = (plan.get('limits') or {}).get('in_flight_max', 4)

    seen = {}
    for r in rows:
        mid = r.get('id')
        if mid in seen:
            errors.append('模块重复登记：%s' % mid)
        seen[mid] = r
        if mid not in mods:
            errors.append('PLAN 登记了不存在的模块：%s' % mid)

    for mid in mods:
        if mid not in seen:
            errors.append('模块没进 PLAN：%s' % mid)

    # 3 owner / machine / retired
    for mid, r in seen.items():
        if r.get('retired') or r.get('state') == 'retired':
            if r.get('owner'):
                errors.append('退役模块不该有 owner：%s' % mid)
            if (mods.get(mid, {}).get('writes') or []):
                errors.append('退役模块仍声明 writes：%s' % mid)
            continue
        if not r.get('owner'):
            errors.append('在役模块没有 owner：%s' % mid)
        if not r.get('machine'):
            errors.append('在役模块没有 machine：%s' % mid)
        elif r['machine'] not in machines:
            errors.append('%s 的 machine 不在 machines 名单：%s' % (mid, r['machine']))

    # 4 写集互不相交（全体在役）
    live = [(mid, r) for mid, r in seen.items()
            if not (r.get('retired') or r.get('state') == 'retired')]
    for i in range(len(live)):
        for j in range(i + 1, len(live)):
            a_id, a = live[i]
            b_id, b = live[j]
            for wa in mods.get(a_id, {}).get('writes') or []:
                for wb in mods.get(b_id, {}).get('writes') or []:
                    if overlap(wa, wb):
                        errors.append('写集相交：%s 与 %s 都写 %s / %s'
                                      % (a_id, b_id, wa, wb))

    # 5/6/7 在飞约束
    flying = [(mid, r) for mid, r in live if r.get('state') == 'in_flight']
    if len(flying) > limit:
        errors.append('在飞模块 %d 个，超过上限 %d' % (len(flying), limit))
    by_machine = {}
    for mid, r in flying:
        mname = r.get('machine')
        by_machine.setdefault(mname, []).append(mid)
        m = machines.get(mname)
        if m and not m.get('online'):
            errors.append('在飞模块 %s 所在机器离线：%s' % (mid, mname))
    for mname, mids in by_machine.items():
        if len(mids) > 1:
            errors.append('同一台机器同时有多个在飞模块：%s -> %s' % (mname, mids))

    # 8 依赖
    deps = {mid: list(r.get('depends_on') or []) for mid, r in seen.items()}
    for mid, ds in deps.items():
        for d in ds:
            if d not in seen:
                errors.append('%s 依赖不存在的模块：%s' % (mid, d))
    if has_cycle(set(seen), deps):
        errors.append('depends_on 存在环')
    ok_status = ('usable', 'stable')
    for mid, r in flying:
        for d in deps.get(mid, []):
            st = mods.get(d, {}).get('status')
            if st not in ok_status:
                warns.append('在飞模块 %s 的依赖 %s 还是 %s，可能需要先做依赖' % (mid, d, st))

    # 汇总
    print('模块=%d  在飞=%d/%d  机器=%d' % (len(mods), len(flying), limit, len(machines)))
    for w in warns:
        print('[WARN]  ' + w)
    for e in errors:
        print('[ERROR] ' + e)
    if errors:
        print('结论：不通过（%d 错 / %d 警）' % (len(errors), len(warns)))
        return 2
    if warns:
        print('结论：通过但有告警（%d）' % len(warns))
        return 1
    print('结论：通过')
    return 0


if __name__ == '__main__':
    sys.exit(main())
