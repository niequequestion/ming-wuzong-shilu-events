# -*- coding: utf-8 -*-
"""inspect_dup2.py —— 對指定人名（本名或別名），列出全部人物條目及其全部事件（卷、條、稱呼、官銜、摘要），
供判斷是否一人被拆成多號、或事件掛錯了號。
用法：python -I work/inspect_dup2.py 劉麟 杭雄 … → work/inspect_dup2.txt"""
import collections
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import s5_merge as M  # noqa: E402

CAP = 60
NAMES = sys.argv[1:]
persons = json.loads((ROOT / "data" / "persons.json").read_text(encoding="utf-8"))
events = M.load_jsonl(ROOT / "data" / "events.jsonl")
ev_of = collections.defaultdict(list)
for e in events:
    for r in e["persons"]:
        ev_of[r].append(e)


def dstr(e):
    d = e.get("date")
    if isinstance(d, dict):
        return f"{d.get('year', '?')}年{d.get('month', '?')}月"
    return str(d)


L = []
for nm in NAMES:
    ps = [p for p in persons if p["name"] == nm or nm in p["aliases"]]
    if not ps:
        L.append(f"■ {nm}：無此人物")
        continue
    L.append(f"■ {nm}：{len(ps)} 號")
    for p in ps:
        evs = sorted(ev_of[p["id"]], key=lambda e: (e["juan"], e["k"]))
        L.append(f"   {p['id']} {p['display']}〔{p['type']}〕 事件 {p['n_events']} 卷 {p['first_juan']}–{p['last_juan']}"
                 f" 別名 {p['aliases'][:8]}｜{p['note'][:120]}")
        for e in evs[:CAP]:
            v = e["persons"][p["id"]]
            L.append(f"        {e['entry_id']}.{e['k']} {dstr(e)} {v['role']} as=「{v['as']}」title=「{v['title']}」"
                     f"｜{e['summary'][:50]}")
        if len(evs) > CAP:
            L.append(f"        ……另 {len(evs) - CAP} 事件")
(ROOT / "work" / "inspect_dup2.txt").write_text("\n".join(L), encoding="utf-8")
print(len(L))
