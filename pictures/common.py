"""Shared by the picture builders: where fonts are found and where previews go."""
import glob, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIRS = [os.path.join(ROOT, 'fonts'), os.path.expanduser('~/.local/share/fonts'), os.path.expanduser('~/.fonts'),
             '/usr/share/fonts', '/usr/local/share/fonts', os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts'),
             os.path.expandvars(r'%LOCALAPPDATA%\Microsoft\Windows\Fonts')]


def font(*names):
    """the first file with one of these names (any case) in fonts/ or the system's font folders"""
    want = [n.lower() for n in names]
    for d in FONT_DIRS:
        if os.path.isdir(d):
            for p in glob.glob(os.path.join(d, '**', '*'), recursive=True):
                if os.path.basename(p).lower() in want:
                    return p
    sys.exit(f'font {names[0]} not found: put it in {os.path.join(ROOT, "fonts")} (see fonts/README.md)')


def preview(name):
    """path for a preview picture: $QOH_PREVIEW, or work/preview in the repository"""
    d = os.environ.get('QOH_PREVIEW') or os.path.join(ROOT, 'work', 'preview')
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, name)
