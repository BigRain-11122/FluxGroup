# -*- coding: utf-8 -*-
import os, json
HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "object_info.json"), "r", encoding="utf-8") as f:
    data = json.load(f)

T = [
 "ModelPatchLoader", "ModelSamplingAuraFlow", "ModelSamplingDiscrete", "ModelSamplingSD3",
 "ModelSamplingFlux", "SamplingPercentToSigma", "SplitSigmas", "SplitSigmasDenoise",
 "ScheduledCFGGuidance", "DualCFGGuider", "PerturbedAttentionGuidance", "RescaleCFG",
 "RenormCFG", "NAGuidance", "TCFG", "SelfAttentionGuidance", "PerpNegGuider",
 "ModelNoiseScale", "InjectNoiseToLatent", "ImageAddNoise", "DisableNoise", "GenerateNoise",
 "RandomNoise", "FluxGuidance", "FluxDisableGuidance", "SkipLayerGuidanceSD3",
 "PatchModelAddDownscale", "ModelPatchTorchSettings", "PatchModelPatcherOrder",
 "ImageCompositeMasked", "MaskToImage", "ImageToMask", "SolidMask", "ImageBlend",
 "ImageAdd", "ImageMultiply", "ImageScaleToTotalPixels", "ImageCrop", "ImagePadForOutpaint",
 "ImageInvert", "InvertMask", "GrowMask", "FeatherMask", "BlurMask", "DilateMask",
 "NoiseImage", "GetLatentSize", "LatentFlip", "SetLatentNoiseMask", "EmptyLatentImagePresets",
 "EmptyLatentImageCustomPresets", "LatentUpscaleBy", "CLIPTextEncode", "CLIPSetLastLayer",
 "ModelMemoryUseReportPatch", "USOStyleReference", "Krea2TurboReferenceSigmaSchedulerFromLatent",
]
lines = []
def fmt(v):
    if isinstance(v, tuple):
        spec = v[0]; extra = v[1] if len(v) > 1 else {}
        if isinstance(spec, list) and len(spec) > 40:
            spec = ["{%d choices}" % len(spec), spec[:12]]
        return json.dumps([spec, extra], ensure_ascii=False, default=str)
    return json.dumps(v, ensure_ascii=False, default=str)

for name in T:
    if name not in data:
        lines.append("### %s NOT FOUND" % name); continue
    n = data[name]
    lines.append("### %s" % name)
    for sec in ("required", "optional"):
        for k, v in n.get("input", {}).get(sec, {}).items():
            lines.append("  %-7s %s : %s" % (sec[:3], k, fmt(v)))
    lines.append("  OUT: %s" % list(zip(n.get("output_name", []), n.get("output", []))))
    lines.append("")
txt = "\n".join(lines)
with open(os.path.join(HERE, "node_schemas3.txt"), "w", encoding="utf-8") as f:
    f.write(txt)
print("wrote node_schemas3.txt lines=%d" % len(lines))
