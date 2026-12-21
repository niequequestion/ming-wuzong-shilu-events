import json, sys
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8")
evs = [json.loads(l) for l in open("data/events.jsonl", encoding="utf-8")]
ps = {p["id"]: p for p in json.load(open("data/persons.json", encoding="utf-8"))}
rows = {json.loads(l)["entry_id"]: json.loads(l) for l in open("data/entries.jsonl", encoding="utf-8")}
for p in ps.values():
    if "太皇太后" in p["name"]:
        print(p["id"], p["name"], p.get("type"), "事件", p.get("n_events"), "卷", p.get("first_juan"), "-", p.get("last_juan"), "| 別名", p.get("aliases"), "|", (p.get("note") or "")[:120])
c = Counter()
bad = []
for e in evs:
    for r in e["main"] + e["other"]:
        nm = ps[r]["name"]
        if "太皇太后" in nm:
            t = rows[e["entry_id"]]["text"]
            key = (nm, "原文有孝肅" if "孝肅" in t else ("原文有孝貞" if "孝貞" in t else "原文僅稱太皇太后等"))
            c[key] += 1
            if nm == "孝肅太皇太后" and "孝肅" not in t:
                bad.append((e["juan"], e["entry_id"], e["k"], e["persons"][r].get("as"), e["summary"][:40]))
for k, v in sorted(c.items(), key=lambda kv: str(kv[0])):
    print(v, k)
print("正德各卷掛孝肅而原文無孝肅二字的事件：", len(bad))
for b in bad:
    print(b)
