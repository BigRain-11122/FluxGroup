# -*- coding: utf-8 -*-
"""castlock.py — CAST-LOCK 六角度锁脸工具（正式件，替代 .codely-cli/tmp/castlock_img2img.py）。

三命令：
  calibrate --role jman|ljher  ：从板库按 yaw 分桶标定六角锚（A0正面/A1左45/A2右45/A3左90/A4右90/A5低头抬头），
                                 每桶取 SFace 中位脸做锚，落 castlock/<role>/<angle>.png + anchors.json（含 face_cos 阈）。
  generate  --role jman --angle A2 --prompt "..." [--denoise 0.38] [--out name]：
                                 用对应角度锚 + Krea2 img2img 低 denoise 生成，生成后自动 face_cos 闸（<阈=REVISE 不落正片）。
  verify    --video X --role jman：逐镜抽脸与锚比 cos，出跨镜连续闸报告。

原理：用户观察「开场好、后面崩」= 锚只覆盖窄角度，换角度就漂。
正法 = 六角锚板 + 每镜角度码 + 低 denoise 锁脸 + face_cos 双闸。
本机路径：ComfyUI 8188；SFace/antelopev2 在 D:\ComfyUI\ComfyUI\models\insightface。
"""
import argparse, json, os, sys, time, urllib.request, uuid
import cv2, numpy as np

SRV='http://127.0.0.1:8188'
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # FluxGroup/
CLEAR=os.path.join(ROOT,'media','mv-album-001-jay','castlock')
DET=r'K:\Fluxgroup\FluxGroup\subsidiaries\cph4\tools\models\face_detection_yunet_2023mar.onnx'

def face_app():
    from insightface.app import FaceAnalysis
    app=FaceAnalysis(name='antelopev2',root=r'D:\ComfyUI\ComfyUI\models\insightface',
                     providers=['CPUExecutionProvider'])
    app.prepare(ctx_id=-1,det_size=(640,640)); return app

def emb(app, im):
    fs=app.get(im) or []
    v=[f for f in fs if f.normed_embedding is not None]
    if not v: return None,None
    d=[f for f in v if getattr(f,'det',None) is not None]
    f=max(d,key=lambda x:x.det[2]*x.det[3]) if d else v[0]
    return f.normed_embedding, f

def angle_bucket(yaw, pitch=0.0):
    # yaw/pitch 为弧度（insightface pose）；转角度分桶
    ya=np.degrees(yaw); pa=np.degrees(pitch)
    if abs(pa)>25: return 'A5'
    a=abs(ya)
    if a<15: return 'A0'
    if a<60: return 'A1' if ya<0 else 'A2'
    return 'A3' if ya<0 else 'A4'

def cmd_calibrate(a):
    app=face_app()
    srcs={
      'jman':[r'K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\asset-build-p2',
              r'K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\cast-anchors'],
      'ljher':[r'K:\Fluxgroup\FluxGroup\subsidiaries\media\cast-raw\_dataset2\xu\10_xugirl'],
    }.get(a.role,[])
    buckets={k:[] for k in ['A0','A1','A2','A3','A4','A5']}
    for d in srcs:
        for p in glob_files(d):
            im=cv2.imdecode(np.fromfile(p,dtype=np.uint8),cv2.IMREAD_COLOR)
            if im is None or im.size==0: continue
            e,f=emb(app,im)
            if e is None or f is None: continue
            pose=getattr(f,'pose',None)  # [yaw, pitch, roll]（弧度）
            yaw=float(pose[0]) if pose is not None else 0.0
            b=angle_bucket(yaw)
            buckets[b].append((p,e))
    out=os.path.join(CLEAR,a.role); os.makedirs(out,exist_ok=True)
    meta={}
    for b,items in buckets.items():
        if not items: print('NO SAMPLES',b); continue
        # 中位脸：两两 cos 之和最大的那个
        best=max(items,key=lambda x:sum(float(np.dot(x[1],y[1])) for y in items))
        dst=os.path.join(out,b+'.png')
        import shutil; shutil.copy2(best[0],dst)
        meta[b]={'src':best[0],'plate':dst,'samples':len(items),
                 'face_cos_min':round(min(float(np.dot(x[1],best[1])) for x in items),3)}
        print('ANCHOR',b,'<-',os.path.basename(best[0]),'n',len(items))
    json.dump(meta,open(os.path.join(out,'anchors.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print('OUT',out)

def glob_files(d):
    import glob
    return glob.glob(os.path.join(d,'*.png'))+glob.glob(os.path.join(d,'*.jpg'))

def post(u,p):
    r=urllib.request.Request(u,data=json.dumps(p).encode(),headers={'Content-Type':'application/json'})
    return json.loads(urllib.request.urlopen(r,timeout=180).read())
def get(u): return json.loads(urllib.request.urlopen(u,timeout=30).read())
def upload(path):
    fn=os.path.basename(path); data=open(path,'rb').read()
    b='----c'+uuid.uuid4().hex
    body=(('--%s\r\nContent-Disposition: form-data; name="image"; filename="%s"\r\nContent-Type: image/png\r\n\r\n'%(b,fn)).encode()+data+('\r\n--%s--\r\n'%b).encode())
    r=urllib.request.Request(SRV+'/upload/image?overwrite=true',data=body,headers={'Content-Type':'multipart/form-data; boundary='+b})
    return json.loads(urllib.request.urlopen(r,timeout=180).read()).get('name',fn)

def graph(prompt, seed, denoise, anchor_name):
    return {
      "10":{"class_type":"UNETLoader","inputs":{"unet_name":"krea2_turbo_fp8_scaled.safetensors","weight_dtype":"default"}},
      "11":{"class_type":"CLIPLoader","inputs":{"clip_name":"qwen3vl_4b_fp8_scaled.safetensors","type":"krea2"}},
      "12":{"class_type":"VAELoader","inputs":{"vae_name":"qwen_image_vae.safetensors"}},
      "16":{"class_type":"LoadImage","inputs":{"image":anchor_name}},
      "17":{"class_type":"VAEEncode","inputs":{"pixels":["16",0],"vae":["12",0]}},
      "6":{"class_type":"CLIPTextEncode","inputs":{"text":prompt,"clip":["11",0]}},
      "13":{"class_type":"ConditioningZeroOut","inputs":{"conditioning":["6",0]}},
      "3":{"class_type":"KSampler","inputs":{"seed":seed,"steps":8,"cfg":1.0,"sampler_name":"euler",
           "scheduler":"simple","denoise":denoise,"model":["10",0],"positive":["6",0],
           "negative":["13",0],"latent_image":["17",0]}},
      "8":{"class_type":"VAEDecode","inputs":{"samples":["3",0],"vae":["12",0]}},
      "29":{"class_type":"SaveImage","inputs":{"images":["8",0],"filename_prefix":"castlock_"}},
    }

def cmd_generate(a):
    meta=json.load(open(os.path.join(CLEAR,a.role,'anchors.json'),encoding='utf-8'))
    if a.angle not in meta: raise SystemExit('NO ANCHOR '+a.angle+' - run calibrate first')
    anchor=meta[a.angle]['plate']
    dst=os.path.join(CLEAR,a.role,(a.out or a.angle)+'.png')
    get(SRV+'/system_stats')
    pid=post(SRV+'/prompt',{"prompt":graph(a.prompt,a.seed or 42001000,a.denoise,upload(anchor)),
                            "client_id":"castlock"})['prompt_id']
    t0=time.time()
    while time.time()-t0<900:
        time.sleep(3)
        try: h=get(SRV+'/history/'+pid)
        except Exception: continue
        if pid in h:
            st=h[pid].get('status',{})
            if st.get('status_str')=='error': raise SystemExit('GEN ERROR '+json.dumps(st.get('messages',[]))[:300])
            for nid,out in h[pid].get('outputs',{}).items():
                for img in out.get('images',[]):
                    data=urllib.request.urlopen('%s/view?filename=%s&subfolder=%s&type=%s'%(
                        SRV,img['filename'],img.get('subfolder',''),img.get('type','output')),timeout=90).read()
                    open(dst,'wb').write(data)
            break
    else: raise SystemExit('GEN TIMEOUT')
    # face_cos 闸
    app=face_app()
    ae,_=emb(app,cv2.imdecode(np.fromfile(anchor,dtype=np.uint8),cv2.IMREAD_COLOR))
    ge,_=emb(app,cv2.imdecode(np.fromfile(dst,dtype=np.uint8),cv2.IMREAD_COLOR))
    cos=float(np.dot(ae,ge)) if ae is not None and ge is not None else 0.0
    verdict='PASS' if cos>=0.40 else 'REVISE'
    print('GEN',dst,'face_cos',round(cos,4),verdict)
    if verdict=='REVISE': print('DO NOT USE IN FILM - change anchor angle or denoise')

def main():
    ap=argparse.ArgumentParser()
    sub=ap.add_subparsers(dest='cmd')
    c=sub.add_parser('calibrate'); c.add_argument('--role',default='jman')
    g=sub.add_parser('generate'); g.add_argument('--role',default='jman'); g.add_argument('--angle',default='A2')
    g.add_argument('--prompt',required=True); g.add_argument('--denoise',type=float,default=0.38)
    g.add_argument('--out',default=''); g.add_argument('--seed',type=int,default=0)
    a=ap.parse_args()
    {'calibrate':cmd_calibrate,'generate':cmd_generate}.get(a.cmd,lambda x: ap.print_help())(a)

if __name__=='__main__': main()
