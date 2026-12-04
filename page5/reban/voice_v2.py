"""AJK reban v2: re-voice only the sentences that named Bar (or a person building),
splice them into the approved pilot take on the same panel clock, then re-align captions.
  .venv/bin/python page5/reban/voice_v2.py --record   # TTS for changed sentences only
  .venv/bin/python page5/reban/voice_v2.py            # splice + align + captions
Same pilot TTS as voice.py: gemini_take(..., "Fenrir", KEYCHAIN_PROJECT, "BM Malaysia, mesra dan tangkas", 148),
model reel_v4_audio.MODEL, ms-MY, 24 kHz mono."""
import json, re, subprocess, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'page4'))
import reel_v4_audio as audio
R = audio.RATE
G2 = Path.home() / 'Renders/ajk/reban/g2/voice'
OUT = Path.home() / 'Renders/ajk/reban/v2/voice'; (OUT / 'lines').mkdir(parents=True, exist_ok=True)
old_clock = json.loads((G2 / 'shot-clock.json').read_text())
old_words = json.loads((G2 / 'words.json').read_text())
OLD = [r['voice'] for r in old_clock]
NEW = list(OLD)
def sub(i, a, b):
    assert a in NEW[i], (i, a); NEW[i] = NEW[i].replace(a, b)
sub(1, 'Bar baru beli lima ekor ayam penelur. Dia pacak empat penjuru dan semak aras.',
       'Lima ekor ayam penelur tunggu dalam raga. Mula-mula pacak empat penjuru dan semak aras.')
sub(2, 'Bar tambat tiang, pasang palang dan pengaku, kemudian buka raga.',
       'Tambat tiang, pasang palang dan pengaku, kemudian baru buka raga.')
sub(3, 'Jadi Bar kepit', 'Jadi korang kepit')
sub(4, 'Jadi Bar naikkan lantai', 'Jadi korang naikkan lantai')
sub(5, 'Bar pasang atap zink.', 'Pasang pula atap zink.')
sub(5, 'Jadi Bar panjangkan cucur.', 'Jadi korang panjangkan cucur.')
sub(6, 'Jadi Bar pasang palang tenggek', 'Jadi korang pasang palang tenggek')
sub(7, 'Bila bayang Bar lalu,', 'Bila ada bayang lalu,')
sub(8, 'Jadi Bar letak kotak sarang di sudut yang dia pilih tadi. Bar isi jerami kering.',
       'Jadi korang letak kotak sarang di sudut yang dia pilih tadi. Isi pula jerami kering.')
sub(9, 'Nak kemaskan pun Bar kena merangkak. Jadi dia pasang pintu kecil belakang kotak. Dari lorong, tangan dia dah sampai ke jerami.',
       'Jerami tu terceruk jauh ke dalam. Jadi korang pasang pintu kecil belakang kotak. Dari lorong, jerami belakang dah senang dikemas.')
sub(10, 'Jadi Bar gantung bekas', 'Jadi korang gantung bekas')
sub(11, 'Jadi Bar pacak tiang', 'Jadi korang pacak tiang')
sub(12, 'Bar tutup selak pagar.', 'Akhir sekali, tutup selak pagar.')
sub(13, 'Beberapa pagi kemudian, Bar buka pintu kutip dari lorong.', 'Beberapa pagi kemudian, pintu kutip terbuka dari lorong.')
for t in NEW: assert not re.search(r'\bBar\b|merangkak|tangan', t), t
def sents(t): return re.split(r'(?<=[.!?])\s+', t.strip())
# contiguous runs of changed sentences per panel: (panel, first sentence, last sentence, new text)
runs = []
for p, (o, n) in enumerate(zip(OLD, NEW)):
    so, sn = sents(o), sents(n); assert len(so) == len(sn), p
    k = 0
    while k < len(so):
        if so[k] == sn[k]: k += 1; continue
        j = k
        while j + 1 < len(so) and so[j + 1] != sn[j + 1]: j += 1
        runs.append((p, k, j, ' '.join(sn[k:j + 1]), ' '.join(so[k:j + 1]))); k = j + 1
if '--record' in sys.argv:
    # --project dbt: the repo's already-configured second Gemini project (reel_v4_audio pattern), used after the
    # pilot Keychain project returned 429 daily (Irfan 4 Dec 15:51). Same model/voice/settings either way.
    proj = 'di-belakang-tabir' if '--project' in sys.argv and sys.argv[sys.argv.index('--project') + 1] == 'dbt' else audio.KEYCHAIN_PROJECT
    for p, a, b, text, _ in runs:
        dst = OUT / 'lines' / f'S{p+1:02}-{a}.wav'
        if dst.exists(): continue
        audio.gemini_take(dst, text, 'Fenrir', proj, 'BM Malaysia, mesra dan tangkas', 148)
        print('TTS', dst.name, 'project', 'dbt' if proj != audio.KEYCHAIN_PROJECT else 'pilot', '|', text, flush=True); time.sleep(7)
    sys.exit()

old = audio.pcm(G2 / 'reban.wav'); new = old.copy()
idx = {}  # global word index of each panel's first word
c = 0
for p, o in enumerate(OLD):
    idx[p] = c; c += len(o.split())
assert c == len(old_words)
def rms_frames(x, hop=240):
    n = len(x) // hop; return np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1))
E = rms_frames(old); HOP = 240; TH = .010
def gap(t0, t1):
    """Longest quiet run in [t0,t1] s -> (quiet start, quiet end) in samples."""
    a, b = max(0, int(t0 * R / HOP)), min(len(E), int(t1 * R / HOP))
    best, cur, s = (a, a), 0, a
    for i in range(a, b):
        if E[i] < TH:
            if cur == 0: s = i
            cur += 1
            if cur > best[1] - best[0]: best = (s, i + 1)
        else: cur = 0
    return best[0] * HOP, best[1] * HOP
report = []
for p, a, b, text, otext in runs:
    toks = [len(s.split()) for s in sents(OLD[p])]
    w0 = idx[p] + sum(toks[:a]); w1 = idx[p] + sum(toks[:b + 1]) - 1
    ts = old_words[w0]['start']; te = old_words[w1 + 1]['start'] if w1 + 1 < len(old_words) else len(old) / R
    q0 = gap(ts - .55, ts + .12) if w0 else (0, 0)
    q1 = gap(te - .65, te + .12) if w1 + 1 < len(old_words) else (len(old), len(old))
    v0, v1 = q0[1], q1[0]                         # old voiced span
    cut0, cut1 = (q0[0] + q0[1]) // 2, (q1[0] + q1[1]) // 2
    src = audio.pcm(OUT / 'lines' / f'S{p+1:02}-{a}.wav')
    act = np.flatnonzero(np.abs(src) > .008); src = src[max(0, act[0] - 120):act[-1] + 240]
    speed = len(src) / (v1 - v0)
    raw = subprocess.check_output(['ffmpeg', '-loglevel', 'error', '-f', 'f32le', '-ar', str(R), '-ac', '1', '-i', 'pipe:0',
                                   '-af', f'atempo={speed:.5f}', '-f', 'f32le', '-'], input=src.astype('<f4').tobytes())
    fit = np.frombuffer(raw, dtype='<f4').copy()
    fit = fit[:v1 - v0] if len(fit) >= v1 - v0 else np.concatenate([fit, np.zeros(v1 - v0 - len(fit))])
    ov = old[v0:v1]; g = np.sqrt((ov ** 2).mean()) / max(1e-6, np.sqrt((fit ** 2).mean())); fit *= g
    f = 192; ramp = np.linspace(0, 1, f); fit[:f] *= ramp; fit[-f:] *= ramp[::-1]
    new[cut0:cut1] = 0; new[v0:v1] = fit
    report.append(dict(panel=p + 1, old=otext, new=text, old_span=[round(v0 / R, 3), round(v1 / R, 3)],
                       tts_seconds=round(len(src) / R, 3), atempo=round(speed, 3), gain=round(float(g), 2)))
assert len(new) == len(old)
audio.write_wav(OUT / 'reban.wav', new)
(OUT / 'splice-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1))
for r in report: print('SPLICE', r)

# ---- align per original pair window (same segmentation as voice.py), build cards as voice.py
align = audio.Aligner()
pairs = [(i, min(i + 2, 14)) for i in range(0, 14, 2)]
offset = 0; cards = []; word_clock = []
for first, end in pairs:
    n = len(audio.pcm(G2 / f'pair-{first+1:02}.wav'))
    seg = new[round(offset * R):round(offset * R) + n]
    path = OUT / f'pair-{first+1:02}.wav'; audio.write_wav(path, seg)
    txt = ' '.join(NEW[first:end])
    _, starts = align.take(path, txt)
    def wordtime(pos): return offset + next((t for k, t in starts if k >= pos), n / R)
    pos = 0
    for i in range(first, end):
        speech = NEW[i]; tokens = list(re.finditer(r'\S+', speech))
        groups = []; k = 0
        while k < len(tokens):
            left = len(tokens) - k
            sizes = [s for s in range(2, min(5, left) + 1) if left - s != 1]
            def score(size):
                endword = tokens[k + size - 1].group()
                internal = sum(t.group().endswith(('.', ',', '!')) for t in tokens[k:k + size - 1])
                return (4 if endword.endswith(('.', ',', '!')) else 0) - 5 * internal - abs(size - 4) * .3
            size = max(sizes, key=score); groups.append(tokens[k:k + size]); k += size
        for t in tokens:
            word_clock.append(dict(start=round(wordtime(pos + t.start()), 3), text=t.group(), panel=i + 1))
        for gr in groups:
            cards.append(dict(start=round(wordtime(pos + gr[0].start()), 3), text=speech[gr[0].start():gr[-1].end()], panel=i + 1))
        pos += len(speech) + 1
    offset += n / R + (.33 if end < 14 else 0)
total = len(new) / R
cards[0]['start'] = 0
for i, row in enumerate(cards): row['end'] = cards[i + 1]['start'] if i + 1 < len(cards) else round(total, 3)
assert all(r['end'] > r['start'] for r in cards)
assert ' '.join(c['text'] for c in cards) == ' '.join(NEW)
# panel clock kept (visual cuts / landings.json); voice text updated
clock = [dict(old, voice=NEW[i]) for i, old in enumerate(old_clock)]
for name, seq in [('shot-clock', clock), ('captions', cards), ('words', word_clock)]:
    (OUT / (name + '.json')).write_text(json.dumps(seq, ensure_ascii=False, indent=2))
def stamp(s):
    ms = round(s * 1000); return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
(OUT / 'captions.srt').write_text('\n\n'.join(f"{i+1}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}" for i, c in enumerate(cards)) + '\n')
(OUT / 'script.txt').write_text('\n\n'.join(NEW) + '\n')
drift = []
for p in range(14):
    fw = next(w for w in word_clock if w['panel'] == p + 1)
    drift.append(round(fw['start'] - old_clock[p]['start'], 3))
print('TOTAL', round(total, 3), 'cards', len(cards), 'words', len(word_clock), 'first-word minus panel cut', drift)
