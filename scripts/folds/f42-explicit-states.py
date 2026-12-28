#!/usr/bin/env python3
"""Usage: python3 -P f42-explicit-states.py <model-dir> [--dry]

BACKLOG #42 (Reid, 2026-12-28: "I would prefer explicit states"). A hold,
suspension, cancellation, decline or return that batches 3-6 stated as a
status enumerator plus a reason field becomes a state of its own. One row of
scripts/folds/f42-explicit-states.tsv per state:

  model  Entity  kind  Source  Event  NewState  Resume  Also

kind  pause  NewState's record carries every field of Source's. Event's fold
             in Source morphs into it (its `set` statements become the
             morph's arguments: the status enumerator, the reason). The
             command yielding Resume and Resume's fold move into NewState (copied, with `+Resume`,
             when the command stays valid in Source);
             the fold morphs back to Source, carrying every field.
      end    NewState's record holds Source's identity field, the reason
             fields, and Event's last TimeStamp field. Event's fold morphs
             into it. NewState has no handler.
Also  for a pause, events (comma list, or -) whose command and fold are
      copied from Source into NewState, so a paused item can still be ended.

A reason field is one Event's fold sets from the event and the source record
declares optional; it leaves Source's record (and `= empty` its
constructors), since only the new state holds it. Validate afterwards.
"""
import re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
M = sys.argv[1]
DRY = "--dry" in sys.argv
rows = [l.rstrip("\n").split("\t") for l in (ROOT / "scripts/folds/f42-explicit-states.tsv").read_text().splitlines()
        if l.strip() and not l.startswith("#")]
rows = [r for r in rows if r[0] == M]
# endings first: a pause then copies a cancellation that already morphs to its state
rows.sort(key=lambda r: r[2] != "end")
if not rows:
    sys.exit(f"no rows for {M}")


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
    """[line start, end after newline) of the definition at start, with its `with { }`."""
    ls = t.rfind("\n", 0, start) + 1
    j = brace_end(t, start)
    m = re.match(r"[ \t]*with\s*\{", t[j:])
    if m:
        j = brace_end(t, j + m.end() - 1)
    return ls, t.find("\n", j) + 1


def fields(t, rec):
    """[(name, type, block text)] of record rec."""
    m = re.search(r"^  record " + rec + r" is \{", t, re.M)
    a, b = m.end(), brace_end(t, m.start()) - 1
    out = []
    for fm in re.finditer(r"^    (\w+): (.+?) with \{", t[a:b], re.M):
        fa, fb = block(t[a:b], fm.start())
        out.append((fm.group(1), fm.group(2), t[a:b][fa:fb]))
    return out


def clause(body, head_re):
    m = re.search(r"^      " + head_re, body, re.M)
    if not m:
        return None
    a, b = block(body, m.start())
    return body[a:b]


def drop_arg(t, ctor, name):
    """Remove `name = empty` from every `ctor(...)` call in t."""
    out, i = [], 0
    while True:
        k = t.find(ctor, i)
        if k < 0:
            out.append(t[i:]); return "".join(out)
        a = k + len(ctor); d, j = 1, a
        while d:
            d += {"(": 1, ")": -1}.get(t[j], 0); j += 1
        inner = t[a:j - 1]
        inner = re.sub(r"(^|, )" + name + r" = empty(?=, |$)", "", inner)
        inner = re.sub(r"^, ", "", inner)
        out.append(t[i:a] + inner + ")"); i = j


log = []
for _, E, kind, src, ev, new, resume, also in rows:
    f = next(p for p in (ROOT / M).glob("*.riddl") if re.search(r"^[a-z -]*entity " + E + r"\b", p.read_text(), re.M))
    s = f.read_text()
    sm = re.search(r"^  state " + src + r" of record (\w+)\.(\w+) is \{", s, re.M)
    pre, srec = sm.group(1), sm.group(2)
    mp = re.search(r"morph entity (\S+) to state (\S+)\.\w+ with", s)
    ent_path, st_prefix = mp.group(1), mp.group(2)
    nrec = new + "Data"
    sa, sb = block(s, sm.start())
    sbody = s[sa:sb]
    fold = clause(sbody, r"on (\w+): event " + ev + r" is \{")
    b = re.search(r"on (\w+): event", fold).group(1)
    sets = re.findall(r"set field " + E + r"\." + src + r"\.(\w+) to (.+)", fold)
    sflds = fields(s, srec)
    ftype = {n: t for n, t, _ in sflds}
    reasons = [n for n, v in sets if v.startswith(b + ".") and ftype.get(n, "").endswith("?")]
    over = {n: v for n, v in sets}

    def morph(to_state, rec, args):
        return (f"morph entity {ent_path} to state {st_prefix}.{to_state} with record {pre}.{rec}("
                + ", ".join(f"{k} = {v}" for k, v in args) + ")")

    if kind == "pause":
        keep = [(n, t, txt) for n, t, txt in sflds]
        # the paused record keeps the status it paused from; the state says it is paused
        enum = re.compile(r"^[A-Z]\w*\.[A-Z]\w*$")
        args = [(n, over[n] if n in over and not enum.match(over[n].strip()) else f"{srec}.{n}")
                for n, _, _ in keep]
        new_fold = f"      on {b}: event {ev} is {{\n        {morph(new, nrec, args)}\n      }}\n"
        # resume: its command and fold move into the paused state, morphing back
        # (`+Event`: copied instead, when the command is also valid in Source)
        keep_resume = resume.startswith("+")
        resume = resume.lstrip("+")
        rcmd = clause(sbody, r"on \w+: command \w+ is \{\n(?:(?!^      \}).*\n)*?\s*yield event " + resume + r"\(")
        rfold = clause(sbody, r"on (\w+): event " + resume + r" is \{")
        rb = re.search(r"on (\w+): event", rfold).group(1)
        rsets = {n: v.replace(srec + ".", nrec + ".") for n, v in re.findall(r"set field " + E + r"\." + src + r"\.(\w+) to (.+)", rfold)
                 if v.strip() != "empty"}
        back = [(n, rsets.get(n, f"{nrec}.{n}")) for n, _, _ in sflds if n not in reasons]
        moved = rcmd.replace(srec + ".", nrec + ".") + \
            f"      on {rb}: event {resume} is {{\n        {morph(src, srec, back)}\n      }}\n"
        for a_ev in ([] if also == "-" else also.split(",")):
            acmd = clause(sbody, r"on \w+: command \w+ is \{\n(?:(?!^      \}).*\n)*?\s*yield event " + a_ev + r"\(")
            afold = clause(sbody, r"on (\w+): event " + a_ev + r" is \{")
            for c in (acmd, afold):
                moved += c.replace(srec + ".", nrec + ".").replace(f"field {E}.{src}.", f"field {E}.{new}.")
        sbody = sbody.replace(fold, new_fold, 1)
        if not keep_resume:
            sbody = sbody.replace(rcmd, "", 1).replace(rfold, "", 1)
        new_rec_fields = "".join(txt for _, _, txt in sflds)
        state_txt = (f"  state {new} of record {pre}.{nrec} is {{\n    handler {new}Handler is {{\n" + moved +
                     f"    }} with {{\n      briefly \"While {new}\"\n      described as {{\n"
                     f"        |The commands and folds accepted while the {E.lower()} is in {new}.\n      }}\n    }}\n"
                     f"  }} with {{\n    briefly \"{new} state\"\n    described as {{\n"
                     f"      |Entered from {src} by {ev}; it holds everything {src} held, so {resume} restores it.\n"
                     f"    }}\n  }}\n")
    else:
        idn, _, idtxt = sflds[0]
        em = re.search(r"^  event " + ev + r" is \{", s, re.M)
        etxt = s[em.start():brace_end(s, em.start())]
        stamps = [n for n, t in re.findall(r"^    (\w+): (\S+) with", etxt, re.M) if t == "TimeStamp"]
        at = stamps[-1] if stamps else None      # an event may carry its time inside a reason
        rtxt = "".join(re.sub(r"^(    \w+: .+?)\? with", r"\1 with", txt, count=1)
                       for n, _, txt in sflds if n in reasons)
        new_rec_fields = idtxt + rtxt + ("" if not at else f"    {at}: TimeStamp with {{\n      briefly \"{at}\"\n"
                                         f"      described as {{\n        |When {ev} happened.\n      }}\n    }}\n")
        args = [(idn, f"{srec}.{idn}")] + [(n, over[n]) for n in reasons] + ([(at, f"{b}.{at}")] if at else [])
        new_fold = f"      on {b}: event {ev} is {{\n        {morph(new, nrec, args)}\n      }}\n"
        sbody = sbody.replace(fold, new_fold, 1)
        state_txt = (f"  state {new} of record {pre}.{nrec} with {{\n    briefly \"{new} state\"\n"
                     f"    described as {{\n      |Entered from {src} by {ev}. Nothing is accepted here.\n    }}\n  }}\n")
    # an end state several sources reach is declared once; later rows only morph into it
    exists = re.search(r"^  state " + new + r" of record", s, re.M) is not None
    s = s[:sa] + sbody + ("" if exists else state_txt) + s[sb:]
    # the record, after the source record
    rm = re.search(r"^  record " + srec + r" is \{", s, re.M)
    ra, rb_ = block(s, rm.start())
    rec_txt = "" if exists else (f"  record {nrec} is {{\n" + new_rec_fields + f"  }} with {{\n    briefly \"{new} data\"\n"
               f"    described as {{\n      |The {E.lower()} while it is in {new}.\n    }}\n  }}\n")
    s = s[:rb_] + rec_txt + s[rb_:]
    # reason fields leave the source record and its constructors
    for n in reasons:
        rm = re.search(r"^  record " + srec + r" is \{", s, re.M)
        ra, rb_ = block(s, rm.start())
        rtx = s[ra:rb_]
        fm = re.search(r"^    " + n + r": ", rtx, re.M)
        fa, fb = block(rtx, fm.start())
        s = s[:ra] + rtx[:fa] + rtx[fb:] + s[rb_:]
        s = drop_arg(s, pre + "." + srec + "(", n)
    log.append(f"{E}: {kind} {src} --{ev}--> {new}" + (f", {resume} back" if kind == "pause" else "")
               + (f"; reasons {reasons}" if reasons else ""))
    if not DRY:
        f.write_text(s)
print("\n".join(log))
