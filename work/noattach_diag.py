# -*- coding: utf-8 -*-
"""noattach_diag.py —— 查「掛了原文裡並沒有的人物」：事件掛了 X，而 X 的名字和全部別名在該條原文裡都找不到。
python -I work/noattach_diag.py → work/noattach_diag.txt

多數是詞表近似匹配掛錯了人（原文「興王」掛成「永興王」、「寧府」掛成「汝寧府」），或者別名清洗後對不上。
報告裡附上原文中確實出現、而事件沒掛的相近人名（互為子串），供改掛時參考。
"""
import collections
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import s5_merge as M  # noqa: E402

persons = json.loads((ROOT / "data" / "persons.json").read_text(encoding="utf-8"))
events = M.load_jsonl(ROOT / "data" / "events.jsonl")
entries = {x["entry_id"]: x for x in M.load_jsonl(ROOT / "data" / "entries.jsonl")}
prec = {p["id"]: p for p in persons}
forms_of = {p["id"]: {p["name"]} | set(p.get("aliases") or []) for p in persons}
name2pid = {}
for p in persons:
    name2pid.setdefault(p["name"], p["id"])
    for a in p.get("aliases", []):
        if len(a) >= 2:
            name2pid.setdefault(a, p["id"])
names = sorted(name2pid, key=len, reverse=True)

flag = []          # (event, pid, 類別, 說明)
texts = {}
for e in events:
    who = [r for r in list(e["main"]) + list(e["other"]) if not prec[r].get("generic") and prec[r]["type"] != "神祇"]
    if not who:
        continue
    text = texts.setdefault(e["entry_id"], entries[e["entry_id"]]["text"].translate(M.CHAR_FIX))
    linked = set(e["main"]) | set(e["other"])
    for r in who:
        as_ = (e["persons"][r].get("as") or "").strip().translate(M.CHAR_FIX)
        forms = {f.translate(M.CHAR_FIX) for f in forms_of[r]}
        if forms & {as_} or any(f in text for f in forms if len(f) >= 2):
            continue                      # 全名或別名見於原文：正常
        if as_ and as_ in text:
            if len(as_) < 2:
                continue                  # 單名（瑾、芳）：正常
            owner = name2pid.get(as_)
            if owner is not None and owner not in linked and owner != r:
                flag.append((e, r, "B", f"原文稱「{as_}」是 {prec[owner]['name']}（{prec[owner]['type']}）的{name2pid and '名字或別名'}，卻掛了 {prec[r]['name']}"))
            else:
                flag.append((e, r, "C", f"原文稱「{as_}」，不是 {prec[r]['name']} 的已登記寫法"))
        else:
            flag.append((e, r, "A", f"所記稱呼「{as_}」原文裡沒有"))

pairs = collections.Counter()
where = collections.defaultdict(list)
for e, r, kind, why in flag:
    key = (kind, prec[r]["name"], prec[r]["type"], why)
    pairs[key] += 1
    where[key].append(f"{e['entry_id']}.{e['k']}｜{e['summary'][:40]}")

L = [f"掛了而原文無其名的人物：{len(flag)} 處／{len(pairs)} 種",
     "A＝所記稱呼原文裡沒有；B＝原文的稱呼是另一個已登記人物的名字或別名（最可疑）；C＝稱呼見於原文但不是此人的登記寫法"]
for key, n in pairs.most_common():
    L.append(f"[{key[0]}] {key[1]}〔{key[2]}〕×{n}：{key[3]}")
    for w in where[key][:2]:
        L.append("      " + w)
(ROOT / "work" / "noattach_diag.txt").write_text("\n".join(L), encoding="utf-8")
cnt = collections.Counter(k for _, _, k, _ in flag)
print(len(flag), len(pairs), dict(cnt))
