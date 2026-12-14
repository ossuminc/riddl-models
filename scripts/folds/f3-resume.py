#!/usr/bin/env python3
"""Usage: f3-resume.py <dumps dir> <families.tsv> [model ...]

Applies Reid's 2026-12-14 ruling on F3's round trips: THE PAUSED STATE
CARRIES THE PAUSED DATA. For each R1-resume row (a morph from paused state S
back to T prompts for T's field f, which S's record does not hold):

  1. S's record gains f, its definition copied from T's record;
  2. every morph INTO S carries f: from T as `f = <TRec>.f`, from another
     state X whose record holds f (same type) as `f = <XRec>.f`, otherwise
     a prompt naming the gap (counted, and printed);
  3. the resume's prompt becomes `f = <SRec>.f`.

Facts (spans, records, fields, morph targets) come from riddlc dump --json.
Edits are spliced from the end of each file. A model that does not validate
at zero afterwards is restored and reported (RIDDLC, default the 2.9.0
cache binary).
"""
import json, pathlib, re, sys, csv, collections, subprocess, os

DUMPS, FAM = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
ONLY = set(sys.argv[3:])
ROOT = pathlib.Path(".")
RIDDLC = os.environ.get("RIDDLC", str(pathlib.Path.home() / ".cache/riddlc/2.9.0/bin/riddlc"))

rows = [r for r in csv.DictReader(open(FAM), delimiter="\t") if r["family"] == "R1-resume"
        and (not ONLY or r["model"] in ONLY)]
by_model = collections.defaultdict(list)
for r in rows:
    by_model[r["model"]].append(r)


def base(t):
    return re.sub(r"[?*+]$", "", t.strip()).replace("type ", "")


def ctor_close(text, start):
    """Index of the ')' closing the '(' at text[start]."""
    depth, q, j = 0, False, start
    while j < len(text):
        ch = text[j]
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
        j += 1
    raise ValueError("unbalanced constructor")


def validate(model, entry):
    p = subprocess.run([RIDDLC, "--provide-tips", "validate", entry], cwd=ROOT / model,
                       capture_output=True, text=True)
    msgs = [l for l in re.sub(r"\x1b\[[0-9;]*m", "", p.stdout + p.stderr).splitlines()
            if l.startswith("[")]
    return msgs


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
    state_rec = {}
    for x in d:
        if x.get("kind") != "state":
            continue
        head = (ROOT / model / x["file"]).read_text()[
            x["span"]["start"]["offset"]:x["span"]["end"]["offset"]]
        m = re.search(r"of\s+record\s+([\w.]+)", head)
        if not m:
            continue
        rid = m.group(1).split(".")[-1]
        ent = x["parent"]
        cands = sorted((p for p, n in by.items() if n.get("kind") == "record" and n["id"] == rid
                        and p.startswith(ent.rsplit(".", 1)[0])),
                       key=lambda p: (not p.startswith(ent + "."), len(p)))
        state_rec[x["path"]] = cands[0]
    morphs = [x for x in d if x.get("kind") == "morph-statement" and "resolved" in x.get("value", {})]

    def state_path(ent, sid):
        return f"{ent}.{sid}"

    # what to add: (S state path) -> {field: T-record field node}
    add = collections.defaultdict(dict)
    resume = []  # (morph node, field, S record id)
    for r in mrows:
        m = next(x for x in morphs if x["file"] == r["file"]
                 and str(x["span"]["start"]["line"]) == r["line"])
        ent = m["target"]["resolved"]
        S = state_path(ent, r["src"])
        T = state_path(ent, r["target"])
        tf = flds[state_rec[T]][r["field"]]
        srec = state_rec[S]
        if r["field"] in flds[srec]:
            print(f"SKIP {model} {r['src']}.{r['field']}: already declared with another type")
            totals["skip-declared"] += 1
            continue
        add[S][r["field"]] = tf
        resume.append((m, r["field"], by[srec]["id"]))

    # A pure pause: every morph into S can carry f. A field some way into S
    # cannot supply is not paused data (a forward pause's own reason, or a
    # cycle such as Idle/Setup/Running/Alarm); it is left for judgement.
    def carriable(S, name, tf):
        for x in morphs:
            if x.get("state", {}).get("resolved") != S:
                continue
            frm = next((a for a in reversed(x["ancestors"])
                        if by.get(a, {}).get("kind") == "state"), None)
            held = flds.get(state_rec.get(frm, ""), {}).get(name)
            if not (held and base(held["type"]) == base(tf["type"])
                    and held["cardinality"] == tf["cardinality"]):
                return False
        return True
    for S in list(add):
        for name in list(add[S]):
            if not carriable(S, name, add[S][name]):
                print(f"NOT A PAUSE {model} {S.split('.')[-1]}.{name}")
                totals["not-a-pause"] += 1
                del add[S][name]
                resume = [t for t in resume if not (t[1] == name and t[2] == by[state_rec[S]]["id"])]
        if not add[S]:
            del add[S]

    edits = collections.defaultdict(list)  # file -> [(start, end, new)]
    # 1. fields into the paused record, after its last field
    for S, fields in add.items():
        srec = state_rec[S]
        last = max(flds[srec].values(), key=lambda f: f["span"]["end"]["offset"])
        src = (ROOT / model / last["file"]).read_text()
        texts = []
        for name, tf in fields.items():
            ttext = (ROOT / model / tf["file"]).read_text()[
                tf["span"]["start"]["offset"]:tf["span"]["end"]["offset"]].rstrip()
            texts.append("\n    " + ttext)
        at = last["span"]["end"]["offset"]
        while src[at - 1] in " \n":
            at -= 1
        edits[last["file"]].append((at, at, "".join(texts)))
        totals["fields-added"] += len(fields)
    # 2 and 3, per morph: carries into S, and the resume's prompts
    per_morph = collections.defaultdict(lambda: {"append": [], "replace": []})
    for S, fields in add.items():
        for x in morphs:
            if x.get("state", {}).get("resolved") != S:
                continue
            frm = next((a for a in reversed(x["ancestors"])
                        if by.get(a, {}).get("kind") == "state"), None)
            for name, tf in fields.items():
                held = flds.get(state_rec.get(frm, ""), {}).get(name)
                if held and base(held["type"]) == base(tf["type"]) and \
                        held["cardinality"] == tf["cardinality"]:
                    val = f"{by[state_rec[frm]]['id']}.{name}"
                    totals["carry-in"] += 1
                else:
                    val = f'prompt("the {name} this {S.split(".")[-1]} keeps for its resume")'
                    totals["new-prompt"] += 1
                    print(f"NEW PROMPT {model} {frm and frm.split('.')[-1]} -> "
                          f"{S.split('.')[-1]}: {name}")
                per_morph[id(x)]["node"] = x
                per_morph[id(x)]["append"].append(f"{name} = {val}")
    for m, name, srid in resume:
        per_morph[id(m)]["node"] = m
        per_morph[id(m)]["replace"].append((name, f"{srid}.{name}"))
    for pm in per_morph.values():
        x = pm["node"]
        src = (ROOT / model / x["file"]).read_text()
        a, b = x["span"]["start"]["offset"], x["span"]["end"]["offset"]
        text = src[a:b]
        rid = x["value"]["resolved"].split(".")[-1]
        i = text.index(rid + "(") + len(rid)
        j = ctor_close(text, i)
        args = text[i + 1:j]
        for name, val in pm["replace"]:
            args, n = re.subn(r'(\b' + re.escape(name) + r'\s*=\s*)prompt\("[^"]*"\)',
                              lambda mm: mm.group(1) + val, args, count=1)
            assert n == 1, (model, name)
            totals["resumed"] += 1
        if pm["append"]:
            args = args + (", " if args.strip() else "") + ", ".join(pm["append"])
        edits[x["file"]].append((a + i + 1, a + j, args))

    backup = {}
    for f, es in edits.items():
        p = ROOT / model / f
        s = backup.setdefault(f, p.read_text())
        es.sort(key=lambda e: e[0], reverse=True)
        prev = None
        for st, en, new in es:
            assert prev is None or en <= prev, (model, f, "overlapping edits")
            s = s[:st] + new + s[en:]
            prev = st
        p.write_text(s)
    msgs = validate(model, entry_of(model))
    if msgs:
        for f, s in backup.items():
            (ROOT / model / f).write_text(s)
        print(f"RESTORED {model}:", *msgs[:6], sep="\n  ")
        totals["models-restored"] += 1
    else:
        totals["models-changed"] += 1
print(dict(totals))
