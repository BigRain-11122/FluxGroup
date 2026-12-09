import numpy as np
from PIL import Image
d = "E:/Flux/world/ugc/tuanjie/FluxStreet/Assets/Flux/Tex/"
for name in ["shop-repair-p60-x96", "lamp-street-p60-x96", "tree-street-p60-x96"]:
    alb = np.asarray(Image.open(d + name + ".albedo.png").convert("RGBA"))
    nrm = np.asarray(Image.open(d + name + ".normal.png").convert("RGBA"))
    msk = np.asarray(Image.open(d + name + ".mask.png").convert("RGBA"))
    ao = np.asarray(Image.open(d + name + ".ao.png").convert("RGBA"))
    emi = np.asarray(Image.open(d + name + ".emissive.png").convert("RGBA"))
    dep = np.asarray(Image.open(d + name + ".depth.png").convert("RGBA"))
    a = alb[..., 3]
    ys, xs = np.nonzero(a > 128)
    print("==", name, "alpha coverage %.1f%%" % (100 * a.mean() / 255), "bbox x[%d,%d] y[%d,%d] (y from top)" % (xs.min(), xs.max(), ys.min(), ys.max()))
    print("   mask alpha uniq(sample):", np.unique(msk[..., 3])[:5], "... rgb mean", msk[..., :3].reshape(-1, 3).mean(0).round(1))
    print("   normal rgb uniq count:", len(np.unique(nrm[..., :3].reshape(-1, 3), axis=0)), " alpha uniq:", np.unique(nrm[..., 3])[:5])
    vals, counts = np.unique(nrm[..., :3][a > 128].reshape(-1, 3), axis=0, return_counts=True)
    order = np.argsort(-counts)[:8]
    for i in order:
        v = vals[i]; n = (v / 255.0) * 2 - 1
        print("   normal rgb", v, "-> n=(%.2f,%.2f,%.2f)" % tuple(n), "count", counts[i])
    print("   ao range", ao[..., 0].min(), ao[..., 0].max(), " mean(on alpha) %.1f" % ao[..., 0][a > 128].mean(), " ao rgb equal:", np.all(ao[..., 0] == ao[..., 1]) and np.all(ao[..., 0] == ao[..., 2]), " alpha", np.unique(ao[..., 3])[:3])
    print("   emissive max", emi[..., :3].max(), " nonblack px", int((emi[..., :3].sum(-1) > 20).sum()), " alpha", np.unique(emi[..., 3])[:3])
    print("   depth range", dep[..., 0].min(), dep[..., 0].max(), " alpha", np.unique(dep[..., 3])[:3])
    # sample rows: ground line
    for yy in [int(0.2 * 1152), int(0.5 * 1152), int(0.78 * 1152), int(0.9 * 1152)]:
        row_a = a[yy]
        xx = np.nonzero(row_a > 128)[0]
        print("   row y=%d alpha cols" % yy, (xx.min(), xx.max()) if len(xx) else None, " n_cols", len(xx))
