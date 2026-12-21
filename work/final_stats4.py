# -*- coding: utf-8 -*-
import json, sys, collections
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
jl = lambda fp: [json.loads(l) for l in fp.read_text(encoding="utf-8").splitlines() if l.strip()]
entries = jl(ROOT / "data/entries.jsonl"); events = jl(ROOT / "data/events.jsonl")
has = collections.Counter(e["entry_id"] for e in events)
out = []
front = [e for e in entries if e["date"].get("precision") == "none"]
out.append("無日期的條：" + str([(e["entry_id"], e["text"][:12] if isinstance(e.get("text"), str) else "") for e in front]))
miss = [e for e in entries if e["entry_id"] not in has and e["date"].get("precision") != "none"]
out.append("無事件的卷身條：" + str(len(miss)) + " " + str([(e["entry_id"], e["juan"], (e.get("text") or "")[:40]) for e in miss]))
extra = [k for k in has if k not in {e["entry_id"] for e in entries}]
out.append("事件指向不存在的條：" + str(extra[:10]))
# 事件所屬條與事件記錄的 juan 是否一致
ej = {e["entry_id"]: e["juan"] for e in entries}
bad = [(e["event_id"], e["entry_id"], e["juan"], ej.get(e["entry_id"])) for e in events if ej.get(e["entry_id"]) != e["juan"]]
out.append("事件 juan 與條 juan 不一致：" + str(len(bad)) + " " + str(bad[:5]))
# 每卷事件數
pc = collections.Counter(e["juan"] for e in events)
out.append("每卷事件數 最少/最多：" + str(min(pc.items(), key=lambda x: x[1])) + " " + str(max(pc.items(), key=lambda x: x[1])) + " 卷數 " + str(len(pc)))
# 子類
st = collections.Counter((e["type"], e.get("subtype")) for e in events)
out.append("子類總數 " + str(len(st)) + " 前 30 " + str(st.most_common(30)))
# 人物 display 含泛稱
ps = json.loads((ROOT / "data/persons.json").read_text(encoding="utf-8"))
pv = list(ps.values()) if isinstance(ps, dict) else ps
gen = collections.Counter(p["name"] for p in pv if p.get("generic"))
out.append("泛稱前 15 " + str(gen.most_common(15)))
out.append("皇帝類人物 " + str([p["display"] for p in pv if p.get("type") == "皇帝"]))
out.append("神祇先賢 " + str([p["display"] for p in pv if p.get("type") in ("神祇", "先賢")]))
(ROOT / "work/final_stats4.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
