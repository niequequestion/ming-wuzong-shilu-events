import json, sys
sys.stdout.reconfigure(encoding="utf-8")
rows = {json.loads(l)["entry_id"]: json.loads(l) for l in open("data/entries.jsonl", encoding="utf-8")}
t = rows["WZ039-039"]["text"]
i = t.find("崇文")
print("WZ039-039:", t[:200])
print("…崇文片段:", t[max(0, i - 50):i + 50])
d = json.load(open("data/review/fixes/juan_039.json", encoding="utf-8"))
print([f for f in d["fixes"] if f["entry"] == "WZ039-039"])
tk = json.load(open("data/review/fix_tasks/juan_040.json", encoding="utf-8"))
for e in tk["entries"]:
    print("卷40 剩餘:", e["entry_id"], e["person_candidates"], e["place_candidates"], e["unknown_person_candidates"], e["unknown_place_candidates"])
    for ev in e["events"]:
        print("   事件:", ev["summary"][:60], ev["main"], ev["other"], ev["places"])
    print("   原文:", e["text"][:300])
