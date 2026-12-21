import json, sys
sys.stdout.reconfigure(encoding="utf-8")
fp = "data/review/fixes/juan_050.json"
d = json.load(open(fp, encoding="utf-8"))
if not any(f["entry"] == "WZ050-032" for f in d["fixes"]):
    d["fixes"].append({"entry": "WZ050-032", "skip_candidates": ["趙宗"], "note": "「趙宗」係「獻縣知縣趙宗武」名字截字，其人已列 main，非另一人"})
json.dump(d, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
fp = "data/review/fixes/juan_048.json"
d = json.load(open(fp, encoding="utf-8"))
for f in d["fixes"]:
    if f["entry"] == "WZ048-036":
        if "陽曲王" not in f["skip_candidates"]:
            f["skip_candidates"].append("陽曲王")
        f["note"] = f["note"].rstrip("。") + "；「陽曲王」見於「陽曲王府故鎮國將軍鍾鏌」，係鍾鏌所屬宗支府第之名，陽曲王其人未與本條之事，不補"
json.dump(d, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
tk = json.load(open("data/review/fix_tasks/juan_049.json", encoding="utf-8"))
for e in tk["entries"]:
    print(e["entry_id"], e["person_candidates"], e["place_candidates"], e["unknown_person_candidates"], e["unknown_place_candidates"])
    for ev in e["events"]:
        print("  事件", ev["k"], ev["summary"][:60], ev["main"], ev["other"], ev["places"])
    print("  原文:", e["text"][:400])
fx = json.load(open("data/review/fixes/juan_049.json", encoding="utf-8"))
print("  已有對象:", [f for f in fx["fixes"] if f["entry"] in {e["entry_id"] for e in tk["entries"]}])
