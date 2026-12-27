#!/usr/bin/env python3
"""The ending credits (System/staff_R.Img, staff_c.Img, staff_n.Img: 320 wide, scrolled) in
English. Each line keeps its place: labels left from x 46, names right-aligned to x 272, white
oblique sans with grey edges on the dark background. The title line THE QUEEN OF HEART '99 and END
are kept, and so is the manga at the
top of staff_R / staff_c; only the caption under it is redone.

  build_staff.py PNG_DIR EN_DIR   -> EN_DIR/System/staff_*.Img.png + preview
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import common
FONT = common.font('DejaVuSansCondensed-Oblique.ttf')
SS, CAP, TRACK = 4, 9, 1
LEFT, RIGHT = 46, 272
BG = 1
LIST_TOP = {'staff_R': 579, 'staff_c': 579, 'staff_n': 261}     # the logo's top row

# (row from the logo's top, (x0, x1) to clear, [(text, x, align)])
LINES = [
    (115, (130, 190), [('STAFF', 160, 'c')]),
    (185, (0, 320), [('Usual Culprit', LEFT, 'l'), ('Nobuya Narita', RIGHT, 'r')]),
    (230, (0, 320), [('Programming', LEFT, 'l'), ('Yutaka Fujisaki', RIGHT, 'r')]),
    (245, (0, 320), [('NONO', RIGHT, 'r')]),
    (275, (0, 320), [('Graphics', LEFT, 'l'), ('Takehiko Wagatsuma', RIGHT, 'r')]),
    (290, (0, 320), [('Nobuya Narita', RIGHT, 'r')]),
    (305, (0, 320), [('Christine Watanabe', RIGHT, 'r')]),
    (350, (0, 320), [('Backgrounds', LEFT, 'l'), ('Ayuayu GHQ', RIGHT, 'r')]),
    (395, (0, 320), [('Music', LEFT, 'l'), ('Raito (@NEXT)', RIGHT, 'r')]),
    (440, (0, 320), [('Opening Movie', LEFT, 'l'), ('StudioRG', RIGHT, 'r')]),
    (455, (0, 320), [('Animation', 104, 'l'), ('Saneatsu Gōno', RIGHT + 4, 'r')]),
    (470, (0, 320), [('Editing', 104, 'l'), ('Shiina Suzunone', RIGHT + 4, 'r')]),
    (485, (0, 320), [('Assistance', 104, 'l'), ('Kayuna Suryū', RIGHT + 4, 'r')]),
    (530, (0, 320), [('System Voice', LEFT, 'l'), ('Ayami Kawamoto', RIGHT, 'r')]),
    (590, (0, 320), [('Special Thanks (honorifics omitted)', LEFT, 'l')]),
    ('akikan', (0, 320), [('Akikan (@Kurejitto)', RIGHT - 2, 'r')]),
    (635, (0, 320), [('S. Nishikawa', RIGHT, 'r')]),
    (650, (0, 320), [('President Watanabe', RIGHT, 'r')]),
    (665, (0, 320), [('Ima & Rian', RIGHT, 'r')]),
    (680, (0, 320), [('Hamudairā', RIGHT, 'r')]),
    (695, (0, 320), [('Nightmare Master K', RIGHT, 'r')]),
    (710, (0, 320), [('Everyone at NEXT', RIGHT, 'r')]),
    (725, (0, 320), [('Nikorin & Kurio', RIGHT, 'r')]),
    (740, (0, 320), [('Kikagura Aoi Aoshi', RIGHT, 'r')]),
    (755, (0, 320), [('Begakichi', RIGHT, 'r')]),
    (770, (0, 320), [('Jirō', RIGHT, 'r')]),
    (785, (0, 320), [('Tomonari Saitō', RIGHT, 'r')]),
    (800, (0, 320), [('Everyone who supported QOH', RIGHT, 'r')]),
]
THANKS = (902, 935, 186, ['Thank you so much', 'for all your support!'], 96)   # rows, x limit, centre
SIGN = (1056, 1070, 214, 306)                  # 渡辺製作所 on its dark plate over the skirt
CAPTIONS = {
    'staff_R': ['↑ Akikan-san, thanks as always~',
                'Paparazzi Shiho and Akari-neesan,',
                'please, seriously, have mercy (lol)'],
    'staff_c': ['↑ Thank you, Akikan-san',
                'and everyone at Kurejitto!'],
}
CAPTION_ROWS = (507, 549)


def text_cov(text, cap, track=TRACK):
    f = ImageFont.truetype(FONT, 40)
    _, t, _, b = f.getbbox('H')
    f = ImageFont.truetype(FONT, round(40 * cap * SS / (b - t)))
    _, ct, _, cb = f.getbbox('H')
    asc, desc = f.getmetrics()
    w = sum(f.getlength(ch) for ch in text) + track * SS * len(text) + 8 * SS
    big = Image.new('L', (int(w), asc + desc + 2 * SS), 0)
    d = ImageDraw.Draw(big)
    x = 2 * SS
    for ch in text:
        d.text((x, SS), ch, font=f, fill=255)
        x += f.getlength(ch) + track * SS
    c = np.asarray(big.resize((big.width // SS, big.height // SS), Image.BOX)).astype(float) / 255
    cols = np.nonzero(c.max(0) > .05)[0]
    return c[:, cols[0]:cols[-1] + 1], (SS + ct) // SS


class Sheet:
    def __init__(self, im):
        self.im = im
        self.a = np.array(im)
        self.pal = np.array(im.getpalette()).reshape(-1, 3)[:256]
        greys = [i for i, p in enumerate(self.pal) if p.max() - p.min() <= 4 and i != BG]
        self.greys = greys
        self.lum = np.array([self.pal[i].mean() for i in greys])
        self.bg = self.pal[BG].mean()

    def clear(self, y0, y1, x0, x1, keep_colour=False):
        rgb = self.pal[self.a[y0:y1, x0:x1]].astype(int)
        grey = rgb.max(2) - rgb.min(2) < 30
        if not keep_colour:
            grey[:] = True
        self.a[y0:y1, x0:x1][grey] = BG

    def draw(self, text, cap_top, x, align, cap=CAP, track=TRACK):
        c, ct = text_cov(text, cap, track)
        h, w = c.shape
        x0 = x - w if align == 'r' else x - w // 2 if align == 'c' else x
        y0 = cap_top - ct
        for yy in range(h):
            for xx in range(w):
                v = c[yy, xx]
                if v < .12:
                    continue
                want = self.bg + (255 - self.bg) * min(1, v * 1.15)
                self.a[y0 + yy, x0 + xx] = self.greys[int(np.abs(self.lum - want).argmin())]
        return x0, x0 + w


def build(png_dir, en_dir):
    previews = []
    for name in ('staff_R', 'staff_c', 'staff_n'):
        im = Image.open(os.path.join(png_dir, 'System', name + '.Img.png'))
        s = Sheet(im)
        top = LIST_TOP[name]
        for row, (x0, x1), parts in LINES:
            if row == 'akikan':
                big = name == 'staff_R'
                y = top + (617 if big else 620)
                s.clear(y - 2, y + (16 if big else 12), x0, x1)
                for t, x, al in parts:
                    s.draw(t, y + (2 if big else 1), x, al, cap=11 if big else CAP)
                continue
            y = top + row
            s.clear(y - 1, y + 12, x0, x1)
            for t, x, al in parts:
                s.draw(t, y + 1, x, al)
        y0, y1, xl, lines, cx = THANKS
        s.clear(top + y0, top + y1, 0, xl, keep_colour=True)
        for k, t in enumerate(lines):
            s.draw(t, top + y0 + 6 + k * 15, cx, 'c')
        ya, yb, xa, xb = SIGN
        plate = s.a[top + ya:top + yb, xa:xb]
        plate[:] = BG
        s.draw('Watanabe Seisakusho', top + ya + 4, xb - 2, 'r', cap=7, track=0)
        if name in CAPTIONS:
            r0, r1 = CAPTION_ROWS
            s.clear(r0, r1, 0, 320)
            lines = CAPTIONS[name]
            first = (r0 + r1) // 2 - (len(lines) * 13 - 4) // 2
            for k, t in enumerate(lines):
                s.draw(t, first + k * 13, 160, 'c')
        out = Image.fromarray(s.a, 'P')
        out.putpalette(im.getpalette())
        out.info = dict(im.info)
        from PIL import PngImagePlugin
        meta = PngImagePlugin.PngInfo()
        for k, v in im.info.items():
            if isinstance(v, str):
                meta.add_text(k, v)
        os.makedirs(os.path.join(en_dir, 'System'), exist_ok=True)
        out.save(os.path.join(en_dir, 'System', name + '.Img.png'), pnginfo=meta)
        previews.append(out.convert('RGB'))
    h = max(p.height for p in previews)
    pv = Image.new('RGB', (len(previews) * 330, h))
    for i, p in enumerate(previews):
        pv.paste(p, (i * 330, 0))
    pv.save(common.preview('staff.png'))
    print('3 credit sheets')


if __name__ == '__main__':
    build(*sys.argv[1:3])
