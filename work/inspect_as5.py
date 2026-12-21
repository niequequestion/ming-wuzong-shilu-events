# -*- coding: utf-8 -*-
"""inspect_as5.py —— 臨時診斷：
① 卷七十二 WZ072-005 的抽取原稿與補標對象；
② 卷七十九、卷七十二補標文件的結構（鍵、末尾對象）；
③ 人物表裡的名稱含「社」「稷」者；
④ 原文含「朱壽」的條：掛了誰。
python -I work/inspect_as5.py → work/inspect_as5.txt
"""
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
L = []

L.append("===== ① 卷七十二 WZ072-005 =====")
d = json.loads((ROOT / "data" / "extracted" / "juan_072.json").read_text(encoding="utf-8"))
L.append(M.json.dumps(d["entries"]["WZ072-005"], ensure_ascii=False)[:1500])
fx = json.loads((ROOT / "data" / "review" / "fixes" / "juan_072.json").read_text(encoding="utf-8"))
for f in fx["fixes"]:
    if f.get("entry") == "WZ072-005":
        L.append("補標對象：" + M.json.dumps(f, ensure_ascii=False)[:1500])
for n in ("吳江", "王錦", "狄公唐", "楊繼宗"):
    for p in persons:
        if p["name"] == n:
            L.append(f"  {p['id']} {p['display']}〔{p['type']}〕事件 {p['n_events']} 卷 {p['first_juan']}–{p['last_juan']}｜{(p['note'] or '')[:80]}")

L.append("")
L.append("===== ② 補標文件結構 =====")
for j in ("079", "072", "031"):
    fp = ROOT / "data" / "review" / "fixes" / f"juan_{j}.json"
    s = fp.read_text(encoding="utf-8")
    dd = json.loads(s)
    L.append(f"juan_{j}: 鍵 {list(dd)}；對象 {len(dd['fixes'])}；末尾字節 {s[-12:]!r}；末對象 {M.json.dumps(dd['fixes'][-1], ensure_ascii=False)[:200]}")
    ids = [f.get("entry") for f in dd["fixes"]]
    L.append(f"   含 WZ079-007／WZ072-005：{'WZ079-007' in ids} {'WZ072-005' in ids}；是否有 event 鍵的對象數 {sum(1 for f in dd['fixes'] if 'event' in f)}")

L.append("")
L.append("===== ③ 名稱含社稷者 =====")
for p in persons:
    if "社" in p["name"] or "稷" in p["name"]:
        L.append(f"{p['id']} {p['display']}〔{p['type']}〕事件 {p['n_events']}｜{(p['note'] or '')[:60]}")

L.append("")
L.append("===== ④ 原文含朱壽的條 =====")
for eid in sorted(entries):
    t = entries[eid]["text"].translate(M.CHAR_FIX)
    if "朱壽" in t:
        who = []
        for e in events:
            if e["entry_id"] == eid:
                who.append(f"事件{e['k']}：" + "、".join(f"{prec[r]['name']}({v['as']})" for r, v in e["persons"].items() if r == "P009914" or prec[r]["name"] == "朱壽"))
        i = t.find("朱壽")
        L.append(f"{eid} 卷{entries[eid]['juan']}｜…{t[max(0, i - 14):i + 10]}…｜{'；'.join(who)}")
(ROOT / "work" / "inspect_as5.txt").write_text("\n".join(L), encoding="utf-8")
print("ok", len(L))
