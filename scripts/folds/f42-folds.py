#!/usr/bin/env python3
"""Usage: python3 -P f42-folds.py <model-dir> <Entity> [--dry]

BACKLOG #42, the judgement half made mechanical where the model decides it,
after f42-mech.sh has event-sourced the entity. Three passes over the
entity's file, typed from `riddlc dump --json`:

1. STATUS. In every `morph ... to state S with record R(...)`, a field of R
   whose name or type says status/state/stage/phase, typed by an
   enumeration, and not filled from the event, is set to the one enumerator
   matching S's name (`S` less a State/Status suffix; exact, else the unique
   enumerator contained in it or containing it). A carry of the departing
   state's status was the defect in every entity of the pilot.
2. CREATION. An entity-level `on init` that self-tells its creation event C:
   each TimeStamp argument C takes from a prompt becomes an init parameter
   (and fills the morph's field of that name), the tell becomes a `send` on
   the entity's outlet admitting C, every `create entity ...<Entity>(...)`
   in the model passes `= system.now`, and C's prose fold goes. `on init`
   re-runs on replay and may not read the clock itself.
3. FOLDS. Each fold whose body is only `do` prose is stated from the event's
   fields against a state record R:
     set     a field of the same name and type (not the entity's own id)
     append  a single value whose type is the element of a collection of R
             (when several collections fit, the one whose name starts with
             or contains the field's)
     remove  a removal event (…Removed, …Resolved, …Deleted, …Cancelled,
             …Unassigned, …Released, …Dropped, …Withdrawn, …Revoked,
             …Discontinued, …Detached, …Unlinked) carrying a key that the
             collection's element declares: `remove from field ... where k
             == e.k`
   A fold in a state is stated against that state's record. An entity-level
   fold, with the command clause that yields it, moves into every state whose
   record gives it a statement, except a state without a handler or one whose
   handler refuses everything (`on other` ... `error`). A fold nothing fits
   is reported and left alone.

A row of scripts/folds/f42-decisions.tsv for (model, Entity, Event)
overrides the rules: `model  Entity  Event  States  statements`. States is a
comma list (the fold, with the command that yields it, goes to each) or `*`
(where the fold already is). Statements are `;`-separated RIDDL with `{S}`
for the state, `{R}` its record, `e.` the event (`{e}` the event itself), plus two directives:
  +Record.f: T       add optional/collection field f to Record (and `f =
                     empty` to every constructor of it)
  >f: T = expr       the event gains field f; the yield in the command that
                     yields it passes `f = expr`, `c.` being the command
An Event column `Y:Ev.f` instead replaces `f = prompt(...)` in every
`yield event Ev(` by the statement column, `c.` being that clause's command
and `{R}` the record of the state the clause is in.
Prints what it did and what it left. Validate afterwards.
"""
import json, re, subprocess, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
R = str(pathlib.Path.home() / ".cache/riddlc/2.9.0/bin/riddlc")
M, E = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
d = ROOT / M
entry = next(d.glob("*.conf")).stem + ".riddl"
dump = json.loads(subprocess.run([R, "dump", entry, "--json"], cwd=d, capture_output=True, text=True).stdout)
by = {x["path"]: x for x in dump if "path" in x}
kids = {}
for x in dump:
    if "parent" in x:
        kids.setdefault(x["parent"], []).append(x)
ent = next(x for x in dump if x.get("kind") == "entity" and x["id"] == E)
EP = ent["path"]
fpath = d / ent["file"]
s = fpath.read_text()
log = []


def base(t):
    t = (t or "").strip().replace("type ", "")
    return re.sub(r"[?*+]$|\{.*\}$", "", t).split(".")[-1].strip()


def is_coll(t):
    return bool(re.search(r"[*+]$|\{\d", (t or "").strip()))


def fields(path):
    return {k["id"]: k.get("type") or "" for k in kids.get(path, []) if k.get("kind") == "field"}


def find(kind, ident, under=None):
    c = [x for x in dump if x.get("kind") == kind and x["id"] == ident]
    if under:
        c.sort(key=lambda x: (not x["path"].startswith(under), len(x["path"])))
    return c[0] if c else None


def type_node(name):
    c = [x for x in dump if x.get("kind") in ("type", "record") and x["id"] == name]
    c.sort(key=lambda x: (not x["path"].startswith(EP), len(x["path"])))
    return c[0] if c else None


def enumerators(tname):
    t = type_node(tname)
    if not t:
        return []
    return [k["id"] for k in kids.get(t["path"], []) if k.get("kind") == "enumerator"]


records = {x["id"]: fields(x["path"]) for x in dump if x.get("kind") == "record" and x["path"].startswith(EP + ".")}


def brace_end(t, i):
    i = t.index("{", i)
    dep, q = 0, False
    for j in range(i, len(t)):
        c = t[j]
        if c == '"' and t[j - 1] != "\\":
            q = not q
        elif not q:
            if c == "{":
                dep += 1
            elif c == "}":
                dep -= 1
                if dep == 0:
                    return j + 1


def paren_end(t, i):
    dep, q = 0, False
    for j in range(i, len(t)):
        c = t[j]
        if c == '"' and t[j - 1] != "\\":
            q = not q
        elif not q:
            if c == "(":
                dep += 1
            elif c == ")":
                dep -= 1
                if dep == 0:
                    return j
    return -1


def split_args(a):
    out, dep, q, cur = [], 0, False, ""
    for c in a:
        if c == '"':
            q = not q
        if not q:
            if c in "([{":
                dep += 1
            elif c in ")]}":
                dep -= 1
            elif c == "," and dep == 0:
                out.append(cur)
                cur = ""
                continue
        cur += c
    if cur.strip():
        out.append(cur)
    return [x.strip() for x in out]


def norm(n):
    return re.sub(r"(state|status|data)$", "", n.lower())


# ---------------------------------------------------------------- 1. STATUS
STATUSY = re.compile(r"status|state|stage|phase", re.I)


def fix_morph(m):
    line = m.group(0)
    st, rec = m.group(1), m.group(2)
    i = line.index(f"{rec}(") + len(rec)
    j = paren_end(line, i)
    if j < 0 or rec not in records:
        return line
    args = split_args(line[i + 1:j])
    out = []
    for a in args:
        f, _, v = a.partition(" = ")
        t = records[rec].get(f.strip())
        if t is not None and (STATUSY.search(f) or STATUSY.search(base(t))) and not is_coll(t):
            ens = enumerators(base(t))
            if ens and not re.match(r"^[a-z]\w*\.\w+$", v.strip()):   # not from the event
                n = norm(st)
                hit = [e for e in ens if norm(e) == n] or \
                      [e for e in ens if norm(e) and (norm(e) in n or n in norm(e))]
                if len(hit) == 1:
                    nv = f"{base(t)}.{hit[0]}"
                    if v.strip() != nv:
                        log.append(f"status {st}: {f.strip()} = {nv} (was {v.strip()[:40]})")
                    a = f"{f.strip()} = {nv}"
        out.append(a)
    return line[:i + 1] + ", ".join(out) + line[j:]


s = re.sub(r"morph entity [\w.]+ to state [\w.]*?\.(\w+) with record (?:[\w]+\.)*(\w+)\(.*", fix_morph, s)

# -------------------------------------------------------------- 2. CREATION
hm = re.search(r"^  handler \w+ is \{", s, re.M)
creators_done = []
if hm:
    he = brace_end(s, hm.start())
    im = re.search(r"^    on init\((.*)\) is \{\n", s[hm.start():he], re.M)
    if im:
        ia = hm.start() + im.start()
        ie = brace_end(s, ia)
        init = s[ia:ie]
        tm = re.search(r"tell event (\w+)\((.*)\) to entity [\w.]+", init)
        if tm and find("event", tm.group(1), EP):
            C = tm.group(1)
            cf = fields(find("event", C, EP)["path"])
            params = im.group(1)
            targs = split_args(tm.group(2))
            new_params = []
            for k, a in enumerate(targs):
                f, _, v = a.partition(" = ")
                f = f.strip()
                if v.strip().startswith("prompt(") and base(cf.get(f)) == "TimeStamp":
                    targs[k] = f"{f} = {f}"
                    if not re.search(r"\b" + f + r":", params):
                        new_params.append(f"{f}: TimeStamp")
            outl = None
            for om in re.finditer(r"^  outlet (\w+) is (?:type|event) ([\w.]+)", s, re.M):
                tn = type_node(om.group(2).split(".")[-1])
                if om.group(2).split(".")[-1] == C or (tn and re.search(r"\b" + C + r"\b", tn.get("type", ""))):
                    outl = om.group(1)
                    break
            ctx = re.search(r"morph entity ([\w.]+)\." + E + r" to", s)
            if outl and ctx:
                init2 = init.replace(tm.group(0), f"send event {C}({', '.join(targs)}) to outlet {ctx.group(1)}.{E}.{outl}")
                if new_params:
                    init2 = init2.replace(f"on init({params})", f"on init({params}{', ' if params else ''}{', '.join(new_params)})", 1)
                for p in new_params:
                    f = p.split(":")[0]
                    init2 = re.sub(r"\b" + f + r' = prompt\("[^"]*"\)', f"{f} = {f}", init2)
                s = s[:ia] + init2 + s[ie:]
                log.append(f"creation: {C} sent on {outl}; init gains {new_params}")
                fm = re.search(r"^    on \w+: event " + C + r" is \{\n(\s*do \"[^\n]*\n)+    \}\n", s, re.M)
                if fm:
                    s = s[:fm.start()] + s[fm.end():]
                if new_params:
                    creators_done = [p.split(":")[0] for p in new_params]

# ----------------------------------------------------------------- 3. FOLDS
# an ending event takes its subject out of a collection of open things
ENDS = re.compile(r"(Closed|Ended|Completed|Finished|Stopped|CheckedOut|Expired)$")
OPENISH = re.compile(r"(open|active|pending|current|inProgress|outstanding|running)", re.I)
PRIMITIVE = {"String", "TimeStamp", "Date", "DateTime", "Time", "Boolean", "Number", "Integer", "Natural",
             "Whole", "Decimal", "Real", "UUID", "Duration", "URL", "Email", "Currency", "Abstract", "Nothing"}
# a paused state's record carries everything (2026-12-14), so its fields say
# nothing about which commands it accepts
PAUSED = re.compile(r"Suspend|Hold|Pause|Inactive|Lapse|Frozen|Freeze|Block|Dormant|Halt", re.I)
REMOVAL = re.compile(r"(Removed|Resolved|Deleted|Cancelled|Canceled|Unassigned|Released|Dropped|Withdrawn|Revoked|Discontinued|Detached|Unlinked)$")
ID_FIELDS = {f for r in records.values() for f, t in r.items() if base(t) == f"{E}Id"} | \
    set(re.findall(r"\b(\w+) = self\.id\b", s))
# a reference to another instance is set only when the event says it changes
ASSIGNS = re.compile(r"(Assigned|Reassigned|Changed|Transferred|Linked|Set|Updated|Moved|Selected|Matched|Allocated|Attached)$")


def element_fields(t):
    n = type_node(base(t))
    return fields(n["path"]) if n else {}


def words(n):
    return {w.lower() for w in re.findall(r"[A-Z]?[a-z]+", n) if len(w) > 3}


def related(g, ev, f):
    """a record field set by type alone must share a word with the event's
    name or field (performance <- PerformanceUpdated.metrics), so that a
    Money is not poured into whatever Money field there is"""
    return bool(words(g) & (words(ev) | words(f)))


def substantive(stm):
    """more than a timestamp: a placement decided only by a same-named time
    (an application's appliedAt vs a payment's) is no evidence"""
    return any(not re.search(r"\.\w+At\b", x.split(" to ")[0] if x.startswith("set") else "") or not x.startswith("set")
               for x in stm)


def statements(ev, b, st, rec):
    ef = fields(find("event", ev, EP)["path"]) if find("event", ev, EP) else {}
    rf = records.get(rec, {})
    out, used, done_r = [], set(), set()
    for f, t in ef.items():
        if f in ID_FIELDS or base(t) == f"{E}Id":
            continue
        if (f.endswith("Id") or base(t).endswith("Id")) and not ASSIGNS.search(ev):
            continue
        if f in rf and base(rf[f]) == base(t) and is_coll(rf[f]) == is_coll(t):
            out.append(f"set field {E}.{st}.{f} to {b}.{f}")
            used.add(f)
            done_r.add(f)
    # set by type: a non-primitive single value whose type exactly one plain
    # field of R has (metrics: PerformanceMetrics -> performance)
    for f, t in ef.items():
        if f in used or is_coll(t) or f in ID_FIELDS or base(t) in PRIMITIVE or base(t).endswith("Id"):
            continue
        same = [g for g, gt in rf.items() if not is_coll(gt) and base(gt) == base(t) and g not in done_r
                and related(g, ev, f)]
        if len(same) == 1:
            out.append(f"set field {E}.{st}.{same[0]} to {b}.{f}")
            used.add(f)
            done_r.add(same[0])
    for f, t in ef.items():
        if f in used or is_coll(t) or f in ID_FIELDS:
            continue
        cols = [g for g, gt in rf.items() if is_coll(gt) and base(gt) == base(t) and g not in used]
        if len(cols) > 1:
            cols = [g for g in cols if g.lower().startswith(f.lower()) or f.lower() in g.lower()]
        if len(cols) == 1 and ENDS.search(ev) and OPENISH.match(cols[0]):
            out.append(f"remove {b}.{f} from field {E}.{st}.{cols[0]}")
            used.add(cols[0])
        elif len(cols) == 1 and not REMOVAL.search(ev):
            out.append(f"append {b}.{f} to field {E}.{st}.{cols[0]}")
            used.add(cols[0])
    if REMOVAL.search(ev) or ENDS.search(ev):
        for g, gt in rf.items():
            if not is_coll(gt) or g in used or (not REMOVAL.search(ev) and not OPENISH.match(g)):
                continue
            el = element_fields(gt)
            keys = [f for f, t in ef.items() if f in el and base(el[f]) == base(t) and not is_coll(t)
                    and (f.endswith("Id") or base(t).endswith("Id") or f in ("sku", "code"))]
            if len(keys) == 1:
                out.append(f"remove from field {E}.{st}.{g} where {keys[0]} == {b}.{keys[0]}")
                used.add(g)
    return out


def states_now():
    out = []
    for m in re.finditer(r"^  state (\w+) of record (?:\w+\.)*(\w+)( is \{| with \{)", s, re.M):
        a = m.start()
        b = brace_end(s, a)
        body = s[a:b]
        closed = m.group(3).strip().startswith("with") or bool(re.search(r"on other is \{\s*error ", body))
        out.append((m.group(1), m.group(2), a, b, closed))
    return out


DEC = {}
_df = ROOT / "scripts/folds/f42-decisions.tsv"
if _df.exists():
    for line in _df.read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        mm, ee, ev, sts, stm = (line.split("\t") + [""] * 5)[:5]
        if mm == M and ee == E:
            DEC[ev] = (sts.strip(), [x.strip() for x in stm.split(";") if x.strip()])


def add_field(rec, decl):
    """+Record.f: T -- before the record's closing `} with {`, and f = empty in
    every constructor of it in this model"""
    global s
    f, t = [x.strip() for x in decl.split(":", 1)]
    i = s.index(f"  record {rec} is {{")
    j = s.index("\n  } with {", i) + 1
    if re.search(r"^    " + f + r":", s[i:j], re.M):
        return
    s = s[:j] + f"    {f}: {t} with {{\n      briefly \"{f}\"\n      described as {{\n        |Recorded by the fold of the event that sets it; empty until then.\n      }}\n    }}\n" + s[j:]
    out, k = "", 0
    for cm in re.finditer(r"record (?:\w+\.)*" + rec + r"\(", s):
        j2 = paren_end(s, cm.end() - 1)
        out += s[k:j2] + (", " if s[cm.end():j2].strip() else "") + f"{f} = empty"
        k = j2
    s = out + s[k:]
    records.setdefault(rec, {})[f] = t
    log.append(f"record {rec} gains {f}: {t}")


def event_gains(ev, decl):
    """>f: T = expr -- the event gains f; each `yield event Ev(` passes expr
    with c. as that clause's command binding"""
    global s
    lhs, expr = decl.split("=", 1)
    f, t = [x.strip() for x in lhs.split(":", 1)]
    i = s.index(f"  event {ev} is {{")
    j = s.index("\n  } with {", i) + 1
    if re.search(r"^    " + f + r":", s[i:j], re.M):
        return
    s = s[:j] + f"    {f}: {t} with {{\n      briefly \"{f}\"\n      described as {{\n        |What the command supplied for {f}.\n      }}\n    }}\n" + s[j:]
    for ym in list(re.finditer(r"yield event " + ev + r"\(", s))[::-1]:
        cb = re.findall(r"on (\w+): command [\w.]+ is \{", s[:ym.start()])[-1]
        j2 = paren_end(s, ym.end() - 1)
        s = s[:j2] + (", " if s[ym.end():j2].strip() else "") + f"{f} = " + re.sub(r"\bc\.", cb + ".", expr.strip()) + s[j2:]
    log.append(f"event {ev} gains {f}: {t}")


def decided(ev, b, st):
    sts, stm = DEC[ev]
    out = []
    for x in stm:
        if x.startswith("+") or x.startswith(">"):
            continue
        rec = next((r for n, r, *_ in states_now() if n == st), "")
        out.append(re.sub(r"\be\.", b + ".", x.replace("{S}", st).replace("{R}", rec).replace("{e}", b)))
    return out


def directives(ev):
    for x in DEC[ev][1]:
        if x.startswith("+"):
            r, decl = x[1:].split(".", 1)
            add_field(r, decl)
        elif x.startswith(">"):
            event_gains(ev, x[1:])


PROSE = re.compile(r"^( *)on (\w+): event ([\w.]+) is \{\n((?:\1  do \"[^\n]*\n|\1  send \w+ to outlet [^\n]*\n|\1  log [^\n]*\n)+)\1\}\n", re.M)
left = []
# folds already inside a state
for st, rec, a, b, closed in states_now():
    pass
changed = True
while changed:
    changed = False
    for st, rec, a, b, closed in states_now():
        body = s[a:b]
        for m in PROSE.finditer(body):
            if len(m.group(1)) != 6:
                continue
            ev = m.group(3).split(".")[-1]
            if ev in DEC and DEC[ev][0] == "*":
                stm = decided(ev, m.group(2), st)
            else:
                stm = statements(ev, m.group(2), st, rec)
            if stm:
                keep = [l for l in m.group(4).splitlines() if l.strip().startswith("log ")]
                new = f"      on {m.group(2)}: event {m.group(3)} is {{\n" + "".join(f"        {x}\n" for x in stm) + \
                      "".join(k + "\n" for k in keep) + "      }\n"
                s = s[:a + m.start()] + new + s[a + m.end():]
                log.append(f"fold {ev} in {st}: " + "; ".join(stm))
                changed = True
                break
        if changed:
            break

# entity-level prose folds
hm = re.search(r"^  handler \w+ is \{", s, re.M)
if hm:
    for m in list(PROSE.finditer(s, hm.start(), brace_end(s, hm.start()))):
        if len(m.group(1)) != 4:
            continue
        ev = m.group(3).split(".")[-1]
        plan = {}
        if ev in DEC and DEC[ev][0] != "*":
            for st in DEC[ev][0].split(","):
                plan[st.strip()] = decided(ev, m.group(2), st.strip())
        else:
            for st, rec, a, b, closed in states_now():
                if closed or PAUSED.search(st):
                    continue
                stm = statements(ev, m.group(2), st, rec)
                if stm and substantive(stm):
                    plan[st] = stm
        if not plan:
            left.append(ev)
            continue
        hm = re.search(r"^  handler \w+ is \{", s, re.M)
        ha, hb = hm.start(), brace_end(s, hm.start())
        cm = re.search(r"^    on \w+: command [\w.]+ is \{\n(?:(?!^    \}).*\n)*?\s*yield event " + ev + r"\((?:.*\n)*?^    \}\n", s[ha:hb], re.M)
        cmd = s[ha:hb][cm.start():cm.end()] if cm else ""
        fold_txt = m.group(0)
        hb_txt = s[ha:hb].replace(fold_txt, "", 1)
        if cmd:
            hb_txt = hb_txt.replace(cmd, "", 1)
        s = s[:ha] + hb_txt + s[hb:]
        for st, rec, a, b, closed in reversed(states_now()):
            if st not in plan:
                continue
            body = s[a:b]
            h = re.search(r"^    (initial )?handler \w+ is \{", body, re.M)
            k = body.rfind("\n", 0, brace_end(body, h.start())) + 1
            add = "".join("  " + l + "\n" for l in cmd.rstrip("\n").split("\n")) if cmd else ""
            add += f"      on {m.group(2)}: event {m.group(3)} is {{\n" + "".join(f"        {x}\n" for x in plan[st]) + "      }\n"
            s = s[:a] + body[:k] + add + body[k:] + s[b:]
        log.append(f"fold {ev} (+command) -> " + "; ".join(f"{st}: {' / '.join(v)}" for st, v in plan.items()))

for ev in [k for k in DEC if not k.startswith("Y:")]:
    directives(ev)
for key in [k for k in DEC if k.startswith("Y:")]:
    ev, f = key[2:].split(".", 1)
    expr = DEC[key][1][0] if DEC[key][1] else ""
    n = 0
    for ym in list(re.finditer(r"yield event " + ev + r"\(", s))[::-1]:
        j2 = paren_end(s, ym.end() - 1)
        seg = s[ym.end():j2]
        pm = re.search(r"\b" + f + r' = prompt\("[^"]*"\)', seg)
        if not pm:
            continue
        cb = re.findall(r"on (\w+): command [\w.]+ is \{", s[:ym.start()])[-1]
        stl = [m2 for m2 in re.finditer(r"^  state \w+ of record (?:\w+\.)*(\w+)", s[:ym.start()], re.M)]
        rec = stl[-1].group(1) if stl else ""
        v = re.sub(r"\bc\.", cb + ".", expr).replace("{R}", rec)
        s = s[:ym.end() + pm.start()] + f"{f} = {v}" + s[ym.end() + pm.end():]
        n += 1
    log.append(f"yield {ev}.{f} = {expr} ({n})")

# prose folds still in states
for st, rec, a, b, closed in states_now():
    for m in PROSE.finditer(s[a:b]):
        left.append(f"{m.group(3).split('.')[-1]}@{st}")

if not DRY:
    fpath.write_text(s)
    if creators_done:
        for f in d.rglob("*.riddl"):
            t = f.read_text()
            n = 0
            for cm in list(re.finditer(r"create entity (?:[\w]+\.)*" + E + r"\(", t))[::-1]:
                j = paren_end(t, cm.end() - 1)
                inner = t[cm.end():j]
                add = ", ".join(f"{p} = system.now" for p in creators_done if not re.search(r"\b" + p + r" =", inner))
                if add:
                    t = t[:j] + (", " if inner.strip() else "") + add + t[j:]
                    n += 1
            if n:
                f.write_text(t)
                log.append(f"creators: {n} in {f.name}")
for l in log:
    print("  " + l)
print(f"  LEFT prose: {left}" if left else "  LEFT prose: none")
