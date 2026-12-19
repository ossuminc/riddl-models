#!/usr/bin/env python3
"""Usage: explicit-states.py <spec.json>

Turns a single-state entity that runs its lifecycle on a status field into
explicit states (Reid, 2026-12-19, BACKLOG #8). The spec names:

  file, entity, record, old_state (the one state today), initial (the state
  `on init` enters), and states: [{name, briefly, described, commands:
  [command ids accepted here], folds: {event id: target state}}].

The entity-level `initial handler` becomes a plain `handler` keeping what is
valid in every state (`on init`, queries). Each command clause moves into
every state that lists it. Each event fold `set field <E>.<old>.f to v` is
rewritten, in every state whose command yields it, as a morph to its target
(or, where the target is the state itself, kept as `set`s on that state)
with the shared record: f = v for each field the fold set, the rest carried
as `<Record>.f`. All states share the one record, so a carry is the same
text in every state. Statements in the fold other than `set field` follow
the morph unchanged.

Writes the file; validate and prettify afterwards.
"""
import json, re, sys, pathlib

spec = json.load(open(sys.argv[1]))
p = pathlib.Path(spec["file"])
s = p.read_text()
E, REC, OLD = spec["entity"], spec["record"], spec["old_state"]


def brace_end(t, i):
    i = t.index("{", i)
    d, q = 0, False
    for j in range(i, len(t)):
        c = t[j]
        if c == '"':
            q = not q
        elif not q:
            if c == "{":
                d += 1
            elif c == "}":
                d -= 1
                if d == 0:
                    return j + 1


def block(t, start):
    """[start of line, end incl. a trailing with { } and newline)."""
    ls = t.rfind("\n", 0, start) + 1
    j = brace_end(t, start)
    m = re.match(r"\s*with\s*\{", t[j:])
    if m:
        j = brace_end(t, j + m.end() - 1)
    return ls, t.find("\n", j) + 1


# record fields, in declaration order
rs = s.index(f"record {REC} is {{")
rtxt = s[rs:brace_end(s, rs)]
fields = re.findall(r"^    (\w+):", rtxt, re.M)

# the entity-level handler
hm = re.search(r"^  (initial )?handler (\w+) is \{", s, re.M)
ha, hb = block(s, hm.start())
htxt = s[ha:hb]
clauses = {}
for m in re.finditer(r"^    on (\w+): (command|event) ([\w.]+) is \{", htxt, re.M):
    a, b = block(htxt, m.start())
    clauses[(m.group(2), m.group(3).split(".")[-1])] = htxt[a:b]
kept = htxt
for c in clauses.values():
    kept = kept.replace(c, "")
kept = kept.replace("  initial handler", "  handler", 1)

# context prefix and the on init morph target
mm = re.search(r"morph entity ([\w.]+)\." + E + r" to state ([\w.]+)\." + E + r"\." + OLD, s)
ctx = mm.group(1)
kept = kept.replace(f"{ctx}.{E}.{OLD} with", f"{ctx}.{E}.{spec['initial']} with")
for f, v in spec.get("init_overrides", {}).items():
    kept = re.sub(r"\b" + f + r" = prompt\(\"[^\"]*\"\)", f"{f} = {v}", kept)


def fold_text(ev, target, here):
    body = clauses[("event", ev)]
    head = re.match(r"    on (\w+): event ([\w.]+) is \{\n", body)
    if target == here:   # re-entering the current state is not a morph: keep the sets
        return indent(body.replace(f"field {E}.{OLD}.", f"field {E}.{here}."))
    inner = body[head.end():body.rstrip().rfind("}")]
    sets, other = {}, []
    for line in inner.splitlines():
        m = re.match(r"\s*set field " + E + r"\." + OLD + r"\.(\w+) to (.+)$", line)
        if m:
            sets[m.group(1)] = m.group(2).strip()
        elif line.strip():
            other.append("  " + line)
    args = ", ".join(f"{f} = {sets.get(f, REC + '.' + f)}" for f in fields)
    out = (f"      on {head.group(1)}: event {ev} is {{\n"
           f"        morph entity {ctx}.{E} to state {ctx}.{E}.{target} with record {E}.{REC}({args})\n")
    out += "".join(o + "\n" for o in other)
    return out + "      }\n"


def indent(c):
    return "".join("  " + l + "\n" if l else "\n" for l in c.rstrip("\n").split("\n"))


states = []
for st in spec["states"]:
    body = "".join(indent(clauses[("command", c)]) for c in st.get("commands", []))
    body += "".join(fold_text(ev, tgt, st["name"]) for ev, tgt in st.get("folds", {}).items())
    desc = "".join(f"      |{l}\n" for l in st["described"])
    if body:
        states.append(
            f"  state {st['name']} of record {E}.{REC} is {{\n"
            f"    initial handler {st['name']}Handler is {{\n{body}"
            f"    }} with {{\n      briefly \"While {st['name']}\"\n      described as {{\n"
            f"        |The commands and folds accepted while the {E} is {st['name']}.\n      }}\n    }}\n"
            f"  }} with {{\n    briefly \"{st['briefly']}\"\n    described as {{\n{desc}    }}\n  }}\n")
    else:
        states.append(
            f"  state {st['name']} of record {E}.{REC} with {{\n    briefly \"{st['briefly']}\"\n"
            f"    described as {{\n{desc}    }}\n  }}\n")

# replace the old state and the handler
om = re.search(r"^  state " + OLD + r" of record", s, re.M)
oa, ob = block(s, om.start())
assert oa < ha
s = s[:oa] + "".join(states) + s[ob:ha] + kept + s[hb:]
leftover = [k for k in clauses if not any(
    (k[0] == "command" and k[1] in st.get("commands", [])) or
    (k[0] == "event" and k[1] in st.get("folds", {})) for st in spec["states"])]
if leftover:
    print("NOT PLACED (dropped):", leftover)
p.write_text(s)
print("states:", [st["name"] for st in spec["states"]], "fields:", len(fields))
