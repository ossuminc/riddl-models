#!/usr/bin/env python3
"""Usage: f42-survey.py <dumps dir> <out.tsv>

BACKLOG #42: classify every boilerplate fold, an `on event E` clause whose
only statement is `do "apply E to the <x> so it can be persisted and
replayed"`, from riddlc dump --json (one <model with / as __>.json per model,
as scripts/folds/f3-dump.sh writes them).

Classes:
  not-entity   the clause is not in an entity
  sibling      E is declared by another entity (the Berth/Vessel shape)
  lifecycle    E is the entity's own, the entity is NOT event-sourced, and it
               has 2+ states (should it be event-sourced?)
  state        E is its own and some state record has a field E carries (same
               name and base type): the fold could state it
  history      E is its own and no state record holds anything E carries

Prints per-class counts with model counts; writes one row per site.
"""
import json, re, sys, csv, collections, pathlib

DUMPS, OUT = pathlib.Path(sys.argv[1]), sys.argv[2]
PAT = re.compile(r"^apply (\w+) to the [\w ]+ so it can be persisted and replayed$")


def base(t):
    return re.sub(r"[?*+]$", "", (t or "").strip()).replace("type ", "").split(".")[-1]


rows, cls_models = [], collections.defaultdict(set)
for f in sorted(DUMPS.glob("*.json")):
    model = f.stem.replace("__", "/")
    try:
        d = json.loads(f.read_text())
    except Exception as e:
        sys.exit(f"FATAL {model}: {e}")
    by = {x["path"]: x for x in d if "path" in x}
    kids = collections.defaultdict(list)
    for x in d:
        if "parent" in x:
            kids[x["parent"]].append(x)
    src = {}

    def text(n):
        fn = n["file"]
        if fn not in src:
            src[fn] = (pathlib.Path(model) / fn).read_text()
        return src[fn][n["span"]["start"]["offset"]:n["span"]["end"]["offset"]]

    def fields_of(path):
        return {x["id"]: base(x.get("type")) for x in kids.get(path, []) if x.get("kind") == "field"}

    def state_records(ent):
        out = []
        for st in kids.get(ent, []):
            if st.get("kind") != "state":
                continue
            m = re.search(r"of\s+record\s+([\w.]+)", text(st)[:300])
            if not m:
                continue
            rid = m.group(1).split(".")[-1]
            cand = [p for p, n in by.items() if n.get("kind") == "record" and n["id"] == rid
                    and p.startswith(ent.rsplit(".", 1)[0])]
            cand.sort(key=lambda p: (not p.startswith(ent + "."), len(p)))
            if cand:
                out.append((st["id"], cand[0]))
        return out

    for x in d:
        if x.get("kind") != "do-statement" or not PAT.match(x.get("prose", "").strip()):
            continue
        clause = by.get(x["parent"]) or next((by[a] for a in reversed(x.get("ancestors", []))
                                               if by.get(a, {}).get("kind") == "on-event"), None)
        if not clause or clause.get("kind") != "on-event":
            continue
        others = [k for k in kids.get(clause["path"], []) if k is not x and k.get("kind", "").endswith("statement")]
        ev = clause.get("message", {}).get("resolved", "")
        owner = next((by[a] for a in reversed(clause.get("ancestors", []))
                      if by.get(a, {}).get("kind") in ("entity", "projector", "repository", "adaptor",
                                                      "streamlet", "context")), None)
        okind = owner["kind"] if owner else "?"
        ev_owner = ev.rsplit(".", 1)[0]
        nstates = sum(1 for k in kids.get(owner["path"], []) if k.get("kind") == "state") if owner else 0
        es = bool(owner) and okind == "entity" and "event-sourced" in \
            src.setdefault(owner["file"], (pathlib.Path(model) / owner["file"]).read_text())[
                max(0, owner["span"]["start"]["offset"] - 80):owner["span"]["start"]["offset"] + 80]
        evf = fields_of(ev)
        held = []
        if okind == "entity":
            for sid, rp in state_records(owner["path"]):
                for fn, ft in fields_of(rp).items():
                    if evf.get(fn) == ft:
                        held.append(f"{sid}.{fn}")
        if okind != "entity":
            c = "not-entity"
        elif ev_owner != owner["path"]:
            c = "sibling"
        elif not es and nstates >= 2:
            c = "lifecycle"
        elif held:
            c = "state"
        else:
            c = "history"
        cls_models[c].add(model)
        rows.append({"class": c, "model": model, "file": clause["file"], "line": clause["span"]["start"]["line"],
                     "owner": owner["id"] if owner else "", "ownerKind": okind, "eventSourced": es,
                     "states": nstates, "event": ev.split(".")[-1], "eventOwner": ev_owner.split(".")[-1],
                     "otherStatements": len(others), "heldFields": ",".join(sorted(set(held)))[:300]})

with open(OUT, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]) if rows else ["class"], delimiter="\t", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
cnt = collections.Counter(r["class"] for r in rows)
print(f"{len(rows)} boilerplate folds in {len({r['model'] for r in rows})} models")
for c, n in cnt.most_common():
    print(f"  {c:11} {n:5}  in {len(cls_models[c])} models")
