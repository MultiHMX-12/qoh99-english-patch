#!/usr/bin/env python3
"""Builds the English patch from an original copy of Queen of Heart '99 SE.

  build.py GAME_DIR OUT_DIR

GAME_DIR is the game's folder (qoh99.exe, Config.exe, System/), left untouched. OUT_DIR gets the
files to copy over it:

  qoh99_en.exe             the English game, runs on its own (always in a window)
  dsound.dll               the layout fixes for the original qoh99.exe, as QOH99 Caster launches it
  Config.exe               the settings program in English
  System/...               the English pictures
  English/                 the two win quotes QOH99 Caster checks: qoh99_en.exe reads these,
                           the caster keeps the Japanese ones in System/WinMes

Work files go to work/ in this folder: work/png (the game's pictures as PNG), work/en (the
English ones) and work/preview.
"""
import hashlib, os, shutil, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'pictures')]

ORIGINAL = {'qoh99.exe': 'a79002592953e8d9ace3e363b3115ce4452c1a0789eb5b17c9bcb032af27f1f6',
            'Config.exe': '2916ec0142ccb14e8f2f0ba0d2ef1c9a87b3990bb388f9bf411e3b9a82572e00'}
CASTER_CHECKED = ['System/WinMes/tir_MES1.Img', 'System/WinMes/Mik_Mes7.Img']
PICTURES = ['build_sysname', 'build_names', 'build_album', 'build_conf', 'build_select', 'build_misc',
            'build_winmes', 'build_staff']


def find(game, rel):
    """rel in game, whatever the case of its letters (the game's own names are mixed)"""
    p = game
    for part in rel.split('/'):
        names = {n.lower(): n for n in os.listdir(p)}
        if part.lower() not in names:
            sys.exit(f'{rel} not found in {game}')
        p = os.path.join(p, names[part.lower()])
    return p


def main(game, out):
    import importlib, qohimg, qohexe, runtime, cfgexe
    for name, sha in ORIGINAL.items():
        if hashlib.sha256(open(find(game, name), 'rb').read()).hexdigest() != sha:
            sys.exit(f'{name} is not the original Queen of Heart \'99 SE one')
    work = os.path.join(ROOT, 'work')
    png, en = os.path.join(work, 'png'), os.path.join(work, 'en')
    if not os.path.isdir(png):
        qohimg.unpack(game, png)
    shutil.rmtree(en, ignore_errors=True)
    os.makedirs(en)
    for m in PICTURES:
        print('==', m)
        importlib.import_module(m).build(png, en)
    os.makedirs(out, exist_ok=True)
    print('== pictures')
    qohimg.pack(en, game, out)
    for rel in CASTER_CHECKED:
        src = os.path.join(out, rel)
        dst = os.path.join(out, 'English', os.path.basename(rel))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        os.replace(src, dst)
    print('== qoh99_en.exe')
    qohexe.build(find(game, 'qoh99.exe'), os.path.join(out, 'qoh99_en.exe'), en)
    print('== dsound.dll')
    runtime.main(find(game, 'qoh99.exe'), os.path.join(out, 'qoh99_en.exe'), os.path.join(out, 'dsound.dll'))
    print('== Config.exe')
    sys.argv = ['cfgexe.py', 'build', find(game, 'Config.exe'), os.path.join(out, 'Config.exe')]
    cfgexe.main()


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
