# -*- coding: utf-8 -*-
"""show_entry.py —— 印出指定條（卷條號）的原文與各事件的人物掛接，寫到 work/show_entry.txt
用法：python -I work/show_entry.py WZ099-014 WZ039-038 …"""
import json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
want = set(sys.argv[1:])
persons = {p["id"]: p for p in json.loads((ROOT/"data"/"persons.json").read_text(encoding="utf-8"))}
entries = {}
for line in (ROOT/"data"/"entries.jsonl").read_text(encoding="utf-8").splitlines():
    x = json.loads(line)
    if x["entry_id"] in want:
        entries[x["entry_id"]] = x
L = []
for eid in sys.argv[1:]:
    x = entries.get(eid)
    if not x:
        L.append(f"【{eid}】找不到條")
        continue
    L.append(f"【{eid}】{x['text']}")
for line in (ROOT/"data"/"events.jsonl").read_text(encoding="utf-8").splitlines():
    e = json.loads(line)
    if e["entry_id"] in want:
        L.append(f"   ▷ {e['entry_id']}.{e['k']} ｜{e.get('summary','')}")
        for r, v in e["persons"].items():
            p = persons[r]
            L.append(f"        - {r} {p['name']}〔{p['tag'] or p['disambig']}〕 {v['role']} as=「{v['as']}」title=「{v['title']}」")
L.append("")
(ROOT/"work"/"show_entry.txt").write_text("\n".join(L), encoding="utf-8")
print(len(L))
