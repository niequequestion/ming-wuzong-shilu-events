import json, sys, glob
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8")
ps = json.load(open("data/persons.json", encoding="utf-8"))
P = {p["name"]: p for p in ps}
kinds = Counter()
rows = []
for fp in sorted(glob.glob("data/review/fix_tasks/juan_*.json")):
    d = json.load(open(fp, encoding="utf-8"))
    if d["juan"] > 30:
        continue
    for e in d["entries"]:
        for k in ("person_candidates", "place_candidates", "unknown_person_candidates", "unknown_place_candidates"):
            for nm in e.get(k) or []:
                kinds[k] += 1
                rows.append((d["juan"], e["entry_id"], k[:6], nm, P.get(nm, {}).get("type", ""), P.get(nm, {}).get("first_juan", ""), P.get(nm, {}).get("n_events", "")))
print(kinds)
for r in rows:
    print(*r, sep=" | ")
