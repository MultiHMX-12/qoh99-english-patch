#!/usr/bin/env python3
"""Config.exe in English: the dialog resources and the two Japanese strings in .data.

  cfgexe.py dump CONFIG.EXE              dialogs and their texts
  cfgexe.py roundtrip CONFIG.EXE         parse + rebuild every dialog, byte-exact
  cfgexe.py build CONFIG.EXE OUT.EXE     English Config.exe, keyboard key config fixed, 16-bit greyed out in window mode

The new dialogs go at the end of .rsrc (the last section), which grows; the resource
directory is kept and its data entries point at the new copies.
"""
import struct, sys
import pefile

FONT = (8, 'MS Shell Dlg')     # ＭＳ ゴシック / ＭＳ Ｐゴシック are Japanese-only; dialog units follow the font

# dialog -> {'title': ..., control index: text}   (index = position in the dialog, as dump prints it)
TEXT = {
    'INITIALPAGE': {'title': 'Startup',
                    1: 'Start in window mode',
                    2: 'Start in 640x480',
                    3: 'Keep the screen at 320x240',
                    4: 'Start in 16-bit colour mode',
                    5: 'Up to 5 configurations can be saved'},
    101: {'title': 'Key Config',
          0: 'Controller 1 Config', 1: 'Controller 2 Config',
          2: 'Controller 3 Config', 3: 'Controller 4 Config',
          4: 'Test'},
    102: {'title': 'Button Setup',
          0: 'Cancel'},
    103: {'title': 'Controller Test',
          1: 'Press Esc to exit',
          2: 'Player 1', 3: 'Player 2', 4: 'Player 3', 5: 'Player 4'},
}
# controls taken out: dialog -> control indices (102's 設定する does the same as OK)
REMOVE = {102: [1]}
# cp932 strings in .data: (file offset, original, new); the new one must fit in the old's bytes
DATA = [(0xbf14, "Queen of Heart'99 コンフィグ", "Queen of Heart'99 Config"),   # property sheet caption
        (0xbfa4, 'フォルダの選択', 'Select folder'),                            # folder browser title
        (0xb818, '↑', 'Up'), (0xb83c, '↓', 'Down'),                            # key names
        (0xb860, '←', 'Left'), (0xb884, '→', 'Right')]
KEYNAME = 0x20      # key name fields are 32 bytes: the arrows may take longer names than the old ones


KEYS_AT = 0x40a180     # the patches: in the zero padding after .rdata (0x40a172..0x40b000), made executable


def patch_code(data):
    """keys.c (keyboard: key config, controller test, layout key names) + page.c (16-bit colour greyed out in window mode)"""
    import cpatch
    code, syms = cpatch.build(['keys.c', 'page.S', 'page.c'], KEYS_AT)
    o = KEYS_AT - 0x400000                      # .rdata: file offset == RVA
    assert len(code) <= 0xb000 - o, 'cave too small'
    assert not any(data[o:o + len(code)]) or data[o:o + len(code)] == code, 'cave not empty'
    data[o:o + len(code)] = code
    off = lambda a: a - 0x400000
    cpatch.apply_sites(data, 'keys_sites.S', {0x401d72: bytes.fromhex('e8f9f7ffff'),
                                              0x4015f5: bytes.fromhex('e806000000'),
                                              0x4029ad: bytes.fromhex('e8cee6ffff')}, off, 'Config.exe',
                       defines={'READ_KEYS': hex(syms['read_keys']), 'KEY_DOWN': hex(syms['key_down']),
                                'INPUT_INIT': hex(syms['input_init'])})
    cpatch.apply_sites(data, 'page_sites.S', {0x4025e5: bytes.fromhex('e866fdffff'),
                                              0x4026a2: bytes.fromhex('e8a9fcffff'),
                                              0x402616: bytes.fromhex('0f8740010000')}, off, 'Config.exe',
                       defines={'PAGE_INIT': hex(syms['page_init']), 'COMMAND_GLUE': hex(syms['command_glue'])})
    pe = pefile.PE(data=bytes(data))
    t = pe.sections[1]
    assert t.Name.startswith(b'.rdata') and t.VirtualAddress <= o < t.VirtualAddress + t.SizeOfRawData
    t.Misc_VirtualSize = max(t.Misc_VirtualSize, o + len(code) - t.VirtualAddress)
    t.Characteristics |= 0xe0000020              # code, executable, writable (keys.c keeps its state there)
    h = t.__pack__(); data[t.get_file_offset():t.get_file_offset() + len(h)] = h


def rd_sz(b, o):
    if struct.unpack_from('<H', b, o)[0] == 0xffff:
        return struct.unpack_from('<H', b, o + 2)[0], o + 4
    e = o
    while struct.unpack_from('<H', b, e)[0]:
        e += 2
    return b[o:e].decode('utf-16le'), e + 2


def wr_sz(v):
    return struct.pack('<HH', 0xffff, v) if isinstance(v, int) else v.encode('utf-16le') + b'\0\0'


def parse(b):
    """classic DLGTEMPLATE (all four are classic)"""
    st, exs, cnt, x, y, cx, cy = struct.unpack_from('<IIHhhhh', b, 0); p = 18
    menu, p = rd_sz(b, p); cls, p = rd_sz(b, p); title, p = rd_sz(b, p)
    font = None
    if st & 0x40:
        ps = struct.unpack_from('<H', b, p)[0]; name, p = rd_sz(b, p + 2); font = (ps, name)
    ctl = []
    for _ in range(cnt):
        pad = b[p:(p + 3) & ~3]; p = (p + 3) & ~3
        hdr = struct.unpack_from('<IIhhhhH', b, p); p += 18
        c, p = rd_sz(b, p); t, p = rd_sz(b, p)
        n = struct.unpack_from('<H', b, p)[0]; extra = b[p + 2:p + 2 + n]; p += 2 + n
        ctl.append(dict(pad=pad, hdr=list(hdr), cls=c, text=t, extra=extra))
    return dict(hdr=[st, exs, cnt, x, y, cx, cy], menu=menu, cls=cls, title=title, font=font,
                ctl=ctl, tail=b[p:])


def build(d):
    b = bytearray(struct.pack('<IIHhhhh', *d['hdr']))
    b += wr_sz(d['menu']) + wr_sz(d['cls']) + wr_sz(d['title'])
    if d['font']:
        b += struct.pack('<H', d['font'][0]) + wr_sz(d['font'][1])
    for c in d['ctl']:
        need = -len(b) % 4
        b += c['pad'] if len(c['pad']) == need else bytes(need)
        b += struct.pack('<IIhhhhH', *c['hdr']) + wr_sz(c['cls']) + wr_sz(c['text'])
        b += struct.pack('<H', len(c['extra'])) + c['extra']
    return bytes(b + d['tail'])


def dialogs(pe):
    for t in pe.DIRECTORY_ENTRY_RESOURCE.entries:
        if t.id == 5:
            for n in t.directory.entries:
                for l in n.directory.entries:
                    key = n.id if n.id is not None else str(n.name)
                    o = pe.get_offset_from_rva(l.data.struct.OffsetToData)
                    yield key, l.data.struct, pe.__data__[o:o + l.data.struct.Size]


def main():
    cmd, src = sys.argv[1], sys.argv[2]
    pe = pefile.PE(src)
    if cmd == 'dump':
        for key, _, b in dialogs(pe):
            d = parse(b)
            print('==', key, repr(d['title']), d['font'])
            for i, c in enumerate(d['ctl']):
                print('  %d  id %5d  %4d,%4d %3dx%3d  %r' % (i, c['hdr'][6], *c['hdr'][2:6], c['text']))
    elif cmd == 'roundtrip':
        bad = [key for key, _, b in dialogs(pe) if build(parse(b)) != b]
        print('dialogs differ:', bad or 'none')
        sys.exit(1 if bad else 0)
    elif cmd == 'build':
        rs = pe.sections[-1]
        assert rs.Name.startswith(b'.rsrc')
        data = bytearray(pe.__data__)
        end = rs.PointerToRawData + rs.Misc_VirtualSize
        new = bytearray(data[rs.PointerToRawData:end])
        ents = []
        for key, ent, b in list(dialogs(pe)):
            ents.append(ent)
            d = parse(b)
            tr = TEXT.get(key, {})
            if 'title' in tr:
                d['title'] = tr['title']
            for i, t in tr.items():
                if i != 'title':
                    d['ctl'][i]['text'] = t
            d['font'] = FONT
            for i in sorted(REMOVE.get(key, []), reverse=True):
                del d['ctl'][i]
            d['hdr'][2] = len(d['ctl'])
            nb = build(d)
            while len(new) % 4:
                new += b'\0'
            ent.OffsetToData = rs.VirtualAddress + len(new)
            ent.Size = len(nb)
            new += nb
        fa, sa = pe.OPTIONAL_HEADER.FileAlignment, pe.OPTIONAL_HEADER.SectionAlignment
        raw = (len(new) + fa - 1) // fa * fa
        rs.Misc_VirtualSize = len(new)
        rs.SizeOfRawData = raw
        pe.OPTIONAL_HEADER.SizeOfImage = (rs.VirtualAddress + len(new) + sa - 1) // sa * sa
        pe.OPTIONAL_HEADER.DATA_DIRECTORY[2].Size = len(new)
        # headers and the entries pefile holds; then the grown section
        for ent in ents:                     # the entries live inside .rsrc
            o = ent.get_file_offset() - rs.PointerToRawData
            new[o:o + 8] = struct.pack('<II', ent.OffsetToData, ent.Size)
        for s in (pe.OPTIONAL_HEADER, rs, pe.OPTIONAL_HEADER.DATA_DIRECTORY[2]):
            o = s.get_file_offset(); h = s.__pack__(); data[o:o + len(h)] = h
        data = data[:rs.PointerToRawData] + new + bytes(raw - len(new))
        for off, old, txt in DATA:
            ob, nb = old.encode('cp932'), txt.encode('cp932')
            room = KEYNAME - 1 if 0xb158 <= off < 0xbbc0 else len(ob)
            assert data[off:off + len(ob) + 1] == ob + b'\0' and len(nb) <= room, (hex(off), old)
            data[off:off + max(len(ob), len(nb))] = nb + bytes(max(0, len(ob) - len(nb)))
        patch_code(data)
        pe2 = pefile.PE(data=bytes(data))
        pe2.OPTIONAL_HEADER.CheckSum = 0
        open(sys.argv[3], 'wb').write(pe2.write())
        print('->', sys.argv[3], len(data), 'bytes')


if __name__ == '__main__':
    main()
