"""v2 G2 post: Page plate, verbatim captions (hard switch, no fade), hook title,
G2 sheet and the 8 s fast-motion clip with its voice slice. Run with repo .venv."""
from bisect import bisect_right
import json, math, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[2]
V2 = Path.home() / 'Renders/ajk/reban/v2'
voice = V2 / 'voice' if (V2 / 'voice/captions.json').exists() else V2.parent / 'g2/voice'  # v2.1 re-voice
cards = json.loads((voice / 'captions.json').read_text())
words = json.loads((voice / 'words.json').read_text())
FPS = 30
STILLS = {'S01': 2.30, 'S03': 14.55, 'S05': 37.00, 'S07': 56.22, 'S09': 77.75,
          'S11': 100.62, 'S13': 117.80, 'S14': 128.80}
T_OPEN = next(w['start'] for w in words if w['panel'] == 3 and w['text'] == 'buka')
STILLS = dict(list(STILLS.items())[:2] + [('S03b', round(T_OPEN + .80, 2))] + list(STILLS.items())[2:])
STILLS['HEN'] = 60.40
def F(t): return 1 + math.ceil(round(t * FPS, 6))
def font(n, bold='Montserrat-Bold.ttf'): return ImageFont.truetype(str(ROOT / 'assets/fonts' / bold), n)
face = font(31)
grouped, cur = [], 0
for c in cards:
    toks = c['text'].split(); grouped.append(words[cur:cur + len(toks)]); cur += len(toks)
starts = [c['start'] for c in cards]

def plate():
    im = Image.new('RGBA', (540, 960)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((28, 75, 250, 147), radius=9, fill='#283b30')
    d.text((39, 81), 'Anak Jati Kedah', font=font(23), fill='white')
    d.text((40, 116), 'Ilustrasi 3D', font=font(16), fill='#f2f9d4')
    return im
PLATE = plate()

def caption(t):
    im = Image.new('RGBA', (540, 960)); d = ImageDraw.Draw(im)
    i = max(0, bisect_right(starts, t) - 1)
    j = max(0, bisect_right([w['start'] for w in grouped[i]], t) - 1)
    toks = cards[i]['text'].split(); rows = [toks]
    if face.getlength(' '.join(toks)) > 470:
        k = min(range(1, len(toks)), key=lambda k: abs(face.getlength(' '.join(toks[:k])) - face.getlength(' '.join(toks[k:]))))
        rows = [toks[:k], toks[k:]]
    at = 0
    for r, row in enumerate(rows):
        x = (540 - face.getlength(' '.join(row))) / 2
        y = 646 - (len(rows) - 1 - r) * 37
        for tok in row:
            d.text((x, y), tok, font=face, anchor='ls', fill='#f6c858' if at == j else 'white', stroke_width=3, stroke_fill='#273e25')
            x += face.getlength(tok + ' '); at += 1
    if t < 2.92:  # hook title, Peekr3D-style big yellow outlined
        tf = font(66, 'Montserrat-ExtraBold.ttf')
        for k, line in enumerate(('REBAN', 'AYAM')):
            w = tf.getlength(line)
            d.text(((540 - w) / 2, 210 + k * 72), line, font=tf, fill='#f6c858', stroke_width=6, stroke_fill='#273e25')
    return im

def finish(raw, t):
    im = Image.open(raw).convert('RGBA')
    im.alpha_composite(PLATE); im.alpha_composite(caption(t))
    return im.convert('RGB')

def stills():
    out = []
    for n, t in STILLS.items():
        im = finish(V2 / f'stills/raw/{n}.png', t)
        im.save(V2 / f'stills/{n}.png'); out.append((n, t, im))
    W, H = 360, 640
    sheet = Image.new('RGB', (W * 5 + 60, 110 + (H + 46) * 2), '#f6f1e4')
    d = ImageDraw.Draw(sheet)
    d.text((20, 18), 'Anak Jati Kedah  /  Reban ayam v2.3 · G2 fixes (bamboo raga + eased exits, no Bar VO, hens, keyed rain)', font=font(34), fill='#283b30')
    d.text((20, 64), 'Self-assembly (no presenter) · Freestyle outlines · 3-tone cel · 540×960 EEVEE on Mac Metal · voice clock 132.068 s', font=font(18), fill='#283b30')
    for k, (n, t, im) in enumerate(out):
        x = 10 + (k % 5) * (W + 10); y = 110 + (k // 5) * (H + 46)
        sheet.paste(im.resize((W, H), Image.LANCZOS), (x, y))
        d.text((x, y + H + 8), (f'{n} · {t:.2f} s · f{F(t)}' if n != 'HEN' else f'HEN close (QC cam) · {t:.2f} s'), font=font(20), fill='#283b30')
    sheet.save(V2 / 'G2-SHEET-v2.3.jpg', quality=90)
    print('SHEET', V2 / 'G2-SHEET-v2.3.jpg')

def clip(a, b, name):
    t0 = (a - 1) / FPS
    dst = V2 / name
    p = subprocess.Popen(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '540x960',
                          '-r', str(FPS), '-i', 'pipe:0', '-ss', f'{t0:.4f}', '-t', f'{(b - a + 1) / FPS:.4f}', '-i', str(voice / 'reban.wav'),
                          '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k',
                          '-shortest', str(dst)], stdin=subprocess.PIPE)
    for f in range(a, b + 1):
        p.stdin.write(finish(V2 / f'clip/frames/f{f:04}.png', (f - 1) / FPS).tobytes())
    p.stdin.close()
    assert p.wait() == 0
    # 4 fps strip for the chief
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', str(dst), '-vf', 'fps=4,scale=135:240,tile=8x4',
                    '-frames:v', '1', str(V2 / (Path(name).stem + '-strip-4fps.jpg'))], check=True)
    print('CLIP', dst)

if __name__ == '__main__':
    if sys.argv[1] == 'stills': stills()
    else: clip(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
