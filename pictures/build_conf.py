#!/usr/bin/env python3
"""Config screen in English.

  build_conf.py PNG_DIR EN_DIR    -> EN_DIR/System/title/CONF_FON.Img.png, config.Img.png
                                     and EN_DIR/conf_rects.json (the exe's rect table, for runtime.py)

CONF_FON.Img holds every word of the config screen; qoh99.exe cuts them out with a table of 30
rects at 0x4a8788 ({dx, dy, sx, sy, w, h}: drawn with its centre at dx + w/2). English words are
composed from the sheet's own Latin letters (cores: white, shaded, no outline), plus a few drawn
here (C U K P Z), outlined in navy, packed into the free space, and the table rewritten (same
centres). config.Img: the コンフィグ logo is covered with the zigzag border (period 20 px).
"""
import json, os, sys
import numpy as np
from PIL import Image
import common

OUTLINE, BG = 11, 0
H = 16
TABLE = [  # dx, dy, sx, sy, w, h  (qoh99.exe 0x4a8788)
    (52, 44, 0, 0, 40, 16), (52, 64, 0, 16, 40, 16), (56, 84, 0, 32, 26, 16), (56, 104, 0, 48, 26, 16),
    (56, 124, 0, 64, 26, 16), (48, 144, 0, 80, 48, 16), (24, 164, 0, 128, 96, 16), (24, 184, 0, 144, 96, 16),
    (32, 204, 0, 160, 81, 16), (184, 44, 88, 0, 48, 16), (172, 44, 136, 0, 72, 16), (184, 44, 208, 0, 48, 16),
    (156, 44, 88, 16, 104, 16), (184, 44, 200, 16, 48, 16), (200, 64, 88, 32, 16, 16), (200, 64, 104, 32, 16, 16),
    (200, 64, 120, 32, 16, 16), (192, 84, 136, 32, 32, 16), (192, 84, 168, 32, 32, 16), (184, 104, 88, 48, 48, 16),
    (188, 104, 136, 48, 40, 16), (188, 104, 176, 48, 40, 16), (188, 124, 88, 64, 40, 16), (184, 124, 128, 64, 48, 16),
    (147, 124, 88, 80, 122, 16), (194, 124, 214, 80, 28, 16), (195, 144, 87, 96, 26, 16), (180, 144, 120, 96, 56, 16),
    (190, 164, 120, 112, 36, 16), (195, 164, 87, 112, 26, 16)]

# entry -> English (None: keep the game's)
WORDS = {0: 'DIFFICULTY', 1: 'ROUNDS', 3: 'FLOOR', 4: 'MUSIC', 5: 'FRAMES', 6: 'HIT FLASH',
         7: 'ALBUM', 8: 'TO TITLE',
         17: 'SINGLE', 18: 'DOUBLE', 19: 'STATIC', 20: 'SCROLL', 21: '+ZOOM',
         25: 'NONE', 26: 'NORMAL', 27: 'SKIP'}

# letters in the sheet: (row y, core x0, x1)
SRC = {'E': (0, 91, 99), 'A': (0, 101, 111), 'S': (0, 112, 121), 'Y': (0, 123, 133), 'N': (0, 139, 149),
       'O': (0, 150, 160), 'R': (0, 161, 171), 'M': (0, 172, 182), 'L': (0, 195, 203), 'H': (0, 211, 219),
       'D': (0, 244, 252), 'I': (16, 106, 109), 'G': (16, 114, 123), 'T': (16, 137, 145), 'B': (32, 3, 11),
       'W': (64, 91, 101), 'V': (64, 113, 123), 'F': (112, 135, 143), '1': (32, 93, 97), '2': (32, 107, 115),
       '3': (32, 124, 132)}

# drawn letters, same shading code as the sheet (1 white .. A dark, . none), rows 4..13 of a cell
DRAWN = {
    'C': ['...ECCE..', '.A311113A', '.51D..C1E', '915......', '817......', 'C18......',
          '81E......', 'A239...9A', '.E1244129', '..861259.'],
    'U': ['C1....C1', 'C1....C1', 'C1....C1', 'C1....C1', 'C1....C1', 'C1....C1',
          'C18..71C', 'A239.924', '.E124419', '..86125.'],
    'K': ['C1....71', 'C1...71C', 'C1..71C.', 'C1.71C..', 'C1171...', 'C1C31...',
          'C1.E31..', 'C1..E31.', 'C1...E31', 'C1....E3'],
    'P': ['.EC65CEA.', '.41111129', '.44...715', '.44...A26', '.33CC5218', '.1111118.',
          '.1C......', '.1C......', 'A1C......', '81C......'],
    'Z': ['A7CCCCC8', '8111111C', '.....71C', '....71C.', '...71C..', '..71C...',
          '.71C....', '71C.....', '5134444E', 'A6211137'],
    '+': ['........', '...C1...', '...C1...', '...C1...', 'C111111C', '...C1...',
          '...C1...', '...C1...', '........', '........'],
}
GAP, SPACE = 1, 5
LABEL_MAX = 96      # the selected label is drawn at 1.5x around its centre (x 72): wider ones leave the screen
PAD = 2             # free pixels kept around each word in the sheet


def cores(sheet):
    a = np.array(sheet)
    out = {}
    for ch, (y, x0, x1) in SRC.items():
        c = a[y:y + H, x0:x1].copy()
        c[(c == OUTLINE)] = BG
        out[ch] = c
    for ch, rows in DRAWN.items():
        c = np.zeros((H, max(map(len, rows))), np.uint8)
        for r, s in enumerate(rows):
            for x, v in enumerate(s):
                if v != '.':
                    c[r + 4, x] = int(v, 16)
        out[ch] = c
    return out


def outline(core, r=2):
    ink = core != BG
    h, w = ink.shape
    o = np.zeros_like(ink)
    ys, xs = np.nonzero(ink)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + r:
                y2, x2 = ys + dy, xs + dx
                k = (y2 >= 0) & (y2 < h) & (x2 >= 0) & (x2 < w)
                o[y2[k], x2[k]] = True
    out = np.where(o, OUTLINE, BG).astype(np.uint8)
    out[ink] = core[ink]
    return fill_holes(out)


def fill_holes(out):
    # holes the outside cannot reach (inside A, O, R...) are filled, so nothing shows through
    from scipy.ndimage import label
    lab, _ = label(out == BG)
    edge = set(lab[0]) | set(lab[-1]) | set(lab[:, 0]) | set(lab[:, -1])
    hole = (out == BG) & ~np.isin(lab, list(edge))
    out[hole] = OUTLINE
    return out


def word(text, cs):
    parts, x = [], 3
    for ch in text:
        if ch == ' ':
            x += SPACE
            continue
        parts.append((x, cs[ch]))
        x += cs[ch].shape[1] + GAP
    w = x - GAP + 3
    img = np.zeros((H, w), np.uint8)
    for x0, c in parts:
        m = c != BG
        img[:, x0:x0 + c.shape[1]][m] = c[m]
    return outline(img)


LOGO_FONT, LOGO_TEXT, LOGO_SIZE, LOGO_SHEAR = common.font('Happiness.OTF'), 'CONFIG', 42, .18
LOGO_CENTRE = (160, 21)
# config.Img palette: 3 white, then pinks inward from the red outline 9; 15 the dark drop shadow
LOGO_IN = [12, 10]           # inner rings, from the edge inward; the rest is white
LOGO_RED, LOGO_SHADOW, LOGO_WHITE, LOGO_DROP = 9, 15, 3, (3, 2)


def grow(m, r):
    from scipy.ndimage import binary_dilation
    return binary_dilation(m, iterations=r)


def shrink(m, r):
    from scipy.ndimage import binary_erosion
    return binary_erosion(m, iterations=r)


def logo(b):
    paste_logo(b, logo_layers(LOGO_TEXT, LOGO_SIZE), LOGO_CENTRE)


def logo_layers(text, size, max_w=None):
    """the pink logo lettering as config.Img palette indices (-1 = none), padded by P"""
    from PIL import ImageDraw, ImageFont
    S = 4
    f = ImageFont.truetype(LOGO_FONT, size * S)
    l, t, r, bt = f.getbbox(text)
    w, h = r - l, bt - t
    big = Image.new('L', (w + int(h * LOGO_SHEAR) + 8 * S, h + 8 * S), 0)
    ImageDraw.Draw(big).text((4 * S - l + int(h * LOGO_SHEAR), 4 * S - t), text, font=f, fill=255)
    big = big.transform(big.size, Image.AFFINE, (1, LOGO_SHEAR, 0, 0, 1, 0), Image.BICUBIC)
    w1 = big.width // S
    if max_w and w1 > max_w:                    # too wide: narrow it rather than shrink it
        w1 = max_w
    g = np.array(big.resize((w1, big.height // S), Image.BOX)) >= 120
    ys, xs = np.nonzero(g)
    g = g[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    P = LOGO_PAD
    g = np.pad(g, P)
    red = grow(g, 2)
    drop = np.zeros_like(red)
    dx, dy = LOGO_DROP
    drop[dy:, dx:] = red[:-dy, :-dx]
    lay = np.full(g.shape, -1, int)
    lay[drop] = LOGO_SHADOW
    lay[red] = LOGO_RED
    lay[g] = LOGO_WHITE
    m = g
    for c in LOGO_IN:
        inner = shrink(m, 1)
        lay[m & ~inner] = c
        m = inner
    lay[m] = LOGO_WHITE
    return lay


LOGO_PAD = 6


def paste_logo(b, lay, centre, remap=None):
    P = LOGO_PAD
    H, W = lay.shape
    x0, y0 = centre[0] - (W - 2 * P) // 2 - P, centre[1] - (H - 2 * P) // 2 - P
    print('logo', W - 2 * P, 'x', H - 2 * P, 'at', x0 + P, y0 + P)
    for y in range(H):
        for x in range(W):
            if lay[y, x] >= 0 and 0 <= y0 + y < b.shape[0] and 0 <= x0 + x < b.shape[1]:
                b[y0 + y, x0 + x] = remap[lay[y, x]] if remap else lay[y, x]


def build(png, en):
    sheet = Image.open(os.path.join(png, 'System/title/CONF_FON.Img.png'))
    a = np.array(sheet)
    cs = cores(sheet)
    used = np.zeros(a.shape, bool)
    new = np.zeros_like(a)
    table = [list(t) for t in TABLE]
    for i, (dx, dy, sx, sy, w, h) in enumerate(TABLE):        # keep the entries left as they are
        if i not in WORDS:
            new[sy:sy + h, sx:sx + w] = fill_holes(a[sy:sy + h, sx:sx + w].copy())
            used[sy:sy + h, sx:sx + w] = True
    for i, text in sorted(WORDS.items(), key=lambda kv: -len(kv[1])):
        img = word(text, cs)
        w = img.shape[1]
        spot = None
        for y in range(0, a.shape[0] - H + 1, H):             # first fit, 16-pixel rows
            for x in range(0, a.shape[1] - w + 1):
                if not used[y:y + H, max(0, x - PAD):x + w + PAD].any():
                    spot = (x, y)
                    break
            if spot:
                break
        if not spot:
            sys.exit(f'no room for {text}')
        x, y = spot
        new[y:y + H, x:x + w] = img
        used[y:y + H, x:x + w] = True
        if i <= 8 and w > LABEL_MAX:
            sys.exit(f'{text}: {w} px, labels must stay within {LABEL_MAX}')
        dx, dy, _, _, ow, oh = TABLE[i]
        centre = dx + ow // 2
        table[i] = [centre - w // 2, dy, x, y, w, H]
        print('%2d %-14s %3d px  at %3d,%3d  dx %d' % (i, text, w, x, y, table[i][0]))
    for i, t in enumerate(table):
        if not 0 <= t[0] and t[0] + t[4] <= 320:
            sys.exit(f'entry {i} off screen')
    out = Image.fromarray(new, 'P'); out.putpalette(sheet.getpalette())
    os.makedirs(os.path.join(en, 'System/title'), exist_ok=True)
    out.save(os.path.join(en, 'System/title/CONF_FON.Img.png'))
    json.dump(table, open(os.path.join(en, 'conf_rects.json'), 'w'))

    # config.Img: zigzag over the logo
    bgim = Image.open(os.path.join(png, 'System/title/config.Img.png'))
    b = np.array(bgim)
    for x in range(110, 220):
        src = x - 20 * ((x - 100) // 20 + 1)
        b[0:48, x] = b[0:48, src]
    logo(b)
    o = Image.fromarray(b, 'P'); o.putpalette(bgim.getpalette())
    o.save(os.path.join(en, 'System/title/config.Img.png'))

    # preview: the screen as the game lays it out
    prev = Image.fromarray(b, 'P'); prev.putpalette(bgim.getpalette()); prev = prev.convert('RGB')
    src = out.convert('RGB')
    shown = [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 15, 18, 21, 22, 26, 29]
    for i in shown:
        dx, dy, sx, sy, w, h = table[i]
        piece = src.crop((sx, sy, sx + w, sy + h))
        mask = Image.fromarray((new[sy:sy + h, sx:sx + w] != BG).astype(np.uint8) * 255)
        prev.paste(piece, (dx, dy), mask)
    prev.resize((640, 480), Image.NEAREST).save(common.preview('config.png'))
    out.convert('RGB').resize((512, 512), Image.NEAREST).save(common.preview('config_sheet.png'))


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
