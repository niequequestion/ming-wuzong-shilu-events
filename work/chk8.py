import json, sys
sys.stdout.reconfigure(encoding="utf-8")
d = json.load(open("data/review/fixes/juan_008.json", encoding="utf-8"))
x = json.load(open("data/extracted/juan_008.json", encoding="utf-8"))
w = json.load(open("work/juan_008.json", encoding="utf-8"))
known = {p["name"] for p in w["known_persons"]} | {p["name"] for r in x["entries"].values() for p in r.get("persons_new", [])}
reg = {}
for f in d["fixes"]:
    for q in f.get("persons_new") or []:
        reg.setdefault(q["name"], []).append(f["entry"])
for f in d["fixes"]:
    for k in ("add_main", "add_other"):
        for p in f.get(k) or []:
            if p["name"] not in known:
                print(f["entry"], k, p["name"], "| 已在詞表/已有登記:", p["name"] in known, "| persons_new 登記於:", reg.get(p["name"]))
print("len fixes", len(d["fixes"]), "known", len(known))
