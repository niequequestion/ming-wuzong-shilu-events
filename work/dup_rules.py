# -*- coding: utf-8 -*-
"""dup_rules.py -- 列出 person_overrides.json split_at 裏重複的規則"""
import collections, json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
ov = json.loads((ROOT / "data/review/person_overrides.json").read_text(encoding="utf-8"))
sa = ov["split_at"]
out = []
tot = dup = 0
rd_notes = {(r["name"], r["tag"]): r["note"] for r in ov.get("conflate_redirect") or []}
for name, rules in sa.items():
    rules = rules if isinstance(rules, list) else [rules]
    tot += len(rules)
    c = collections.Counter((tuple(r.get("events") or []), r.get("to"), r.get("to_class"), r.get("to_tag"), r.get("note")) for r in rules)
    for k, n in c.items():
        if n > 1:
            dup += n - 1
            note = (k[4] or "")[:40]
            out.append(f"{name} ×{n} to={k[1]} tag={k[3]} note={note}")
out.append(f"規則總數 {tot}，重複多出來的 {dup}")
pref = collections.Counter((r.get("note") or "")[:4] for rules in sa.values() for r in (rules if isinstance(rules, list) else [rules]))
out.append("note 開頭統計：" + json.dumps(dict(pref), ensure_ascii=False))
(ROOT / "work/dup_rules.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
