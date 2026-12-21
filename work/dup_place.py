import json, sys
from collections import defaultdict
sys.stdout.reconfigure(encoding="utf-8")
pl = json.load(open("data/places.json", encoding="utf-8"))
def key(n):
    return (len(n), n[1:], n[0])
# 同長度且僅一字之差的地名對
by = defaultdict(list)
for q in pl:
    if q.get("n_events", 0) >= 2:
        by[len(q["name"])].append(q)
pairs = []
for L, qs in by.items():
    names = [q["name"] for q in qs]
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            diff = [(x, y) for x, y in zip(a, b) if x != y]
            if len(diff) == 1:
                qa, qb = qs[i], [q for q in qs if q["name"] == b][0]
                pairs.append((a, qa.get("n_events"), (qa.get("geo") or {}).get("lng"), b, qb.get("n_events"), (qb.get("geo") or {}).get("lng"), diff[0]))
for p in sorted(pairs, key=lambda p: -(p[1] + p[4])):
    print(p)
print("地名總數", len(pl), "| 已定位", sum(1 for q in pl if (q.get("geo") or {}).get("lng") is not None))
