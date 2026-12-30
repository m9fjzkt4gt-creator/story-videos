import subprocess, textwrap, sys, os, tempfile
from PIL import Image, ImageDraw, ImageFont
W,H=1080,1920
# usage: python3 make_video.py stories/NAME.txt OUT.mp4  (line 1 = title, then one caption per line)
src_file,out=sys.argv[1],os.path.abspath(sys.argv[2])
L=[l.strip() for l in open(src_file,encoding="utf-8") if l.strip()]
work=tempfile.mkdtemp()
F="/usr/share/fonts/truetype/dejavu/DejaVuSerif%s.ttf"
def font(s,b=False):
    return ImageFont.truetype(F%("-Bold" if b else ""),s)
args=[];dur=[]
for i,t in enumerate(L):
    im=Image.new("RGB",(W,H),(6,6,9));d=ImageDraw.Draw(im)
    f=font(88 if i==0 else 62,i==0)
    lines=textwrap.wrap(t,16 if i==0 else 24);lh=int(f.size*1.5)
    y=(H-lh*len(lines))//2
    for ln in lines:
        d.text((W//2,y),ln,font=f,fill=(190,30,30) if i==0 else (225,222,215),anchor="ma");y+=lh
    im.save(f"{work}/{i:02}.png")
    s=3 if i==0 else max(3.2,len(t.split())*0.42+1.2);dur.append(s)
    args+=["-loop","1","-framerate","30","-t",f"{s:.2f}","-i",f"{work}/{i:02}.png"]
T=sum(dur);n=len(L)
fc="".join(f"[{i}:v]fade=t=in:d=0.5,fade=t=out:st={s-0.4:.2f}:d=0.4[v{i}];" for i,s in enumerate(dur))
fc+="".join(f"[v{i}]" for i in range(n))+f"concat=n={n}:v=1:a=0,format=yuv420p[v];"
fc+=f"[{n}:a][{n+1}:a][{n+2}:a]amix=inputs=3:normalize=0,tremolo=f=0.15:d=0.6,afade=t=in:d=3,afade=t=out:st={T-3:.2f}:d=3[a]"
for src in ["sine=f=55","sine=f=58.3","anoisesrc=c=brown:a=0.15"]:
    args+=["-f","lavfi","-t",f"{T:.2f}","-i",src]
subprocess.run(["ffmpeg","-y","-v","error",*args,"-filter_complex",fc,"-map","[v]","-map","[a]","-c:v","libx264","-crf","23","-c:a","aac",out],check=True)
print(T)
