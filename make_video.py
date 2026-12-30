# usage: python3 make_video.py STORY.txt OUT.mp4 [VOICE.wav STARTS]
# STORY: line 1 = title, then one caption per line.
# STARTS: comma-separated second at which the voice begins each line (title included).
import subprocess, textwrap, sys, os, tempfile, wave
from PIL import Image, ImageDraw, ImageFont
W,H=1080,1920
story,out=sys.argv[1],os.path.abspath(sys.argv[2])
voice=sys.argv[3] if len(sys.argv)>3 else None
L=[l.strip() for l in open(story,encoding="utf-8") if l.strip()]
n=len(L); work=tempfile.mkdtemp()
F="/usr/share/fonts/truetype/dejavu/DejaVuSerif%s.ttf"
if voice:
    starts=[float(x) for x in sys.argv[4].split(",")]
    assert len(starts)==n, f"need {n} start times"
    with wave.open(voice) as w: length=w.getnframes()/w.getframerate()
    cuts=[0]+[s-0.15 for s in starts[1:]]+[length+1.5]
    dur=[b-a for a,b in zip(cuts,cuts[1:])]; fin,fout=0.2,0.15
else:
    dur=[3 if i==0 else max(3.2,len(t.split())*0.42+1.2) for i,t in enumerate(L)]; fin,fout=0.5,0.4
args=[]
for i,t in enumerate(L):
    im=Image.new("RGB",(W,H),(6,6,9));d=ImageDraw.Draw(im)
    f=ImageFont.truetype(F%("-Bold" if i==0 else ""),88 if i==0 else 62)
    lines=textwrap.wrap(t,16 if i==0 else 24);lh=int(f.size*1.5)
    y=(H-lh*len(lines))//2
    for ln in lines:
        d.text((W//2,y),ln,font=f,fill=(190,30,30) if i==0 else (225,222,215),anchor="ma");y+=lh
    im.save(f"{work}/{i:02}.png")
    args+=["-loop","1","-framerate","30","-t",f"{dur[i]:.3f}","-i",f"{work}/{i:02}.png"]
T=sum(dur)
fc="".join(f"[{i}:v]{'' if i==0 else f'fade=t=in:d={fin},'}fade=t=out:st={s-fout:.3f}:d={fout}[v{i}];" for i,s in enumerate(dur))
fc+="".join(f"[v{i}]" for i in range(n))+f"concat=n={n}:v=1:a=0,fps=30,format=yuv420p[v];"
for src in ["sine=f=55","sine=f=58.3","anoisesrc=c=brown:a=0.15"]:
    args+=["-f","lavfi","-t",f"{T:.2f}","-i",src]
fc+=f"[{n}:a][{n+1}:a][{n+2}:a]amix=inputs=3:normalize=0,tremolo=f=0.15:d=0.6,afade=t=in:d=2,afade=t=out:st={T-2:.2f}:d=2[bed];"
if voice:
    args+=["-i",voice]
    fc+=f"[bed]volume=0.35[b];[{n+3}:a]aresample=48000,apad[s];[b][s]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5[a]"
else:
    fc+="[bed]anull[a]"
subprocess.run(["ffmpeg","-y","-v","error",*args,"-filter_complex",fc,"-map","[v]","-map","[a]","-c:v","libx264","-crf","23","-c:a","aac","-ar","48000","-t",f"{T:.2f}",out],check=True)
print(round(T,2))
