# -*- coding: utf-8 -*-
"""Dump full ComfyUI node schemas (inputs/outputs/defaults) for target nodes."""
import os
import json

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "object_info.json"), "r", encoding="utf-8") as f:
    data = json.load(f)

TARGETS = [
    # DetailDaemon
    "DetailDaemonSamplerNode", "DetailDaemonSamplerGUINode", "DetailDaemonGraphSigmasNode", "DetailTransfer",
    # Krea2
    "ComfyUI-Krea2T-Enhancer", "Krea2T-Enhancer-Advanced", "Krea2ImageNode", "Krea3ImageNode",
    "Krea2StyleReferenceNode", "Krea2PromptWeight", "Krea2AttentionWeightedPhraseEncoder",
    "Krea2SelectiveLoraLoaderModelOnlyProjection", "Krea2TextPathDeltaIsolation",
    "Krea2TurboReferenceSigmaSchedulerFromLatent", "ModelMergeKrea2",
    # ICLight
    "ICLightConditioning", "LoadAndApplyICLightUnet",
    # Qwen
    "TextEncodeQwenImageEditPlus", "TextEncodeQwenImageEdit", "TextEncodeQwenImage21",
    "EmptyQwenImage21LatentImage", "EmptyQwenImageLayeredLatentImage", "QwenImage21Cache",
    "QwenImageDiffsynthControlnet", "TorchCompileModelQwenImage", "ModelMergeQwenImage",
    # samplers / schedulers / guidance
    "KSamplerAdvanced", "KSampler", "SamplerCustomAdvanced", "SamplerCustom",
    "BasicScheduler", "KarrasScheduler", "SDTurboScheduler", "ExponentialScheduler",
    "PolyexponentialScheduler", "BetaSamplingScheduler", "VPScheduler", "LaplaceScheduler",
    "AlignYourStepsScheduler", "Flux2Scheduler", "OptimalStepsScheduler",
    "CFGGuider", "BasicGuider", "CFGGuider", "CFGOverride", "CFGZeroStar", "CFGZeroStarAndInit",
    "CFGNorm", "SkipLayerGuidanceDiT", "SkipLayerGuidanceDiTSimple", "APG",
    # upscale
    "UpscaleModelLoader", "ImageUpscaleWithModel", "ImageUpscaleWithModelBatched",
    "LatentUpscale", "LatentUpscaleBy", "ImageScale", "ImageScaleBy",
    # preprocessors
    "CannyEdgePreprocessor", "DepthAnythingV2Preprocessor", "AIO_Preprocessor", "TilePreprocessor",
    # loaders / io
    "CheckpointLoaderSimple", "UNETLoader", "CLIPLoader", "CLIPLoaderGGUF", "DualCLIPLoader",
    "VAELoader", "LoraLoader", "LoraLoaderModelOnly", "LoadImage", "SaveImage", "PreviewImage",
    "EmptyLatentImage", "VAEDecode", "VAEEncode", "ImageInvert", "ImageCompositeMasked",
    # weights
    "WeightScheduleConvert", "WeightScheduleExtend",
]

def _fmt(v):
    """Compact representation of a ComfyUI input spec."""
    try:
        if isinstance(v, tuple):
            spec = v[0]
            extra = v[1] if len(v) > 1 else {}
            if isinstance(spec, list):
                spec = ["{%d choices}" % len(spec), spec[:8]]
            return json.dumps([spec, extra], ensure_ascii=False, default=str)
        return json.dumps(v, ensure_ascii=False, default=str)
    except Exception as e:
        return "<fmt err %r>" % e


lines = []
for name in TARGETS:
    if name not in data:
        lines.append("### %s  -- NOT FOUND --" % name)
        continue
    node = data[name]
    lines.append("### %s" % name)
    lines.append("  display_name: %s" % node.get("display_name", ""))
    req = node.get("input", {}).get("required", {})
    opt = node.get("input", {}).get("optional", {})
    lines.append("  REQUIRED:")
    for k, v in req.items():
        lines.append("    %s : %s" % (k, _fmt(v)))
    lines.append("  OPTIONAL:")
    for k, v in opt.items():
        lines.append("    %s : %s" % (k, _fmt(v)))
    outs = node.get("output", [])
    o_names = node.get("output_name", [])
    lines.append("  OUTPUTS: %s" % list(zip(o_names, outs)))
    lines.append("")

txt = "\n".join(lines)
with open(os.path.join(HERE, "node_schemas.txt"), "w", encoding="utf-8") as f:
    f.write(txt)
print("wrote node_schemas.txt lines=%d targets=%d found=%d" % (
    len(lines), len(TARGETS), sum(1 for t in TARGETS if t in data)))
