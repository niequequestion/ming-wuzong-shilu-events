# -*- coding: utf-8 -*-
import json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
ids = {"E000769","E011107","E001160","E011169","E007318","E009192","E001089","E003834","E003871","E002158","E012285","E000892","E003188","E004340","E010541","E010779","E008247","E008548","E012611","E003563"}
out = []
ex = None; ex_p = None
ps = json.loads((ROOT / "data/persons.json").read_text(encoding="utf-8"))
pv = list(ps.values()) if isinstance(ps, dict) else ps
pmap = {p["id"]: p for p in pv}
for l in (ROOT / "data/events.jsonl").read_text(encoding="utf-8").splitlines():
    e = json.loads(l)
    if e["event_id"] in ids:
        out.append(f'{e["event_id"]} {e["entry_id"]} 卷{e["juan"]} {e["date"]["era"]}{e["date"]["era_year"]}年{e["date"]["month"]}月{e["date"]["ganzhi"]} {e["type"]}/{e["subtype"]} | {e["summary"]}')
    if e["event_id"] == "E000122":
        ex = e
out.append("E000122: " + json.dumps(ex, ensure_ascii=False))
out.append("劉麟 各號: " + str([(p["id"], p["display"], p.get("type"), p.get("n_events")) for p in pv if p["name"] == "劉麟"])); p = next(p for p in pv if p["name"] == "劉麟" and p.get("type") == "文官")
out.append("劉麟: " + json.dumps(p, ensure_ascii=False)[:1500])
pl = json.loads((ROOT / "data/places.json").read_text(encoding="utf-8"))
plv = list(pl.values()) if isinstance(pl, dict) else pl
out.append("L00120: " + json.dumps(next(x for x in plv if x["id"] == "L00120"), ensure_ascii=False))
out.append("unlocated 樣本: " + json.dumps(next(x for x in plv if not x.get("geo")), ensure_ascii=False))
(ROOT / "work/final_stats6.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
