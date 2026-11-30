"""Small, deterministic rain and water accents on the pilot photographic plates."""
from pathlib import Path
from math import cos, sin, pi
import random
import subprocess

W,H,FPS=270,480,12

def finish(source,output):
    rain=random.Random(9401)
    drops=[(rain.uniform(-20,W+30),rain.uniform(0,460),rain.uniform(160,340),rain.uniform(.2,1)) for _ in range(82)]
    bpf=W*H*3
    ffbase=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-threads','2','-filter_threads','2']
    p1=subprocess.Popen(ffbase+['-i',str(source),'-pix_fmt','rgb24','-f','rawvideo','pipe:1'],stdout=subprocess.PIPE)
    p2=subprocess.Popen(ffbase+['-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-threads','2','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(output)],stdin=subprocess.PIPE)
    frame=0
    def put(x,y,opacity,col):
        if x<0 or y<0 or x>=W or y>=H:return
        idx=(int(y)*W+int(x))*3
        for c in range(3):buf[idx+c]=int(buf[idx+c]+opacity*(col[c]-buf[idx+c]))
    def line(x1,y1,x2,y2,alpha,col):
        steps=max(1,round(max(abs(x2-x1),abs(y2-y1))))
        for i in range(steps+1):
            u=i/steps;x=x1+(x2-x1)*u;y=y1+(y2-y1)*u
            ix=int(x);iy=int(y);fx=x-ix;fy=y-iy
            for dx,dy,w in ((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)):put(ix+dx,iy+dy,alpha*w,col)
    try:
        while True:
            data=p1.stdout.read(bpf)
            if not data:break
            if len(data)!=bpf:raise RuntimeError('Partial preview frame')
            buf=bytearray(data); t=frame/FPS
            if 5.5<=t<10:
                local=t-5.5
                for ox,oy,s,k in drops:
                    y=(oy+local*s) % 368-16
                    if not 1<y<260:continue
                    x=(ox-(y+16)*.15+W)%W;fade=min(1,(260-y)/36)
                    line(x,y,x-1.9*k,y+10*k,.26*k*fade,(214,228,225))
            if 3.5<=t<5.5 or 40.5<=t<46:
                if t<5.5: start,sec,z0,z1,xf,yf=3.5,2,1.20,1.10,.80,.58
                elif t<43.25:start,sec,z0,z1,xf,yf=40.5,2.75,1.14,1.27,.78,.55
                else:start,sec,z0,z1,xf,yf=43.25,2.75,1.56,1.67,.87,.60
                z=z0+(z1-z0)*(1-cos(pi*(t-start)/sec))/2
                def proj(x,y):return (x*z-(z-1)*W*xf,y*z-(z-1)*H*yf)
                # The tiny expanding rings stay on the receiving water, around the contact.
                for phase in (0,.5):
                    u=((t-start)*1.03+phase)%1
                    cen=proj(232.8+1.3*u,294.1+1.0*u)
                    rr=(2+11*u)*z;prev=None
                    for j in range(26):
                        theta=(j/25)*1.65*pi+.14*pi
                        q=(cen[0]+rr*cos(theta),cen[1]+.28*rr*sin(theta))
                        if prev:line(*prev,*q,.25*(1-u),(198,226,207))
                        prev=q
            p2.stdin.write(buf);frame+=1
    finally:
        p1.stdout.close();p2.stdin.close()
    if p1.wait() or p2.wait() or frame!=552:raise RuntimeError(f'Preview encode failed or duration mismatch ({frame} frames)')
if __name__=='__main__':
    import sys
    finish(Path(sys.argv[1]),Path(sys.argv[2]))
