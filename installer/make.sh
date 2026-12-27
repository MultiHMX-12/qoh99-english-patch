#!/bin/bash
# The installer: OUT_DIR/QOH99SE_English_Patch.exe, from build.py's output.
#   installer/make.sh GAME_DIR BUILD_DIR OUT_DIR
# Needs makensis (with VPatch and GenPat, both part of NSIS).
set -euo pipefail
K="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(dirname "$K")"
P="$ROOT/work/installer"
python3 "$K/payload.py" "$1" "$2" "$P"
mkdir -p "$3"
makensis -V2 -DOUT="$P" -DOUTFILE="$(realpath "$3")/QOH99SE_English_Patch.exe" "$K/qoh99.nsi"
ls -l "$3/QOH99SE_English_Patch.exe"
