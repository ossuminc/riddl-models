#!/usr/bin/env python3
"""Usage: f3-fill.py <dumps dir> <fills.tsv>

Replaces a prompted constructor argument of a morph with a value. Each row of
fills.tsv (tab-separated, with a header) names model, file, line (the morph's
first line, as f3-census.py reports it), field, and value. Within that
morph's span, `field = prompt("...")` becomes `field = value`; a row whose
argument is not found is reported and left alone.

A model that does not validate at zero afterwards is restored and reported
(RIDDLC, default the 2.9.0 cache binary).
"""
import json, pathlib, re, sys, csv, collections, subprocess, os

DUMPS, FILLS = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
ROOT = pathlib.Path(".")
RIDDLC = os.environ.get("RIDDLC", str(pathlib.Path.home() / ".cache/riddlc/2.9.0/bin/riddlc"))

by_model = collections.defaultdict(list)
for r in csv.DictReader(open(FILLS), delimiter="\t"):
    by_model[r["model"]].append(r)


def entry_of(model):
    for c in (ROOT / model).glob("*.conf"):
        m = re.search(r'input-file\s*=\s*"([^"]+)"', c.read_text())
        if m:
            return m.group(1)


totals = collections.Counter()
for model, rows in sorted(by_model.items()):
    d = json.loads((DUMPS / (model.replace("/", "__") + ".json")).read_text())
    morphs = [x for x in d if x.get("kind") == "morph-statement"]
    edits = collections.defaultdict(list)
    for r in rows:
        m = next((x for x in morphs if x["file"] == r["file"]
                  and str(x["span"]["start"]["line"]) == r["line"]), None)
        if m is None:
            print(f"NO MORPH {model} {r['file']}:{r['line']}")
            totals["missing"] += 1
            continue
        edits[r["file"]].append((m["span"]["start"]["offset"], m["span"]["end"]["offset"],
                                 r["field"], r["value"]))
    backup = {}
    for f, es in edits.items():
        p = ROOT / model / f
        s = backup.setdefault(f, p.read_text())
        spans = collections.defaultdict(list)
        for a, b, field, value in es:
            spans[(a, b)].append((field, value))
        for (a, b) in sorted(spans, reverse=True):
            text = s[a:b]
            for field, value in spans[(a, b)]:
                text, n = re.subn(r'(\b' + re.escape(field) + r'\s*=\s*)prompt\("[^"]*"\)',
                                  lambda mm: mm.group(1) + value, text, count=1)
                if n != 1:
                    print(f"NOT FOUND {model} {f}:{field}")
                    totals["not-found"] += 1
                else:
                    totals["filled"] += 1
            s = s[:a] + text + s[b:]
        p.write_text(s)
    p = subprocess.run([RIDDLC, "--provide-tips", "validate", entry_of(model)],
                       cwd=ROOT / model, capture_output=True, text=True)
    msgs = [l for l in re.sub(r"\x1b\[[0-9;]*m", "", p.stdout + p.stderr).splitlines()
            if l.startswith("[")]
    if msgs:
        for f, s in backup.items():
            (ROOT / model / f).write_text(s)
        print(f"RESTORED {model}:", *msgs[:6], sep="\n  ")
        totals["models-restored"] += 1
    else:
        totals["models-changed"] += 1
print(dict(totals))
