import json, sys, glob
sys.stdout.reconfigure(encoding="utf-8")
tot = {}
for fp in glob.glob("data/review/fix_tasks/juan_*.json"):
    try:
        d = json.load(open(fp, encoding="utf-8"))
    except ValueError:
        continue
    tot[int(d["juan"])] = d["n_entries"]
print("任務清單合計條數:", sum(tot.values()), "| 有任務的卷數:", len(tot))
print(sorted(tot.items()))
s = json.load(open("data/reports/coverage_summary.json", encoding="utf-8"))
c5, c6 = s["checks"]["5_person"], s["checks"]["6_place"]
print("人物候選條:", c5.get("candidate_entries"), "未決:", c5.get("unresolved_entries"), c5.get("unknown_unresolved_entries"), "| 人物數:", c5.get("persons"))
print("地名候選條:", c6.get("candidate_entries"), "未決:", c6.get("unresolved_entries"), c6.get("unknown_unresolved_entries"), "| 地名數:", c6.get("places"), "已定位:", c6.get("located"))
