import json, subprocess, sys, numpy as np
from PIL import Image, ImageFilter
W,H,FPS=1080,1920,30
plan=json.load(open('plan.json')); man=json.load(open('ov/manifest.json')); faces=json.load(open('faces.json'))
K=plan['keep']
def m(t):
    o=0
    for a,b in K:
        if t<a: return None
        if t<=b: return o+(t-a)
        o+=b-a
    return None
F=[(m(t),cx,cy) for t,cx,cy,w in faces if m(t) is not None]
def face_at(a,b):
    xs=[(cx,cy) for t,cx,cy in F if a<=t<=b] or [(683,1112)]
    return float(np.median([x for x,_ in xs])), float(np.median([y for _,y in xs]))
Z=[(a,b)+face_at(a,b) for a,b in plan['zooms']]
ZMAX=1.12; EASE=0.4
def ease(x): x=min(max(x,0),1); return 1-(1-x)**3
def zoom(t):
    for a,b,fx,fy in Z:
        if a<=t<b: p=ease((t-a)/EASE); return 1+(ZMAX-1)*p, fx, fy, p
    return 1,W/2,H/2,0
ld=lambda f: Image.open('ov/'+f).convert('RGBA')
caps=[(c['s'],c['e'],ld(c['file'])) for c in man['captions']]
hook=ld(man['hook']['file']); labels=[(l['s'],ld(l['file'])) for l in man['labels']]; card=ld(man['card']['file'])
CAPY=742; HOOKY=222; HOOKD=3.3; LABY=236; LABD=2.6; TAUPE=(150,142,135,255)
def put(base, im, x, y, alpha=1.0):
    if alpha<=0: return
    if alpha<1:
        im=im.copy(); a=im.getchannel('A').point(lambda v: int(v*alpha)); im.putalpha(a)
    base.alpha_composite(im,(int(x),int(y)))
dur=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0','cut.mp4']))
N=int(round(dur*FPS)); ENDD=3.2; NE=int(ENDD*FPS)
dec=subprocess.Popen(['ffmpeg','-v','error','-i','cut.mp4','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','cut.mp4',
  '-map','0:v','-map','1:a','-af',f'apad=pad_dur={ENDD},afade=t=out:st={dur-0.4:.2f}:d=0.4','-t',f'{dur+ENDD:.3f}',
  '-c:v','libx264','-preset','slow','-crf','17','-profile:v','high','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
  '-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart','out.mp4'],stdin=subprocess.PIPE)
last=None; i=0
while True:
    raw=dec.stdout.read(W*H*3)
    if len(raw)<W*H*3: break
    t=i/FPS
    fr=Image.frombuffer('RGB',(W,H),raw)
    z,fx,fy,p=zoom(t)
    if z>1.0005:
        cw,ch=W/z,H/z
        cx=W/2+(fx-W/2)*p; cy=H/2+(fy-H/2)*p
        x0=min(max(cx-cw/2,0),W-cw); y0=min(max(cy-ch/2,0),H-ch)
        fr=fr.resize((W,H),Image.BICUBIC,box=(x0,y0,x0+cw,y0+ch))
    base=fr.convert('RGBA')
    # caption
    for s,e,im in caps:
        if s<=t<e:
            a=min(1,(t-s)/0.12); put(base,im,(W-im.width)//2,CAPY-im.height//2+(1-a)*10,a); break
    # section labels
    for s,im in labels:
        if s<=t<s+LABD:
            a=min(1,(t-s)/0.35,(s+LABD-t)/0.35); put(base,im,46-(1-min(1,(t-s)/0.35))*30,LABY,a)
    # hook
    if t<HOOKD+0.3:
        a=min(1,(t+0.15)/0.4,(HOOKD+0.3-t)/0.3); put(base,hook,(W-hook.width)//2,HOOKY-(1-min(1,(t+0.15)/0.4))*30,a)
    # progress bar
    arr=np.asarray(base).copy(); bw=int(W*min(1,t/dur))
    arr[H-8:H,:,:3]=(arr[H-8:H,:,:3]*0.65+255*0.35).astype(np.uint8); arr[H-8:H,:bw]=TAUPE
    out=Image.fromarray(arr,'RGBA').convert('RGB')
    enc.stdin.write(out.tobytes()); last=fr; i+=1
    if i%300==0: print(i,'/',N,flush=True)
# end card
bg=last.filter(ImageFilter.GaussianBlur(22)).convert('RGBA')
dark=Image.new('RGBA',(W,H),(34,35,35,0))
for j in range(NE):
    t=j/FPS; p=ease(t/0.5)
    b=bg.copy(); ov=Image.new('RGBA',(W,H),(34,35,35,int(255*0.45*p))); b.alpha_composite(ov)
    put(b,card,(W-card.width)//2,int(H*0.42-card.height/2+(1-p)*50),p)
    enc.stdin.write(b.convert('RGB').tobytes())
enc.stdin.close(); enc.wait(); print('done',i,NE)
