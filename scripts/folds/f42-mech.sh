#!/bin/sh
# BACKLOG #42, the mechanical half of converting one lifecycle entity:
#   f42-mech.sh <model-dir> <Entity>
# event-source.py (kept even on regression), the answer wiring of the
# 2026-11-21 ruling, then colocate-folds.py. What is left is judgement.
set -e
M=$1; E=$2
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
cd "$ROOT"
T=${TMPDIR:-/tmp}/f42-$$
mkdir -p "$T"
python3 -P scripts/folds/event-source.py "$M" "$E" --keep | tail -1
python3 -P "$ROOT/scripts/folds/model-warnings.py" "$M" > "$T/w.jsonl"
python3 -P scripts/answers/facts.py "$T/w.jsonl" > "$T/f.jsonl"
python3 -P scripts/answers/wire-answers.py "$T/f.jsonl" --apply | tail -1
F=$(grep -l "^[a-z -]*entity $E\b" "$M"/*.riddl "$M"/*/*.riddl 2>/dev/null | head -1)
python3 -P scripts/folds/colocate-folds.py "$F" "$E" | sed 's/^/  /'
rm -rf "$T"
