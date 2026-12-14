#!/bin/sh
# Usage: scripts/folds/f3-dump.sh <riddlc> <outdir>
# riddlc dump --json for every model entry point (patterns/ excluded), one
# file per model named a__b__model.json, with the diagnostics beside it in
# a__b__model.err. Run from the repository root.
RC=$1; OUT=$2
mkdir -p "$OUT"
find . -name '*.conf' -not -path './patterns/*' -not -path './project/*' \
    -not -path './target/*' | while read -r c; do
  d=$(dirname "$c")
  e=$(sed -n 's/.*input-file *= *"\(.*\)".*/\1/p' "$c")
  [ -n "$e" ] && echo "$d|$e|$(echo "${d#./}" | sed 's#/#__#g')"
done | xargs -P 8 -L 1 sh -c 'IFS="|"; set -- $0; cd "$1" && "'"$RC"'" dump "$2" --json > "'"$OUT"'/$3.json" 2> "'"$OUT"'/$3.err"'
