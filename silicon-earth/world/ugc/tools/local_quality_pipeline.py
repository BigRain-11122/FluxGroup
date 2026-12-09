#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""local_quality_pipeline.py — 本地质量攻坚：Depth ControlNet + 二段式 hires + tiled VAE。

用法：
  python tools/local_quality_pipeline.py --jobs <jobs.json> --out <dir>
jobs.json: [{"id","checkpoint","reference","positive","negative","seed","steps","cfg","scale_by"}]
reference 必须是 ComfyUI input 目录中的文件名。
"""
import argparse, json, os, shutil, sys, time, urllib.parse, urllib.request, uuid

SERVER = 'http://127.0.0.1:8188'


def http_json(path, payload=None, timeout=60):
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    req = urllib.request.Request(SERVER + path, data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def build(job):
    ckpt = job['checkpoint']
    pos_text = job['positive']
    neg_text = job['negative']
    seed = int(job.get('seed', 42))
    steps = int(job.get('steps', 28))
    cfg = float(job.get('cfg', 6.5))
    scale = float(job.get('scale_by', 1.5))
    ref = job['reference']
    return {
      '1': {'class_type':'CheckpointLoaderSimple','inputs':{'ckpt_name':ckpt}},
      '2': {'class_type':'LoadImage','inputs':{'image':ref}},
      '3': {'class_type':'DepthAnythingV2Preprocessor','inputs':{'image':['2',0],'ckpt_name':'depth_anything_v2_vitl.pth','resolution':1152}},
      '4': {'class_type':'ControlNetLoader','inputs':{'control_net_name':'controlnet_union_sdxl_promax.safetensors'}},
      '5': {'class_type':'CLIPTextEncodeSDXL','inputs':{'clip':['1',1],'width':1152,'height':1152,'crop_w':0,'crop_h':0,'target_width':1152,'target_height':1152,'text_g':pos_text,'text_l':pos_text}},
      '6': {'class_type':'CLIPTextEncodeSDXL','inputs':{'clip':['1',1],'width':1152,'height':1152,'crop_w':0,'crop_h':0,'target_width':1152,'target_height':1152,'text_g':neg_text,'text_l':neg_text}},
      '7': {'class_type':'ControlNetApplyAdvanced','inputs':{'positive':['5',0],'negative':['6',0],'control_net':['4',0],'image':['3',0],'strength':0.75,'start_percent':0.0,'end_percent':0.85,'vae':['1',2]}},
      '8': {'class_type':'EmptyLatentImage','inputs':{'width':1152,'height':1152,'batch_size':1}},
      '9': {'class_type':'KSampler','inputs':{'model':['1',0],'seed':seed,'steps':steps,'cfg':cfg,'sampler_name':'dpmpp_2m','scheduler':'karras','positive':['7',0],'negative':['7',1],'latent_image':['8',0],'denoise':1.0}},
      '10': {'class_type':'LatentUpscaleBy','inputs':{'samples':['9',0],'upscale_method':'bislerp','scale_by':scale}},
      '11': {'class_type':'KSamplerAdvanced','inputs':{'model':['1',0],'add_noise':'enable','noise_seed':seed+1,'steps':steps,'cfg':cfg,'sampler_name':'dpmpp_2m','scheduler':'karras','positive':['7',0],'negative':['7',1],'latent_image':['10',0],'start_at_step':max(1,steps//3),'end_at_step':steps,'return_with_leftover_noise':'disable'}},
      '12': {'class_type':'VAEDecodeTiled','inputs':{'samples':['11',0],'vae':['1',2],'tile_size':512,'overlap':64,'temporal_size':64,'temporal_overlap':8}},
      '13': {'class_type':'SaveImage','inputs':{'images':['12',0],'filename_prefix':'lqp_' + job['id']}}
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jobs', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    jobs = json.load(open(args.jobs, encoding='utf-8'))
    os.makedirs(args.out, exist_ok=True)
    results = []
    for j in jobs:
        prompt = build(j)
        cid = uuid.uuid4().hex
        r = http_json('/prompt', {'prompt':prompt,'client_id':cid}, timeout=60)
        pid = r.get('prompt_id')
        if not pid:
            print(json.dumps({'id':j['id'],'error':'SUBMIT_FAIL','detail':r}, ensure_ascii=False), flush=True)
            continue
        img = None
        t0 = time.time()
        for tick in range(360):
            time.sleep(2)
            try:
                h = http_json('/history/' + pid, timeout=20)
            except Exception:
                continue
            if pid in h:
                for node in (h[pid].get('outputs') or {}).values():
                    for im in node.get('images', []):
                        img = im
                break
            if tick % 15 == 0:
                print(f"... {j['id']} running {tick*2}s", flush=True)
        if not img:
            print(json.dumps({'id':j['id'],'error':'TIMEOUT','task_id':pid}, ensure_ascii=False), flush=True)
            continue
        q = urllib.parse.urlencode({'filename':img['filename'],'subfolder':img.get('subfolder',''),'type':img.get('type','output')})
        data = urllib.request.urlopen(SERVER + '/view?' + q, timeout=120).read()
        ext = os.path.splitext(img['filename'])[1] or '.png'
        out_path = os.path.join(args.out, j['id'] + ext)
        open(out_path, 'wb').write(data)
        rec = {'id':j['id'],'task_id':pid,'file':out_path,'bytes':len(data),'seconds':round(time.time()-t0,1),'checkpoint':j['checkpoint'],'reference':j['reference'],'seed':j.get('seed',42)}
        results.append(rec)
        print(json.dumps(rec, ensure_ascii=False), flush=True)
    json.dump(results, open(os.path.join(args.out,'manifest.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=2)
    print('[local-quality] done', flush=True)


if __name__ == '__main__':
    main()
