#!/usr/bin/env python3
"""Usage: colocate-folds.py <entity file> <Entity>

In an event-sourced entity, the command and the fold of the event it yields
go together (CLAUDE.md, "A clause lives in the handler of the state(s) that
accept its message"). event-source.py leaves every fold in the entity-level
handler; this moves each entity-level `on x: event E` fold into every state
whose handler holds a command clause that yields E, re-indented, and deletes
the entity-level copy. A fold no state's command yields stays where it is.
A fold copied into several states keeps its text; a `set field <E>.<S>.f`
path is rewritten to each target state.

Prints what moved. Validate and prettify afterwards.
"""
import re, sys, pathlib

p, E = pathlib.Path(sys.argv[1]), sys.argv[2]
s = p.read_text()


def brace_end(t, i):
    i = t.index("{", i)
    d, q = 0, False
    for j in range(i, len(t)):
        c = t[j]
        if c == '"' and t[j - 1] != "\\":
            q = not q
        elif not q:
            if c == "{":
                d += 1
            elif c == "}":
                d -= 1
                if d == 0:
                    return j + 1


def block(t, start):
    ls = t.rfind("\n", 0, start) + 1
    j = brace_end(t, start)
    m = re.match(r"[ \t]*with\s*\{", t[j:])
    if m:
        j = brace_end(t, j + m.end() - 1)
    return ls, t.find("\n", j) + 1


# entity-level handler: a 2-space-indented `handler` (not inside a state)
hm = re.search(r"^  handler \w+ is \{", s, re.M)
if not hm:
    sys.exit("no entity-level handler")
ha, hb = block(s, hm.start())
htxt = s[ha:hb]
folds = {}
for m in re.finditer(r"^    on \w+: event ([\w.]+) is \{", htxt, re.M):
    a, b = block(htxt, m.start())
    folds[m.group(1).split(".")[-1]] = htxt[a:b]

# states, and the events their handlers' commands yield
states = []
for m in re.finditer(r"^  state (\w+) of record [\w.]+ is \{", s, re.M):
    a, b = block(s, m.start())
    states.append((m.group(1), a, b))
targets = {}
for name, a, b in states:
    for ev in re.findall(r"yield event ([\w.]+)\(", s[a:b]):
        targets.setdefault(ev.split(".")[-1], []).append(name)

moves = {ev: sorted(set(t)) for ev, t in targets.items() if ev in folds}
if not moves:
    print("nothing to move")
    sys.exit(0)


srec = {m.group(1): m.group(2).split(".")[-1]
        for m in re.finditer(r"^  state (\w+) of record ([\w.]+)", s, re.M)}
records = set(srec.values())


def own_morphs(c, st):
    """A fold copied from a clause valid in several states holds one morph per
    source state, each carrying from that state's record. In state st only
    the morph reading st's record (or no state record) is its own."""
    lines = c.split("\n")
    morphs = [i for i, l in enumerate(lines) if l.strip().startswith("morph entity")]
    if len(morphs) < 2:
        return c
    keep = []
    for i in morphs:
        reads = set(re.findall(r"\b(\w+)\.\w+", lines[i].split(" with record ", 1)[-1])) & records
        if not reads or reads == {srec[st]}:
            keep.append(i)
    if len(keep) > 1 and len({lines[i].strip() for i in keep}) == 1:
        keep = keep[:1]          # the same morph from every source state
    if len(keep) != 1:
        print(f"  WARN {st}: {len(keep)} morphs fit; left as is")
        return c
    return "\n".join(l for i, l in enumerate(lines) if i not in morphs or i in keep)


def reindent(c, st):
    c = own_morphs(c, st)
    c = re.sub(r"field " + E + r"\.\w+\.", f"field {E}.{st}.", c)
    return "".join("  " + l + "\n" if l else "\n" for l in c.rstrip("\n").split("\n"))


# insert into states from last to first so offsets stay valid, then drop
# the entity-level copies (the handler sits after every state)
assert all(b <= ha for _, _, b in states), "a state follows the entity handler"
for name, a, b in reversed(states):
    add = "".join(reindent(folds[ev], name) for ev, sts in moves.items() if name in sts)
    if not add:
        continue
    stxt = s[a:b]
    hm2 = re.search(r"^    (initial )?handler \w+ is \{", stxt, re.M)
    he = brace_end(stxt, hm2.start())          # index just past the handler's }
    close = stxt.rfind("\n", 0, he) + 1        # start of the line holding it
    stxt = stxt[:close] + add + stxt[close:]
    s = s[:a] + stxt + s[b:]
    ha += len(add)
    hb += len(add)
htxt = s[ha:hb]
for ev in moves:
    htxt = htxt.replace(folds[ev], "", 1)
s = s[:ha] + htxt + s[hb:]
p.write_text(s)
for ev, sts in moves.items():
    print(f"moved {ev} -> {', '.join(sts)}")
