import numpy as np
from PIL import Image
d = "E:/Flux/world/ugc/tuanjie/FluxStreet/Assets/Flux/Tex/"
name = "shop-repair-p60-x96"
alb = np.asarray(Image.open(d + name + ".albedo.png").convert("RGBA")).astype(int)
nrm = np.asarray(Image.open(d + name + ".normal.png").convert("RGBA")).astype(int)
msk = np.asarray(Image.open(d + name + ".mask.png").convert("RGBA")).astype(int)
ao = np.asarray(Image.open(d + name + ".ao.png").convert("RGBA")).astype(int)
emi = np.asarray(Image.open(d + name + ".emissive.png").convert("RGBA")).astype(int)
dep = np.asarray(Image.open(d + name + ".depth.png").convert("RGBA")).astype(int)
mat = np.asarray(Image.open(d + name + ".material.png").convert("RGBA")).astype(int)
# columns through the middle (x=576) : print a profile every 40 rows
print("row  alb                 normal          mask(a)  depth  mat  ao  emi")
for y in range(0, 960, 40):
    print("%4d %s %s %3d  %3d  %3d  %3d  %s" % (y, alb[y, 576], nrm[y, 576, :3], msk[y, 576, 3], dep[y, 576, 0], mat[y, 576, 0], ao[y, 576, 0], emi[y, 576, :3]))
print("--- depth along column 576 every 10 rows (rows 480..920)")
print([int(dep[y, 576, 0]) for y in range(480, 921, 10)])
print("--- depth along row 300 (roof) every 48 cols")
print([int(dep[300, x, 0]) for x in range(168, 984, 48)])
print("--- depth along row 880 (sidewalk?) every 48 cols")
print([int(dep[880, x, 0]) for x in range(168, 984, 48)])
print("--- normal along column 576 rows 480..920 step 10 (1=top,0=front)")
print([int(nrm[y, 576, 1] == 255) for y in range(480, 921, 10)])
print("--- mask rgb uniq:", np.unique(msk[..., :3].reshape(-1, 3), axis=0)[:10])
print("--- material uniq:", np.unique(mat[..., 0])[:40])
# where is emissive
ys, xs = np.nonzero(emi[..., :3].sum(-1) > 20)
print("emissive bbox x[%d,%d] y[%d,%d]" % (xs.min(), xs.max(), ys.min(), ys.max()))
# bounding region of normal top vs front along column 576
col = nrm[:, 576, 1]
top_rows = np.nonzero(col == 255)[0]
print("top-face rows range along col 576:", top_rows.min(), top_rows.max(), " front rows:", np.nonzero(col == 128)[0][[0, -1]])
