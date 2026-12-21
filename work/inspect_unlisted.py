# -*- coding: utf-8 -*-
"""inspect_unlisted.py —— 「同名併人覆核」裁定為 mixed 的人物：該姓名所有裁定各組事件清單之外、仍掛在該姓名各號上的事件
（覆核員漏列的事件會默認留在原號，可能掛錯）。→ work/inspect_unlisted.txt"""
import collections, json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
persons = json.loads((ROOT/"data"/"persons.json").read_text(encoding="utf-8"))
events = json.loads("[" + ",".join((ROOT/"data"/"events.jsonl").read_text(encoding="utf-8").splitlines()) + "]")
pid_of = collections.defaultdict(list)
for p in persons:
    pid_of[p["name"]].append(p["id"])
tag_of = {p["id"]: (p["tag"] or p["disambig"]) for p in persons}
ev_of = collections.defaultdict(dict)
for e in events:
    for r, v in e["persons"].items():
        ev_of[r][f"{e['entry_id']}.{e['k']}"] = (e, v)
U = collections.defaultdict(set)          # 每個姓名：全部裁定各組的事件並集
for fp in sorted((ROOT/"data"/"review"/"conflate_review").glob("out_*.json")):
    for it in json.loads(fp.read_text(encoding="utf-8")):
        if it.get("verdict") == "mixed" and it.get("groups"):
            U[it["name"]] |= {x for g in it["groups"] for x in (g.get("evs") or [])}
L, n = [], 0
for name in sorted(U):
    for pid in pid_of.get(name, []):
        for k, (e, v) in sorted(ev_of[pid].items()):
            if k not in U[name]:
                n += 1
                L.append(f"{name}〔{tag_of[pid]}〕{pid} {k} 卷{e['juan']} {v['role']} as=「{v['as']}」title=「{v['title']}」｜{e['summary'][:40]}")
L.insert(0, f"覆核各組清單之外、仍掛在該姓名各號上的事件：{n}")
(ROOT/"work"/"inspect_unlisted.txt").write_text("\n".join(L), encoding="utf-8")
print(n)
