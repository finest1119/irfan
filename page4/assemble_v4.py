"""Assemble either pilot from verified v4 frames, the matching recording and approved cards."""
import argparse
import bisect
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image,ImageDraw,ImageFont,ImageFilter
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
from page_watermark import stamp
from reel_v4_audio import ROOT,PILOTS,MODEL,beats
from reel_v4_render import FPS,PREVIEW_STEP,PREVIEW_SIZE,MASTER_SIZE,png_ok,source_digest

STYLE={
    'KBD':dict(logo='logo_C.png',name='Kita Buat Dia',paper='#F0F5FF',ink='#193EAA',accent='#8AF0D6',
               caption='#F6F8FF',caption_size=66,shadow=(14,19,29),
               place='Terengganu',issue='Lebihan buah bermusim · 17 Nov 2026',preset='sme',
               setup='Kisar tembikai',payoff='GUNA KAKI?',hero=103),
    'DBT':dict(logo='logo_A.png',name='Di Belakang Tabir',paper='#F8F4E7',ink='#18343D',accent='#63CEB2',
               caption='#FFFEF9',caption_size=62,shadow=(18,45,54),
               place='Kelantan',issue='Ramalan risiko banjir JPS · 26 Nov 2026',preset='ed',
               setup='Hujan dah reda.',payoff='AIR DARI MANA?',hero=55),
}
FONT=ROOT/'review-fonts/Montserrat-Bold.ttf'


def safe_lines(draw,text,font,maxwidth):
    if draw.textlength(text,font=font)<=maxwidth:return [text]
    tokens=text.split()
    pairs=[(' '.join(tokens[:i]),' '.join(tokens[i:])) for i in range(1,len(tokens))]
    lines=min(pairs,key=lambda p:max(draw.textlength(s,font=font) for s in p))
    if any(draw.textlength(line,font=font)>maxwidth for line in lines):
        raise ValueError(f'Caption exceeds mobile safe area: {text}')
    return lines


def overlay(width,height,info,logo,card,opening,tag,guide):
    factor=width/1080
    n=lambda v:round(v*factor)
    image=Image.new('RGBA',(width,height))
    d=ImageDraw.Draw(image)
    big=ImageFont.truetype(str(FONT),n(info['caption_size']))
    small=ImageFont.truetype(str(FONT),n(33));tiny=ImageFont.truetype(str(FONT),n(29))
    if opening:
        # A short clear strip below the Reels controls. Its edge fades into the actual scene.
        for yy in range(n(78),n(402)):
            a=int(162*min(1,(yy-n(78))/max(1,n(55)),(n(402)-yy)/max(1,n(85))))
            d.line((0,yy,width,yy),fill=(12,24,31,max(0,a)))
        image.alpha_composite(logo,(n(67),n(147)))
        d.text((n(162),n(145)),info['name'],font=small,fill='white',stroke_width=n(1),stroke_fill=info['ink'])
        d.text((n(162),n(190)),'Ilustrasi 3D · '+info['place'],font=tiny,fill=info['accent'],
               stroke_width=max(1,n(1)),stroke_fill=info['ink'])
        if opening==2:d.text((n(66),n(248)),info['issue'],font=tiny,fill='white')
    if tag:
        box=d.textbbox((0,0),tag,font=small)
        w=box[2]-box[0]
        d.rounded_rectangle((n(64),n(204),n(104)+w,n(275)),radius=n(9),fill=info['ink'])
        d.rectangle((n(64),n(204),n(74),n(275)),fill=info['accent'])
        d.text((n(86),n(239)),tag,anchor='lm',font=small,fill=info['paper'])
    if card:
        anchor=(n(500),n(1404))
        lines=safe_lines(d,card,big,n(851))
        shadow=Image.new('RGBA',image.size);sd=ImageDraw.Draw(shadow)
        positions=[(anchor[0],anchor[1]-n(75)*(len(lines)-1-i)) for i in range(len(lines))]
        for (x,y),line in zip(positions,lines):
            sd.text((x,y+n(5)),line,anchor='ms',font=big,fill=(*info['shadow'],224),
                    stroke_width=max(1,n(6)),stroke_fill=(*info['shadow'],210))
        image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(max(.7,n(3)))))
        for xy,line in zip(positions,lines):
            d.text(xy,line,font=big,anchor='ms',fill=info['caption'],stroke_width=max(1,n(2)),stroke_fill=(*info['shadow'],244))
    if guide and opening:
        label='Suara panduan'
        d.text((n(65),n(312)),label,font=tiny,fill=info['paper'],stroke_width=max(1,n(2)),stroke_fill=info['ink'])
    stamp(image, info["name"])
    return image


def list_file(path,items):
    # Relative assets are deliberately resolved from the concat file, independent of shell cwd.
    def quoted(p):return "'"+str(p.resolve()).replace("'","'\\''")+"'"
    with path.open('w') as out:
        out.write('ffconcat version 1.0\n')
        for p,frames in items:
            out.write(f'file {quoted(p)}\noption framerate {FPS}\nduration {frames/FPS:.9f}\n')
        out.write(f'file {quoted(items[-1][0])}\noption framerate {FPS}\n')


def cover(episode,src,brand,work,dest):
    # Use the same executable Layout A and type faces as the two English pages.
    info=STYLE[episode]; shared=ROOT.parent/'tools'; preset=info['preset']
    raw=(shared/'thumb_styles'/f'{preset}.json').read_text()
    subs=({'#14212E':info['ink'],'#F4F1EA':info['paper'],'#FF7A1A':info['accent']} if episode=='KBD' else
          {'#1B1F24':info['ink'],'#00B3A4':info['accent'],'#FFB000':'#22806B','#FFFFFF':info['paper']})
    for old,new in subs.items():raw=raw.replace(old,new)
    style=json.loads(raw)
    style['badge']=None;style['text_top']=424
    if episode=='DBT': style['payoff']['min_size']=86
    st=work/'layout-a.json';st.write_text(json.dumps(style))
    picture=Image.open(src).convert('RGB').resize(MASTER_SIZE,Image.Resampling.LANCZOS)
    # Leave the eye line/mouth of the pipe clear below the two-tier heading.
    offset=236 if episode=='KBD' else 206
    canvas=Image.new('RGB',MASTER_SIZE,info['ink'])
    canvas.paste(picture.crop((0,0,1080,offset)).transpose(Image.Transpose.FLIP_TOP_BOTTOM),(0,0))
    canvas.paste(picture,(0,offset))
    hero=work/'hero.jpg';canvas.save(hero,quality=96)
    subprocess.run([sys.executable,'-B',str(shared/'make_thumbnail.py'),str(hero),str(work/'cover.jpg'),
                    '--style',str(st),'--setup',info['setup'],'--payoff',info['payoff']],check=True,
                   stdout=subprocess.DEVNULL)
    image=Image.open(work/'cover.jpg').convert('RGBA')
    logo=Image.open(brand/info['logo']).convert('RGBA').resize((112,112),Image.Resampling.LANCZOS)
    image.alpha_composite(logo,(882,270))
    image.convert('RGB').save(dest,quality=94,subsampling=0)


def assemble(episode,preview,guide,v5=False):
    if guide and not preview:raise ValueError('Timing-guide audio is restricted to preview exports.')
    folder,rows=beats(episode)
    info=STYLE[episode];seconds=PILOTS[episode][2];count=seconds*FPS
    target=folder/'v2'; target.mkdir(exist_ok=True)
    audio=target/('audio-guide' if guide else 'audio-gemini')
    if not (audio/'cues.json').is_file():raise ValueError('Generate the matching voice and cues first.')
    manifest=json.loads((audio/'cues.json').read_text())
    if manifest['script_sha256']!=hashlib.sha256((folder/'SKRIP-BM-v2.md').read_bytes()).hexdigest():
        raise ValueError('Audio belongs to another script revision.')
    if not guide and (manifest['engine']!=MODEL or manifest['voice']!=PILOTS[episode][1] or not manifest['google_project']):
        raise ValueError('Gemini voice/project provenance is missing or belongs to another pilot.')
    allcards=manifest['cards'];starts=[c['in'] for c in allcards]
    if [c['text'] for c in allcards]!=[c for *_,cards in rows for c in cards]:raise ValueError('Wrong caption script.')
    if any(not(0<=c['in']<c['out']<=seconds) or (i and c['in']<allcards[i-1]['out']-.001) for i,c in enumerate(allcards)):
        raise ValueError('Overlapping/out-of-bounds subtitles.')
    branch=folder.parent/('out_v5' if v5 else 'out_v4')/('preview' if preview else 'full')
    script=folder.parent/(('build_sme01_v5.py' if v5 else 'build_sme01_v4.py') if episode=='KBD' else 'build_ed01_v5.py' if v5 else 'build_ed01_v4.py')
    if (branch/'sources.sha256').read_text()!=source_digest(script):raise ValueError('Render the current v4 scene before assembly.')
    fr=branch/'frames'
    step=PREVIEW_STEP if preview else 1
    dim=PREVIEW_SIZE if preview else MASTER_SIZE
    images=[fr/f'f_{i:04}.png' for i in range(1,count+1,step)]
    bad=next((p for p in images if not png_ok(p,dim)),None)
    if bad:raise ValueError(f'Incomplete frame set, first missing frame {bad.name}')
    w,h=(360,640) if preview else MASTER_SIZE
    brand=folder.parents[1]/'branding_v3'
    logo=Image.open(brand/info['logo']).convert('RGBA').resize((round(w*76/1080),)*2,Image.Resampling.LANCZOS)
    reveal=next((c['in'] for c in allcards if c['in']>67 and c['text'].lower().startswith('hujan tadi')),72.5)
    tags=[(30.1,32.5,'Keratan pengadang'),(41.12,43.3,'Keratan jag')] if episode=='KBD' else [(14,20.3,'Ujian model · longkang lebar'),(20.3,27,'Ujian model · dengan kolam'),
                                    (28.7,34.4,'Ujian model · bukaan tinggi'),(38.4,42.8,'Ujian model · tanpa jeriji'),
                                    (48,58,'Ujian hujan luar biasa'),(58,62.6,'Ujian model · tanpa batu'),
                                    (reveal,min(reveal+2.0,78),'Hujan tadi')]
    suffix=('360p-panduan' if guide else '360p') if preview else '1080p'
    name=f'{episode}-BM-v2-{suffix}.mp4'
    with tempfile.TemporaryDirectory(dir=target) as tmp:
        work=Path(tmp)
        runs=[];prev=None
        for i in range(count):
            t=(i+.5)/FPS;idx=bisect.bisect_right(starts,t)-1
            card=allcards[idx]['text'] if idx>=0 and t<allcards[idx]['out'] else ''
            tag=next((text for a,b,text in tags if a<=t<b),'')
            state=(card,1 if t<1.05 else 2 if t<4.55 else 0,tag)
            if state!=prev:
                out=work/f'overlay_{len(runs):03}.png'
                overlay(w,h,info,logo,*state,guide).save(out,compress_level=1)
                runs.append([out,0]);prev=state
            runs[-1][1]+=1
        list_file(work/'cards.ffconcat',runs)
        list_file(work/'frames.ffconcat',[(p,step) for p in images])
        cmd=['ffmpeg','-hide_banner','-loglevel','error','-xerror','-y','-filter_complex_threads','2']
        for filename in ('frames.ffconcat','cards.ffconcat'):
            cmd+=['-threads','2','-f','concat','-safe','0','-i',str(work/filename)]
        cmd+=['-i',str(audio/'mix.wav'),'-filter_complex',
              f'[0:v]fps={FPS},scale={w}:{h}:flags=lanczos:out_color_matrix=bt709,setsar=1[plate];'
              f'[1:v]fps={FPS},format=rgba[ink];[plate][ink]overlay=0:0:format=yuv420[v]',
              '-map','[v]','-map','2:a','-map_metadata','-1','-t',str(seconds),
              '-metadata:s:a:0','language=msa','-c:a','aac','-b:a','160k','-ar','48000',
              '-c:v','libx264','-threads','3','-preset','fast','-crf','18','-pix_fmt','yuv420p',
              '-color_primaries','bt709','-colorspace','bt709','-color_trc','iec61966-2-1','-movflags','+faststart',str(work/name)]
        subprocess.run(cmd,check=True)
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(work/name)]))
        video=next(s for s in probe['streams'] if s['codec_type']=='video')
        sound=next(s for s in probe['streams'] if s['codec_type']=='audio')
        if ((video['width'],video['height'])!=(w,h) or int(video['nb_read_frames'])!=count or
            any(abs(float(s['duration'])-seconds)>.025 for s in [sound,video])):
            raise ValueError('Encoded delivery has the wrong frame count, size or stream duration.')
        # Full audio decode catches damaged packets; ffprobe -count_frames already decoded all video.
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(work/name),'-map','0:a','-f','null','-'],check=True)
        hero=branch/'cover-proof.png' if preview and (branch/'cover-proof.png').exists() else fr/f'f_{info["hero"]:04}.png'
        cover(episode,hero,brand,work,work/'sampul-A.jpg')
        (work/name).replace(target/name)
        if not preview or not (target/f'{episode}-BM-v2-1080p.mp4').is_file():
            (work/'sampul-A.jpg').replace(target/'sampul-A.jpg')
    print(f'{target/name} · {count} frames · {seconds}s · {len(allcards)} caption cards')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('episode',choices=PILOTS)
    ap.add_argument('--preview',action='store_true');ap.add_argument('--guide',action='store_true')
    ap.add_argument('--v5',action='store_true',help='assemble Quality v5 frames from out_v5 (build_ed01_v5.py / build_sme01_v5.py)')
    a=ap.parse_args();assemble(a.episode,a.preview,a.guide,a.v5)
