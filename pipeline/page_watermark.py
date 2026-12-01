"""Burn the publishing Page name into portrait edits at the compositing stage."""
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

NAMES = {
    "wjh": "What Just Happened",
    "self-made-engineer": "Self-Made Engineer",
    "everyday-decoded": "Everyday Decoded",
    "di-belakang-tabir": "Di Belakang Tabir",
    "kita-buat-dia": "Kita Buat Dia",
}
FONT = Path(__file__).resolve().parents[1] / "page4/review-fonts/Montserrat-Bold.ttf"


def episode_name(ep):
    key = ep.get("page", "wjh").lower().replace("_", "-").replace(" ", "-")
    if key == "what-just-happened":
        key = "wjh"
    return NAMES[key]


@lru_cache(maxsize=32)
def nameplate(name, width):
    if name not in NAMES.values():
        raise ValueError(f"Unknown publishing Page: {name}")
    font = ImageFont.truetype(str(FONT), max(10, round(width * .028)))
    stroke = max(1, round(width / 750))
    box = font.getbbox(name, stroke_width=stroke)
    layer = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]))
    ImageDraw.Draw(layer).text((-box[0], -box[1]), name, font=font,
                               fill=(255, 255, 255, 202), stroke_width=stroke,
                               stroke_fill=(16, 21, 28, 170))
    return layer


def stamp(image, name):
    plate = nameplate(name, image.width)
    image.alpha_composite(plate, (round(image.width * .055), round(image.height * .17)))
