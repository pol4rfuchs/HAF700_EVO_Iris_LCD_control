# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Draw the application icon (an eye whose iris carries the text HAF 700 EVO).

Original artwork, drawn here with Pillow so it can be regenerated and is covered by the repo license.
Usage:  python tools/make_icon.py [output_dir]      (needs Pillow)
Writes haf_iris.ico (16-256 px) and haf_iris.png (256 px, used as the window icon).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SIZE = 1024          # drawn big, then scaled down for clean edges
C = SIZE // 2
FONT_CANDIDATES = (r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf",
                   "DejaVuSans-Bold.ttf")


def _font(px: int) -> ImageFont.FreeTypeFont:
    for name in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(name, px)
        except OSError:
            continue
    return ImageFont.load_default()


def _lens(a: float, h: float, steps: int = 240) -> list[tuple[float, float]]:
    top = [(C + x, C - h * math.cos(math.pi / 2 * x / a) ** 1.15)
           for x in (a * (2 * i / steps - 1) for i in range(steps + 1))]
    bottom = [(px, 2 * C - py) for px, py in reversed(top)]
    return top + bottom


def draw() -> Image.Image:
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    a, h = 490, 360
    lens = _lens(a, h)

    # Lens: dark outline, pale sclera.
    d = ImageDraw.Draw(img)
    d.polygon(lens, fill=(9, 24, 38, 255))
    inner = _lens(a - 34, h - 30)
    d.polygon(inner, fill=(226, 234, 243, 255))

    # Everything inside the lens is drawn on its own layer and masked to the inner lens.
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    r_iris, r_pupil = 330, 222
    # Iris: radial gradient from deep blue (centre) to bright cyan (edge), like the case LCD ring.
    for i in range(r_iris, 0, -2):
        t = i / r_iris
        col = (int(8 + 20 * (1 - t)), int(70 + 150 * t ** 1.6), int(120 + 130 * t ** 1.3), 255)
        ld.ellipse((C - i, C - i, C + i, C + i), fill=col)
    # Fibres.
    for k in range(72):
        ang = math.radians(k * 5)
        r0, r1 = r_pupil + 6, r_iris - 24
        ld.line((C + r0 * math.cos(ang), C + r0 * math.sin(ang),
                 C + r1 * math.cos(ang), C + r1 * math.sin(ang)), fill=(255, 255, 255, 38), width=3)
    # Limbal ring + bright ring accent (the LCD's ring look).
    ld.ellipse((C - r_iris, C - r_iris, C + r_iris, C + r_iris), outline=(5, 28, 52, 255), width=18)
    ld.ellipse((C - r_iris + 40, C - r_iris + 40, C + r_iris - 40, C + r_iris - 40),
               outline=(120, 235, 255, 200), width=6)
    # Pupil carrying the name.
    ld.ellipse((C - r_pupil, C - r_pupil, C + r_pupil, C + r_pupil), fill=(3, 8, 14, 255))
    ld.ellipse((C - r_pupil, C - r_pupil, C + r_pupil, C + r_pupil), outline=(120, 235, 255, 255), width=8)
    lines = ("HAF", "700", "EVO")
    font = _font(118)
    line_h = 128
    y = C - line_h * len(lines) / 2 - 8
    for text in lines:
        w = ld.textlength(text, font=font)
        ld.text((C - w / 2, y), text, font=font, fill=(235, 250, 255, 255))
        y += line_h
    # Soft highlight on the sclera/iris to read as an eye.
    glow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((C + 90, C - 300, C + 260, C - 170), fill=(255, 255, 255, 70))
    layer = Image.alpha_composite(layer, glow.filter(ImageFilter.GaussianBlur(14)))

    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).polygon(inner, fill=255)
    img.paste(layer, (0, 0), Image.composite(layer.getchannel("A"), Image.new("L", (SIZE, SIZE), 0), mask))
    # Lens outline drawn again on top for a crisp edge.
    ImageDraw.Draw(img).line(lens + [lens[0]], fill=(9, 24, 38, 255), width=30, joint="curve")
    return img


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    out.mkdir(parents=True, exist_ok=True)
    big = draw()
    png = big.resize((256, 256), Image.LANCZOS)
    png.save(out / "haf_iris.png")
    big.save(out / "haf_iris.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    print("wrote", out / "haf_iris.ico", "and", out / "haf_iris.png")


if __name__ == "__main__":
    main()
