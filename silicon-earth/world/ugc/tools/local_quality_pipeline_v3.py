#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3: Canny ControlNet + DetailDaemon sampler + img2img + hires + 4x sharpen-return."""
import argparse, json, os, time, urllib.parse, urllib.request, uuid
SERVER='http://127.0.0.1:8188'

def http_json(path,payload=None,timeout=60):
    data=json.dumps(payload).encode('utf-8') if payload is not None else None
    req=urllib.request.Request(SERVER+path,data=data,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=timeout) as r: return json.loads(r.read().decode('utf-8'))

def build(j):
    ckpt=j['checkpoint']; seed=int(j.get('seed',42)); steps=int(j.get('steps',28))
    cfg=float(j.get('cfg',6.5)); denoise=float(j.get('denoise',0.45)); canny=float(j.get('canny_strength',0.6))
    scale=float(j.get('scale_by',1.5)); detail=float(j.get('detail_amount',0.35))
    pos=j['positive']; neg=j['negative']
    return {
      '1':{'class_type':'CheckpointLoaderSimple','inputs':{'ckpt_name':ckpt}},
      '2':{'class_type':'LoadImage','inputs':{'image':j['reference']}},
      '3':{'class_type':'CannyEdgePreprocessor','inputs':{'image':['2',0],'low_threshold':100,'high_threshold':200,'resolution':1152}},
      '4':{'class_type':'ControlNetLoader','inputs':{'control_net_name':'controlnet-canny-sdxl-1.0-fp16.safetensors'}},
      '5':{'class_type':'CLIPTextEncodeSDXL','inputs':{'clip':['1',1],'width':1152,'height':1152,'crop_w':0,'crop_h':0,'target_width':1152,'target_height':1152,'text_g':pos,'text_l':pos}},
      '6':{'class_type':'CLIPTextEncodeSDXL','inputs':{'clip':['1',1],'width':1152,'height':1152,'crop_w':0,'crop_h':0,'target_width':1152,'target_height':1152,'text_g':neg,'text_l':neg}},
      '7':{'class_type':'ControlNetApplyAdvanced','inputs':{'positive':['5',0],'negative':['6',0],'control_net':['4',0],'image':['3',0],'strength':canny,'start_percent':0.0,'end_percent':0.8,'vae':['1',2]}},
      '8':{'class_type':'VAEEncode','inputs':{'pixels':['2',0],'vae':['1',2]}},
      '9':{'class_type':'RandomNoise','inputs':{'noise_seed':seed}},
      '10':{'class_type':'CFGGuider','inputs':{'model':['1',0],'positive':['7',0],'negative':['7',1],'cfg':cfg}},
      '11':{'class_type':'KSamplerSelect','inputs':{'sampler_name':'dpmpp_2m'}},
      '12':{'class_type':'DetailDaemonSamplerNode','inputs':{'sampler':['11',0],'detail_amount':detail,'start':0.2,'end':0.8,'bias':0.5,'exponent':1.0,'start_offset':0.0,'end_offset':0.0,'fade':0.0,'smooth':True,'cfg_scale_override':0}},
      '13':{'class_type':'BasicScheduler','inputs':{'model':['1',0],'scheduler':'karras','steps':steps,'denoise':denoise}},
      '14':{'class_type':'SamplerCustomAdvanced','inputs':{'noise':['9',0],'guider':['10',0],'sampler':['12',0],'sigmas':['13',0],'latent_image':['8',0]}},
      '15':{'class_type':'LatentUpscaleBy','inputs':{'samples':['14',0],'upscale_method':'bislerp','scale_by':scale}},
      '16':{'class_type':'KSamplerAdvanced','inputs':{'model':['1',0],'add_noise':'enable','noise_seed':seed+1,'steps':steps,'cfg':cfg,'sampler_name':'dpmpp_2m','scheduler':'karras','positive':['7',0],'negative':['7',1],'latent_image':['15',0],'start_at_step':max(1,steps//3),'end_at_step':steps,'return_with_leftover_noise':'disable'}},
      '17':{'class_type':'VAEDecodeTiled','inputs':{'samples':['16',0],'vae':['1',2],'tile_size':512,'overlap':64,'temporal_size':64,'temporal_overlap':8}},
      '18':{'class_type':'UpscaleModelLoader','inputs':{'model_name':'4x-UltraSharp.pth'}},
      '19':{'class_type':'ImageUpscaleWithModel','inputs':{'upscale_model':['18',0],'image':['17',0]}},
      '20':{'class_type':'ImageScaleBy','inputs':{'image':['19',0],'upscale_method':'lanczos','scale_by':0.25/scale}},
      '21':{'class_type':'SaveImage','inputs':{'images':['20',0],'filename_prefix':'lqp3_'+j['id']}}
    }

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--jobs',required=True); ap.add_argument('--out',required=True)
    a=ap.parse_args(); jobs=json.load(open(a.jobs,encoding='utf-8')); os.makedirs(a.out,exist_ok=True); results=[]
    for j in jobs:
        r=http_json('/prompt',{'prompt':build(j),'client_id':uuid.uuid4().hex},timeout=60); pid=r.get('prompt_id')
        if not pid: print(json.dumps({'id':j['id'],'error':'SUBMIT_FAIL','detail':r},ensure_ascii=False),flush=True); continue
        img=None; t0=time.time()
        for tick in range(420):
            time.sleep(2)
            try: h=http_json('/history/'+pid,timeout=20)
            except Exception: continue
            if pid in h:
                for node in (h[pid].get('outputs') or {}).values():
                    for im in node.get('images',[]): img=im
                break
            if tick%15==0: print(f"... {j['id']} running {tick*2}s",flush=True)
        if not img: print(json.dumps({'id':j['id'],'error':'TIMEOUT','task_id':pid},ensure_ascii=False),flush=True); continue
        q=urllib.parse.urlencode({'filename':img['filename'],'subfolder':img.get('subfolder',''),'type':img.get('type','output')})
        data=urllib.request.urlopen(SERVER+'/view?'+q,timeout=120).read(); ext=os.path.splitext(img['filename'])[1] or '.png'
        out=os.path.join(a.out,j['id']+ext); open(out,'wb').write(data)
        rec={'id':j['id'],'task_id':pid,'file':out,'bytes':len(data),'seconds':round(time.time()-t0,1),'checkpoint':j['checkpoint'],'reference':j['reference'],'seed':j.get('seed',42),'detail_amount':j.get('detail_amount',0.35)}
        results.append(rec); print(json.dumps(rec,ensure_ascii=False),flush=True)
    json.dump(results,open(os.path.join(a.out,'manifest.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print('[local-quality-v3] done',flush=True)
if __name__=='__main__': main()
