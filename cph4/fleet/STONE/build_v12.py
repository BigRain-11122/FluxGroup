# -*- coding: utf-8 -*-
"""v12 装配：以 v11.1 结构骨架（52有脸镜）+ 8个新烧镜（注视链/演唱/意境）+ 港台 MV 导演空镜法。
阶段替换：按 V12-SHOTLIST 把新镜插到注视链关键位；xfade 真叠化（废块尾延律同源取帧）；
段级调色（现代5246冷/古代5279暖）；音轨copy。时长守恒 234.25±0.1。
"""
import os, subprocess, json

FF=r'C:\Program Files\ffmpeg\bin\ffmpeg.exe'
FP=r'C:\Program Files\ffmpeg\bin\ffprobe.exe'
ROOT=r'K:\Fluxgroup\FluxGroup'
SRC=os.path.join(ROOT,'media','mv-album-001-jay','v11','STONE-v11-768p.mp4')
ORIG=os.path.join(ROOT,'media','mv0001-handover','deliverable','石刻之约-全片-v1-master.mp4')
CLIPS=os.path.join(ROOT,'media','mv-album-001-jay','v12','clips')
OUT=os.path.join(ROOT,'media','mv-album-001-jay','v12','STONE-v12-768p.mp4')
TMP=os.path.join(ROOT,'media','mv-album-001-jay','v12','tmp')
os.makedirs(TMP,exist_ok=True)
TOTAL=234.25

# 新镜替换表（V12-SHOTLIST）：clip -> (v11 时间线起点, 目标段长, 档, 角色)
# SING1-4 插四副歌前半；GAZE_HER/HIM 插主歌1注视链[1][2]；TOUCH_HAND 插副歌4；WIDE_MUSEUM 插段界大场面
REPLACE=[
 ('v12_GAZE_HER.mp4', 31.125, 4.5, '5246', '注视链[1]她看碑'),
 ('v12_GAZE_HIM.mp4',  35.625, 4.5, '5246', '注视链[2]我看她'),
 ('v12_SING1.mp4',     77.250, 4.5, '5279', '副歌1演唱镜'),
 ('v12_SING2.mp4',    141.417, 4.5, '5279', '副歌2演唱镜'),
 ('v12_SING3.mp4',    187.260, 4.5, '5279', '副歌3演唱镜/重演'),
 ('v12_SING4.mp4',    205.100, 4.5, '5279', '副歌4演唱镜'),
 ('v12_TOUCH_HAND.mp4',211.292, 3.0, '5279', '手贴玻璃刻痕重合'),
 ('v12_WIDE_MUSEUM.mp4',61.792, 4.0, '5246', '大场面横移'),
]
GRADE={
 '5279':"eq=contrast=1.02:saturation=1.04,curves=all='0/0.072 0.25/0.28 0.5/0.52 0.78/0.79 1/0.96',colorbalance=rm=0.10:gm=0.02:bm=-0.13:rh=0.02:bh=-0.02:pl=1",
 '5246':"eq=contrast=1.01:saturation=1.00,curves=all='0/0.066 0.25/0.27 0.5/0.52 0.78/0.79 1/0.965',colorbalance=rm=-0.06:gm=0.00:bm=0.10:rh=-0.02:bh=0.03:pl=1",
}
# 9 点 xfade（V11-GRADE §5.2）；真叠化：offset=锚点，两侧取不同源帧（A到锚点/B从锚点起）
XFS=[('XF1',38.42,0.40,'fade'),('XF2',40.02,0.40,'fade'),('XF3',47.50,1.00,'fade'),
     ('XF4',80.18,0.60,'hblur'),('XF5',102.88,0.60,'fade'),('XF6',110.52,1.40,'fade'),
     ('XF7',131.72,0.50,'hblur'),('XF8',187.26,0.90,'fade'),('XF9',219.84,1.20,'fade')]

def run(c,t=1800):
    r=subprocess.run(c,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=t)
    if r.returncode!=0: print('ERR',r.returncode,(r.stderr or '')[-500:],flush=True)
    return r
def dur(p):
    r=run([FP,'-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',p])
    try: return float(r.stdout.strip())
    except: return 0.0
def nframes(p):
    r=run([FP,'-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','default=nw=1:nk=1',p])
    try: return int(r.stdout.strip())
    except: return 0

def norm_clip(path,d,grade,dst):
    target=int(round(d*24)); src=nframes(path) or max(1,int(dur(path)*24))
    ratio=target/float(src)
    vf='setpts=%.6f*PTS,fps=24,scale=1344:768,setsar=1,%s'%(ratio,GRADE[grade])
    run([FF,'-y','-v','error','-i',path,'-vf',vf,'-frames:v',str(target),'-an',
         '-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p',dst])
    real=nframes(dst)
    if abs(real-target)>2: raise SystemExit('norm fail %s %d/%d'%(path,real,target))
    return dst

def build_base():
    reps=sorted([(s,d,c,g) for c,s,d,g,_ in REPLACE])
    segs=[]; cursor=0.0
    for s,d,c,g in reps:
        if s>cursor+0.01: segs.append(('src',cursor,s-cursor,None))
        segs.append(('clip',os.path.join(CLIPS,c),d,g)); cursor=s+d
    if cursor<TOTAL-0.01: segs.append(('src',cursor,TOTAL-cursor,None))
    paths=[]
    for i,seg in enumerate(segs):
        p=os.path.join(TMP,'v12_seg_%02d.mp4'%i)
        if seg[0]=='src':
            s,d=seg[1],seg[2]
            run([FF,'-y','-v','error','-ss','%.3f'%s,'-t','%.3f'%d,'-i',SRC,
                 '-vf','scale=1344:768,fps=24,setsar=1','-frames:v',str(int(round(d*24))),'-an',
                 '-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p',p])
        else: norm_clip(seg[1],seg[2],seg[3],p)
        if not os.path.isfile(p): raise SystemExit('seg fail %d'%i)
        paths.append(p)
    lst=os.path.join(TMP,'v12_concat.txt')
    with open(lst,'w',encoding='utf-8') as f: f.write(''.join("file '%s'\n"%x.replace('\\','/') for x in paths))
    base=os.path.join(TMP,'v12_base.mp4')
    run([FF,'-y','-v','error','-f','concat','-safe','0','-i',lst,'-c','copy',base])
    bd=dur(base)
    print('BASE %.4f (target %.2f)'%(bd,TOTAL),flush=True)
    if abs(bd-TOTAL)>0.15: raise SystemExit('BASE 时长不守恒')
    return base

def assemble_xfade(base):
    # 真叠化：A 取到锚点、B 从锚点起；每块用 tpad 尾延 D 给过渡（但两侧源不同：A尾是前镜、B头是后镜）
    # 简化可靠版：块 k = [cut[k], cut[k+1]]，各块 -ss/-t 独立取（源不同），xfade offset = running - D
    anchors=[x[1] for x in XFS]; Ds=[x[2] for x in XFS]
    cuts=[0.0]+anchors+[TOTAL]
    lens=[cuts[i+1]-cuts[i] for i in range(10)]
    # 用 tpad 在每块尾补 D（定格自身末帧），让 xfade 有混合区；offset=累计输出-D
    cmd=[FF,'-y','-v','error']
    parts=[]
    for i in range(10):
        # filter_complex 内 trim+tpad，避免逐输入 -vf 在 fc 模式失效
        parts.append((cuts[i],cuts[i+1],Ds[i] if i<9 else 0.0))
    cmd += ['-i',base]
    fc=[]; prev='0:v'
    for i,(s,e,d) in enumerate(parts):
        lab='[c%d]'%i
        tail=',tpad=stop_mode=clone:stop_duration=%.3f'%d if d else ''
        fc.append('[0:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,fps=24%s%s'%(s,e,tail,lab))
    # 链式 xfade：用 parts 时长+尾延算 offset
    seg_len=[(e-s)+(Ds[i] if i<9 else 0) for i,(s,e,d) in enumerate(parts)]
    running=seg_len[0]
    for k,(xfid,t,d,tr) in enumerate(XFS):
        out='[v%d]'%k
        offset=running-d
        fc.append('%s[c%d]xfade=transition=%s:duration=%.3f:offset=%.3f%s'%(prev,k+1,tr,d,offset,out))
        running=running+seg_len[k+1]-d
        prev=out
    cmd += ['-filter_complex',';'.join(fc),'-map',prev,'-i',ORIG,'-map','10:a',
            '-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-c:a','copy',OUT]
    r=run(cmd,3600)
    if r.returncode!=0: raise SystemExit('xfade fail')
    fd=dur(OUT)
    print('FINAL %.4f (target %.2f)'%(fd,TOTAL),flush=True)
    if abs(fd-TOTAL)>0.15: raise SystemExit('FINAL 时长不守恒')

def main():
    missing=[c for c,*_ in REPLACE if not os.path.isfile(os.path.join(CLIPS,c)) or os.path.getsize(os.path.join(CLIPS,c))<100000]
    if missing: raise SystemExit('MISSING: '+','.join(missing))
    print('[1/2] 段替换',flush=True); base=build_base()
    print('[2/2] xfade+音轨',flush=True); assemble_xfade(base)
    print('OUT',OUT,os.path.getsize(OUT) if os.path.isfile(OUT) else 0,flush=True)

if __name__=='__main__': main()
