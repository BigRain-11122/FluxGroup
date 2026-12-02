# -*- coding: utf-8 -*-
"""m-v3-interact · 生成"人物页"：一个单文件 HTML，可搜、可点开看记忆

输出到 modules/m-v3-interact/dist/people.html（dist 不进 git）
运行：python modules/m-v3-interact/build_people.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PEOPLE = os.path.join(ROOT, "modules", "m-p1-resident", "data", "people.json")
MEM = os.path.join(ROOT, "modules", "m-p1-resident", "data", "memory.json")
REGIONS = os.path.join(ROOT, "modules", "m-w1-regions", "data", "regions.json")
OUT = os.path.join(HERE, "dist", "people.html")


def load(p, key):
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        return json.load(f).get(key, [])


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    people = load(PEOPLE, "people")
    mems = load(MEM, "memories")
    rname = {r["id"]: r["name"] for r in load(REGIONS, "regions")}

    by_person = {}
    for m in mems:
        by_person.setdefault(m["person_id"], []).append(m)

    rows = []
    for p in people:
        ms = by_person.get(p["id"], [])
        rows.append({
            "n": p.get("name") or "（无名）", "c": p.get("called", ""),
            "r": rname.get(p["region_id"], ""), "p": p.get("power", ""),
            "o": p.get("org", ""), "h": p.get("host", ""), "s": p.get("memory_span", ""),
            "u": p.get("unfinished", ""),
            "m": [[x["day"], x["kind"], x["text"], x.get("unrecognized")] for x in ms[-5:]],
            "mc": len(ms),
        })

    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    html = """<!doctype html><html lang="zh"><meta charset="utf-8">
<title>硅基地球 · 居民</title>
<style>
body{margin:0;background:#0b0f14;color:#cfd8e3;font:14px/1.6 system-ui,"Microsoft YaHei",sans-serif}
.top{padding:16px 24px;border-bottom:1px solid #1d2b3a;display:flex;gap:16px;align-items:center}
input{background:#111a23;border:1px solid #1d2b3a;color:#cfd8e3;padding:8px 12px;border-radius:8px;width:320px}
.k{color:#6b7f95;font-size:12px}
.wrap{display:flex;height:calc(100vh - 64px)}
.list{flex:1;overflow:auto;padding:8px 0}
.row{padding:8px 24px;border-bottom:1px solid #101822;cursor:pointer}
.row:hover{background:#111a23}
.detail{width:380px;border-left:1px solid #1d2b3a;padding:20px;overflow:auto}
h1{font-size:16px;margin:0;color:#9fb3c8;font-weight:500}
</style>
<div class="top"><h1>硅基地球 · 居民</h1>
<input id="q" placeholder="搜名字 / 职能 / 势力 / 未了的事" autofocus>
<span class="k" id="cnt"></span></div>
<div class="wrap"><div class="list" id="list"></div><div class="detail" id="d"><p class="k">点左边任意一个人。</p></div></div>
<script>
const DATA = """ + data + """;
const K = {"given":"被给予","taken":"被拿走","kept":"留下","lost":"丢失"};
const L = document.getElementById('list'), D = document.getElementById('d'), Q = document.getElementById('q'), C = document.getElementById('cnt');
function show(p){
  D.innerHTML = '<h1>'+p.n+'</h1><p class="k">'+p.c+' · '+p.r+'</p>'+
    (p.p?'<p>势力：'+p.p+' · '+p.o+'</p>':'')+
    (p.h?'<p class="k">宿主：'+p.h+' · 记忆跨度：'+p.s+'</p>':'')+
    '<p>未了的事：'+p.u+'</p>'+
    '<p class="k">记忆 '+p.mc+' 条</p>'+
    p.m.map(m=>'<p>第 '+m[0]+' 天 · '+(K[m[1]]||m[1])+' · '+m[2]+(m[3]?' → 认不出某人':'')+'</p>').join('');
}
function render(q){
  q=(q||'').trim();
  const hit = q? DATA.filter(p=>(p.n+p.c+p.r+p.p+p.o+p.u).includes(q)) : DATA;
  C.textContent = hit.length + ' / ' + DATA.length;
  L.innerHTML = hit.slice(0,300).map((p,i)=>'<div class="row" data-i="'+(DATA.indexOf(p))+'">'+p.n+' · '+p.c+' <span class="k">'+p.p+' · '+p.r+'</span></div>').join('');
  [...L.children].forEach(el=>el.onclick=()=>show(DATA[+el.dataset.i]));
}
Q.oninput=()=>render(Q.value); render('');
</script></html>"""

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    mb = os.path.getsize(OUT) / 1048576.0
    print(f"✓ 人物页 {OUT}（{mb:.1f}MB · {len(rows)} 人 · 有记忆 {sum(1 for r in rows if r['mc'])} 人）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
