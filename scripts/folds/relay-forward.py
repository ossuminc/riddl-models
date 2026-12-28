#!/usr/bin/env python3
"""A boundary clause relaying a command that declares `yields` must `forward`,
not `send` (`msg-yield-undeclared` otherwise). For each such error riddlc
reports on a model, rewrite `send <b> to outlet` -> `forward <b> to outlet`
in that clause."""
import re,subprocess,sys
from pathlib import Path
ROOT=Path("/Users/reid/Code/ossuminc/riddl-models"); import os; R=os.environ.get("RIDDLC", str(Path.home()/".cache/riddlc/2.9.0/bin/riddlc"))
def entry(d):
    for c in d.glob("*.conf"):
        m=re.search(r'input-file\s*=\s*"([^"]+)"',c.read_text())
        if m: return m.group(1)
for model in sys.argv[1:]:
    d=ROOT/model; e=entry(d)
    p=subprocess.run([R,"--no-ansi-messages","validate",e],cwd=d,capture_output=True,text=True); out=p.stdout+p.stderr
    hits=re.findall(r"^\[error\] \[msg-yield-undeclared\] (\S+?)\((\d+):",out,re.M)
    byfile={}
    for f,ln in hits: byfile.setdefault(f,set()).add(int(ln))
    n=0
    for f,lines in byfile.items():
        fp=(d/e).parent/f; L=fp.read_text().split("\n")
        for ln in lines:
            i=ln  # clause head at ln-1; statements follow until the closing brace
            hb=re.match(r"\s*on (\w+):",L[ln-1]); b=hb.group(1) if hb else None
            fwd=None
            while i<len(L) and not re.match(r"\s*}\s*$",L[i]):
                # only the relayed message itself, and never a deadline send
                # (`send x to outlet O at t` is a new message, not a relay)
                m=re.match(r"(\s*)send (\w+) to outlet (\S+)$",L[i])
                if m and m.group(2)==b:
                    L[i]=f"{m.group(1)}forward {m.group(2)} to outlet {m.group(3)}"; n+=1; fwd=i
                i+=1
            if fwd is not None and fwd!=i-1:   # a forward ends its clause
                L.insert(i-1,L.pop(fwd))
        fp.write_text("\n".join(L))
    p=subprocess.run([R,"--no-ansi-messages","validate",e],cwd=d,capture_output=True,text=True); out=p.stdout+p.stderr
    print(f"{model}: {n} sends -> forwards; errors left: {len(re.findall(r'^\[error\]',out,re.M))}")
