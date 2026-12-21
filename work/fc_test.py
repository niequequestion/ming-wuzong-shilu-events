import json, sys
sys.stdout.reconfigure(encoding="utf-8")
x = json.load(open("data/extracted/juan_008.json", encoding="utf-8"))
w = json.load(open("work/juan_008.json", encoding="utf-8"))
d = json.load(open("data/review/fixes/juan_008.json", encoding="utf-8"))
print("work keys:", list(w.keys()))
ents = w["entries"]
e0 = ents[0] if isinstance(ents, list) else next(iter(ents.values()))
print("entry keys:", list(e0.keys()) if isinstance(e0, dict) else type(e0))
if isinstance(ents, dict):
    ent = ents
else:
    k = "id" if "id" in e0 else ("eid" if "eid" in e0 else None)
    ent = {e[k]: e for e in ents}
fx = {f["entry"]: f for f in d["fixes"]}
for eid in ("WZ008-030", "WZ008-061", "WZ008-084"):
    e = ent.get(eid)
    print("==", eid)
    print(json.dumps(fx.get(eid), ensure_ascii=False)[:1200])
    t = e.get("text", "") if isinstance(e, dict) else ""
    for kw in ("孔子", "睦㰂", "恭讓章皇后"):
        i = t.find(kw)
        if i >= 0:
            print("  …" + t[max(0, i - 80):i + 80] + "…")
    print("  事件人物:", [(p["name"], p.get("title")) for ev in x["entries"][eid]["events"] for p in ev["main"] + ev["other"]][:14])
print("person_types:", w.get("person_types"))
print("known_persons 樣例:", json.dumps(w["known_persons"][:2], ensure_ascii=False))
