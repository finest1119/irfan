"""Side-by-side sheet: Mildly Elsewhere reference frame | our v5 still for each DBT beat.
Run with the repo .venv (Pillow):  .venv/bin/python -B page4/di-belakang-tabir/pilot_ed01/camera_match_v5.py REF_DIR
REF_DIR holds the extracted reference PNGs (ffmpeg -ss T -i fb_<id>.mp4 -frames:v 1), named ref_<n>_<reel id>_<t>.png.
The reference reels are not in the repo (download for analysis only); the sheet is written to out_v5/stills/."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
STILLS = HERE / 'out_v5' / 'stills'
FONT = HERE.parents[1] / 'review-fonts' / 'Montserrat-Bold.ttf'
# ref key -> (file prefix, label)
REFS = {
    'R09': ('ref_10_', 'ME #09 racing wheel 15.2 s'), 'R13b': ('ref_4_', 'ME #13 basement 22.5 s'),
    'R02a': ('ref_0_', 'ME #02 roof 17.5 s'), 'R02b': ('ref_1_', 'ME #02 street 20.0 s'),
    'R02c': ('ref_2_', 'ME #02 sand dam 50.0 s'), 'R13e': ('ref_7_', 'ME #13 wall 45.0 s'),
    'R01': ('ref_8_', 'ME #01 grain pit 10.0 s'), 'R13a': ('ref_3_', 'ME #13 cutaway 12.5 s'),
    'R13c': ('ref_5_', 'ME #13 sump 37.5 s'), 'R13d': ('ref_6_', 'ME #13 trench 20.0 s'),
}
BEATS = [(0.72, 'R09'), (2.2, 'R13b'), (4.9, 'R02a'), (8.7, 'R02a'), (12.3, 'R02b'), (19.0, 'R13e'),
         (20.5, 'R02c'), (23.1, 'R01'), (32.5, 'R13e'), (36.4, 'R13c'), (43.0, 'R13c'), (53.0, 'R13a'),
         (55.6, 'R13d'), (62.5, 'R02c'), (72.5, 'R13b'), (81.0, 'R13a')]


def main(ref_dir):
    ref_dir = Path(ref_dir)
    w, h = 240, 427
    cols, rows = 4, 4
    sheet = Image.new('RGB', (cols * 2 * w + (cols - 1) * 12, rows * (h + 34)), (20, 24, 28))
    d = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(str(FONT), 15)
    for k, (t, key) in enumerate(BEATS):
        prefix, label = REFS[key]
        ref = next(ref_dir.glob(prefix + '*.png'))
        ours = STILLS / f'DBT_v5_{t:05.2f}.png'
        x = (k % cols) * (2 * w + 12)
        y = (k // cols) * (h + 34)
        sheet.paste(Image.open(ref).convert('RGB').resize((w, h)), (x, y))
        sheet.paste(Image.open(ours).convert('RGB').resize((w, h)), (x + w, y))
        d.text((x + 4, y + h + 6), label, font=font, fill=(240, 220, 160))
        d.text((x + w + 4, y + h + 6), f'DBT v5 {t:g} s', font=font, fill=(160, 230, 210))
    out = STILLS / 'camera_match.jpg'
    sheet.save(out, quality=88)
    print(out)


if __name__ == '__main__':
    main(sys.argv[1])
