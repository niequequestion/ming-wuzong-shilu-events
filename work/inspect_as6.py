# -*- coding: utf-8 -*-
"""inspect_as6.py —— 臨時診斷：事件繫了、而該條原文裡找不到的地名（規範名、別名、去掉末字府州縣衛所關堡後的形式都不在）。
python -I work/inspect_as6.py → work/inspect_as6.txt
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

places = {q["id"]: q for q in json.loads((ROOT / "data" / "places.json").read_text(encoding="utf-8"))}
events = M.load_jsonl(ROOT / "data" / "events.jsonl")
entries = {x["entry_id"]: x for x in M.load_jsonl(ROOT / "data" / "entries.jsonl")}
L = []
TAIL = re.compile(r"(府|州|縣|衛|衞|所|關|堡|城|驛|山|河|橋|閘|陵|苑|倉|鎮|村|島|嶼|口|嶺|關廂)$")
flag = []
cnt = collections.Counter()
for e in events:
    text = entries[e["entry_id"]]["text"].translate(M.CHAR_FIX)
    etext = text[e["span"][0]:e["span"][1]]
    for lid in e["places"]:
        q = places[lid]
        forms = {q["name"].translate(M.CHAR_FIX)} | {a.translate(M.CHAR_FIX) for a in q.get("aliases") or []}
        forms |= {TAIL.sub("", f) for f in list(forms)}
        if any(len(f) >= 2 and f in text for f in forms):
            continue
        core = TAIL.sub("", q["name"].translate(M.CHAR_FIX))
        if core and core[0] in text:
            continue                      # 首字見於原文：多是「蘇、杭等府」「宣大」一類的省稱，不列
        in_span = any(len(f) >= 2 and f in etext for f in forms)
        cnt[(q["name"], "條內他處" if in_span else "全條皆無")] += 1
        flag.append((e, q["name"], in_span))
L.append(f"原文找不到的地名：{len(flag)} 處／{len(cnt)} 種")
for (nm, k), n in cnt.most_common(80):
    L.append(f"  {nm}｜{k}｜{n}")
L.append("")
shown = collections.Counter()
for e, nm, in_span in flag:
    if cnt[(nm, "條內他處" if in_span else "全條皆無")] > 12:
        continue
    shown[nm] += 1
    if shown[nm] > 2:
        continue
    L.append(f"{e['entry_id']}.{e['k']} 卷{e['juan']} 地點={e['place_names']}｜缺={nm}（{'條內他處' if in_span else '全條皆無'}）｜{e['summary'][:60]}")
(ROOT / "work" / "inspect_as6.txt").write_text("\n".join(L), encoding="utf-8")
print(len(flag), len(cnt))
