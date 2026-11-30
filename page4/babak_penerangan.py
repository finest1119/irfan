"""Animated technical inserts for the BM pilot edits; render at review size only."""
import io
import math
import subprocess
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
W,H,S = 360,640,2
WHITE = '#FAF7EC'
MINT = '#81E2C9'
GOLD = '#F7BE78'
MUTED = '#AAC2C6'
GRID = '#355158'
TAU = 2*math.pi

def clamp(t):
    return max(0,min(1,t))

def ease(t):
    t=clamp(t)
    return t*t*(3-2*t)

@lru_cache(maxsize=16)
def font(size):
    return ImageFont.truetype(str(ROOT/'review-fonts'/'Montserrat-Bold.ttf'),size*S)

class Canvas:
    def __init__(self,im):
        self.im=im
        self.d=ImageDraw.Draw(im)
    def line(self,pts,col,width=1):
        self.d.line([(round(x*S),round(y*S)) for x,y in pts],fill=col,width=round(width*S),joint='curve')
    def poly(self,pts,col):
        self.d.polygon([(round(x*S),round(y*S)) for x,y in pts],fill=col)
    def dot(self,x,y,r,col):
        self.d.ellipse(tuple(round(z*S) for z in (x-r,y-r,x+r,y+r)),fill=col)
    def txt(self,x,y,s,size,col=WHITE,anchor='la'):
        self.d.text((round(x*S),round(y*S)),s,font=font(size),fill=col,anchor=anchor)
    def arrow(self,x,y,x2,y2,col):
        self.line([(x,y),(x2,y2)],col,2)
        a=math.atan2(y2-y,x2-x)
        self.poly([(x2,y2),(x2-8*math.cos(a-.50),y2-8*math.sin(a-.50)),(x2-8*math.cos(a+.50),y2-8*math.sin(a+.50))],col)

def water_head(c,t,duration):
    high=297+38*ease((t-3)/(duration-4)); low=375
    c.txt(27,268,'Kolam',14);c.txt(281,340,'Hilir',14)
    c.poly([(28,high),(169,high),(169,382),(28,382)],'#267C80')
    c.poly([(214,low),(333,low),(333,382),(214,382)],'#267C80')
    for left,right,y in [(28,169,high),(214,333,low)]:
        c.line([(x,y+1.2*math.sin(x*.13-t*2)) for x in range(left,right+1,3)],MINT,2)
    c.line([(24,290),(24,385),(174,385),(174,362)],MUTED,3)
    c.line([(174,291),(174,352),(217,352)],MUTED,3)
    c.line([(174,362),(217,362)],MUTED,3)
    c.line([(210,384),(335,384)],MUTED,3)
    reach=30-12*ease((t-3)/(duration-4))
    arc=[(215+u*reach,357+18*u*u) for u in [i/22 for i in range(23)]]
    c.line([(171,357),(215,357)]+arc,MINT,4)
    for i in range(3):
        u=(i/3+t*.66)%1;c.dot(215+u*reach,357+18*u*u,1.4,WHITE)
    c.line([(106,high),(130,high)],WHITE,1)
    c.line([(106,357),(171,357)],WHITE,1)
    c.arrow(120,(high+357)/2,120,high,GOLD);c.arrow(120,(high+357)/2,120,357,GOLD)
    c.line([(24,411),(42,411)],GOLD,3);c.txt(50,399,'Tinggi air di atas bukaan',15)

def hydrograph(c,t,duration):
    # A linear reservoir with unit time steps. Inflow and outflow have the same units.
    series=[];out=0
    for i in range(121):
        inflow=max(0,min(i/32,(66-i)/34))
        out+=(inflow-out)/22
        series.append((inflow,out))
    c.txt(24,266,'Contoh model  ·  Kadar aliran relatif',12,MUTED)
    for y in (303,342,381):c.line([(31,y),(325,y)],GRID)
    c.line([(31,290),(31,381),(330,381)],MUTED)
    c.txt(327,383,'Masa',11,MUTED,'ra')
    incoming=[(31+i*2.42,381-a*81) for i,(a,_) in enumerate(series)]
    outgoing=[(31+i*2.42,381-b*81) for i,(_,b) in enumerate(series)]
    for points,progress,col in [(incoming,clamp(t/(duration*.51)),GOLD),(outgoing,clamp((t-1.8)/(duration*.60)),MINT)]:
        n=min(len(points),max(1,round(progress*120)+1))
        if n>1:c.line(points[:n],col,2.8);c.dot(*points[n-1],3,col)
        top=min(points,key=lambda p:p[1])
        if progress>.80:c.dot(*top,4,col)
    for x,name,col in [(27,'Masuk',GOLD),(166,'Keluar',MINT)]:
        c.line([(x,413),(x+20,413)],col,3);c.txt(x+28,401,name,16)

def spin(c,x,y,r,turns,tyre):
    angle=TAU*turns
    c.dot(x,y,r,'#97A8A5' if tyre else '#E5AB64')
    c.dot(x,y,r-2,'#273441' if tyre else '#384A5C')
    c.dot(x,y,r*.78,'#132636' if tyre else '#223547')
    for i in range(12 if tyre else 8):
        theta=angle+TAU*i/(12 if tyre else 8)
        a=(x+math.cos(theta)*r*.17,y+math.sin(theta)*r*.17)
        b=(x+math.cos(theta)*r*.76,y+math.sin(theta)*r*.76)
        c.line([a,b],'#78919C' if tyre else '#8F9E9A',1.2)
    c.dot(x,y,r*.16,'#A1B4B4')
    c.line([(x+math.cos(angle)*r*.66,y+math.sin(angle)*r*.66),(x+math.cos(angle)*r*.95,y+math.sin(angle)*r*.95)],WHITE,4)

def contact(c,t,duration):
    # Zoom on the tangent point. At contact the two rims move upwards together.
    ratio=.55/.096
    a=-.055*t
    spin(c,2,354,118,a,True);spin(c,120+118/ratio,354,118/ratio,-a*ratio,False)
    c.dot(120,354,4,GOLD)
    c.line([(124,351),(174,318),(207,318)],GOLD,1)
    c.txt(183,291,'Titik sentuhan',14,GOLD)
    for x in (111,129):c.arrow(x,348,x,320,MINT)
    c.txt(193,352,'Gerak permukaan',13)
    c.txt(193,371,'sehala',16,MINT)

def count(c,t,duration):
    progress=ease((t-1.0)/(duration-3))
    ratio=.55/.096
    for x,r,turn,label,col in [(89,41,-progress,'Tayar',MINT),(257,32,progress*ratio,'Penggelek',GOLD)]:
        spin(c,x,332,r,turn,label=='Tayar')
        c.txt(x,271,label,16,col,'ma')
        c.txt(x,377,f'{abs(turn):.2f}',23,WHITE,'ma')
    c.txt(174,413,'Bilangan pusingan',13,MUTED,'ma')

# Each close-up is an original v3 plate; the animated diagrams below use a fixed datum.
PLATES={
    ('ED-01',0):('beat4_outflow.png',.54,'Jarak pancutan air',water_head),
    ('ED-01',1):('beat2_inflow.png',.45,'Bila air tiba di hilir?',hydrograph),
    ('SME-01',0):('beat2_tapi_roller_tergelincir.png',.60,'Tayar dan penggelek',contact),
    ('SME-01',1):('beat1_hook.png',.36,'Satu pusingan tayar',count),
}

def frames(folder,episode,index,duration,fps):
    filename,cy,title,draw=PLATES[(episode,index)]
    if episode=='SME-01' and index==0:
        # Show the actual rubber cartridge fitted by Bar during the replay.
        sample=subprocess.check_output(['ffmpeg','-v','error','-threads','1','-ss','32','-i',
            str(folder/'review'/'picture.mp4'),'-frames:v','1','-f','image2pipe','-vcodec','png','-'])
        with Image.open(io.BytesIO(sample)) as source:
            plate=source.convert('RGB')
        cy=.51
    else:
        with Image.open(folder/'out_v3'/'preview'/filename) as source:
            plate=source.convert('RGB')
    ed=episode=='ED-01'
    base=Image.new('RGB',(W*S,H*S),'#122B31' if ed else '#132438')
    template=Canvas(base)
    template.line([(0,200),(360,200)],MINT if ed else GOLD,2)
    template.txt(23,216,title,20 if len(title)>25 else 23)
    template.line([(23,255),(337,255)],GRID)
    for f in range(duration*fps):
        t=f/fps
        img=base.copy()
        u=ease(t/duration)
        w=plate.width*(.99-.065*u);h=w*198/W
        x=(plate.width-w)*(.45+.12*u);y=min(plate.height-h,max(0,plate.height*cy-h/2))
        crop=plate.resize((W*S,198*S),Image.Resampling.BICUBIC,(x,y,x+w,y+h))
        img.paste(crop,(0,0))
        panel=img.copy()
        draw(Canvas(panel),t,duration)
        bounds=(0,260*S,W*S,434*S)
        img.paste(panel.crop(bounds),(0,260*S))
        yield img.resize((W,H),Image.Resampling.LANCZOS).tobytes()
