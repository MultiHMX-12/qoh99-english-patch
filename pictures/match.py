#!/usr/bin/env python3
"""Fit HG Maru Gothic M-PRO renders of a word to the game's Sys_name.Img lettering.

The game's lettering: white text, anti-aliased with grey levels, on a blue rim and a dark
blue outline. Model: the text rendered at SS x supersampling with size, horizontal scale,
slant and an optional stroke, box-downsampled to coverage, compared with the game's levels.

  match.py WORD Y0 Y1          search; writes best.png (game | ours, x8)
"""
import itertools, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import common

FONT = common.font('HGRSMP.TTF', 'HGMaruGothicMPRO.ttf')
SS = 8
TRACK = 0.0         # extra px between characters
LEVEL = {10: 1.0, 11: .8, 12: .62, 13: .55, 14: .45, 15: .33, 5: .15}   # palette index -> coverage


def target(y0, y1):
    im = Image.open(os.path.join(common.ROOT, 'work', 'png', 'System', 'Sys_name.Img.png'))
    a = np.array(im)[y0:y1]
    t = np.zeros(a.shape)
    for k, v in LEVEL.items():
        t[a == k] = v
    return a, t


def render(word, size, sx, shear, stroke, w, h, dx, dy):
    f = ImageFont.truetype(FONT, int(round(size * SS)))
    l, top, r, b = f.getbbox(word, stroke_width=stroke)
    big = Image.new('L', (r - l + 4 * SS + int(TRACK * SS * len(word)), b - top + 4 * SS), 0)
    d = ImageDraw.Draw(big); x = 2 * SS - l
    for ch in word:                     # one character at a time: TRACK px added after each
        d.text((x, 2 * SS - top), ch, font=f, fill=255, stroke_width=stroke, stroke_fill=255)
        x += f.getlength(ch) + TRACK * SS
    W, H = big.size
    # slant (top to the right) and horizontal scale, about the baseline
    nw = int(W * sx + shear * H) + SS
    big = big.transform((nw, H), Image.AFFINE, (1 / sx, shear / sx, -shear * H / sx, 0, 1, 0),
                        Image.BILINEAR)
    canvas = Image.new('L', (w * SS, h * SS), 0)
    canvas.paste(big, (int(round(dx * SS)), int(round(dy * SS))))
    small = canvas.resize((w, h), Image.BOX)
    return np.asarray(small, float) / 255


def score(c, t):
    return float(((c - t) ** 2).sum())


def search(word, y0, y1):
    """coarse grid (bounding boxes aligned), then sub-pixel offsets for the 15 best"""
    a, t = target(y0, y1)
    h, w = t.shape
    ys, xs = np.nonzero(t > .3)
    cand = []
    for size in np.arange(12, 17.01, .5):
        for sx in np.arange(.4, 1.01, .05):
            for shear in (0, .15, .25, .35, .45):
                for stroke in (0, 3, 6):                  # in supersampled pixels (1/8 px)
                    c0 = render(word, size, sx, shear, stroke, w, h, 0, 0)
                    cy, cx = np.nonzero(c0 > .3)
                    if not len(cx):
                        continue
                    bx, by = xs.min() - cx.min(), ys.min() - cy.min()
                    c = render(word, size, sx, shear, stroke, w, h, bx, by)
                    cand.append((score(c, t), size, sx, shear, stroke, bx, by))
    cand.sort()
    print('coarse', cand[:5], flush=True)
    best = cand[0]
    for s0, size, sx, shear, stroke, bx, by in cand[:15]:
        for dsz, dsx, dsh, dst in itertools.product((-.25, 0, .25), (-.025, 0, .025), (-.05, 0, .05), (-1, 0, 1)):
            for ddx in (-.5, -.25, 0, .25, .5):
                for ddy in (-.5, -.25, 0, .25, .5):
                    p = (size + dsz, sx + dsx, shear + dsh, max(0, stroke + dst), bx + ddx, by + ddy)
                    c = render(word, *p[:4], w, h, *p[4:])
                    sc = score(c, t)
                    if sc < best[0]:
                        best = (sc,) + p
    return best, a, t


def show(word, y0, y1, p, out='best.png'):
    a, t = target(y0, y1)
    h, w = t.shape
    c = render(word, *p[1:5], w, h, *p[5:7])
    g = Image.fromarray((t * 255).astype(np.uint8))
    o = Image.fromarray((c * 255).astype(np.uint8))
    s = Image.new('L', (w * 2 + 4, h), 80)
    s.paste(g, (0, 0)); s.paste(o, (w + 4, 0))
    s.resize((s.width * 8, h * 8), Image.NEAREST).save(out)


if __name__ == '__main__':
    word, y0, y1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    if len(sys.argv) > 4:
        TRACK = float(sys.argv[4])
    best, a, t = search(word, y0, y1)
    print('BEST', best)
    show(word, y0, y1, best)
