#!/bin/zsh
# Pendientes de shelf contra la teoria analogica y contra la 1.3.0 (20 renders cortos, REAPER propio).
# Uso: tests/shelf.sh [commit de la 1.3.0]
cd "$(dirname "$0")/.."; PY=${NUBE_PY:-python3}; python3 tools/build.py >/dev/null || exit 1
[ -f tests/signals/impulse.wav ] || $PY tests/make_signals.py
DEV="$HOME/Library/Application Support/REAPER/Effects/Nube EQ Dev"; mkdir -p tests/out/shelf "$DEV"; rm -f tests/out/shelf/*(.N)
git show "${1:-1e1b73d}:nube_eq.jsfx" > "$DEV/eq13.jsfx"; L=0; [ -e "$DEV/nube_eq.jsfx" ] || { ln -s "$PWD/nube_eq.jsfx" "$DEV/nube_eq.jsfx"; L=1; }
tests/reaper_propio.sh "$PWD/tests/shelf.lua" "$PWD/tests/out/shelf/log.txt" | grep -v caso
rm -f "$DEV/eq13.jsfx"; [ $L = 1 ] && rm -f "$DEV/nube_eq.jsfx"; rmdir "$DEV" 2>/dev/null
$PY tests/shelf.py
