# -*- coding: utf-8 -*-
"""Build 5 ComfyUI API-format workflow skeletons and validate them offline against /object_info.
No job is submitted; nothing is generated.
"""
import os, json
HERE = os.path.dirname(os.path.abspath(__file__))
INFO = json.load(open(os.path.join(HERE, "object_info.json"), encoding="utf-8"))

DD = dict(detail_amount=0.25, start=0.35, end=0.95, bias=0.8, exponent=1.5,
          start_offset=0.0, end_offset=0.0, fade=0.0, smooth=True, cfg_scale_override=5.0)
DD_FINE = dict(detail_amount=0.18, start=0.40, end=0.95, bias=0.82, exponent=1.5,
               start_offset=0.0, end_offset=0.0, fade=0.0, smooth=True, cfg_scale_override=4.0)

def dd(sampler, **over):
    d = dict(DD); d.update(sampler=sampler); d.update(over)
    return {"class_type": "DetailDaemonSamplerNode", "inputs": d}

def upscale_refine(model_node, decoded_node, vae_node, pos_node, neg_node, prefix,
                   steps=12, denoise=0.30, cfg=1.0, dd_params=None, seed=7):
    """Real 4x ESRGAN -> downscale to 2K -> tiled VAE encode -> low-denoise img2img -> tiled decode."""
    n = {}
    n["200"] = {"class_type": "UpscaleModelLoader", "inputs": {"model_name": "4x-UltraSharp.pth"}}
    n["201"] = {"class_type": "ImageUpscaleWithModel", "inputs": {"upscale_model": ["200", 0], "image": decoded_node}}
    n["202"] = {"class_type": "ImageScaleBy", "inputs": {"image": ["201", 0], "upscale_method": "lanczos", "scale_by": 0.5}}
    n["203"] = {"class_type": "VAEEncodeTiled", "inputs": {"pixels": ["202", 0], "vae": vae_node,
                "tile_size": 512, "overlap": 64, "temporal_size": 64, "temporal_overlap": 8}}
    n["204"] = {"class_type": "BasicScheduler", "inputs": {"model": model_node, "scheduler": "simple",
                "steps": steps, "denoise": denoise}}
    n["205"] = dd(["206", 0], **(dd_params or DD_FINE))
    n["206"] = {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}}
    n["207"] = {"class_type": "SamplerCustom", "inputs": {"model": model_node, "add_noise": False,
                "noise_seed": seed, "cfg": cfg, "positive": pos_node, "negative": neg_node,
                "sampler": ["205", 0], "sigmas": ["204", 0], "latent_image": ["203", 0]}}
    n["208"] = {"class_type": "VAEDecodeTiled", "inputs": {"samples": ["207", 0], "vae": vae_node,
                "tile_size": 512, "overlap": 64, "temporal_size": 64, "temporal_overlap": 8}}
    n["209"] = {"class_type": "SaveImage", "inputs": {"images": ["208", 0], "filename_prefix": prefix}}
    return n

# ---------------- W1: Qwen-Image-2512 turbo + DetailDaemon + real-4x two-stage ----------------
W1 = {
 "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "qwen_image_2512_fp8_e4m3fn.safetensors", "weight_dtype": "default"}},
 "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_2.5_vl_7b_fp8_scaled.safetensors", "type": "qwen_image", "device": "cpu"}},
 "3": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
 "4": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": "Wuli-Qwen-Image-2512-Turbo-LoRA-2steps-V1.0-bf16.safetensors", "strength_model": 1.0}},
 "5": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["4", 0], "shift": 3.0, "sampling": "flow"}},
 "6": {"class_type": "CLIPTextEncode", "inputs": {"text": "ARCH PROMPT: ...", "clip": ["2", 0]}},
 "7": {"class_type": "CLIPTextEncode", "inputs": {"text": "blurry, noisy, warped perspective, floating shadows", "clip": ["2", 0]}},
 "8": {"class_type": "EmptyLatentImage", "inputs": {"width": 1024, "height": 1024, "batch_size": 1}},
 "9": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
 "10": dd(["9", 0]),
 "11": {"class_type": "BasicScheduler", "inputs": {"model": ["5", 0], "scheduler": "simple", "steps": 4, "denoise": 1.0}},
 "12": {"class_type": "SamplerCustom", "inputs": {"model": ["5", 0], "add_noise": True, "noise_seed": 12345,
        "cfg": 1.0, "positive": ["6", 0], "negative": ["7", 0], "sampler": ["10", 0],
        "sigmas": ["11", 0], "latent_image": ["8", 0]}},
 "13": {"class_type": "VAEDecode", "inputs": {"samples": ["12", 0], "vae": ["3", 0]}},
}
W1.update(upscale_refine(["5", 0], ["13", 0], ["3", 0], ["6", 0], ["7", 0], "ARCH_Qwen2512_4x", steps=12, denoise=0.30, cfg=1.0))

# ---------------- W2: Qwen-Image-Edit-2511 + 3 reference images (structure lock) ----------------
W2 = {
 "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "qwen_image_edit_2511_int8_convrot.safetensors", "weight_dtype": "default"}},
 "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_2.5_vl_7b_fp8_scaled.safetensors", "type": "qwen_image", "device": "cpu"}},
 "3": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
 "4": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": 3.0}},
 "5": {"class_type": "LoadImage", "inputs": {"image": "your_building_concept.png"}},
 "6": {"class_type": "CannyEdgePreprocessor", "inputs": {"image": ["5", 0], "low_threshold": 80, "high_threshold": 160, "resolution": 1024}},
 "7": {"class_type": "DepthAnythingV2Preprocessor", "inputs": {"image": ["5", 0], "ckpt_name": "depth_anything_v2_vitl.pth", "resolution": 1024}},
 "8": {"class_type": "TextEncodeQwenImageEditPlus", "inputs": {"clip": ["2", 0],
       "prompt": "Keep the exact building silhouette, perspective, window rhythm and roofline of image 1. Image 2 is the edge guide, image 3 the depth guide. Add only local self-shadowing in the recesses; do NOT add any external cast shadow on the ground. Painted architectural concept art, fine brushwork.",
       "vae": ["3", 0], "image1": ["5", 0], "image2": ["6", 0], "image3": ["7", 0]}},
 "9": {"class_type": "CLIPTextEncode", "inputs": {"text": "cast shadow, drop shadow, changed camera angle, new building, warped lines", "clip": ["2", 0]}},
 "10": {"class_type": "EmptyLatentImage", "inputs": {"width": 1024, "height": 1024, "batch_size": 1}},
 "11": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
 "12": dd(["11", 0], detail_amount=0.12, start=0.45, end=0.95, bias=0.8, cfg_scale_override=4.0),
 "13": {"class_type": "BasicScheduler", "inputs": {"model": ["4", 0], "scheduler": "simple", "steps": 20, "denoise": 0.50}},
 "14": {"class_type": "SamplerCustom", "inputs": {"model": ["4", 0], "add_noise": False, "noise_seed": 99,
        "cfg": 3.5, "positive": ["8", 0], "negative": ["9", 0], "sampler": ["12", 0],
        "sigmas": ["13", 0], "latent_image": ["10", 0]}},
 "15": {"class_type": "VAEDecode", "inputs": {"samples": ["14", 0], "vae": ["3", 0]}},
}
W2.update(upscale_refine(["4", 0], ["15", 0], ["3", 0], ["8", 0], ["9", 0], "ARCH_QwenEdit_3ref_4x", steps=12, denoise=0.22, cfg=2.5, seed=101))

# ---------------- W3: local Krea2 Turbo (enhancer + prompt weight + reference sigmas) ----------------
W3 = {
 "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "krea2_turbo_fp8_scaled.safetensors", "weight_dtype": "default"}},
 "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_4b_fp8_scaled.safetensors", "type": "krea2", "device": "cpu"}},
 "3": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
 "4": {"class_type": "Krea2T-Enhancer-Advanced", "inputs": {"model": ["1", 0], "enabled": True, "strength": 0.6, "text_scale": 1.15, "debug": False}},
 "5": {"class_type": "Krea2PromptWeight", "inputs": {"clip": ["2", 0], "model": ["4", 0],
       "text": "architectural concept art of a (monolithic stone civic hall:1.3), fluted columns, deep recesses, (cast shadow:-1), overcast soft light, painterly",
       "strength": 0.8}},
 "6": {"class_type": "CLIPTextEncode", "inputs": {"text": "blurry, low detail, warped perspective", "clip": ["2", 0]}},
 "7": {"class_type": "EmptyLatentImage", "inputs": {"width": 1024, "height": 1024, "batch_size": 1}},
 "8": {"class_type": "Krea2TurboReferenceSigmaSchedulerFromLatent", "inputs": {"model": ["5", 0], "latent": ["7", 0], "steps": 8, "denoise": 1.0}},
 "9": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
 "10": dd(["9", 0], detail_amount=0.12, start=0.5, end=0.95, bias=0.8, cfg_scale_override=3.0),
 "11": {"class_type": "SamplerCustom", "inputs": {"model": ["5", 0], "add_noise": True, "noise_seed": 2026,
        "cfg": 1.0, "positive": ["5", 1], "negative": ["6", 0], "sampler": ["10", 0],
        "sigmas": ["8", 0], "latent_image": ["8", 1]}},
 "12": {"class_type": "VAEDecode", "inputs": {"samples": ["11", 0], "vae": ["3", 0]}},
}
W3.update(upscale_refine(["5", 0], ["12", 0], ["3", 0], ["5", 1], ["6", 0], "ARCH_Krea2Turbo_4x", steps=10, denoise=0.25, cfg=1.0, seed=303))

# ---------------- W4: split-sigma CFG schedule (early high CFG / late low CFG) ----------------
W4 = {
 "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "qwen_image_2512_fp8_e4m3fn.safetensors", "weight_dtype": "default"}},
 "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_2.5_vl_7b_fp8_scaled.safetensors", "type": "qwen_image", "device": "cpu"}},
 "3": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
 "4": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": 3.0}},
 "5": {"class_type": "CLIPTextEncode", "inputs": {"text": "ARCH PROMPT: ...", "clip": ["2", 0]}},
 "6": {"class_type": "CLIPTextEncode", "inputs": {"text": "noise, oversharpen, warped geometry", "clip": ["2", 0]}},
 "7": {"class_type": "EmptyLatentImage", "inputs": {"width": 1152, "height": 896, "batch_size": 1}},
 "8": {"class_type": "BasicScheduler", "inputs": {"model": ["4", 0], "scheduler": "simple", "steps": 20, "denoise": 1.0}},
 "9": {"class_type": "SplitSigmas", "inputs": {"sigmas": ["8", 0], "step": 7}},
 "10": {"class_type": "CFGGuider", "inputs": {"model": ["4", 0], "positive": ["5", 0], "negative": ["6", 0], "cfg": 5.5}},
 "11": {"class_type": "CFGGuider", "inputs": {"model": ["4", 0], "positive": ["5", 0], "negative": ["6", 0], "cfg": 1.3}},
 "12": {"class_type": "RandomNoise", "inputs": {"noise_seed": 555}},
 "13": {"class_type": "DisableNoise", "inputs": {}},
 "14": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
 "15": dd(["14", 0], detail_amount=0.20, start=0.45, end=0.95, bias=0.8, cfg_scale_override=4.0),
 "16": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["12", 0], "guider": ["10", 0],
        "sampler": ["15", 0], "sigmas": ["9", 0], "latent_image": ["7", 0]}},
 "17": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["13", 0], "guider": ["11", 0],
        "sampler": ["15", 0], "sigmas": ["9", 1], "latent_image": ["16", 0]}},
 "18": {"class_type": "VAEDecode", "inputs": {"samples": ["17", 0], "vae": ["3", 0]}},
}
W4.update(upscale_refine(["4", 0], ["18", 0], ["3", 0], ["5", 0], ["6", 0], "ARCH_Qwen2512_CFGsched_4x", steps=12, denoise=0.25, cfg=1.5, seed=404))

# ---------------- W5: detail donor injection, structure untouched (pixel-space) ----------------
W5 = {
 "1": {"class_type": "LoadImage", "inputs": {"image": "W2_structure_locked.png"}},
 "2": {"class_type": "LoadImage", "inputs": {"image": "W1_detail_donor.png"}},
 "3": {"class_type": "ImageScaleBy", "inputs": {"image": ["1", 0], "upscale_method": "lanczos", "scale_by": 2.0}},
 "4": {"class_type": "ImageScaleBy", "inputs": {"image": ["2", 0], "upscale_method": "lanczos", "scale_by": 2.0}},
 "5": {"class_type": "DetailTransfer", "inputs": {"target": ["3", 0], "source": ["4", 0],
       "mode": "soft_light", "blur_sigma": 1.0, "blend_factor": 0.25}},
 "6": {"class_type": "SaveImage", "inputs": {"images": ["5", 0], "filename_prefix": "ARCH_DetailDonor_SoftLight"}},
}

WS = {"W1_Qwen2512_turbo_4x": W1, "W2_QwenEdit_3ref_4x": W2, "W3_Krea2Turbo_local_4x": W3,
      "W4_Qwen2512_CFGsplit_4x": W4, "W5_DetailDonor": W5}

def validate(wf):
    errs = []
    for nid, node in wf.items():
        ct = node.get("class_type")
        if ct not in INFO:
            errs.append("%s: unknown class %s" % (nid, ct)); continue
        req = set(INFO[ct]["input"].get("required", {}))
        opt = set(INFO[ct]["input"].get("optional", {}))
        ins = node.get("inputs", {})
        for k in req:
            if k not in ins:
                errs.append("%s %s: missing required input %s" % (nid, ct, k))
        for k, v in ins.items():
            if k not in req and k not in opt:
                errs.append("%s %s: unknown input %s" % (nid, ct, k))
            if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str):
                src = wf.get(v[0])
                if src is None:
                    errs.append("%s %s input %s: link to missing node %s" % (nid, ct, k, v[0]))
                else:
                    outs = INFO.get(src["class_type"], {}).get("output", [])
                    if not (0 <= v[1] < len(outs)):
                        errs.append("%s %s input %s: output index %s out of range (%d)" % (nid, ct, k, v[1], len(outs)))
    return errs

allerrs = []
for name, wf in WS.items():
    e = validate(wf)
    allerrs += ["[%s] %s" % (name, x) for x in e]
    print("%s: nodes=%d errors=%d" % (name, len(wf), len(e)))
    for x in e:
        print("   ", x)
json.dump(WS, open(os.path.join(HERE, "workflows.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(os.path.join(HERE, "validation.txt"), "w", encoding="utf-8").write("\n".join(allerrs) if allerrs else "ALL OK")
print("wrote workflows.json + validation.txt")
