"""Assemble a 48 s CPU review edit from the small v3 pilot and newly rendered preview frames."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
PILOT=HERE.parent/'out_v3'/'preview'
W,H,FPS=270,480,12
def encode(args):
    subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-filter_threads','1','-threads','1',*args],check=True)
def add_original(source,seconds,start=0):
    frames=round(seconds*FPS)
    args=['-ss',str(start),'-i',str(PILOT/source),'-vf',f'fps={FPS},scale={W}:{H}:flags=lanczos,setsar=1']
    create(args,frames)
def add_render(folder,seconds,start=0):
    first_frame=1+round(start*8)
    args=['-framerate','8','-start_number',str(first_frame),'-i',str(HERE/folder/'%04d.jpg'),
          '-vf',f'framerate=fps={FPS}:interp_start=16:interp_end=228:scene=8,tpad=stop_mode=clone:stop_duration=0.25,scale={W}:{H}:flags=lanczos,setsar=1']
    create(args,round(seconds*FPS))
def photo(source,seconds,z0,z1,xa,xb,ya,yb):
    # Pan between physical details using the original 432 x 768 source and an eased transition.
    # A modest supersampled move avoids step artefacts in these intentionally small previews.
    n=seconds*FPS
    t=f'(on/{n-1})';u=f'({t}*{t}*(3-2*{t}))'
    scale=f'{z0}+({z1}-{z0})*{u}'
    xpos=f'(iw-iw/zoom)*({xa}+({xb}-{xa})*{u})'
    ypos=f'(ih-ih/zoom)*({ya}+({yb}-{ya})*{u})'
    vf=f"scale=864:1536:flags=lanczos,zoompan=z='{scale}':x='{xpos}':y='{ypos}':d={n}:s={W}x{H}:fps={FPS},setsar=1"
    create(['-i',str(PILOT/source),'-vf',vf],n)
def create(args,n):
    path=temp/f'shot{len(clips):02}.mp4'
    encode([*args,'-frames:v',str(n),'-an','-threads','1','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',str(path)])
    clips.append(path)
with TemporaryDirectory(dir=HERE,prefix='.sme-edit-') as work:
    temp=Path(work);clips=[]
    add_original('hook_6s.mp4',6)
    photo('beat1_hook.png',4,1.76,1.19,.96,.58,.37,.46)
    photo('beat2_tapi_roller_tergelincir.png',4,1.05,1.67,.56,.63,.54,.59)
    # Both trials start with the same view of Bar's pedal stroke.
    add_original('hook_6s.mp4',1.5,start=0.5)
    add_render('.drive-preview',13.5,start=1.5)
    add_original('hook_6s.mp4',1.5,start=0.5)
    add_render('.drive-preview',7.5,start=16.5)
    photo('beat3_jadi_pemacu.png',3,1.29,1.57,.65,.87,.47,.29)
    add_render('.pour-preview',4)
    photo('beat4_segelas_jus.png',3,1.09,1.02,.52,.53,.48,.47)
    lst=temp/'sequence.txt'
    lst.write_text(''.join("file '"+p.name+"'\n" for p in clips))
    encode(['-f','concat','-safe','1','-i',str(lst),'-c','copy','-movflags','+faststart',str(temp/'picture.mp4')])
    (temp/'picture.mp4').replace(HERE/'picture.mp4')
