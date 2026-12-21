# -*- coding: utf-8 -*-
import json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
ov = json.loads((ROOT/"data"/"review"/"person_overrides.json").read_text(encoding="utf-8"))
print("keys:", {k: (len(v) if hasattr(v, "__len__") else v) for k, v in ov.items()})
for nm in sys.argv[1:]:
    print(f"■ {nm}")
    print("  rename:", ov.get("rename", {}).get(nm))
    r = ov.get("split_at", {}).get(nm)
    if r is None:
        print("  split_at: 無")
    else:
        rs = r if isinstance(r, list) else [r]
        for i, x in enumerate(rs):
            print(f"  rule{i}: tag={x.get('tag')} to={x.get('to')} to_class={x.get('to_class')} class={x.get('class')} main={x.get('main')} juans={x.get('juans')} since={x.get('since')} n_ev={len(x.get('events') or [])} note={str(x.get('note'))[:70]}")
    for rd in ov.get("conflate_redirect") or []:
        if rd.get("name") == nm:
            print("  redirect:", rd)
