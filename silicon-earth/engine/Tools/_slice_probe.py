import zlib, struct, sys
def load(path):
    with open(path,'rb') as f: data=f.read()
    assert data[:8]==b'\x89PNG\r\n\x1a\n'
    i=8; w=h=bd=ct=None; idat=b''
    while i<len(data):
        ln=struct.unpack('>I',data[i:i+4])[0]; typ=data[i+4:i+8]; chunk=data[i+8:i+8+ln]; i+=12+ln
        if typ==b'IHDR':
            w,h,bd,ct=struct.unpack('>IIBB',chunk[:10])
        elif typ==b'IDAT': idat+=chunk
        elif typ==b'IEND': break
    raw=zlib.decompress(idat)
    ch = 3 if ct==2 else (4 if ct==6 else 1)
    bpp=ch
    stride=w*bpp
    out=bytearray()
    prev=bytearray(stride)
    p=0
    for y in range(h):
        ft=raw[p]; p+=1
        line=bytearray(raw[p:p+stride]); p+=stride
        if ft==1:
            for x in range(bpp,stride): line[x]=(line[x]+line[x-bpp])&255
        elif ft==2:
            for x in range(stride): line[x]=(line[x]+prev[x])&255
        elif ft==3:
            for x in range(stride):
                a=line[x-bpp] if x>=bpp else 0
                line[x]=(line[x]+((a+prev[x])>>1))&255
        elif ft==4:
            for x in range(stride):
                a=line[x-bpp] if x>=bpp else 0
                b=prev[x]; c=prev[x-bpp] if x>=bpp else 0
                pa=abs(b-c); pb=abs(a-c); pc=abs(a+b-2*c)
                pr=a if (pa<=pb and pa<=pc) else (b if pb<=pc else c)
                line[x]=(line[x]+pr)&255
        out+=line; prev=line
    return w,h,ch,out

def analyze(path):
    w,h,ch,px=load(path)
    # background = top-left pixel
    bg=px[0:ch]
    tot=w*h
    minx,miny,maxx,maxy=w,h,0,0
    colors=set()
    nonbg=0
    for y in range(h):
        row=y*w*ch
        for x in range(w):
            o=row+x*ch
            r,g,b=px[o],px[o+1],px[o+2]
            if len(colors)<5000: colors.add((r,g,b))
            if abs(r-bg[0])+abs(g-bg[1])+abs(b-bg[2])>24:
                nonbg+=1
                if x<minx:minx=x
                if x>maxx:maxx=x
                if y<miny:miny=y
                if y>maxy:maxy=y
    frac=nonbg/tot
    if nonbg>0:
        bw=(maxx-minx+1)/w; bh=(maxy-miny+1)/h; cx=(minx+maxx)/2/w; cy=(miny+maxy)/2/h
    else:
        bw=bh=cx=cy=0
    print("%s %dx%d nonbg=%.3f contentbbox=%.2fx%.2f center=(%.2f,%.2f) distinctcolors=%d" % (
        path.split('\\')[-1], w,h, frac, bw,bh,cx,cy, len(colors)))

for p in sys.argv[1:]:
    analyze(p)
