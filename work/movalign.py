import sys, subprocess, numpy as np
FF='C:/claude/utils/ffmpeg-9.0.1-essentials_build/bin/ffmpeg.exe'
def sig(path, crop):
    vf=(crop+',' if crop else '')+'scale=32:24,format=gray'
    p=subprocess.run([FF,'-v','error','-i',path,'-vf',vf,'-f','rawvideo','-'],capture_output=True)
    return np.frombuffer(p.stdout,np.uint8).reshape(-1,24*32).astype(float)
X='kotor2-kr-patch/work/movies/orig/'; S='E:/kotor2ns/romfs/Localized/English/Movies/'
for n in sys.argv[1:]:
    cs='crop=1920:816:0:132' if n=='PerMov01' else 'crop=1440:1080:240:0'
    a=sig(X+n+'.bik',None); b=sig(S+n+'.bik',cs)
    a=(a-a.mean(1,keepdims=True)); b=(b-b.mean(1,keepdims=True))
    res=[]
    for st in range(0,len(a)-60,150):
        w=a[st:st+60]; best=None
        for d in range(-250,251):
            if st+d<0 or st+d+60>len(b): continue
            e=np.abs(b[st+d:st+d+60]-w).mean()
            if best is None or e<best[0]: best=(e,d)
        res.append((st,best[1],round(best[0],1)))
    print(n,len(a),len(b),res)
