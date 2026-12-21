import json, sys
sys.stdout.reconfigure(encoding="utf-8")
fp = "data/review/fixes/juan_040.json"
d = json.load(open(fp, encoding="utf-8"))
for f in d["fixes"]:
    if f["entry"] == "WZ040-003":
        f.setdefault("skip_candidates", [])
        if "華陽王" not in f["skip_candidates"]:
            f["skip_candidates"].append("華陽王")
        f["note"] += "；候選「華陽王」即本條已掛之賓泟（同一人另一爵號號），不另補"
json.dump(d, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
evs = [json.loads(l) for l in open("data/events.jsonl", encoding="utf-8")]
ps = {p["id"]: p for p in json.load(open("data/persons.json", encoding="utf-8"))}
for e in evs:
    names = [ps[r]["name"] for r in e["main"] + e["other"]]
    if "華陽王" in names:
        print(e["event_id"], names, e["summary"][:50])
