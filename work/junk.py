import json, sys
sys.stdout.reconfigure(encoding="utf-8")
rows = [json.loads(l) for l in open("data/entries.jsonl", encoding="utf-8")]
ps = json.load(open("data/persons.json", encoding="utf-8"))
idx = {}
for r in rows:
    for c in set(r["text"]):
        idx.setdefault(c, []).append(r["text"])
def freq(n):
    return sum(1 for t in idx.get(n[0], []) if n in t)
out = []
for p in ps:
    out.append((freq(p["name"]), p["n_events"], p["name"], p.get("type", ""), p.get("generic", False)))
sus = sorted([o for o in out if o[0] >= 10 and o[1] <= 2], reverse=True)
print("人物數", len(ps))
print("出現≥10條而事件≤2 的『人物』：", len(sus))
print("、".join(f"{n}({f}/{e})" for f, e, n, t, g in sus[:200]))
mid = sorted([o for o in out if 5 <= o[0] <= 9 and o[1] <= 2], reverse=True)
print("出現 5–9 條而事件≤2：", len(mid))
print("、".join(f"{n}({f}/{e})" for f, e, n, t, g in mid[:120]))
