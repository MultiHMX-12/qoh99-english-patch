#!/usr/bin/env python3
"""The win quotes (System/WinMes/*_MES*.Img, 280x70) in English from text/winmes.tsv, set like
the originals: thin oblique sans, white with grey edges on the cyan key colour, lines 17 px apart
(top rows 28 / 19,36 / 11,28,45), the block centred and its lines left-aligned.

  build_winmes.py PNG_DIR EN_DIR   -> EN_DIR/System/WinMes/<file>.Img.png + preview
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TSV = os.path.join(HERE, '..', 'text', 'winmes.tsv')
import common
FONT = common.font('DejaVuSansCondensed-Oblique.ttf')
SIZE, SS = 13, 4
W, H, PITCH, GLYPH = 280, 70, 17, 13
MAX_W = 256             # the originals keep within x 20..259
MIN_SX = .72            # narrowest a line may be squeezed before the size goes down
CUT = .18               # coverage below this is left transparent


def tops(n):
    first = (H - (n - 1) * PITCH - GLYPH) // 2 + 1
    return [first + k * PITCH for k in range(n)]


def line_cov(text, size, sx=1.0):
    f = ImageFont.truetype(FONT, size * SS)
    asc, _ = f.getmetrics()
    _, ct, _, cb = f.getbbox('H')
    l, t, r, b = f.getbbox(text)
    big = Image.new('L', (r - l + 4 * SS, asc + 6 * SS), 0)
    ImageDraw.Draw(big).text((2 * SS - l, 0), text, font=f, fill=255)
    w = max(1, round(big.width * sx / SS))
    c = np.asarray(big.resize((w, big.height // SS), Image.BOX)).astype(float) / 255
    cap_top = ct // SS                        # rows above the capitals' top
    return c, cap_top


def fit(lines):
    size = SIZE
    while size > 8:
        out = []
        for t in lines:
            c, top = line_cov(t, size)
            xs = np.nonzero(c.max(0) > CUT)[0]
            w = xs[-1] - xs[0] + 1 if len(xs) else 0
            if w > MAX_W:
                sx = MAX_W / w * .98
                if sx < MIN_SX:
                    break
                c, top = line_cov(t, size, sx)
            out.append((c, top))
        else:
            return out, size
        size -= 1
    sys.exit(f'does not fit: {lines}')


def greys(pal):
    cols = np.array(pal, float).reshape(-1, 3)[:256]
    idx = [k for k in range(1, 16) if abs(cols[k][0] - cols[k][1]) < 12 or k == 15]
    return np.array(idx), cols[idx].mean(1)


def render(lines, pal):
    a = np.zeros((H, W), np.uint8)
    rows, size = fit(lines)
    idx, lum = greys(pal)
    crops = []
    for c, top in rows:
        xs = np.nonzero(c.max(0) > CUT)[0]
        crops.append((c[:, xs[0]:xs[-1] + 1] if len(xs) else c[:, :1], top))
    block = max(c.shape[1] for c, _ in crops)
    x0 = (W - block) // 2
    for (c, top), y in zip(crops, tops(len(crops))):
        y0 = y - top
        h, w = c.shape
        for yy in range(h):
            if not 0 <= y0 + yy < H:
                continue
            for xx in range(w):
                v = c[yy, xx]
                if v >= CUT:
                    want = 140 + min(1, v * 1.25) * 107
                    a[y0 + yy, x0 + xx] = idx[np.abs(lum - want).argmin()]
    return a, size


def build(png, en):
    rows = [l.split('\t') for l in open(TSV, encoding='utf-8').read().split('\n')[1:] if l.strip()]
    os.makedirs(os.path.join(en, 'System/WinMes'), exist_ok=True)
    src_dir = os.path.join(png, 'System/WinMes')
    names = {f.split('.')[0].lower(): f for f in os.listdir(src_dir)}
    shots = []
    for name, speaker, jp, enl in rows:
        if not enl.strip():
            continue
        f = names[name.lower()]
        im = Image.open(os.path.join(src_dir, f))
        a, size = render(enl.replace('...', '…').split('\\n'), im.getpalette())
        out = Image.fromarray(a, 'P'); out.putpalette(im.getpalette())
        out.save(os.path.join(en, 'System/WinMes', f))
        if size != SIZE:
            print(f'{name}: size {size}')
        shots.append(out.convert('RGB'))
    sheet = Image.new('RGB', (W * 2, H * ((len(shots) + 1) // 2)), (0, 0, 0))
    for k, s in enumerate(shots):
        bg = np.array(s); bg[(bg == [0, 255, 255]).all(2)] = [8, 8, 8]
        sheet.paste(Image.fromarray(bg), ((k % 2) * W, (k // 2) * H))
    sheet.save(common.preview('winmes.png'))
    print(len(shots), 'quotes')


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
