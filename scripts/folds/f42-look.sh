#!/bin/zsh
# f42-look.sh <jsonl> <model> <Entity>: sheet, automatic statements, entity-level yields
cd /Users/reid/Code/ossuminc/riddl-models
python3 -P scripts/folds/f42-sheet.py $1 $2 $3 | cut -c1-330
f=$(grep -l "entity $3 " $2/*.riddl | head -1)
n=$(grep -n '^  state ' $f | head -1 | cut -d: -f1)
h=$(grep -n '^  handler ' $f | head -1 | cut -d: -f1)
echo "  -- state statements"; sed -n "$n,${h}p" $f | grep -E '^\s+(set |append |remove |when |error )' | sed 's/^ */    /' | cut -c1-200
echo "  -- entity level"; sed -n "$h,\$p" $f | grep -E '^\s+(on init|yield |when |let |tell |morph )' | sed 's/^ */    /' | cut -c1-260
