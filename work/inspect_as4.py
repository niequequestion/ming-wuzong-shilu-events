# -*- coding: utf-8 -*-
"""inspect_as4.py —— 臨時診斷：
① 8 處未掛神祇的條，補標文件裡有沒有相關裁定；
② 人物表裡的神祇類與形似神祇而歸別類的名字；
③ 興王、興獻王、獻皇帝 等條目；
④ 朱厚照的 as 取值分布、別名滿 12 個而被截斷的人物。
python -I work/inspect_as4.py → work/inspect_as4.txt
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
ov = json.loads((ROOT / "data" / "review" / "person_overrides.json").read_text(encoding="utf-8"))
L = []

L.append("===== ① 補標文件裡關於神祇的裁定 =====")
for fp in sorted((ROOT / "data" / "review" / "fixes").glob("juan_*.json")):
    d = json.loads(fp.read_text(encoding="utf-8"))
    for f in d.get("fixes", []):
        s = M.json.dumps(f, ensure_ascii=False)
        if re.search("之神|神祇|后土|社稷|城隍|太歲|旗纛", s):
            L.append(f"{fp.name} {s[:420]}")

L.append("")
L.append("===== ② 神祇類與形似神祇者 =====")
for p in persons:
    if p["type"] == "神祇" or re.search(r"神$|上帝|后土|社稷|城隍|真武|東嶽|東岳|龍王|關王|關帝|文昌|魁星|觀音|天妃|菩薩|天妃|真君|靈官", p["name"]):
        L.append(f"{p['id']} {p['display']}〔{p['type']}〕事件 {p['n_events']}｜{(p['note'] or '')[:50]}")
L.append("set_type 裡的神祇：" + "、".join(k for k, v in (ov.get("set_type") or {}).items() if v == "神祇"))

L.append("")
L.append("===== ③ 興王、獻皇帝 =====")
for p in persons:
    if re.search(r"興王|興獻|獻皇|祐杬", p["name"]) or any(re.search(r"興王|興獻|獻皇|祐杬", a) for a in p["aliases"]):
        L.append(f"{p['id']} {p['display']}〔{p['type']}〕事件 {p['n_events']} 卷 {p['first_juan']}–{p['last_juan']}｜別名：{'、'.join(p['aliases'])}")

L.append("")
L.append("===== ④ 朱厚照 as 分布 =====")
c = collections.Counter()
for e in events:
    for r, v in e["persons"].items():
        if r == "P009914":
            c[(v.get("as") or "").translate(M.CHAR_FIX)] += 1
L.append("、".join(f"{k or '（空）'}×{n}" for k, n in c.most_common()))
L.append("別名滿 12 個的人物：" + "；".join(f"{p['display']}（{len(p['aliases'])}）" for p in persons if len(p["aliases"]) >= 12))
(ROOT / "work" / "inspect_as4.txt").write_text("\n".join(L), encoding="utf-8")
print("ok", len(L))
