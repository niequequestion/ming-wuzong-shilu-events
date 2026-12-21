import json, sys, re
sys.stdout.reconfigure(encoding="utf-8")
rows = [json.loads(l) for l in open("data/entries.jsonl", encoding="utf-8")]
n = 0
for r in rows:
    if int(r["juan"]) > 40: break
    t = r["text"]
    if "睦㰂" in t or "周王" in t or "朝堈" in t:
        d = r["date"]
        print(r["entry_id"], d.get("era"), d.get("year"), d.get("month"), "|", t[:150].replace("\n", " "))
        n += 1
        if n >= 40: break
