"""AJK reban v2.3 G3: assemble the voiced animatic from v2/clip/frames, a caption-free copy for 3b,
the v2 gate plan (cuts = panel entries + 129.33 s payoff cut, whips = camera marks <=0.35 s apart,
derived from build_v2.py; the pilot g3/gate-plan.json is not touched), and the 3c sheets.
Run with the repo .venv:  .venv/bin/python page5/reban/g3_post_v2.py [plan|encode|sheets]"""
import json, math, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
ROOT = Path(__file__).resolve().parents[2]
V2 = Path.home() / 'Renders/ajk/reban/v2'; G3 = V2 / 'g3'; G3.mkdir(exist_ok=True)
FPS, LAST = 30, 3963
def F(t): return 1 + math.ceil(round(t * FPS, 6))
words = json.loads((V2 / 'voice/words.json').read_text())
clock = json.loads((V2 / 'voice/shot-clock.json').read_text())
T_OPEN = next(w['start'] for w in words if w['panel'] == 3 and w['text'] == 'buka')

def plan():
    src = (Path(__file__).parent / 'build_v2.py').read_text()
    body = src[src.index('marks = {'):src.index('\n}\n', src.index('marks = {')) + 2]
    env = {'T_OPEN': T_OPEN}; exec(body, env); marks = env['marks']
    entries = [F(r['start']) for r in clock]
    cuts = sorted(set(entries + [F(129.33)]))
    whips = []
    for n, ms in marks.items():
        for (a, *_), (b, *_) in zip(ms, ms[1:]):
            if 0 < b - a <= .35: whips.append([F(a), F(b)])
    # process shots for 3c strips: S03 buka raga and the S06 rain (the v2.1/v2.2/v2.3 changes)
    shots = [[F(T_OPEN - .2), F(T_OPEN + 2.4), 'S03 buka raga'], [F(43.0), F(45.0), 'S06 rain keyed']]
    p = dict(fps=FPS, last_frame=LAST, cuts=cuts, whips=whips, occluded=[], process_shots=shots,
             source='derived from page5/reban/build_v2.py camera marks (v2.3); pilot g3/gate-plan.json untouched')
    (G3 / 'gate-plan.json').write_text(json.dumps(p, indent=1)); print('PLAN', len(cuts), 'cuts', len(whips), 'whips')

def encode():
    import post_v2
    post_v2.clip(1, LAST, 'g3/animatic.mp4')          # captions + plate + voice, and an 8x4 strip
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-start_number', '1',
                    '-i', str(V2 / 'clip/frames/f%04d.png'), '-i', str(V2 / 'voice/reban.wav'), '-map', '0:v', '-map', '1:a',
                    '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest',
                    str(G3 / 'animatic-nocap.mp4')], check=True)
    print('ENCODED')

def sheets():
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype(str(ROOT / 'assets/fonts/Montserrat-Bold.ttf'), 16)
    src = G3 / 'animatic.mp4'
    tmp = G3 / 'every2s'; tmp.mkdir(exist_ok=True)
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', str(src), '-vf', 'fps=0.5,scale=180:320',
                    str(tmp / 's%03d.jpg')], check=True)
    ims = sorted(tmp.glob('s*.jpg')); cols = 11; rows = math.ceil(len(ims) / cols)
    sheet = Image.new('RGB', (cols * 186 + 6, 50 + rows * 344), '#f6f1e4'); d = ImageDraw.Draw(sheet)
    d.text((8, 12), 'AJK · Reban ayam v2.3 · G3 animatic · 1 frame / 2 s · 540x960 EEVEE Mac Metal · 132.068 s', font=font, fill='#283b30')
    for k, p in enumerate(ims):
        x, y = 6 + (k % cols) * 186, 50 + (k // cols) * 344
        sheet.paste(Image.open(p), (x, y)); d.text((x, y + 322), f'{k*2:.0f} s', font=font, fill='#283b30')
    sheet.save(G3 / 'G3-SHEET-every2s.jpg', quality=88); print('SHEET', G3 / 'G3-SHEET-every2s.jpg')
    for a, b, name in json.loads((G3 / 'gate-plan.json').read_text())['process_shots']:
        tag = name.split()[0]
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-ss', f'{(a-1)/FPS:.3f}', '-t', f'{(b-a+1)/FPS:.3f}',
                        '-i', str(src), '-vf', 'fps=4,scale=135:240,tile=10x1', '-frames:v', '1', str(G3 / f'{tag}-strip-4fps.jpg')], check=True)
    print('STRIPS')

if __name__ == '__main__':
    {'plan': plan, 'encode': encode, 'sheets': sheets}[sys.argv[1]]()
