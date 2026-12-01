"""Make the approved BM narration, word-aligned cards and location sound. No dotenv loader."""
import argparse
import ctypes as ct
import ctypes.util
import difflib
try:
    import fcntl  # POSIX only; only log_project() needs it (not used by assemble on Windows)
except ImportError:
    fcntl=None
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import wave

import numpy as np

ROOT=Path(__file__).resolve().parent
RATE=24000
MODEL='gemini-3.8-flash-tts'
KEYCHAIN_PROJECT='Gemini CLI Free (configured Keychain credential; project ID unverified)'
PILOTS={
    'KBD': ('kita-buat-dia/pilot_sme01','Fenrir',83,195,
            'Suara lelaki Malaysia yang mesra, bertenaga dan sedikit nakal. Bercakap terus kepada kawan di gerai.'),
    'DBT': ('di-belakang-tabir/pilot_ed01','Sadaltager',84,170,
            'Narator Malaysia yang tenang dan ingin tahu. Ikut aliran air dengan jelas. Beri tekanan kecil pada hujan tadi.'),
}


def beats(episode):
    folder=ROOT/PILOTS[episode][0]/'production'
    rows=[]
    for line in (folder/'SKRIP-BM-v2.md').read_text().splitlines():
        if not re.match(r'^\| \d\d[–-]\d\d ',line): continue
        clock,visual,speech,sub=[p.strip() for p in line.strip('|').split('|')]
        start,end=map(int,re.split('[–-]',clock))
        cards=[p.strip() for p in sub.split('/')]
        if ' '.join(cards)!=speech or start!=(rows[-1][1] if rows else 0):
            raise ValueError(f'Approved script/card mismatch at {clock}')
        rows.append((start,end,speech,cards))
    assert rows and rows[-1][1]==PILOTS[episode][2] and 75<=rows[-1][1]<=90
    return folder,rows


def write_wav(path,samples):
    with wave.open(str(path),'wb') as wav:
        wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(RATE)
        wav.writeframes(np.rint(np.clip(samples,-.999,.999)*32767).astype('<i2').tobytes())


def pcm(path):
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-ar',str(RATE),'-ac','1','-f','f32le','-'])
    samples=np.frombuffer(raw,dtype='<f4').copy()
    if len(samples)<RATE*.1 or not np.isfinite(samples).all() or abs(samples).max()<.01:
        raise ValueError(f'Empty take: {path.name}')
    return samples


def words(text):
    return re.findall(r"[^\W_]+(?:[-’'][^\W_]+)*",text.casefold())


class Event(ct.Structure):
    # Public espeak_EVENT layout. Its final union occupies one pointer.
    _fields_=[('kind',ct.c_int),('uid',ct.c_uint),('position',ct.c_int),('length',ct.c_int),
              ('time_ms',ct.c_int),('sample',ct.c_int),('user',ct.c_void_p),('id',ct.c_void_p)]


class TimingVoice:
    """Offline timing guide only. The engine returns the spoken position of each word."""
    def __init__(self,episode):
        import importlib.util
        spec=importlib.util.find_spec('espeakng_loader')
        candidates=[Path(spec.origin).parent] if spec else []
        candidates+=sorted((Path.home()/'.cache/uv/archive-v0').glob('*/espeakng_loader'))
        path=next((p for p in candidates if (p/'libespeak-ng.dylib').exists()),None)
        lib=str(path/'libespeak-ng.dylib') if path else ctypes.util.find_library('espeak-ng')
        if not lib: raise RuntimeError('Install eSpeak NG or espeakng-loader for the optional timing guide.')
        self.lib=ct.CDLL(lib)
        self.rate=self.lib.espeak_Initialize(2,0,os.fsencode(path) if path else None,0)
        if self.rate<=0: raise RuntimeError('eSpeak NG data unavailable')
        if self.lib.espeak_SetVoiceByName(b'ms+m3' if episode=='KBD' else b'ms+m1')!=0:
            raise RuntimeError('Malay voice unavailable')
        self.lib.espeak_SetParameter(1,PILOTS[episode][3],0)
        self.lib.espeak_SetParameter(3,54 if episode=='KBD' else 41,0)
        self.lib.espeak_SetParameter(4,63 if episode=='KBD' else 40,0)
        callback=ct.CFUNCTYPE(ct.c_int,ct.POINTER(ct.c_short),ct.c_int,ct.POINTER(Event))
        self.callback=callback(self.collect); self.lib.espeak_SetSynthCallback(self.callback)

    def collect(self,samples,count,events):
        if count and samples: self.data.append(ct.string_at(samples,count*2))
        i=0
        while events[i].kind:
            e=events[i]
            if e.kind==1: self.starts.append((e.position-1,e.time_ms/1000.))
            i+=1
        return 0

    def take(self,text):
        self.data=[]; self.starts=[]
        data=text.encode()+b'\0'
        code=self.lib.espeak_Synth(data,len(data),0,1,0,1|0x1000,None,None)
        self.lib.espeak_Synchronize()
        if code or not self.starts: raise RuntimeError('Malay timing take failed')
        raw=np.frombuffer(b''.join(self.data),dtype='<i2').astype(float)/32768
        data=np.interp(np.arange(round(len(raw)*RATE/self.rate))*self.rate/RATE,np.arange(len(raw)),raw)
        return data,self.starts


class Aligner:
    def __init__(self):
        import torch,whisper
        torch.set_num_threads(4)
        self.model=whisper.load_model('small',device='cpu')
        self.tokenizer=whisper.tokenizer.get_tokenizer(True,language='ms',task='transcribe',
                                                       num_languages=self.model.num_languages)

    def take(self,path,text):
        import whisper
        from whisper.timing import find_alignment
        recording=whisper.load_audio(str(path))
        result=self.model.transcribe(recording,language='ms',fp16=False,temperature=0,verbose=None)
        similarity=difflib.SequenceMatcher(None,words(text),words(result['text']),autojunk=False).ratio()
        if similarity<.65:
            raise ValueError(f'{path.name}: transcript differs from the approved read ({similarity:.0%}); review the take.')
        mel=whisper.log_mel_spectrogram(recording,n_mels=self.model.dims.n_mels,padding=whisper.audio.N_SAMPLES)
        aligned=find_alignment(self.model,self.tokenizer,self.tokenizer.encode(' '+text),
                               whisper.pad_or_trim(mel,3000),round(len(recording)/160))
        # Map character offsets across BPE punctuation and hyphenated BM words.
        source=' '+text; cursor=0; starts=[]
        for item in aligned:
            token=item.word.strip()
            if not token: continue
            at=source.find(token,cursor)
            if at<0: raise ValueError('Cannot map the aligned transcript to its caption cards')
            starts.append((max(0,at-1),float(item.start)));cursor=at+len(token)
        return pcm(path),starts


def gemini_take(path,script,voice,project,direction,rate):
    if project != KEYCHAIN_PROJECT and not re.fullmatch(r'[a-z][a-z0-9-]{4,28}[a-z0-9]',project):
        raise ValueError('Provide the Google Cloud quota project ID, name only.')
    cli=shutil.which('gemini-api') or str(Path.home()/'.local/bin/gemini-api')
    prompt=(f'{direction} Bahasa Melayu Malaysia, sekitar {rate} patah seminit. '
            f'Baca petikan sahaja, kekalkan semua perkataan.\n\n{script}\n')
    quota_args=[] if project==KEYCHAIN_PROJECT else ['--user-project',project]
    env=None
    if project=='di-belakang-tabir':
        key=subprocess.run(['security','find-generic-password','-s','DBT Gemini TTS','-a',project,'-w'],
                           capture_output=True,check=True).stdout.decode().strip()
        env=dict(os.environ,GEMINI_API_KEY=key)
        quota_args=[]
    if project in (KEYCHAIN_PROJECT,'di-belakang-tabir'):
        prompt=script+'\n'
    args=[cli,'tts','--model',MODEL,*quota_args,'--language','ms-MY',
          '--voice',voice,'--stdin','--out',str(path)]
    for attempt in range(2):
        result=subprocess.run(args,env=env,input=prompt.encode(),stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        if result.returncode==0 and path.is_file():
            return
        # Report only an allowlisted status, since a CLI diagnostic can contain private URLs.
        message=result.stderr.decode(errors='replace')
        status=re.search(r'\b(400|401|402|403|404|408|429|500|502|503|504|RESOURCE_EXHAUSTED|UNAVAILABLE|DEADLINE_EXCEEDED)\b',message)
        reason=status.group(1) if status else 'no public status'
        if reason in {'429','RESOURCE_EXHAUSTED'}:
            quota='daily' if re.search(r'per.?day|daily',message,re.I) else (
                'per-minute' if re.search(r'per.?minute',message,re.I) else 'unspecified')
            delay=re.search(r'(?:retry in|retryDelay[\"\s:]+)\s*([\d.]+)s',message,re.I)
            detail=f', retry after {delay.group(1)}s' if delay else ''
            raise RuntimeError(f'Gemini speech rate limit ({reason}, {quota}{detail}).')
        if attempt==0 and reason in {'408','500','502','503','504','UNAVAILABLE','DEADLINE_EXCEEDED'}:
            time.sleep(20)
            continue
        raise RuntimeError(f'Gemini speech failed (exit {result.returncode}, {reason}).')


def fit(samples,starts,window):
    # Trim only outside the audible envelope; stretch the whole utterance once, preserving pitch.
    active=np.flatnonzero(abs(samples)>.008)
    if not len(active): raise ValueError('Silent narration')
    lo=max(0,int(active[0]) - round(.025*RATE)); hi=min(len(samples),int(active[-1])+round(.040*RATE))
    lead=.10; available=window-lead-.16
    speed=(hi-lo)/RATE/available
    if not .52<=speed<=1.95: raise ValueError(f'Take needs a new reading ({speed:.2f}x)')
    raw=samples[lo:hi].astype('<f4').tobytes()
    out=subprocess.check_output(['ffmpeg','-v','error','-f','f32le','-ar',str(RATE),'-ac','1','-i','pipe:0',
                                 '-af',f'atempo={speed:.9f}','-f','f32le','-'],input=raw)
    voice=np.frombuffer(out,dtype='<f4')
    if len(voice)<RATE*.1: raise ValueError('Empty tempo output')
    pos=round(lead*RATE)
    fitted=np.zeros(round(window*RATE))
    count=min(len(voice),len(fitted)-pos)
    fitted[pos:pos+count]=voice[:count]
    audible=np.flatnonzero(abs(fitted)>.008)
    end=min(window-.02,audible[-1]/RATE+.05)
    return fitted,[(i,max(lead,min(end,lead+(t-lo/RATE)/speed))) for i,t in starts],end,speed


def sound_effects(episode,duration):
    rng=np.random.default_rng(20264)
    x=np.arange(duration*RATE)/RATE
    white=rng.normal(0,1,len(x))
    mellow=np.convolve(white,np.ones(19)/19,'same')
    bed=mellow*.011
    def span(a,b):
        return np.minimum(np.clip((x-a)/.08,0,1),np.clip((b-x)/.12,0,1))
    def ping(t,hz,level,decay):
        at=int(t*RATE); time=np.arange(min(len(bed)-at,round(5*decay*RATE)))/RATE
        bed[at:at+len(time)]+=level*np.exp(-time/decay)*(np.sin(2*np.pi*hz*time)+.30*np.sin(2*np.pi*2.71*hz*time))
    if episode=='KBD':
        for a,b in [(0,2.8),(7.2,13.72),(14.02,17.10),(19.28,22.53),(26.75,32.1),(37.03,42.54),
                    (48.32,53.55),(56.94,63.34),(64.90,66.0),(68.65,70.88)]:
            bed+=span(a,b)*(.010*np.sin(2*np.pi*70*x)+.034*mellow)*(0.32+.68*np.maximum(0,np.cos(2*np.pi*1.32*x)))
            for t in np.arange(a+.04,b,.383): ping(t,1240,.028,.018)
        for t in (15.29,16.55,20.48,21.67):ping(t,1380,.075,.11)
        for t in (22.98,23.25,77.29,77.92):ping(t,710,.13,.038)
        for t in (45.65,46.38):ping(t,340,.085,.031)
        bed+=span(71.96,73.52)*mellow*.07
        for i in range(27):ping(76.65+i*.129,float(rng.uniform(1390,2410)),.043,.060)
    else:
        flow=(.5+.2*np.sin(x*7)+.1*np.sin(x*13))
        bed+=flow*mellow*(.026+.058*span(3.2,13.65)+.08*span(20.6,27.3)+.12*span(53.2,66.9)+.068*span(67,84))
        for t in (.94,1.52,2.12,67.15,68.1,77.8,82.7):ping(t,820,.052,.082)
    return bed


def sfx_enabled():
    return os.environ.get('REEL_SFX','1').strip().lower() not in ('0','off','false','no')


def sfx_timeline(episode,rows,allcards,seconds):
    """sfx.py Timeline from the pilot's beat rows and word-aligned caption cards (no timings.json here)."""
    import sys
    sys.path.insert(0,str(ROOT.parent/'pipeline'/'quality'))
    import sfx as SFX
    tl=SFX.Timeline(total=float(seconds))
    ep={'id':episode.lower(),'page':episode,'beats':[]}
    for i,(start,end,speech,cards) in enumerate(rows,1):
        bid=f'b{i:02}'
        tl.beats.append({'id':bid,'start':float(start),'end':float(end),'speech_start':float(start),'speech_end':float(end)})
        ep['beats'].append({'id':bid,'text':speech})
    for c in allcards:
        bid=next((b['id'] for b in tl.beats if b['start']<=c['in']<b['end']),tl.beats[-1]['id'])
        toks=c['text'].split()
        for j,w in enumerate(toks):
            tl.words.append({'word':w,'norm':re.sub(r'[^\w]','',w.lower()),'beat':bid,
                             'start':c['in']+(c['out']-c['in'])*j/max(1,len(toks))})
    return SFX,tl,ep


def mix_sfx(episode,folder,rows,allcards,voice,seconds,work):
    """Voice (24 kHz) + scene-matched SFX -> work/mix.wav (48 kHz mono, -14 LUFS). Cue sheet: <pilot>/sfx.json;
    when missing, the suggester writes a draft there for review (BM keywords: hujan, paip, longkang, tukul, ...)."""
    SFX,tl,ep=sfx_timeline(episode,rows,allcards,seconds)
    side=folder/'sfx.json'
    if side.exists():
        sheet=json.loads(side.read_text())
        if sheet.get('auto'):
            auto=SFX.suggest(ep,tl,ep_path=str(folder))
            dis=set(sheet.get('disable',[]))
            for key in ('beds','cues'):
                ids={c.get('id') for c in sheet.get(key,[]) if c.get('id')}
                sheet[key]=[c for c in auto[key] if c['id'] not in dis and c['id'] not in ids]+sheet.get(key,[])
            for k,v in auto.items(): sheet.setdefault(k,v)
    else:
        sheet=SFX.suggest(ep,tl,ep_path=str(folder))
        sheet['_note']=('Draft from sfx.py suggest (auto, %s). Beats b01.. follow the SKRIP-BM-v2 rows. Review: prune '
                        'cues on abstract words, time contacts to the shot, then rebuild audio.'%time.strftime('%Y-%m-%d %H:%M'))
        side.write_text(json.dumps(sheet,ensure_ascii=False,indent=1)+'\n')
        print(f'{episode}: no SFX cue sheet; wrote draft {side} ({len(sheet["beds"])} beds, {len(sheet["cues"])} cues)')
    sheet['target_lufs']=-14.0
    sheet.setdefault('limit_dbfs',-2.0)
    write_wav(work/'voice.wav',np.clip(voice,-.99,.99))
    v=SFX.read_audio(str(work/'voice.wav'))
    n=int(round(seconds*SFX.SR)); v=np.pad(v,(0,max(0,n-len(v))))[:n]
    y,stem,stats=SFX.mix(v,sheet,tl)
    SFX.write_wav(str(work/'mix.wav'),y,bits=16)
    SFX.write_wav(str(work/'sfx_stem.wav'),stem)
    SFX.write_wav(str(work/'voice.wav'),v)
    (work/'sfx_resolved.json').write_text(json.dumps(sheet,ensure_ascii=False,indent=1))
    (work/'sfx_stats.json').write_text(json.dumps(stats,indent=1))


def srt_time(t):
    ms=round(t*1000)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'


def log_project(episode,project,voice):
    # Lock the directory across the atomic replace, so two pilot jobs cannot lose a row.
    status=ROOT/'PRODUCTION-STATUS.md'
    marker=f'<!-- audio-{episode} -->'
    fd=os.open(ROOT,os.O_RDONLY)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX)
        text=status.read_text()
        lines=text.splitlines(keepends=True)
        indices=[i for i,line in enumerate(lines) if marker in line]
        if len(indices)!=1: raise ValueError('Missing unique audio provenance row in production status.')
        local='ms+m3' if episode=='KBD' else 'ms+m1'
        lines[indices[0]]=f'| {episode} | {local} | {voice} · {MODEL} | Tiada | {project} | {marker}\n'
        with tempfile.NamedTemporaryFile('w',dir=ROOT,delete=False) as tmp:
            tmp.writelines(lines)
        Path(tmp.name).replace(status)
    finally:
        fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)


def build_audio(episode,mode,project=None):
    folder,rows=beats(episode)
    _,voice,seconds,rate,direction=PILOTS[episode]
    target=folder/'v2'/('audio-gemini' if mode=='gemini' else 'audio-guide')
    target.mkdir(parents=True,exist_ok=True)
    if mode=='gemini' and not project: raise ValueError('--project is required for Gemini')
    aligner=None; guide=TimingVoice(episode) if mode=='guide' else None
    mix=np.zeros(seconds*RATE); allcards=[]; metadata=[]
    with tempfile.TemporaryDirectory(dir=target) as tmp:
        work=Path(tmp)
        for i,(start,end,speech,cards) in enumerate(rows,1):
            if guide:
                samples,starts=guide.take(speech)
            else:
                fingerprint=hashlib.sha256(json.dumps([MODEL,voice,project,speech,direction,rate]).encode()).hexdigest()[:12]
                take=target/f'beat-{i:02}-{fingerprint}.wav'
                origin=project
                if project=='di-belakang-tabir' and not take.exists():
                    old=hashlib.sha256(json.dumps([MODEL,voice,KEYCHAIN_PROJECT,speech,direction,rate]).encode()).hexdigest()[:12]
                    cached=target/f'beat-{i:02}-{old}.wav'
                    if cached.is_file():
                        take=cached
                        origin=KEYCHAIN_PROJECT
                aligner=aligner or Aligner()
                if take.is_file():
                    samples,starts=aligner.take(take,speech)
                else:
                    # Commit only a recording that passes transcript and duration checks.
                    candidate=work/'take.wav'
                    for attempt in range(2):
                        gemini_take(candidate,speech,voice,project,direction,rate+attempt*15)
                        try:
                            samples,starts=aligner.take(candidate,speech)
                            fit(samples,starts,end-start)
                            break
                        except ValueError:
                            if attempt: raise
                    candidate.replace(take)
            fitted,onsets,last,speed=fit(samples,starts,end-start)
            mix[start*RATE:end*RATE]=fitted
            cursor=0; positions=[]
            for card in cards:
                at=speech.index(card,cursor)
                positions.append(min(onsets,key=lambda ix:abs(ix[0]-at))[1])
                cursor=at+len(card)
            for j,(card,a,b) in enumerate(zip(cards,positions,positions[1:]+[last])):
                if b-a<.075: raise ValueError(f'Collapsed caption at beat {i}, card {j+1}')
                allcards.append({'in':round(start+a,4),'out':round(start+b,4),'text':card})
            metadata.append({'source_project':None if guide else origin,'beat':i,'start':start,'end':end,'tempo':round(speed,4)})
        if sfx_enabled():
            # House audio (Irfan, 1 Dec 2026): scene-matched SFX (real CC0/PD samples, synthesis fallback) ducked
            # under the voice, -14 LUFS / TP <= -1 like every other Page (pipeline/quality/sfx.py).
            mix_sfx(episode,folder,rows,allcards,mix,seconds,work)
        else:
            # REEL_SFX=0: the original pilot path (re-assembling an already-approved cut byte-for-byte).
            # EBU loudness pass over speech + locally designed FX, with 1.5 dB true-peak headroom.
            write_wav(work/'unmixed.wav',np.clip(mix*.80+sound_effects(episode,seconds),-.99,.99))
            subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(work/'unmixed.wav'),'-af',
                            'loudnorm=I=-16:TP=-1.5:LRA=8,aresample=48000,apad','-t',str(seconds),'-c:a','pcm_s16le',
                            str(work/'mix.wav')],check=True)
        manifest={'engine':'eSpeak NG' if guide else MODEL,'voice':('ms+m3' if episode=='KBD' else 'ms+m1') if guide else voice,
                  'google_project':project if not guide else None,'env_file':None,'duration':seconds,
                  'script_sha256':hashlib.sha256((folder/'SKRIP-BM-v2.md').read_bytes()).hexdigest(),'beats':metadata,'cards':allcards}
        (work/'cues.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
        (work/'sari-kata.srt').write_text(''.join(f"{n}\n{srt_time(c['in'])} --> {srt_time(c['out'])}\n{c['text']}\n\n" for n,c in enumerate(allcards,1)))
        for name in ('mix.wav','sari-kata.srt','cues.json'): (work/name).replace(target/name)
        for name in ('voice.wav','sfx_stem.wav','sfx_stats.json','sfx_resolved.json'):
            if (work/name).exists(): (work/name).replace(target/name)
            elif (target/name).exists(): (target/name).unlink()   # no stale SFX stem after a REEL_SFX=0 rebuild
    if not guide: log_project(episode,project,voice)
    print(f'{episode}: {seconds}s; {len(allcards)} cards; {manifest["engine"]} {manifest["voice"]}')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('episode',choices=PILOTS); ap.add_argument('--source',choices=['gemini','guide'],default='gemini')
    billing=ap.add_mutually_exclusive_group()
    billing.add_argument('--project',help='Google Cloud project ID used as the quota project')
    billing.add_argument('--keychain-project',action='store_const',const=KEYCHAIN_PROJECT,dest='project',
                         help='Use the project bound to the existing Gemini CLI Free Keychain configuration')
    a=ap.parse_args();build_audio(a.episode,a.source,a.project)
