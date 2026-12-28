#!/usr/bin/env python3
"""Two small pictures in English:
  System/WinMes/FONT.Img    the continue prompt: question (sheet y 96, 176 wide), YES / NO bright
                            (y 120) and dim (y 144); the game cuts YES as x 0..63 and NO as x 40..111,
                            the slash between them (x 42..61) is the original's
  System/title/COPY.Img     "(c)1999 Watanabe Seisakusho": the game centres it by its own size, so the
                            picture is made wider; the original (c)1999 is kept

  build_misc.py PNG_DIR EN_DIR
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common
import build_names as bn

QUESTION, YES, NO = 'Continue?', 'Yes', 'No'
OUTLINE = 13
BRIGHT = [(0, (248, 248, 248)), (.45, (224, 232, 248)), (1, (104, 160, 248))]   # fill, top to bottom
DIM = [(0, (96, 104, 128)), (1, (32, 40, 56))]
COPY_TEXT = 'Watanabe Seisakusho'
COPY_FONT = common.font('FRADM.TTF', '05_FranklinGothicDemi.ttf')
COPY_FILL = [(0, (237, 239, 242)), (.5, (191, 191, 204)), (.56, (252, 202, 199)), (1, (241, 74, 78))]
COPY_OUTLINE, COPY_KEEP, COPY_GAP = 111, 75, 7     # outline index, (c)1999 columns kept, gap after


def lerp(stops, t):
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0) if t1 > t0 else 0
            return np.array(c0) + (np.array(c1) - np.array(c0)) * k
    return np.array(stops[-1][1])


def paint(c, pal, stops, outline, usable, r=2, cut=.3):
    """coverage -> fill coloured by height (stops), outline r px round it; palette from usable"""
    cols = np.array(pal, float).reshape(-1, 3)[:256]
    ink = c >= cut
    rows = np.nonzero(ink.any(1))[0]
    out = np.where(bn.disc(ink, r), outline, 0).astype(np.int32)
    out[out == 0] = -1
    for y in rows:
        t = (y - rows[0]) / max(1, rows[-1] - rows[0])
        want = lerp(stops, t)
        for x in np.nonzero(ink[y])[0]:
            v = min(1, c[y, x] * 1.2)
            rgb = cols[outline] + (want - cols[outline]) * v
            out[y, x] = usable[((cols[usable] - rgb) ** 2).sum(1).argmin()]
    return out


def put(a, img, x, y):
    h, w = img.shape
    m = img >= 0
    a[y:y + h, x:x + w][m] = img[m]


def font_png(png, en):
    im = Image.open(os.path.join(png, 'System/WinMes/FONT.Img.png'))
    a = np.array(im); pal = im.getpalette()
    usable = np.array([k for k in range(1, 32) if k not in (2, 13, 14)])
    slash = a[118:166, 40:64].copy()
    a[96:118, 0:180] = 0
    a[118:166, 0:116] = 0
    a[118:166, 40:64] = slash
    q = paint(np.pad(bn.fit(QUESTION, 15, 168), 2), pal, BRIGHT, OUTLINE, usable)
    put(a, q, (176 - q.shape[1]) // 2, 98)
    for y0, stops in ((120, BRIGHT), (144, DIM)):
        yes = paint(np.pad(bn.fit(YES, 15, 34), 2), pal, stops, OUTLINE, usable)
        no = paint(np.pad(bn.fit(NO, 15, 42), 2), pal, stops, OUTLINE, usable)
        put(a, yes, max(0, 41 - yes.shape[1]), y0 + 1)          # right against the slash
        put(a, no, 63, y0 + 1)
    out = Image.fromarray(a, 'P'); out.putpalette(pal)
    os.makedirs(os.path.join(en, 'System/WinMes'), exist_ok=True)
    out.save(os.path.join(en, 'System/WinMes/FONT.Img.png'))
    return out


def copy_png(png, en):
    im = Image.open(os.path.join(png, 'System/title/COPY.Img.png'))
    a = np.array(im); pal = im.getpalette()
    S = 4
    f = ImageFont.truetype(COPY_FONT, 17 * S)
    l, t, r, b = f.getbbox(COPY_TEXT)
    h = b - t
    shear = .22
    big = Image.new('L', (r - l + int(h * shear) + 8 * S, h + 8 * S), 0)
    ImageDraw.Draw(big).text((4 * S - l + int(h * shear), 4 * S - t), COPY_TEXT, font=f, fill=255)
    big = big.transform(big.size, Image.AFFINE, (1, shear, 0, 0, 1, 0), Image.BICUBIC)
    c = np.asarray(big.resize((big.width // S, big.height // S), Image.BOX)).astype(float) / 255
    ys, xs = np.nonzero(c > .3)
    c = np.pad(c[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 2)
    used = sorted(set(a.flatten().tolist()) - {0, COPY_OUTLINE})
    img = paint(c, pal, COPY_FILL, COPY_OUTLINE, np.array(used))
    W = (COPY_KEEP + COPY_GAP + img.shape[1] + 2 + 3) // 4 * 4
    new = np.zeros((a.shape[0], W), np.uint8)
    new[:, :COPY_KEEP] = a[:, :COPY_KEEP]
    put(new, img, COPY_KEEP + COPY_GAP, 3)
    out = Image.fromarray(new, 'P'); out.putpalette(pal)
    os.makedirs(os.path.join(en, 'System/title'), exist_ok=True)
    out.save(os.path.join(en, 'System/title/COPY.Img.png'))
    print('COPY.Img', W, 'x', a.shape[0])
    return out


def build(png, en):
    f = font_png(png, en).convert('RGB')
    c = copy_png(png, en).convert('RGB')
    s = Image.new('RGB', (max(256, c.width), 80 + c.height), (40, 40, 40))
    s.paste(f.crop((0, 94, 256, 168)), (0, 0)); s.paste(c, (0, 78))
    s.resize((s.width * 3, s.height * 3), Image.NEAREST).save(common.preview('misc.png'))


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
