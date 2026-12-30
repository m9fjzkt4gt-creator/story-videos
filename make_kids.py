import math, wave, array, random, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont
# usage: python3 make_kids.py kids/SONG.txt OUT.mp4 v1.wav ... v6.wav
# SONG: 6 lines "move|caption"; moves: wiggle, hop, flap, stomp, spin, freeze. Each voice clip under 3.8 s.
song,out,V=sys.argv[1],sys.argv[2],sys.argv[3:]
L=[l.strip().split("|",1) for l in open(song,encoding="utf-8") if l.strip()]
assert len(L)==6 and len(V)==6, "need 6 lines and 6 voice clips"
M=[m for m,_ in L]; T=[c for _,c in L]
work=tempfile.mkdtemp()
R=48000; LEN=27.0; N=int(R*LEN); beat=0.5
mix=[0.0]*N
def note(t,f,d,a,sq=False):
    s=int(t*R)
    for i in range(int(d*R)):
        if s+i>=N: break
        x=i/R; v=math.sin(2*math.pi*f*x)
        if sq: v+=0.3*math.sin(6*math.pi*f*x)
        mix[s+i]+=a*v*min(1,x*200)*math.exp(-4*x/d)
chords=[(261.63,329.63,392.0),(349.23,440.0,523.25),(392.0,493.88,587.33),(261.63,329.63,392.0)]
for b in range(int(LEN/beat)):
    t=b*beat; c=chords[(b//4)%4]
    note(t,c[0]/4,0.35,0.22)
    note(t+0.25,c[1],0.15,0.05,True); note(t+0.25,c[2],0.15,0.05,True)
    note(t,c[[0,1,2,1][b%4]]*2,0.3,0.09)
    note(t,70,0.12,0.3)
    if b%2:
        s=int(t*R)
        for i in range(int(.06*R)):
            if s+i<N: mix[s+i]+=random.uniform(-.1,.1)*(1-i/(.06*R))
for k,v in enumerate(V):
    raw=subprocess.run(["ffmpeg","-v","error","-i",v,"-ac","1","-ar",str(R),"-f","s16le","-"],capture_output=True,check=True).stdout
    a=array.array("h",raw); s=int((2+k*4+0.1)*R)
    for i,x in enumerate(a):
        if s+i<N: mix[s+i]=mix[s+i]*0.7+x/32768*1.1
p=max(map(abs,mix))
with wave.open(work+"/audio.wav","wb") as w:
    w.setnchannels(1);w.setsampwidth(2);w.setframerate(R)
    w.writeframes(array.array("h",[int(x/p*30000) for x in mix]).tobytes())
W,H,FPS=720,1280,30
F=lambda s:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",s)
BG=[(135,206,250),(255,214,102),(170,230,160),(255,170,190),(196,170,255),(255,180,120),(140,225,225)]
def buddy(d,x,y,col,r,move,ph,frozen):
    s=0 if frozen else math.sin(ph); hop=0 if frozen else abs(math.sin(ph))*60
    wig=s*30 if move=="wiggle" else 0
    if move in("hop","stomp"): hop*=1.8
    y-=hop; x+=wig
    if move=="spin" and not frozen: x+=math.cos(ph/2)*60
    sq=r*(0 if frozen else 0.08*math.cos(2*ph))
    for side in(-1,1):
        arm=side*r*1.55; ay=-r*0.9*s*side if move!="flap" else -r*s
        d.line([(x+side*r*.8,y),(x+arm,y+ay)],fill=col,width=22)
        d.ellipse([x+arm-18,y+ay-18,x+arm+18,y+ay+18],fill=col)
        d.line([(x+side*r*.4,y+r*.8),(x+side*r*.6,y+r*1.45)],fill=col,width=26)
        d.ellipse([x+side*r*.6-30,y+r*1.35,x+side*r*.6+30,y+r*1.6],fill=(60,60,90))
    d.ellipse([x-r-sq,y-r+sq,x+r+sq,y+r-sq],fill=col,outline=(60,60,90),width=6)
    for side in(-1,1):
        ex,ey=x+side*r*.35,y-r*.25
        d.ellipse([ex-22,ey-26,ex+22,ey+26],fill="white")
        d.ellipse([ex-10,ey-8,ex+10,ey+14],fill=(30,30,50))
    d.chord([x-r*.4,y,x+r*.4,y+r*.55],0,180,fill=(130,40,60))
ff=subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",work+"/audio.wav","-vf","scale=1080:1920","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-shortest",out],stdin=subprocess.PIPE)
for n in range(int(LEN*FPS)):
    t=n/FPS; k=min(5,int((t-2)//4)) if t>=2 else -1
    im=Image.new("RGB",(W,H),BG[k+1]);d=ImageDraw.Draw(im)
    for i in range(14):
        cx=(i*137)%W; cy=(i*263+t*60)%H
        d.ellipse([cx-12,cy-12,cx+12,cy+12],fill="white")
    d.rectangle([0,1040,W,H],fill=(100,190,100))
    move=M[k] if k>=0 else ""
    frozen=move=="freeze" and (t-2-k*4)<2.3; ph=t*math.pi/beat
    buddy(d,360,700,(255,120,90),130,move,ph,frozen)
    buddy(d,140,930,(90,150,255),70,move,ph+1.5,frozen)
    buddy(d,580,930,(250,200,40),70,move,ph+1.5,frozen)
    title="Dance with me!" if k<0 else T[k]
    words=title.split(); lines=[""]
    for w in words:
        if len(lines[-1])+len(w)>13 and lines[-1]: lines.append("")
        lines[-1]=(lines[-1]+" "+w).strip()
    for j,l in enumerate(lines):
        d.text((360,180+j*90),l,font=F(70),anchor="mm",fill="white",stroke_width=8,stroke_fill=(60,60,90))
    ff.stdin.write(im.tobytes())
ff.stdin.close(); assert ff.wait()==0
