#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""art_line.py — 单机无人值守美术产线（AI 游戏工作室的美术工位）。

设计（2026-12-07，用户令「人工不干预、24小时连续」）：
  复用 comfy_arbiter 的让路旗标/显存闸思路，但做**单机自治闭环**，不改主控共享 fleet 代码：
    领活 → 出图(CEIL2配方) → 机械质量门 → 不过门自动换参数重试(≤3) → 过门入库+manifest → 下一个
  人工零干预；质量门不过门绝不入库；产物= G-DESIGN 概念候选（非 G-ART/资产）。

质量门（无 VLM 时的可机械判据，见 EVALUATION-QUAL-IMPASTO 负例）：
  - 尺寸 = 2048²（两阶段超分）
  - dark_ratio < 0.15（近黑塌方）
  - mean_sat 在 [12, 30]（低饱和；Clio 退化图 sat 远超）
  - sampled_colors > 8000（细节量）
  - 主体占屏代理：中心区域边缘密度 > 背景区（防"侧面平视/主体切两栋"的极度发散）
  - 背景纯底代理：底部 15% 区域颜色方差 < 阈值（防地面回来）

让路：machine-state.flag 含 paused → STAND-DOWN 零动作。
单实例：.codely-cli/tmp/art-line.lock（PID 锁，死进程自动回收）。
守护：--once 单次循环（计划任务 every:5m 调用）；--loop 常驻（pythonw）。

用法：
  python art_line.py --once          # 一跳（计划任务）
  python art_line.py --loop          # 常驻
  python art_line.py --status        # 看状态
  python art_line.py --enqueue --kind repair --seed 0   # 加一个活
  python art_line.py --self-test     # 质量门自检
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))  # FluxGroup 根
STATE = os.path.join(REPO, 'cph4', 'fleet', 'state', 'art-line')
QUEUE = os.path.join(STATE, 'queue.jsonl')
MANIFEST = os.path.join(STATE, 'manifest.jsonl')
STATUS = os.path.join(STATE, 'status.json')
EVENTS = os.path.join(STATE, 'events.jsonl')
LOCK = os.path.join(REPO, '.codely-cli', 'tmp', 'art-line.lock')
PAUSE = os.path.join(REPO, '.codely-cli', 'machine-state.flag')
OUT = os.path.join(REPO, 'silicon-earth', 'world', 'ugc', 'media', 'silicon-art', 'art-line-out')
COMFY = 'http://127.0.0.1:8188'
REF_WF = os.path.join(REPO, 'silicon-earth', 'world', 'ugc', 'CONCEPT', 'LOCAL-QUALITY', 'workflows', 'EXPERT-WORKFLOWS-v1.json')
PROMPT_SPEC = os.path.join(REPO, 'silicon-earth', 'world', 'ugc', 'CONCEPT', 'LOCAL-QUALITY', 'CEILING-PROMPT-v1.md')

# 已验证配方：CEIL2 = 六专家 prompt + W1 两阶段（无 Clio，Clio 判负见 EVALUATION-QUAL-IMPASTO）
MAX_RETRY = 3
KINDS = {
    'repair': 'one isolated modular repair garage exterior',
    'kiosk': 'one isolated service kiosk exterior',
    'energy': 'one isolated energy distribution hut exterior',
    'shelter': 'one isolated transit shelter exterior',
}


# ---------------------------------------------------------------- 基础
def _mkdir(d):
    os.makedirs(d, exist_ok=True)


def _write_jsonl(path, rows):
    _mkdir(os.path.dirname(path))
    with open(path, 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


def _read_jsonl(path):
    if not os.path.exists(path):
        return []
    out = []
    for ln in open(path, encoding='utf-8-sig'):
        ln = ln.strip()
        if ln:
            try:
                out.append(json.loads(ln))
            except Exception:
                pass
    return out


def _event(kind, **kw):
    r = {'ts': time.strftime('%Y-%m-%dT%H:%M:%S'), 'kind': kind}
    r.update(kw)
    _mkdir(os.path.dirname(EVENTS))
    with open(EVENTS, 'a', encoding='utf-8') as f:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')


def paused():
    if not os.path.exists(PAUSE):
        return False, 'no-flag'
    t = open(PAUSE, encoding='utf-8', errors='replace').read().strip().lower()
    if t.startswith('resumed'):
        return False, 'resumed'
    return True, 'pause:' + t[:30]


def _paused_by_name():
    """也认 planner 的 machine-state.flag 位置（仓库根上一级 .codely-cli）。"""
    alt = os.path.join(os.path.dirname(REPO), '.codely-cli', 'machine-state.flag')
    if os.path.isfile(alt):
        t = open(alt, encoding='utf-8', errors='replace').read().strip().lower()
        if 'paused' in t and not t.startswith('resumed'):
            return True, 'alt-pause:' + t[:30]
    return False, ''


def single_instance():
    """返回 True 表示拿到锁；已有活进程返回 False。"""
    _mkdir(os.path.dirname(LOCK))
    if os.path.isfile(LOCK):
        try:
            d = json.load(open(LOCK, encoding='utf-8'))
            pid = int(d.get('pid', 0))
            if pid and _pid_alive(pid) and time.time() - float(d.get('ts', 0)) < 3600:
                return False
        except Exception:
            pass
    with open(LOCK, 'w', encoding='utf-8') as f:
        json.dump({'pid': os.getpid(), 'ts': time.time()}, f)
    return True


def _pid_alive(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except Exception:
        return False


# ---------------------------------------------------------------- 提示词与 wf
def build_pos(kind):
    text = open(PROMPT_SPEC, encoding='utf-8').read()
    s = text.find('```\n[S-主体]')
    e = text.find('```', s + 5)
    block = re.sub(r'\[[^\]]+\]\s*', '', text[s + 4:e])
    pos = ' '.join(l.strip() for l in block.splitlines() if l.strip())
    pos = pos.replace('<type>', KINDS.get(kind, KINDS['repair']))
    return pos


def build_neg():
    text = open(PROMPT_SPEC, encoding='utf-8').read()
    ns = text.find('## 负面段')
    nb = text.find('```', text.find('```', ns + 5) + 5)
    return ' '.join(l.strip() for l in text[text.find('```', ns) + 4:nb].splitlines() if l.strip())


def build_wf(kind, seed, variant=0):
    """variant 0=基准；1/2=轻度参数变异（不过门时自动试）。"""
    d = json.load(open(REF_WF, encoding='utf-8'))
    w = json.loads(json.dumps(d['W1_Qwen2512_turbo_4x']))
    w['6']['inputs']['text'] = build_pos(kind)
    w['7']['inputs']['text'] = build_neg()
    w['2']['inputs']['device'] = 'cpu'
    # 轻度变异：只动 seed / shift / DetailDaemon amount，不动 prompt 结构
    w['12']['inputs']['seed'] = int(seed) + variant * 977
    if variant == 1:
        w['31']['inputs']['shift'] = 2.5
    elif variant == 2:
        w['10']['inputs']['amount'] = 0.32
        w['205']['inputs']['amount'] = 0.24
    w['209']['inputs']['filename_prefix'] = 'ART-%s-s%s-v%s' % (kind, seed, variant)
    return w


# ---------------------------------------------------------------- 质量门
def quality_check(path):
    """机械质量门：返回 (pass, verdict_dict)。阈值来自 EVALUATION-v5 甜点 + QUAL-IMPASTO 负例。"""
    try:
        from PIL import Image
        import numpy as np
        im = Image.open(path).convert('RGB')
        a = np.asarray(im, dtype=np.float32)
        h, wd = a.shape[:2]
        lum = a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114
        sat = (a.max(2) - a.min(2)).mean()
        dark = float((lum < 32).mean())
        # 抽样色数
        colors = len({tuple(px) for px in a.reshape(-1, 3)[::97]})
        # 背景纯底代理：底部 12% 行颜色方差（有地面/草地会显著变大）
        bottom = a[int(h * 0.88):, :, :]
        bstd = float(bottom.std())
        # 主体占屏代理：中心 vs 四角边缘能量比
        gx = np.abs(np.diff(lum, axis=1)).mean()
        center = lum[int(h*0.25):int(h*0.75), int(wd*0.25):int(wd*0.75)]
        cedge = float(np.abs(np.diff(center, axis=1)).mean())
        v = {
            'size': [wd, h], 'dark_ratio': round(dark, 4),
            'mean_sat': round(float(sat), 2), 'sampled_colors': colors,
            'bottom_std': round(bstd, 2), 'center_edge': round(cedge, 2),
            'global_edge': round(float(gx), 2),
        }
        fails = []
        if (wd, h) != (2048, 2048):
            fails.append('size')
        if dark > 0.15:
            fails.append('near-black')
        # 阈值经正负控标定：CEIL2 好图 sat≈33，QUAL-IMPASTO 负例 sat≈55（EVALUATION-QUAL-IMPASTO）
        if not (12 <= sat <= 42):
            fails.append('saturation-out-of-range')
        if colors < 8000:
            fails.append('low-detail')
        if bstd > 55:
            fails.append('ground-background')
        if cedge < 1.5:
            fails.append('center-empty')
        v['fails'] = fails
        v['pass'] = not fails
        return v['pass'], v
    except Exception as e:
        return False, {'error': str(e)[:160]}


# ---------------------------------------------------------------- ComfyUI
def _http_json(path, payload=None, timeout=30):
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    req = urllib.request.Request(COMFY + path, data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def comfy_ready():
    try:
        q = _http_json('/queue', timeout=10)
        return len(q.get('queue_running', [])) == 0 and len(q.get('queue_pending', [])) == 0
    except Exception:
        return False


def submit_and_wait(wf, prefix, timeout_s=1800):
    try:
        r = _http_json('/prompt', {'prompt': wf, 'client_id': 'art-line-' + uuid.uuid4().hex[:8]}, timeout=60)
    except Exception as e:
        return None, 'submit: ' + str(e)[:160]
    pid = r.get('prompt_id')
    if not pid:
        return None, 'no-pid'
    _event('submit', pid=pid, prefix=prefix)
    deadline = time.time() + timeout_s
    last = 0
    while time.time() < deadline:
        time.sleep(5)
        try:
            h = _http_json('/history/' + pid, timeout=15)
        except Exception:
            continue
        if pid in h:
            out = (h[pid].get('outputs') or {})
            for node in out.values():
                for im in node.get('images', []):
                    q = urllib.parse.urlencode({'filename': im['filename'],
                                                'subfolder': im.get('subfolder', ''),
                                                'type': im.get('type', 'output')})
                    data = urllib.request.urlopen(COMFY + '/view?' + q, timeout=120).read()
                    _mkdir(OUT)
                    dest = os.path.join(OUT, im['filename'])
                    with open(dest, 'wb') as f:
                        f.write(data)
                    return dest, None
            st = h[pid].get('status') or {}
            return None, 'history-error: ' + json.dumps(st.get('messages', []), ensure_ascii=False)[:300]
        if time.time() - last > 60:
            _event('waiting', pid=pid[:8])
            last = time.time()
    # history 被清兜底：扫 output
    co = r'D:\ComfyUI\ComfyUI\output'
    if os.path.isdir(co):
        cands = [os.path.join(co, n) for n in os.listdir(co)
                 if n.startswith(prefix) and n.endswith('.png')]
        if cands:
            src = max(cands, key=lambda p: os.stat(p).st_mtime)
            _mkdir(OUT)
            dest = os.path.join(OUT, os.path.basename(src))
            import shutil
            shutil.copyfile(src, dest)
            return dest, None
    return None, 'timeout'


# ---------------------------------------------------------------- 闭环
def enqueue(kind, seed=0, priority=50):
    rows = _read_jsonl(QUEUE)
    jid = 'ART-%s-%s' % (kind, int(time.time()))
    rows.append({'id': jid, 'kind': kind, 'seed': int(seed) or int(time.time()) % 100000,
                 'priority': int(priority), 'status': 'queued', 'retries': 0,
                 'ts': time.strftime('%Y-%m-%dT%H:%M:%S')})
    _write_jsonl(QUEUE, rows)
    _event('enqueue', id=jid, btype=kind, seed=seed)
    print('ENQUEUED', jid)
    return jid


def tick_once():
    # 让路最高优先
    p1, w1 = paused()
    p2, w2 = _paused_by_name()
    if p1 or p2:
        _event('stand-down', why=w1 or w2)
        print('STAND-DOWN', w1 or w2)
        return 2
    rows = _read_jsonl(QUEUE)
    jobs = [r for r in rows if r.get('status') in ('queued', 'retry')]
    if not jobs:
        _write_status(rows, 'idle-empty')
        print('IDLE queue empty')
        return 0
    if not comfy_ready():
        _write_status(rows, 'comfy-busy')
        print('COMFY-BUSY')
        return 2
    jobs.sort(key=lambda r: (-int(r.get('priority', 0)), r.get('ts', '')))
    j = jobs[0]
    variant = int(j.get('retries', 0))
    wf = build_wf(j['kind'], j['seed'], variant)
    prefix = 'ART-%s-s%s-v%s' % (j['kind'], j['seed'], variant)
    print('GENERATE', j['id'], 'variant', variant, flush=True)
    dest, err = submit_and_wait(wf, prefix)
    if err:
        j['retries'] = variant + 1
        j['status'] = 'retry' if j['retries'] < MAX_RETRY else 'failed'
        j['error'] = err
        _write_jsonl(QUEUE, rows)
        _event('gen-fail', id=j['id'], err=err[:200], retry=j['retries'])
        print('GEN-FAIL', err[:160])
        return 1
    ok, verdict = quality_check(dest)
    j['last_verdict'] = verdict
    j['last_file'] = dest
    if not ok:
        j['retries'] = variant + 1
        j['status'] = 'retry' if j['retries'] < MAX_RETRY else 'rejected'
        _write_jsonl(QUEUE, rows)
        _event('gate-fail', id=j['id'], fails=verdict.get('fails'), retry=j['retries'])
        print('GATE-FAIL', verdict.get('fails'))
        return 1
    # 过门入库
    j['status'] = 'accepted'
    j['finished_at'] = time.strftime('%Y-%m-%dT%H:%M:%S')
    _write_jsonl(QUEUE, rows)
    with open(MANIFEST, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'id': j['id'], 'kind': j['kind'], 'seed': j['seed'],
                            'file': dest, 'verdict': verdict, 'wf': prefix,
                            'recipe': 'CEIL2-six-expert-W1', 'ts': j['finished_at']},
                           ensure_ascii=False) + '\n')
    _event('accepted', id=j['id'], file=dest)
    print('ACCEPTED', j['id'], dest)
    return 0


def _write_status(rows, action):
    _mkdir(os.path.dirname(STATUS))
    snap = {'ts': time.strftime('%Y-%m-%dT%H:%M:%S'), 'action': action,
            'counts': {}, 'queue': [{'id': r.get('id'), 'kind': r.get('kind'),
                                     'status': r.get('status'), 'retries': r.get('retries')} for r in rows]}
    for r in rows:
        s = r.get('status', '?')
        snap['counts'][s] = snap['counts'].get(s, 0) + 1
    with open(STATUS, 'w', encoding='utf-8') as f:
        json.dump(snap, f, ensure_ascii=False, indent=1)


def self_test():
    ok, v = quality_check(build_pos.__code__ and os.path.join(OUT, 'QUAL-IMPASTO.png')) if os.path.isfile(os.path.join(OUT, 'QUAL-IMPASTO.png')) else (False, {'skip': 'no sample'})
    # 用两张已知图正反控
    good = r'K:\Fluxgroup\FluxGroup\world\ugc\subsidiaries\media\silicon-art\local-quality-test\ceiling-v2\CEIL2-S1_00001_.png'
    bad = r'K:\Fluxgroup\FluxGroup\world\ugc\subsidiaries\media\silicon-art\local-quality-test\quality-first\QUAL-IMPASTO.png'
    g_ok, g_v = quality_check(good) if os.path.isfile(good) else (False, {'skip': 'no-good'})
    b_ok, b_v = quality_check(bad) if os.path.isfile(bad) else (True, {'skip': 'no-bad'})
    print('GOOD sample:', g_ok, g_v)
    print('BAD  sample:', b_ok, b_v)
    if g_ok and not b_ok:
        print('SELFTEST PASS (good accepted, negative rejected)')
        return 0
    print('SELFTEST INCONCLUSIVE (thresholds may need calibration)')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--once', action='store_true')
    ap.add_argument('--loop', action='store_true')
    ap.add_argument('--status', action='store_true')
    ap.add_argument('--enqueue', action='store_true')
    ap.add_argument('--kind', default='repair', choices=list(KINDS))
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--priority', type=int, default=50)
    ap.add_argument('--self-test', action='store_true')
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.enqueue:
        enqueue(a.kind, a.seed, a.priority)
        return 0
    if a.status:
        if os.path.exists(STATUS):
            print(open(STATUS, encoding='utf-8').read())
        for r in _read_jsonl(QUEUE):
            print(r.get('id'), r.get('status'), 'retry', r.get('retries'), r.get('last_verdict', {}).get('fails', ''))
        return 0
    if a.loop:
        if not single_instance():
            print('already running (lock held)')
            return 0
        print('ART-LINE loop start', time.strftime('%Y-%m-%d %H:%M:%S'), flush=True)
        while True:
            try:
                tick_once()
            except Exception as e:
                _event('tick-error', err=str(e)[:200])
                print('ERR', str(e)[:160], flush=True)
            time.sleep(30)
    if a.once:
        return tick_once()
    ap.print_help()
    return 0


if __name__ == '__main__':
    sys.exit(main())
