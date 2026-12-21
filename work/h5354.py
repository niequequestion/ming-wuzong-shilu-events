import json, sys
sys.stdout.reconfigure(encoding="utf-8")
for j, eid in ((53, "WZ053-008"), (54, "WZ054-048")):
    tk = json.load(open(f"data/review/fix_tasks/juan_{j:03d}.json", encoding="utf-8"))
    fx = json.load(open(f"data/review/fixes/juan_{j:03d}.json", encoding="utf-8"))
    for e in tk["entries"]:
        if e["entry_id"] != eid:
            continue
        print(e["entry_id"], e["person_candidates"], e["place_candidates"], e["unknown_person_candidates"], e["unknown_place_candidates"])
        for ev in e["events"]:
            print("  事件", ev["k"], ev["summary"][:60], ev["main"], ev["other"], ev["places"])
        print("  原文:", e["text"][:400])
        print("  對象:", json.dumps([f for f in fx["fixes"] if f["entry"] == eid], ensure_ascii=False)[:500])
