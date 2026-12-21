import json, sys, glob
sys.stdout.reconfigure(encoding="utf-8")
ps = json.load(open("data/persons.json", encoding="utf-8"))
P = {p["name"]: p for p in ps}
names = ["崇文", "李文", "唐錦", "陳言", "廣武", "于成", "黃華", "黃昌", "李永", "王景", "史文", "白金", "田正", "王英", "王鑑", "汪妃", "何綸", "熊傑", "于英", "黃中", "趙文", "李良", "王金", "安宗", "李情", "朱德", "王本", "陳善", "史春", "徐永", "萬安", "李浩", "王泰", "王潮", "江潮", "杜甫", "張龍", "李經"]
ex = {}
for fp in glob.glob("data/extracted/juan_*.json"):
    if fp.endswith(".status.json"): continue
    d = json.load(open(fp, encoding="utf-8"))
    for eid, r in d["entries"].items():
        for k, ev in enumerate(r["events"], 1):
            for slot in ("main", "other"):
                for q in ev[slot]:
                    if q["name"] in names:
                        ex.setdefault(q["name"], []).append((d["juan"], eid, k, slot, q.get("as"), q.get("title"), ev.get("subtype", "")[:30]))
rows = {json.loads(l)["entry_id"]: json.loads(l) for l in open("data/entries.jsonl", encoding="utf-8")}
for n in names:
    p = P.get(n)
    print(f"== {n} | type={p.get('type') if p else None} n_events={p.get('n_events') if p else None} | 事件：{ex.get(n, [])[:3]}")
    for (j, eid, k, slot, a, t, st) in ex.get(n, [])[:2]:
        t2 = rows[eid]["text"]; i = t2.find(n)
        print("    …" + t2[max(0, i - 40):i + 40] + "…")
