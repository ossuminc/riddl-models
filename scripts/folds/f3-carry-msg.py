#!/usr/bin/env python3
"""Usage: f3-carry-msg.py <dumps dir> <f3-remainder.tsv> [model ...]

Applies the F3 remainder rows with action "a": THE MESSAGE CARRIES IT. For a
morph whose target record requires field f that nothing supplies:

  1. the clause's message M gains f, its definition copied from the target
     record (skipped, and reported, if M already has an f of another type);
  2. the prompt becomes `<binding>.f`;
  3. every constructor of M in the model passes f:
       - from its own clause's message, when that has an f of the same type;
       - in a `yield`, the yielding command gains f too and passes it on
         (an event-sourced fold's event is built by its command);
       - otherwise `f = prompt(...)`, a prompt moved to the sender (counted,
         and printed).

Facts come from riddlc dump --json; a constructor's message is read from
the first token of its own span. Edits are point insertions plus the
prompt replacement, applied from the end of each file. A model that does
not validate at zero is restored and reported (RIDDLC, default 2.9.0).
"""
import json, pathlib, re, sys, csv, collections, subprocess, os

DUMPS, TSV = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
ONLY = set(sys.argv[3:])
ROOT = pathlib.Path(".")
RIDDLC = os.environ.get("RIDDLC", str(pathlib.Path.home() / ".cache/riddlc/2.9.0/bin/riddlc"))
CLAUSES = ("onmessageclause", "on-event", "on-other", "on-init")

rows = [r for r in csv.DictReader(open(TSV), delimiter="\t")
        if r["action"] == "a" and (not ONLY or r["model"] in ONLY)]
by_model = collections.defaultdict(list)
for r in rows:
    by_model[r["model"]].append(r)


def base(t):
    return re.sub(r"[?*+]$", "", t.strip()).replace("type ", "")


def close_paren(s, open_at):
    depth, q = 0, False
    for j in range(open_at, len(s)):
        ch = s[j]
        if q:
            if ch == '"':
                q = False
        elif ch == '"':
            q = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return j
    raise ValueError("unbalanced")


def entry_of(model):
    for c in (ROOT / model).glob("*.conf"):
        m = re.search(r'input-file\s*=\s*"([^"]+)"', c.read_text())
        if m:
            return m.group(1)


totals = collections.Counter()
for model, mrows in sorted(by_model.items()):
    d = json.loads((DUMPS / (model.replace("/", "__") + ".json")).read_text())
    by = {x["path"]: x for x in d if "path" in x}
    flds = collections.defaultdict(dict)
    for x in d:
        if x.get("kind") == "field":
            flds[x["parent"]][x["id"]] = x
    text = {}

    def src(f):
        if f not in text:
            text[f] = (ROOT / model / f).read_text()
        return text[f]

    def clause_of(node):
        return next((by[a] for a in reversed(node["ancestors"])
                     if by.get(a, {}).get("kind") in CLAUSES), None)

    ctors = []
    for x in d:
        if x.get("kind") != "constructor":
            continue
        s = src(x["file"])
        a = x["span"]["start"]["offset"]
        m = re.match(r"(?:(command|event|query|result|record)\s+)?([\w.]+)\s*\(", s[a:a + 300])
        if m:
            ctors.append((x, m.group(2).split(".")[-1], a + m.end() - 1))
    edits = collections.defaultdict(list)   # file -> [(start, end, text)]
    added = {}                               # (message path, field) -> True
    report = []

    def add_field(mpath, fname, fdef_node):
        """Insert field fname into message mpath; False if impossible."""
        if (mpath, fname) in added:
            return True
        have = flds.get(mpath, {})
        if fname in have:
            return base(have[fname]["type"]) == base(fdef_node["type"])
        if not have:
            return False
        last = max(have.values(), key=lambda f: f["span"]["end"]["offset"])
        s = src(last["file"])
        at = last["span"]["end"]["offset"]
        while s[at - 1] in " \n":
            at -= 1
        ftxt = src(fdef_node["file"])[fdef_node["span"]["start"]["offset"]:
                                      fdef_node["span"]["end"]["offset"]].rstrip()
        edits[last["file"]].append((at, at, "\n    " + ftxt))
        added[(mpath, fname)] = True
        totals["fields-added"] += 1
        return True

    def pass_to_ctors(mpath, fname, fdef_node, depth=0):
        mid = mpath.split(".")[-1]
        for x, name, open_at in ctors:
            if name != mid:
                continue
            s = src(x["file"])
            close = close_paren(s, open_at)
            inner = s[open_at + 1:close]
            if re.search(r"\b" + re.escape(fname) + r"\s*=", inner):
                continue
            cl = clause_of(x)
            val = None
            if cl and cl.get("binding") and cl.get("message"):
                cpath = cl["message"]["resolved"]
                h = flds.get(cpath, {}).get(fname)
                if h and base(h["type"]) == base(fdef_node["type"]):
                    val = f"{cl['binding']}.{fname}"
                elif depth == 0 and "yield" in s[max(0, x["span"]["start"]["offset"] - 20):
                                                  x["span"]["start"]["offset"]] \
                        and by.get(cpath, {}).get("kind") == "command":
                    if add_field(cpath, fname, fdef_node):
                        val = f"{cl['binding']}.{fname}"
                        pass_to_ctors(cpath, fname, fdef_node, depth + 1)
            if val is None:
                val = f'prompt("the {fname} for this {mid}")'
                totals["prompt-moved-to-sender"] += 1
                report.append(f"SENDER PROMPT {model} {x['file']}:{x['span']['start']['line']} "
                              f"{mid}.{fname}")
            sep = ", " if inner.strip() else ""
            edits[x["file"]].append((close, close, f"{sep}{fname} = {val}"))
            totals["ctor-args"] += 1

    for r in mrows:
        m = next((x for x in d if x.get("kind") == "morph-statement" and x["file"] == r["file"]
                  and str(x["span"]["start"]["line"]) == r["line"]), None)
        if m is None:   # lines moved since the TSV was written: find it by message and field
            frm, tgt = (t.strip() for t in r["transition"].split("->"))
            cands = [x for x in d if x.get("kind") == "morph-statement" and x["file"] == r["file"]
                     and x.get("state", {}).get("resolved", "").endswith("." + tgt)
                     and any(a.endswith("." + frm) and by.get(a, {}).get("kind") == "state"
                             for a in x["ancestors"])
                     and (clause_of(x) or {}).get("message", {}).get("resolved", "").endswith("." + r["message"])
                     and re.search(r"\b" + re.escape(r["field"]) + r'\s*=\s*prompt\(',
                                   src(x["file"])[x["span"]["start"]["offset"]:x["span"]["end"]["offset"]])]
            m = cands[0] if len(cands) == 1 else None
        if m is None:
            report.append(f"NO MORPH {model} {r['file']}:{r['line']}")
            totals["missing"] += 1
            continue
        cl = clause_of(m)
        mpath = cl["message"]["resolved"]
        fnode = flds[m["value"]["resolved"]][r["field"]]
        if not add_field(mpath, r["field"], fnode):
            report.append(f"SKIP {model} {mpath.split('.')[-1]}.{r['field']}: "
                          "message has it with another type, or has no fields")
            totals["skipped"] += 1
            continue
        pass_to_ctors(mpath, r["field"], fnode)
        s = src(m["file"])
        a, b = m["span"]["start"]["offset"], m["span"]["end"]["offset"]
        mm = re.search(r"\b" + re.escape(r["field"]) + r'\s*=\s*prompt\("[^"]*"\)', s[a:b])
        if not mm:
            report.append(f"NOT FOUND {model} {r['file']}:{r['line']} {r['field']}")
            totals["not-found"] += 1
            continue
        edits[m["file"]].append((a + mm.start(), a + mm.end(),
                                 f"{r['field']} = {cl['binding']}.{r['field']}"))
        totals["filled"] += 1

    backup = {}
    for f, es in edits.items():
        p = ROOT / model / f
        s = backup.setdefault(f, p.read_text())
        for st, en, new in sorted(set(es), key=lambda e: (e[0], e[1]), reverse=True):
            s = s[:st] + new + s[en:]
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
        print(*report, sep="\n") if report else None
print(dict(totals))
