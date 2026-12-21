import json, sys
from collections import Counter, defaultdict
sys.stdout.reconfigure(encoding="utf-8")
ps = json.load(open("data/persons.json", encoding="utf-8"))
cnt = Counter()
for p in ps:
    for a in set(p.get("aliases") or []):
        cnt[a] += 1
shared = [(a, c) for a, c in cnt.most_common() if c >= 3]
print("別名總數", len(cnt), "| 被≥3人共用的別名數", len(shared))
print("共用最多的 80 個：", "、".join(f"{a}({c})" for a, c in shared[:80]))
# 不含本人姓名任何字的別樣別名
odd = Counter()
for p in ps:
    n = p["name"]
    for a in set(p.get("aliases") or []):
        if len(a) >= 2 and not any(ch in a for ch in n):
            odd[a] += 1
print("不含本人名字的別名數", len(odd))
print(" ".join(f"{a}" for a, c in odd.most_common(200)))
