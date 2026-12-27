#!/usr/bin/env python3
"""qoh99.exe patches (C in tools/patches, linked into the zero padding after .text's code).

  qohexe.py build QOH99.EXE OUT.EXE [EN_DIR]

  movie.c     the opening's picture fills its window (Wine left it at 320x240 in the corner)
  window16.c  window mode on a 24/32-bit desktop draws in 16 bits (it failed to load the title)
  standalone.c  runs without QOH99 Caster: always in a window, System32's ddraw.dll, the opening
              skipped when no Indeo 5 decoder, the two caster-checked quotes from English/
  + the rect tables EN_DIR/conf_rects.json and rect_tables.json (pictures/build_conf.py, build_album.py)
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pefile, cpatch

BASE = 0x400000
CAVE = 0x498880          # .text code ends at 0x498875; raw data runs to 0x499000
CAVE_END = 0x499000
EN_SECTION = 0x8a8000    # standalone.c: a section added after .rsrc (the cave is full)


CONF_TABLE = 0x4a8788    # config screen: 30 x {dx, dy, sx, sy, w, h} into CONF_FON.Img
EN_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'work', 'en')


def conf_table(data, en):
    """the rects pictures/build_conf.py wrote for its CONF_FON.Img"""
    import json, struct
    path = os.path.join(en, 'conf_rects.json')
    if not os.path.exists(path):
        return
    rects = json.load(open(path))
    assert len(rects) == 30
    o = CONF_TABLE - BASE                             # .data: file offset == RVA
    data[o:o + 30 * 24] = b''.join(struct.pack('<6i', *r) for r in rects)


MAXHIT_TITLE_W = 0x489ce7 + 7     # mov [..+0x18858], 0xa8: the MAX HIT title's width in omoide.Img


def rect_tables(data, en):
    """other {dx, dy, sx, sy, w, h} tables, keyed by address (pictures/build_album.py...)"""
    import json, struct
    path = os.path.join(en, 'rect_tables.json')
    if not os.path.exists(path):
        return
    for at, rects in json.load(open(path)).items():
        o = int(at, 16) - BASE
        data[o:o + 24 * len(rects)] = b''.join(struct.pack('<6i', *r) for r in rects)
    o = MAXHIT_TITLE_W - BASE
    assert data[o:o + 4] in (struct.pack('<i', 0xa8), struct.pack('<i', 200))
    data[o:o + 4] = struct.pack('<i', 200)


def drop_ddraw_import(data, start):
    """standalone.c: DDRAW.dll out of the import table (en_start loads System32's), en_start the
    entry point"""
    import struct
    pe = pefile.PE(data=bytes(data))
    d = pe.OPTIONAL_HEADER.DATA_DIRECTORY[1]
    o = pe.get_offset_from_rva(d.VirtualAddress)
    descs = [bytes(data[o + 20 * i:o + 20 * i + 20]) for i in range(d.Size // 20)]
    names = [pe.get_string_at_rva(struct.unpack_from('<I', x, 12)[0]) if any(x) else b'' for x in descs]
    if b'DDRAW.dll' in names:
        i = names.index(b'DDRAW.dll')
        descs = descs[:i] + descs[i + 1:] + [bytes(20)]
        data[o:o + 20 * len(descs)] = b''.join(descs)
    oh = pe.OPTIONAL_HEADER.get_file_offset()
    struct.pack_into('<I', data, oh + 16, start - BASE)              # AddressOfEntryPoint


def add_section(data, name, va, code):
    """a new executable section at va (the next free RVA) holding code, at the end of the file"""
    import struct
    pe = pefile.PE(data=bytes(data))
    oh, fa = pe.OPTIONAL_HEADER, pe.OPTIONAL_HEADER.FileAlignment
    if any(x.Name.rstrip(b'\0') == name for x in pe.sections):
        sys.exit(f'{name} already there')
    assert va - BASE == oh.SizeOfImage
    raw = -(-len(code) // fa) * fa
    at = pe.sections[-1].get_file_offset() + 40
    assert at + 40 <= oh.SizeOfHeaders and not any(data[at:at + 40])
    data[at:at + 40] = struct.pack('<8s6I2HI', name, len(code), va - BASE, raw, len(data), 0, 0, 0, 0, 0xe0000020)
    pe.FILE_HEADER.NumberOfSections += 1
    oh.SizeOfImage += -(-len(code) // oh.SectionAlignment) * oh.SectionAlignment
    for hdr in (pe.FILE_HEADER, oh):
        h = hdr.__pack__(); data[hdr.get_file_offset():hdr.get_file_offset() + len(h)] = h
    return data + code + bytes(raw - len(code))


def build(src, out, en=EN_DIR):
    data = bytearray(open(src, 'rb').read())
    conf_table(data, en)
    rect_tables(data, en)
    code, syms = cpatch.build(['movie.c', 'window16.S', 'window16.c'], CAVE)
    en, ensyms = cpatch.build(['standalone.S', 'standalone.c'], EN_SECTION)
    o = CAVE - BASE                                   # .text: file offset == RVA
    assert CAVE + len(code) <= CAVE_END, 'cave too small'
    assert not any(data[o:o + len(code)]) or data[o:o + len(code)] == code, 'cave not empty'
    data[o:o + len(code)] = code
    cpatch.apply_sites(data, 'movie_sites.S', {0x470246: bytes.fromhex('e8854a0000')}, lambda a: a - BASE,
                       'qoh99.exe', defines={'MOVIE_PUT': hex(syms['movie_put@16'] if 'movie_put@16' in syms else syms['movie_put'])})
    cpatch.apply_sites(data, 'window16_sites.S', {
        0x44f7f6: bytes.fromhex('a358ee6600'), 0x44f81e: bytes.fromhex('a358ee6600'),
        0x44fa72: bytes.fromhex('c744247440000000'), 0x44fe61: bytes.fromhex('c784248400000040080000'),
        0x44fd20: bytes.fromhex('e8cbe1ffff')}, lambda a: a - BASE, 'qoh99.exe',
        defines={k.upper(): hex(syms[k]) for k in ('bpp_glue', 'backbuf_glue', 'picture_glue', 'tables_glue')})
    syms.update(ensyms)
    call = bytes.fromhex('ff15ac904900')                   # call [OpenFile]
    cpatch.apply_sites(data, 'standalone_sites.S', {0x470fc8: bytes.fromhex('a1e03d6100'), 0x45c8c2: call,
        0x45cb34: call, 0x45f7f1: call, 0x45fcd4: call, 0x48545a: bytes.fromhex('e871b3fdff'),
        0x47018c: bytes.fromhex('e8ef490000')}, lambda a: a - BASE, 'qoh99.exe',
        defines={'FORCE_WINDOW': hex(syms['force_window']), 'EN_OPENFILE_PTR': hex(syms['en_openfile_ptr']), 'SAVE_GLUE': hex(syms['save_glue']),
                 'MOVIE_GLUE': hex(syms['movie_glue'])})
    drop_ddraw_import(data, syms['en_start'])
    pe = pefile.PE(data=bytes(data))
    t = pe.sections[0]
    assert t.Name.startswith(b'.text')
    t.Characteristics |= 0x80000000              # the patches keep their state in the cave: .text writable
    t.Misc_VirtualSize = max(t.Misc_VirtualSize, CAVE + len(code) - BASE - t.VirtualAddress)
    h = t.__pack__(); data[t.get_file_offset():t.get_file_offset() + len(h)] = h
    data = add_section(data, b'.en', EN_SECTION, en)
    open(out, 'wb').write(data)
    print('->', out, '(%d bytes of code at %#x)' % (len(code), CAVE))


if __name__ == '__main__':
    if len(sys.argv) not in (4, 5) or sys.argv[1] != 'build':
        sys.exit(__doc__)
    build(*sys.argv[2:])
