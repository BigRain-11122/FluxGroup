import zlib, struct, sys
def load(path):
    with open(path,'rb') as f: data=f.read()
    i=8; w=h=ct=None; idat=b''
    while i<len(data):
        ln=struct.unpack('>I',data[i:i+4])[0]; typ=data[i+4:i+8]; ch=data[i+8:i+8+ln]; i+=12+ln
        if typ==b'IHDR': w,h,bd,ct=struct.unpack('>IIBB',ch[:10])
        elif typ==b'IDAT': idat+=ch
        elif typ==b'IEND': break
    raw=zlib.decompress(idat); chn=3 if ct==2 else 4; stride=w*chn
    out=bytearray(); prev=bytearray(stride); p=0
    for y in range(h):
        ft=raw[p]; p+=1; line=bytearray(raw[p:p+stride]); p+=stride
        if ft==1:
            for x in range(chn,stride): line[x]=(line[x]+line[x-chn])&255
        elif ft==2:
            for x in range(stride): line[x]=(line[x]+prev[x])&255
        elif ft==3:
            for x in range(stride):
                a=line[x-chn] if x>=chn else 0
                line[x]=(line[x]+((a+prev[x])>>1))&255
        elif ft==4:
            for x in range(stride):
                a=line[x-chn] if x>=chn else 0; b=prev[x]; c=prev[x-chn] if x>=chn else 0
                pa=abs(b-c); pb=abs(a-c); pc=abs(a+b-2*c)
                pr=a if (pa<=pb and pa<=pc) else (b if pb<=pc else c)
                line[x]=(line[x]+pr)&255
        out+=line; prev=line
    return w,h,chn,out
def ascii_art(path, CW=72, CH=30):
    w,h,chn,px=load(path)
    ramp=" .:-=+*#%@"
    lums=[]; tot=0; n=0; bright=0
    for cy in range(CH):
        line=[]
        for cx in range(CW):
            x0=int(cx*w/CW); x1=max(x0+1,int((cx+1)*w/CW))
            y0=int(cy*h/CH); y1=max(y0+1,int((cy+1)*h/CH))
            s=0;c=0
            for y in range(y0,y1,2):
                for x in range(x0,x1,2):
                    o=(y*w+x)*chn; l=(px[o]*30+px[o+1]*59+px[o+2]*11)//100
                    s+=l;c+=1
            l=s//max(1,c); lums.append(l); tot+=l; n+=1
            if l>64: bright+=1
            line.append(ramp[min(9,l*10//256)])
        print("".join(line))
    mean=tot//n
    import statistics
    sd=int(statistics.pstdev(lums))
    print("STATS mean=%d std=%d bright%%=%d distinctcells=%d" % (mean, sd, bright*100//n, len(set(lums))))
for p in sys.argv[1:]:
    print("=== "+p.split('\\')[-1]+" ===")
    ascii_art(p)
    print()
