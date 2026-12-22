#!/usr/bin/env python3
"""model-warnings.py <model-dir>...: collect-warnings.py JSONL for just these models
(run with python3 -P)."""
import importlib.util, json, sys, pathlib
ROOT = pathlib.Path("/Users/reid/Code/ossuminc/riddl-models")
spec = importlib.util.spec_from_file_location("cw", ROOT / "scripts/collect-warnings.py")
cw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cw)
want = {str((ROOT / a).resolve()) for a in sys.argv[1:]}
for d, entry in cw.models(include_patterns=False):
    if str(pathlib.Path(d).resolve()) in want:
        for rec in cw.collect(d, entry):
            print(json.dumps(rec))
