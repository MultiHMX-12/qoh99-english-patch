# Queen of Heart '99 SE: English patch

An English translation of *Queen of Heart '99 SE* (Watanabe Seisakusho, 1999). Almost all of the
game's text is drawn into its pictures. The tools here redraw those pictures in English, patch
the two programs, and build the files that go into the game's folder.

| | |
|---|---|
| ![Config screen](screenshots/config.png) | ![Character and stage select](screenshots/stage_select.png) |
| ![Fight](screenshots/fight.png) | ![Win quote](screenshots/win_quote.png) |

## What is translated

- Character names in battle and in the memory album, plus the stage list
- The 168 win quotes (`text/winmes.tsv`)
- The config screen and Config.exe (dialogs, keyboard key config fixed)
- Versus mode and character select logos
- The memory album and MAX HIT list
- The continue prompt, the copyright line and the ending credits

The opening movie's studio logo is left as it is.

## Installing

Run `QOH99SE_English_Patch.exe` (from the releases) and pick the game's folder. It works on a plain
copy and on one set up for QOH99 Caster. It holds no game data: every English file is made from
your own copy (VPatch patches), and the files it replaces are kept in `_original`. The uninstaller
puts them back.

- **Standalone:** start `qoh99_en.exe`. On Windows 10/11 it needs the same compatibility fix as
  the original, made for `qoh99_en.exe`.
- **QOH99 Caster:** start the caster as usual. The caster keeps two win quotes in Japanese,
  because it checks those files.

## Building

You need:
- Python 3 with Pillow, NumPy, SciPy and pefile
- GCC (32-bit x86, `-m32`) and binutils
- MinGW-w64 (`i686-w64-mingw32-gcc`)
- the fonts listed in [fonts/README.md](fonts/README.md)

Build from an unmodified copy of the game:

```
python3 build.py "path/to/Queen of Heart '99 SE" out
```

`out/` holds the files to copy over the game's folder. The game's own files are only read.
To build the installer from that output (needs makensis, which includes VPatch and GenPat):

```
installer/make.sh "path/to/Queen of Heart '99 SE" out release
```


| File | What it is |
|---|---|
| `qoh99_en.exe` | the English game. It runs on its own, always in a window. On Windows 10/11 it needs the same compatibility fix as the original (an entry for `qoh99_en.exe`). |
| `dsound.dll` | the screen layout changes for the original `qoh99.exe`, applied in memory, for QOH99 Caster (which only starts the unmodified exe) |
| `Config.exe` | the settings program in English |
| `System/` | the English pictures |
| `English/` | two win quotes that QOH99 Caster checks. `qoh99_en.exe` reads them from here, so the caster keeps seeing the Japanese ones in `System/WinMes`. |

## Layout

- `build.py`: the whole build
- `text/winmes.tsv`: the win quotes, Japanese and English
- `pictures/`: one builder per group of pictures. The English text of each group is in its builder.
  - `build_sysname.py`, `build_names.py`: character names
  - `build_conf.py`: config screen
  - `build_select.py`: versus logos, stage list
  - `build_album.py`: memory album
  - `build_misc.py`: continue prompt, copyright
  - `build_winmes.py`: win quotes
  - `build_staff.py`: credits
- `tools/qohimg.py`: `.Img` ⇄ PNG (`unpack`, `pack`, `roundtrip`: byte-exact)
- `tools/qohexe.py`, `tools/cfgexe.py`: the qoh99.exe and Config.exe patches. These are C and assembly in `tools/patches/`, built by `tools/cpatch.py`.
- `tools/runtime.py`: builds `dsound.dll` from `tools/patches/runtime/`
- `installer/`: the NSIS installer (`qoh99.nsi`) and its patches (`payload.py`)

## Credits

Translation and tools: MultiHMX-12, with Claude (Anthropic).
