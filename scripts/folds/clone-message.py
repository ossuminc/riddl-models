#!/usr/bin/env python3
"""Usage: python3 -P clone-message.py <model-dir> <Old=New>... [-drop f]... [-prose a=b]...

Gives a model a new command/event pair shaped like an existing one, wired
everywhere the old one is: every declaration, clause, application input,
repository Persist command and its handler, and alternation that names an
Old identifier is copied right after itself with the renames applied
(`SuspendCredential=ReinstateCredential` also renames `suspendCredential`).
`-drop f` removes field f from the copies (its declaration and every
`f = ...` argument). `-prose a=b` renames inside the copies' prose.

Built for BACKLOG #42's reinstate commands (Reid, 2026-12-28). It copies
text, so read the copies: a fold copied from the suspend fold still
suspends until it is edited. Validate afterwards.
"""
import re, sys, pathlib

M = sys.argv[1]
ren, drops, prose = [], [], []
args = sys.argv[2:]
i = 0
while i < len(args):
    if args[i] == "-drop":
        drops.append(args[i + 1]); i += 2
    elif args[i] == "-prose":
        prose.append(args[i + 1].split("=", 1)); i += 2
    else:
        o, n = args[i].split("=", 1)
        ren.append((o, n)); ren.append((o[0].lower() + o[1:], n[0].lower() + n[1:])); i += 1
olds = [o for o, _ in ren]
word = re.compile(r"\b(" + "|".join(map(re.escape, olds)) + r")\b")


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


def transform(txt):
    for f in drops:
        while True:
            m = re.search(r"^[ \t]*" + f + r": [^\n]* with \{", txt, re.M)
            if not m:
                break
            a, b = block(txt, m.start())
            txt = txt[:a] + txt[b:]
        txt = re.sub(r"\b" + f + r" = [\w.]+(, )?", "", txt)
        txt = txt.replace(", )", ")")
    txt = word.sub(lambda m: dict(ren)[m.group(1)], txt)
    # prose renames touch only description lines and string literals, never names
    def in_prose(m):
        t = m.group(0)
        for a, b in prose:
            t = t.replace(a, b)
        return t
    txt = re.sub(r"^[ \t]*\|.*$|\"[^\"\n]*\"", in_prose, txt, flags=re.M)
    return txt


HEAD = re.compile(r"^[ \t]*(?:(?:command|event|record) \w+|input \w+ acquires command [\w.]+"
                  r"|on \w+: (?:command|event) [\w.]+)[^\n]*\{", re.M)
done = 0
for p in sorted((pathlib.Path(M)).glob("*.riddl")):
    s = p.read_text()
    out, pos = [], 0
    heads = [m for m in HEAD.finditer(s) if word.search(m.group(0))]
    # outermost blocks only
    spans, last_end = [], -1
    for m in heads:
        a, b = block(s, m.start())
        if a >= last_end:
            spans.append((a, b)); last_end = b
    for a, b in spans:
        out.append(s[pos:b]); out.append(transform(s[a:b])); pos = b; done += 1
    s = "".join(out) + s[pos:]
    # alternations (an `or` list on one line): `X.Old` gains ` or X.New`
    lines = s.split("\n")
    for k, l in enumerate(lines):
        # an alternation line is names joined by `or`, nothing else
        if not re.match(r"^\s*[\w.]+(?: or [\w.]+)+\s*$", l):
            continue
        for o, n in ren:
            m = re.search(r"(?<![\w.])([\w.]*\.)?" + o + r"\b", l)
            if m and not re.search(r"\b" + n + r"\b", l):
                q = m.group(1) or ""
                l = l[:m.end()] + " or " + q + n + l[m.end():]
        lines[k] = l
    s = "\n".join(lines)
    p.write_text(s)
print(f"{M}: {done} blocks copied")
