# -*- coding: utf-8 -*-
"""inspect_as.py —— 臨時診斷：事件掛的人物，所記稱呼 as 在該條原文裡找不到的，按人物統計並列出。
python -I work/inspect_as.py → work/inspect_as.txt
"""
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
entries = {x["entry_id"]: x for x in M.load_jsonl(ROOT / "data" / "entries.jsonl")}
prec = {p["id"]: p for p in persons}
forms_of = {p["id"]: {p["name"]} | set(p.get("aliases") or []) for p in persons}

L = []
cnt = collections.Counter()
flag = []
for e in events:
    text = entries[e["entry_id"]]["text"].translate(M.CHAR_FIX)
    for r in list(e["main"]) + list(e["other"]):
        p = prec[r]
        as_ = (e["persons"][r].get("as") or "").strip().translate(M.CHAR_FIX)
        if not as_:
            cnt[(p["name"], "空")] += 1
            continue
        if as_ in text:
            cnt[(p["name"], "稱呼在原文")] += 1
            continue
        forms = {f.translate(M.CHAR_FIX) for f in forms_of[r]}
        named = any(f in text for f in forms if len(f) >= 2)
        cnt[(p["name"], "名字在原文" if named else "名字也不在")] += 1
        flag.append((p["name"], p["type"], as_, named, e))

L.append(f"稱呼不在原文：{len(flag)} 處；as 為空：{sum(n for (nm, k), n in cnt.items() if k == '空')} 處")
by = collections.Counter((nm, k) for nm, k in cnt if k != "稱呼在原文")
for (nm, k), n in sorted(by.items(), key=lambda x: -x[1]):
    L.append(f"  {nm}｜{k}｜{n}")
L.append("")
for nm, tp, as_, named, e in flag:
    L.append(f"{e['entry_id']}.{e['k']} {nm}〔{tp}〕as=「{as_}」 名字在原文={named}｜{e['summary'][:34]}")

L.append("")
L.append("===== 卷七十九 WZ079-007 =====")
en = entries["WZ079-007"]
L.append(en["text"])
for e in events:
    if e["entry_id"] == "WZ079-007":
        L.append(M.json.dumps(e, ensure_ascii=False))
L.append("===== 卷一 WZ001-010 =====")
en = entries["WZ001-010"]
L.append(en["text"])
for e in events:
    if e["entry_id"] == "WZ001-010":
        L.append(M.json.dumps(e, ensure_ascii=False))
L.append("===== 朱厚照、朱瞻基、朱見深 人物表 =====")
for p in persons:
    if p["name"] in ("朱厚照", "朱瞻基", "朱見深"):
        L.append(M.json.dumps(p, ensure_ascii=False))
L.append("===== 神祇 =====")
for p in persons:
    if p["type"] == "神祇":
        L.append(M.json.dumps(p, ensure_ascii=False))
(ROOT / "work" / "inspect_as.txt").write_text("\n".join(L), encoding="utf-8")
print(len(flag), sum(by.values()))
