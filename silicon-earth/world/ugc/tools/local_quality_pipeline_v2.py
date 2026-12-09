#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""local_quality_pipeline_v2.py — Canny ControlNet + img2img low-denoise + hires fix.

jobs.json: [{"id","checkpoint","reference","positive","negative","seed","steps","cfg","denoise","canny_strength","scale_by"}]
reference 为 ComfyUI input 目录中的文件名。
"""
import argparse, json, os, time, urllib.parse, urllib.request, uuid

SERVER = 'http://127.0.0.1:8188'


def http_json(path, payload=None, timeout=60):
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    req = urllib.request.Request(SERVER + path, data=data, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def build(j):
    ckpt = j['checkpoint']; seed = int(j.get('seed',42)); steps = int(j.get('steps',28))
    cfg = float(j.get('cfg',6.5)); denoise = float(j.get('denoise',0.45))
    canny = float(j.get('canny_strength',0.6)); scale = float(j.get('scale_by',1.5))
    pos = j['positive']; neg = j['negative']
    return {
      '1': {'class_type':'CheckpointLoaderSimple','inputs':{'ckpt_name':ckpt}},
      '2': {'class_type':'LoadImage','inputs':{'image':j['reference']}},
      '3': {'class_type':'CannyEdgePreprocessor','inputs':{'image':['2',0],'low_threshold':100,'high_threshold':200,'resolution':1152}},
      '4': {'class_type':'ControlNetLoader','inputs':{'control_net_name':'controlnet-canny-sdxl-1.0-fp16.safetensors'}},
      '5': {'class_type':'CLIPTextEncodeSDXL','inputs':{'clip':['1',1],'width':1152,'height':1152,'crop_w':0,'crop_h':0,'target_width':1152,'target_height':1152,'text_g':pos,'text_l':pos}},
      '6': {'class_type':'CLIPTextEncodeSDXL','inputs':{'clip':['1',1],'width':1152,'height':1152,'crop_w':0,'crop_h':0,'target_width':1152,'target_height':1152,'text_g':neg,'text_l':neg}},
      '7': {'class_type':'ControlNetApplyAdvanced','inputs':{'positive':['5',0],'negative':['6',0],'control_net':['4',0],'image':['3',0],'strength':canny,'start_percent':0.0,'end_percent':0.8,'vae':['1',2]}},
      '8': {'class_type':'VAEEncode','inputs':{'pixels':['2',0],'vae':['1',2]}},
      '9': {'class_type':'KSampler','inputs':{'model':['1',0],'seed':seed,'steps':steps,'cfg':cfg,'sampler_name':'dpmpp_2m','scheduler':'karras','positive':['7',0],'negative':['7',1],'latent_image':['8',0],'denoise':denoise}},
      '10': {'class_type':'LatentUpscaleBy','inputs':{'samples':['9',0],'upscale_method':'bislerp','scale_by':scale}},
      '11': {'class_type':'KSamplerAdvanced','inputs':{'model':['1',0],'add_noise':'enable','noise_seed':seed+1,'steps':steps,'cfg':cfg,'sampler_name':'dpmpp_2m','scheduler':'karras','positive':['7',0],'negative':['7',1],'latent_image':['10',0],'start_at_step':max(1,steps//3),'end_at_step':steps,'return_with_leftover_noise':'disable'}},
      '12': {'class_type':'VAEDecodeTiled','inputs':{'samples':['11',0],'vae':['1',2],'tile_size':512,'overlap':64,'temporal_size':64,'temporal_overlap':8}},
      '13': {'class_type':'SaveImage','inputs':{'images':['12',0],'filename_prefix':'lqp2_' + j['id']}}
    }


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--jobs',required=True); ap.add_argument('--out',required=True)
    args = ap.parse_args(); jobs = json.load(open(args.jobs,encoding='utf-8')); os.makedirs(args.out,exist_ok=True)
    results = []
    for j in jobs:
        prompt = build(j); cid = uuid.uuid4().hex
        r = http_json('/prompt',{'prompt':prompt,'client_id':cid},timeout=60); pid = r.get('prompt_id')
        if not pid:
            print(json.dumps({'id':j['id'],'error':'SUBMIT_FAIL','detail':r},ensure_ascii=False),flush=True); continue
        img = None; t0=time.time()
        for tick in range(360):
            time.sleep(2)
            try: h = http_json('/history/'+pid,timeout=20)
            except Exception: continue
            if pid in h:
                for node in (h[pid].get('outputs') or {}).values():
                    for im in node.get('images',[]): img=im
                break
            if tick%15==0: print(f"... {j['id']} running {tick*2}s",flush=True)
        if not img:
            print(json.dumps({'id':j['id'],'error':'TIMEOUT','task_id':pid},ensure_ascii=False),flush=True); continue
        q = urllib.parse.urlencode({'filename':img['filename'],'subfolder':img.get('subfolder',''),'type':img.get('type','output')})
        data = urllib.request.urlopen(SERVER+'/view?'+q,timeout=120).read()
        ext = os.path.splitext(img['filename'])[1] or '.png'; out_path=os.path.join(args.out,j['id']+ext); open(out_path,'wb').write(data)
        rec={'id':j['id'],'task_id':pid,'file':out_path,'bytes':len(data),'seconds':round(time.time()-t0,1),'checkpoint':j['checkpoint'],'reference':j['reference'],'seed':j.get('seed',42),'denoise':j.get('denoise',0.45),'canny_strength':j.get('canny_strength',0.6)}
        results.append(rec); print(json.dumps(rec,ensure_ascii=False),flush=True)
    json.dump(results,open(os.path.join(args.out,'manifest.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print('[local-quality-v2] done',flush=True)

if __name__=='__main__': main()
