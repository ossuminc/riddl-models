#!/usr/bin/env python3
"""Usage: python3 -P f42-sheet.py <findings.jsonl> <model> <Entity>...

BACKLOG #42 worksheet: what is left in an entity after f42-mech.sh and
f42-folds.py, compactly, so a decision row can be written for each:
  states (x = closed, p = paused) with their records' fields
  every prose fold: where it is, the event's fields, the yielding command's
  every other finding in the model, one line each
"""
import json, re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
W, M, ENTS = sys.argv[1], sys.argv[2], sys.argv[3:]
d = ROOT / M
PAUSED = re.compile(r"Suspend|Hold|Pause|Inactive|Lapse|Frozen|Freeze|Block|Dormant|Halt", re.I)


def blk(t, i):
    i = t.index("{", i)
    dep, q = 0, False
    for j in range(i, len(t)):
        c = t[j]
        if c == '"' and t[j - 1] != "\\":
            q = not q
        elif not q:
            dep += (c == "{") - (c == "}")
            if dep == 0:
                return j + 1


def flds(t, kind, name):
    m = re.search(r"^  " + kind + r" " + name + r" (?:yields event \w+ )?is \{", t, re.M)
    if not m:
        return "?"
    body = t[m.start():blk(t, m.start())]
    return " ".join(f"{a}:{b}" for a, b in re.findall(r"^    (\w+): ([^\s]+)", body, re.M))


for E in ENTS:
    f = next(p for p in d.rglob("*.riddl") if re.search(r"^[a-z -]*entity " + E + r"\b", p.read_text(), re.M))
    t = f.read_text()
    print(f"### {M} {E} ({f.name})")
    for m in re.finditer(r"^  state (\w+) of record (?:\w+\.)*(\w+)( is \{| with \{)", t, re.M):
        body = t[m.start():blk(t, m.start())]
        fl = ("x" if m.group(3).strip().startswith("with") or re.search(r"on other is \{\s*error ", body) else "") + \
             ("p" if PAUSED.search(m.group(1)) else "")
        print(f"  S {m.group(1)}{'['+fl+']' if fl else ''} {m.group(2)}: {flds(t, 'record', m.group(2))}")
    for m in re.finditer(r"^( *)on (\w+): event ([\w.]+) is \{\n((?:\1  (?:do|send|log) [^\n]*\n)+)\1\}\n", t, re.M):
        ev = m.group(3).split(".")[-1]
        sts = [x.group(1) for x in re.finditer(r"^  state (\w+) ", t[:m.start()], re.M)]
        where = sts[-1] if len(m.group(1)) == 6 and sts else "entity"
        cm = re.search(r"on (\w+): command ([\w.]+) is \{\n\s*yield event " + ev + r"\(", t)
        cmd = cm.group(2).split(".")[-1] if cm else "-"
        print(f"  F {ev} @{where} | ev: {flds(t, 'event', ev)} | cmd {cmd}: {flds(t, 'command', cmd) if cm else ''}")
for l in open(W):
    r = json.loads(l)
    if r["model"] == M and r["rule"] != "entity-event-sourced-prose-folds":
        print(f"  W {r['rule']} {r['file']}:{r['line']} {r['message'][:150]}")
