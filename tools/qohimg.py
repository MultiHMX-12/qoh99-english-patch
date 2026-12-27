#!/usr/bin/env python3
"""qohimg.py - The Queen of Heart '99 (SE) .Img pictures <-> PNG.

.Img: u32 0, u32 colour count, u32 bits per pixel (4 / 8 / 24), u32 width, u32 height;
the palette (count x B, G, R, 0); then the pixels, bottom row first. 4 bpp: high nibble =
left pixel. Rows are packed, except when a row's byte length is not a multiple of 4 and the
file is that much bigger: then each row is padded to 4 bytes (one file; its padding holds junk,
which pack copies from the original).

PNG: 4/8 bpp -> palette PNG with the file's own palette (indices kept), 24 bpp -> RGB PNG.
The PNG's "qohimg" text chunk keeps what the .Img needs back (bpp, padding).

  qohimg.py unpack GAME_DIR OUT_DIR            every .Img -> OUT_DIR/<same path>.png
  qohimg.py pack PNG_DIR GAME_DIR OUT_DIR      every PNG -> OUT_DIR/<same path> (.Img), on the
                                               original's palette, size and depth
  qohimg.py roundtrip GAME_DIR                 decode + encode every .Img, compare bytes

An edited PNG may be RGB(A): each pixel takes the nearest colour of the original's palette
(exact colours stay exact). Its size must be the original's.
"""
import glob, io, os, struct, sys
from PIL import Image, PngImagePlugin

HEAD = struct.Struct('<5I')


def parse(d):
    z, n, bpp, w, h = HEAD.unpack_from(d)
    pal = [tuple(d[20 + i * 4:23 + i * 4][::-1]) for i in range(n)]      # (R, G, B)
    body = d[20 + n * 4:]
    stride = {4: (w + 1) // 2, 8: w, 24: w * 3}[bpp]
    pad = (stride + 3) & ~3 if len(body) != stride * h else stride
    assert len(body) == pad * h, ('size', len(body), stride, h)
    return dict(z=z, bpp=bpp, w=w, h=h, pal=pal, stride=stride, pad=pad, body=body)


def decode(d):
    """.Img bytes -> PIL image (top row first)"""
    f = parse(d); w, h, bpp = f['w'], f['h'], f['bpp']
    rows = [f['body'][y * f['pad']:y * f['pad'] + f['stride']] for y in range(h)][::-1]
    if bpp == 24:
        im = Image.frombytes('RGB', (w, h), b''.join(rows), 'raw', 'BGR')
    else:
        if bpp == 4:
            rows = [bytes(v for b in r for v in (b >> 4, b & 15))[:w] for r in rows]
        im = Image.frombytes('P', (w, h), b''.join(rows))
        im.putpalette([c for rgb in f['pal'] for c in rgb] + [0] * (768 - 3 * len(f['pal'])))
    im.info['qohimg'] = '%d %d %d' % (bpp, f['pad'], len(f['pal']))
    return im


def nearest(pal):
    cache = {}
    def idx(rgb):
        if rgb not in cache:
            cache[rgb] = min(range(len(pal)), key=lambda i: sum((a - b) ** 2 for a, b in zip(pal[i], rgb)))
        return cache[rgb]
    return idx


def encode(im, orig):
    """PIL image -> .Img bytes, on the original .Img's header, palette and depth"""
    f = parse(orig); w, h, bpp = f['w'], f['h'], f['bpp']
    resized = im.size != (w, h)
    if resized:                    # a new size (the game sizes some pictures by their header)
        if bpp != 8:
            raise SystemExit('size %s, the original is %dx%d' % (im.size, w, h))
        w, h = im.size
    if bpp == 24:
        data = im.convert('RGB').tobytes('raw', 'BGR')
        rows = [data[y * w * 3:(y + 1) * w * 3] for y in range(h)]
    else:
        n = len(f['pal'])
        if im.mode == 'P' and im.getpalette()[:3 * n] == [c for rgb in f['pal'] for c in rgb] \
                and max(im.get_flattened_data()) < n:
            px = im.tobytes()
        else:
            idx = nearest(f['pal'])
            px = bytes(idx(p[:3]) for p in im.convert("RGB").get_flattened_data())
        rows = [px[y * w:(y + 1) * w] for y in range(h)]
        if bpp == 4:
            rows = [bytes((r[x] << 4) | (r[x + 1] if x + 1 < w else 0) for x in range(0, w, 2)) for r in rows]
    if resized:                    # rows padded to 4 bytes with zeros, as most pictures are
        pd = (w + 3) & ~3
        body = b''.join(r + bytes(pd - w) for r in rows[::-1])
        return HEAD.pack(f['z'], len(f['pal']), bpp, w, h) + orig[20:20 + len(f['pal']) * 4] + body
    st, pd, ob = f['stride'], f['pad'], f['body']          # padding bytes: the original's (not zero)
    body = b''.join(r + ob[y * pd + st:(y + 1) * pd] for y, r in enumerate(rows[::-1]))
    return orig[:20 + len(f['pal']) * 4] + body


def save_png(im, path):
    meta = PngImagePlugin.PngInfo(); meta.add_text('qohimg', im.info['qohimg'])
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    im.save(path, pnginfo=meta)


def imgs(game):
    return sorted(p for p in glob.glob('**/*', root_dir=game, recursive=True) if p.lower().endswith('.img'))


def unpack(game, out):
    for p in imgs(game):
        save_png(decode(open(os.path.join(game, p), 'rb').read()), os.path.join(out, p + '.png'))
    print(len(imgs(game)), 'pictures ->', out)


def pack(pngs, game, out):
    n = 0
    for p in sorted(glob.glob('**/*.png', root_dir=pngs, recursive=True)):
        rel = p[:-4]
        orig = open(os.path.join(game, rel), 'rb').read()
        new = encode(Image.open(os.path.join(pngs, p)), orig)
        if new != orig:
            dst = os.path.join(out, rel); os.makedirs(os.path.dirname(dst) or '.', exist_ok=True)
            open(dst, 'wb').write(new); n += 1
    print(n, 'changed pictures ->', out)


def roundtrip(game):
    """through a PNG file as unpack writes it, and through RGB as an editor may save it"""
    bad = []; rgb = []
    for p in imgs(game):
        d = open(os.path.join(game, p), 'rb').read()
        buf = io.BytesIO(); decode(d).save(buf, 'PNG')
        im = Image.open(io.BytesIO(buf.getvalue()))
        if encode(im, d) != d:
            bad.append(p)
        elif im.mode == 'P' and encode(im.convert('RGB'), d) != d:
            rgb.append(p)                   # same colour twice in the palette: RGB can't tell
    print(len(imgs(game)), 'pictures,', len(bad), 'differ', bad[:10])
    print(len(rgb), 'differ when saved as RGB (duplicate palette colours):', rgb[:10])
    return not bad


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd = {'unpack': unpack, 'pack': pack, 'roundtrip': roundtrip}[a[0]]
    r = cmd(*a[1:])
    sys.exit(0 if r is not False else 1)
