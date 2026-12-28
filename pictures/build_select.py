#!/usr/bin/env python3
"""The versus screens in English: the pink logos of mode_Sel0.Img (対戦モードセレクト) and
sel_bg03/_.Img (キャラクターセレクト), lettered like the config logo (build_conf.py),
and the stage list st_name.Img (16-px rows, centred, white with a navy outline) in HG Maru.

  build_select.py PNG_DIR EN_DIR   -> EN_DIR/System/select/{mode_Sel0,sel_bg03,sel_bg03_,st_name}.Img.png
"""
import os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common
import build_conf as bc
import build_names as bn

# the game shows only the old logo's box of these pictures (x0..x1): the new one, outline and
# shadow included, has to stay inside it
LOGOS = [('mode_Sel0', 'VERSUS MODE', 62, 255), ('sel_bg03', 'CHARACTER SELECT', 74, 240),
         ('sel_bg03_', 'CHARACTER SELECT', 75, 240)]
LOGO_SIZE, LOGO_ROWS, LOGO_Y = 30, 50, 21           # the old logo lies in rows 0..44 only
EDGE = 2 + 3                                        # red outline, plus the drop shadow on the right
# st_name rows 1..30; row 0 (STAGE SELECT) and row 31 (arrows) stay. Leaf locations, the
# owner in brackets as on the original
STAGES = ['Random', 'Default (Last Pick)', 'Gym (Saori)', 'Courtyard (Mizuho)', 'Rooftop (Ruriko)',
          'Kashiwagi House (Hatsune)', 'Floodgate (Kaede)', 'Station (Azusa)', 'Park (Chizuru)',
          'Comic Party Hall (Mizuki)', 'School Road (Akari)', 'Club Room (Serika)', 'School Gate (Tomoko)',
          'Yack (Shiho)', 'Shrine (Aoi)', 'Stage (Yuki)', 'Arcade, Night (Serio)', 'Arcade, Day (Multi)',
          'Rooftop (Kotone)', 'Archery Range (Lemmy)', 'Station (Rio)', 'Riverbank (Ayaka)', 'Stage (Rina)',
          'Floodgate (Oni Chizuru)', 'Witch Night (Comic Mode)', 'Playground (Tiria)',
          'Riverbank (Rapid)', 'Dojo (Sakashita)', 'Arena (Corin)', 'In a Dream (VS)']
ST_W, ST_TOP, ST_H, ST_OUTLINE = 128, 2, 12, 2


def nearest(pal, rgb, avoid=(0,)):
    cols = np.array(pal, float).reshape(-1, 3)[:256]
    d = ((cols - np.array(rgb, float)) ** 2).sum(1)
    for k in avoid:
        d[k] = 1e18
    return int(d.argmin())


def logos(png, en):
    cpal = Image.open(os.path.join(png, 'System/title/config.Img.png')).getpalette()
    for name, text, x0, x1 in LOGOS:
        centre = ((x0 + x1 - 3) // 2, LOGO_Y)
        im = Image.open(os.path.join(png, f'System/select/{name}.Img.png'))
        a = np.array(im); pal = im.getpalette()
        bg = a[0, 0]
        a[:LOGO_ROWS] = np.where(a[:LOGO_ROWS] != bg, bg, a[:LOGO_ROWS])
        lay = bc.logo_layers(text, LOGO_SIZE, x1 - x0 + 1 - 2 * EDGE)
        remap = {k: nearest(pal, cpal[k * 3:k * 3 + 3], (bg,)) for k in set(lay[lay >= 0].tolist())}
        bc.paste_logo(a, lay, centre, remap)
        out = Image.fromarray(a, 'P'); out.putpalette(pal)
        out.save(os.path.join(en, f'System/select/{name}.Img.png'))
        print(name, text)


def stages(png, en):
    im = Image.open(os.path.join(png, 'System/select/st_name.Img.png'))
    a = np.array(im); pal = im.getpalette()
    lo = np.array(pal[ST_OUTLINE * 3:ST_OUTLINE * 3 + 3], float); hi = np.array([248, 248, 248], float)
    used = sorted(set(a.flatten().tolist()) - {0, ST_OUTLINE})
    cols = np.array([pal[k * 3:k * 3 + 3] for k in used], float)
    for k, text in enumerate(STAGES):
        y0 = (k + 1) * 16
        a[y0:y0 + 16] = 0
        c = np.pad(bn.fit(text, ST_H, ST_W - 2 * bn.R - 2), bn.R)
        ink = c >= .12
        want = lo[None] + (hi - lo)[None] * np.clip(c[ink] * 1.15, 0, 1)[:, None]
        img = np.where(bn.disc(ink, bn.R), ST_OUTLINE, 0).astype(np.uint8)
        img[ink] = np.array(used)[((want[:, None] - cols[None]) ** 2).sum(2).argmin(1)]
        h, w = img.shape
        x = (ST_W - w) // 2
        y = y0 + ST_TOP - bn.R
        a[y:y + h, x:x + w] = np.where(img > 0, img, a[y:y + h, x:x + w])
    out = Image.fromarray(a, 'P'); out.putpalette(pal)
    out.save(os.path.join(en, 'System/select/st_name.Img.png'))
    out.convert('RGB').resize((256, 1024), Image.NEAREST).save(common.preview('st_name.png'))


def build(png, en):
    os.makedirs(os.path.join(en, 'System/select'), exist_ok=True)
    logos(png, en)
    stages(png, en)
    s = Image.new('RGB', (660, 250), (40, 40, 40))
    for i, n in enumerate(['mode_Sel0', 'sel_bg03']):
        s.paste(Image.open(os.path.join(en, f'System/select/{n}.Img.png')).convert('RGB'), (i * 330, 0))
    s.save(common.preview('select_logos.png'))


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
