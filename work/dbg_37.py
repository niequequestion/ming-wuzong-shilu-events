# -*- coding: utf-8 -*-
"""dbg_37.py —— 查 WZ037-040 為何冒出候選「見瀟」。→ work/dbg_37.txt"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import s6_check_coverage as S6  # noqa: E402

persons = json.loads((ROOT / "data" / "persons.json").read_text(encoding="utf-8"))
entries = {x["entry_id"]: x for x in (lambda fp: [json.loads(l) for l in open(fp, encoding="utf-8")])(ROOT / "data" / "entries.jsonl")}
events = [json.loads(l) for l in open(ROOT / "data" / "events.jsonl", encoding="utf-8")]
prec = {p["id"]: p for p in persons}
L = []
for p in persons:
    if p["name"] in ("見瀟", "見潚", "厚烇") or any(a in ("見瀟", "見潚", "厚烇", "荊庶人見潚") for a in p["aliases"]):
        L.append(f"{p['id']} {p['name']}〔{p['type']}〕事件 {p['n_events']}｜別名 {p['aliases']}｜{p['note'][:80]}")
text = entries["WZ037-040"]["text"]
L.append(text)
linked = set()
for e in events:
    if e["entry_id"] == "WZ037-040":
        L.append(f"事件{e['k']} main={[prec[r]['name'] for r in e['main']]} other={[prec[r]['name'] for r in e['other']]}")
        linked |= set(e["main"]) | set(e["other"])
for nm in sorted({p["name"] for p in persons} | {a for p in persons for a in p["aliases"]}, key=len, reverse=True):
    for m in re.finditer(re.escape(nm), text):
        owner = next((p for p in persons if p["name"] == nm or nm in p["aliases"]), None)
        L.append(f"出現「{nm}」@{m.start()}-{m.end()} → {owner['id'] if owner else None} {owner['name'] if owner else ''} linked={owner['id'] in linked if owner else None}")
(ROOT / "work" / "dbg_37.txt").write_text("\n".join(L), encoding="utf-8")
print("ok")
