import json, sys
from collections import defaultdict, Counter
sys.stdout.reconfigure(encoding="utf-8")
pl = json.load(open("data/places.json", encoding="utf-8"))
by = defaultdict(list)
for q in pl:
    if q.get("n_events", 0) >= 5:
        by[len(q["name"])].append(q)
rows = []
var = Counter()
for L, qs in by.items():
    for i, qa in enumerate(qs):
        for qb in qs[i + 1:]:
            a, b = qa["name"], qb["name"]
            diff = [(x, y) for x, y in zip(a, b) if x != y]
            if len(diff) == 1:
                var[tuple(sorted(diff[0]))] += 1
                rows.append((qa["n_events"] + qb["n_events"], a, qa["n_events"], (qa.get("geo") or {}).get("lng"), b, qb["n_events"], (qb.get("geo") or {}).get("lng")))
for r in sorted(rows, reverse=True)[:70]:
    print(r)
print("常見的一字之差：", var.most_common(40))
