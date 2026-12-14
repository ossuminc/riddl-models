#!/usr/bin/env python3
"""Usage: f3-families.py <dumps dir> <f3-census.tsv> <out.tsv>

Takes f3-census.py's rows classed "none" (no state left holds the field) and
sorts each into a ruling family:

  R1-resume          a round trip (the target also morphs into the source):
                     the paused state dropped data the resume needs
  R2-time-now        a timestamp named for the transition: system.now (CRUD)
                     or carried on the event (event-sourced)
  R2-time-msg        a timestamp the message carries under another name
  R2-time-history    a timestamp recording an EARLIER transition
  R3-coll            a T+ held by no state left
  R4-enum            an enumeration (a status), by message verb or target
  R5-msg-other-name  the message carries a field of the same type
  R6-other           a decision per row

Facts come from riddlc dump --json; only the prompt text is read from source.
"""
import json, pathlib, re, sys, csv, collections

DUMPS, CENSUS, OUT = (pathlib.Path(a) for a in sys.argv[1:4])
ROOT = pathlib.Path(".")
rows = [r for r in csv.DictReader(open(CENSUS), delimiter="\t") if r["cls"] == "none"]
cache = {}


def load(model):
    if model not in cache:
        d = json.loads((DUMPS / (model.replace("/", "__") + ".json")).read_text())
        by = {x["path"]: x for x in d if "path" in x}
        flds = collections.defaultdict(dict)
        for x in d:
            if x.get("kind") == "field":
                flds[x["parent"]][x["id"]] = x
        enums = {x["id"]: [e.strip() for e in x["type"].strip("{} ").split(",")]
                 for x in d if x.get("kind") == "type"
                 and x["type"].startswith("{") and ":" not in x["type"]}
        edges = collections.defaultdict(set)
        for x in d:
            if x.get("kind") == "morph-statement":
                s = next((a for a in reversed(x["ancestors"])
                          if by.get(a, {}).get("kind") == "state"), "")
                edges[x["target"]["resolved"]].add(
                    (s.split(".")[-1], x.get("state", {}).get("resolved", "").split(".")[-1]))
        cache[model] = (d, by, flds, enums, edges)
    return cache[model]


def base(t):
    return re.sub(r"[?*+]$", "", t.strip()).replace("type ", "")


def stem(w):
    w = w.lower()
    for suf in ("ation", "ment", "ing", "ed", "al", "e", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[:-len(suf)]
    return w


def words(s):
    return [w for w in re.findall(r"[A-Z][a-z]+|[a-z]+", s) if len(w) > 2]


out, fam = [], collections.Counter()
for r in rows:
    d, by, flds, enums, edges = load(r["model"])
    m = next(x for x in d if x.get("kind") == "morph-statement" and x["file"] == r["file"]
             and str(x["span"]["start"]["line"]) == r["line"])
    clause = next(a for a in reversed(m["ancestors"]) if by.get(a, {}).get("kind")
                  in ("onmessageclause", "on-event", "on-other", "on-init"))
    c = by[clause]
    msg = c.get("message", {}).get("resolved", "")
    rec = m["value"]["resolved"]
    tf = flds[rec][r["field"]]
    tt = base(tf["type"])
    ent = m["target"]["resolved"]
    e = by[ent]
    esrc = (ROOT / r["model"] / e["file"]).read_text()
    head = esrc[max(0, e["span"]["start"]["offset"] - 60):e["span"]["start"]["offset"] + 80]
    es = "event-sourced" in head.split("entity")[0]
    same = [n for n, f in flds.get(msg, {}).items() if base(f["type"]) == tt]
    target = m.get("state", {}).get("resolved", "").split(".")[-1]
    src = next((a for a in reversed(m["ancestors"])
                if by.get(a, {}).get("kind") == "state"), "").split(".")[-1]
    roundtrip = (target, src) in edges[ent]
    text = (ROOT / r["model"] / r["file"]).read_text()[
        m["span"]["start"]["offset"]:m["span"]["end"]["offset"]]
    pm = re.search(re.escape(r["field"]) + r'\s*=\s*prompt\("([^"]*)"\)', text)
    mname = msg.split(".")[-1]
    en = enums.get(tt)
    prop = ""
    if tt in ("TimeStamp", "DateTime", "Date", "Time"):
        fw = re.sub(r"(At|Date|Time|On|Since)$", "", r["field"])
        fw = re.sub(r"^(last|actual|updated|final)", "", fw)
        hit = any(stem(w)[:5] == stem(fw)[:5] for w in words(mname)) or \
            fw.lower() in ("closed", "completed", "ended", "terminated", "decided", "processed")
        if same and hit:
            f, prop = "R2-time-msg", f"{mname}.{same[0]}"
        elif hit:
            f, prop = "R2-time-now", ("event carries it" if es else "system.now")
        elif roundtrip:
            f, prop = "R1-resume", f"{src} keeps {r['field']}"
        else:
            f, prop = "R2-time-history", "?"
    elif same and not roundtrip:
        f, prop = "R5-msg-other-name", f"{mname}.{same[0]}"
    elif roundtrip:
        f, prop = "R1-resume", f"{src} keeps {r['field']}"
    elif en:
        cands = [x for x in en if any(stem(w)[:5] == stem(x)[:5] for w in words(mname))] or \
                [x for x in en if stem(x)[:5] in stem(target.replace("State", ""))]
        f = "R4-enum"
        prop = f"{tt}.{cands[0]}" if len(cands) == 1 else "?" + "|".join(cands)
    elif r["target_card"] == "one-or-more":
        f, prop = "R3-coll", "T* = empty"
    else:
        f = "R6-other"
    fam[f] += 1
    out.append(dict(family=f, proposal=prop, model=r["model"], file=r["file"], line=r["line"],
                    entity=r["entity"], clause=c["kind"], es=es, msg=mname, field=r["field"],
                    type=tf["type"], card=r["target_card"], same=",".join(same),
                    target=target, src=src, prompt=pm.group(1) if pm else ""))

with OUT.open("w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0]), delimiter="\t", lineterminator="\n")
    w.writeheader()
    w.writerows(out)
for k, v in sorted(fam.items()):
    print(k, v)
print("total", sum(fam.values()))
