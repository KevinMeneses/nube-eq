#!/bin/zsh
# Renderiza los casos en una instancia PROPIA de REAPER (-newinst: no toca el REAPER del usuario aunque esté abierto),
# calcula la fase con el código del plugin (ReaScript EEL) y verifica todo contra la teoría y lo medido.
# NUBE_FX=carpeta en Effects (por defecto "Nube EQ"). Para probar una rama: enlazar su nube_eq.jsfx en
# "Effects/Nube EQ Dev/" y correr con NUBE_FX="Nube EQ Dev".
cd "$(dirname "$0")/.."
python3 tools/build.py >/dev/null || exit 1
PY=${NUBE_PY:-python3}   # necesita numpy, scipy y soundfile
[ -f tests/signals/impulse.wav ] || $PY tests/make_signals.py
export NUBE_FX=${NUBE_FX:-Nube EQ}
mkdir -p tests/out
tests/reaper_propio.sh "$PWD/tests/render_cases.lua" "$PWD/tests/out/log.txt" >/dev/null || { echo "REAPER no terminó los renders"; exit 1; }
grep -q done tests/out/log.txt || { echo "REAPER no terminó (¿diálogo abierto?)"; exit 1; }
grep -i error tests/out/log.txt
python3 tests/make_phase_eval.py >/dev/null || exit 1
tests/reaper_propio.sh "$PWD/tests/out/phase_eval.eel" "$PWD/tests/out/phase.txt" >/dev/null || { echo "REAPER no corrió phase_eval.eel"; exit 1; }
$PY tests/check.py
