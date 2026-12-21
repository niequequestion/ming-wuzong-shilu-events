# -*- coding: utf-8 -*-
"""inspect_dup.py —— 同名而同類別的人物條目（可能是一人被拆成兩號）：列出各號的卷次、標籤、備註與首幾個事件，供判斷。
python -I work/inspect_dup.py → work/inspect_dup.txt"""
import collections
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import s5_merge as M  # noqa: E402

persons = json.loads((ROOT / "data" / "persons.json").read_text(encoding="utf-8"))
events = M.load_jsonl(ROOT / "data" / "events.jsonl")
prec = {p["id"]: p for p in persons}
ev_of = collections.defaultdict(list)
for e in events:
    for r in e["persons"]:
        ev_of[r].append(e)
by = collections.defaultdict(list)
for p in persons:
    if not p["generic"]:
        by[(p["name"], p["type"])].append(p)
L = []
n = 0
for (nm, tp), ps in sorted(by.items(), key=lambda kv: (kv[0][0], kv[0][1])):
    if len(ps) < 2:
        continue
    n += 1
    L.append(f"■ {nm}〔{tp}〕{len(ps)} 號")
    for p in ps:
        evs = sorted(ev_of[p["id"]], key=lambda e: (e["juan"], e["k"]))
        L.append(f"   {p['id']} {p['display']} 事件 {p['n_events']} 卷 {p['first_juan']}–{p['last_juan']}｜{p['note'][:90]}")
        for e in evs[:3]:
            v = e["persons"][p["id"]]
            L.append(f"        {e['entry_id']}.{e['k']} {v['role']} as=「{v['as']}」title=「{v['title']}」｜{e['summary'][:44]}")
L.insert(0, f"同名同類多號：{n} 組")
(ROOT / "work" / "inspect_dup.txt").write_text("\n".join(L), encoding="utf-8")
print(n, len(L))
