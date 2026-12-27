#!/usr/bin/env python3
"""The album's character names in Latin letters: Name.Img (full names, 32-px slots, 160 wide)
and res_name.Img (short names, 16-px slots, 64 wide), in HG Maru Gothic M-PRO (the font matched
for Sys_name.Img), white shading with the sheets' 2-px dark blue outline (index 1).

  build_names.py PNG_DIR EN_DIR   -> EN_DIR/System/title/result/{Name,res_name}.Img.png
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import common

FONT = common.font('HGRSMP.TTF', 'HGMaruGothicMPRO.ttf')
FULL = ['Saori Shinjo', 'Mizuho Aihara', 'Ruriko Tsukishima', 'Hatsune Kashiwagi', 'Kaede Kashiwagi',
        'Azusa Kashiwagi', 'Chizuru Kashiwagi', 'Mizuki Takase', 'Akari Kamigishi', 'Serika Kurusugawa',
        'Tomoko Hoshina', 'Shiho Nagaoka', 'Aoi Matsubara', 'Yuki Morikawa', 'Serio', 'Multi',
        'Kotone Himekawa', 'Lemmy Miyauchi', 'Rio Hinayama', 'Ayaka Kurusugawa', 'Rina Ogata',
        'Twintail Akari', 'HM-12', 'Oni Chizuru', 'Kanako Oota', 'Comic Mode Serika', 'Satsui no Hado Shiho',
        'True Heroine Kotone', "Leaf Fight '97 Aoi", 'Delinquent Hatsune', 'Tiria Frey', 'Rapid Ayaka',
        'Corin', 'Yoshie Sakashita', 'Mystery Schoolgirl']
SHORT = ['Saori', 'Mizuho', 'Ruriko', 'Hatsune', 'Kaede', 'Azusa', 'Chizuru', 'Mizuki', 'Akari',
         'Serika', 'Tomoko', 'Shiho', 'Aoi', 'Yuki', 'Serio', 'Multi', 'Kotone', 'Lemmy', 'Rio',
         'Ayaka', 'Rina', 'T.Akari', 'HM-12', 'O.Chizuru', 'Kanako', 'C.Serika', 'S.Shiho',
         'T.Kotone', '97 Aoi', 'D.Hatsune', 'Tiria']
# sheet, names, slot height, text top row and height (ascender to descender), widest text
SHEETS = [('Name', FULL, 32, 3, 20, 155), ('res_name', SHORT, 16, 2, 12, 59)]
OUTLINE, BG, R = 1, 0, 2
MIN_SX = .62           # narrowest horizontal squeeze before the size goes down instead
SS = 4
TRACK = .07            # extra space between letters, in ems (the added weight closes them up)


def render(text, size, sx):
    f = ImageFont.truetype(FONT, size * SS)
    stroke = max(1, round(size * SS * .05))           # the game's lettering is bolder than the font
    _, top, _, bottom = f.getbbox('Hgjy', stroke_width=stroke)
    l, _, r, _ = f.getbbox(text, stroke_width=stroke)
    track = round(size * SS * TRACK)
    big = Image.new('L', (r - l + 2 * SS + track * len(text), bottom - top), 0)
    d, x = ImageDraw.Draw(big), SS - l
    for k, ch in enumerate(text):
        d.text((x, -top), ch, font=f, fill=255, stroke_width=stroke, stroke_fill=255)
        x += f.getlength(text[:k + 1]) - f.getlength(text[:k]) + track
    w = max(1, round(big.width * sx / SS)); h = round(big.height / SS)
    c = np.asarray(big.resize((w, h), Image.BOX)).astype(float) / 255
    xs = np.nonzero(c.max(0) > .08)[0]
    return c[:, xs[0]:xs[-1] + 1]


def fit(text, height, width):
    size = height
    while size > 6:
        c = render(text, size, 1)
        if c.shape[0] <= height:
            if c.shape[1] <= width:
                return c
            sx = width / c.shape[1]
            if sx >= MIN_SX:
                return render(text, size, sx * .98)
        size -= 1
    sys.exit(f'{text} does not fit')


def disc(ink, r):
    h, w = ink.shape; o = np.zeros_like(ink)
    ys, xs = np.nonzero(ink)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + r:
                y2, x2 = ys + dy, xs + dx
                k = (y2 >= 0) & (y2 < h) & (x2 >= 0) & (x2 < w)
                o[y2[k], x2[k]] = True
    return o


def paint(c, pal):
    """coverage -> the nearest palette colour between the outline blue and white"""
    lo = np.array(pal[OUTLINE * 3:OUTLINE * 3 + 3], float); hi = np.array([248, 248, 248], float)
    cand = [k for k in range(1, 15)]
    cols = np.array([pal[k * 3:k * 3 + 3] for k in cand], float)
    ink = c >= .12
    want = lo[None] + (hi - lo)[None] * np.clip(c[ink] * 1.15, 0, 1)[:, None]
    idx = np.array(cand)[((want[:, None] - cols[None]) ** 2).sum(2).argmin(1)]
    out = np.where(disc(ink, R), OUTLINE, BG).astype(np.uint8)
    out[ink] = idx
    return out


def build(png, en):
    for name, texts, slot, top, height, width in SHEETS:
        src = Image.open(os.path.join(png, f'System/title/result/{name}.Img.png'))
        pal = src.getpalette()
        a = np.zeros(np.array(src).shape, np.uint8)
        for k, text in enumerate(texts):
            img = paint(np.pad(fit(text, height, width), R), pal)
            h, w = img.shape
            y, x = k * slot + top - R, 1
            a[y:y + h, x:x + w] = img
        out = Image.fromarray(a, 'P'); out.putpalette(pal)
        os.makedirs(os.path.join(en, 'System/title/result'), exist_ok=True)
        out.save(os.path.join(en, f'System/title/result/{name}.Img.png'))
        out.convert('RGB').resize((a.shape[1] * 2, a.shape[0] * 2), Image.NEAREST).save(common.preview(f'album_{name}.png'))
        print(name, len(texts), 'names')


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
