import json, sys, glob
sys.stdout.reconfigure(encoding="utf-8")
emp = []
for fp in sorted(glob.glob("work/juan_[0-9][0-9][0-9].json")):
    d = json.load(open(fp, encoding="utf-8"))
    ents = d["entries"].values() if isinstance(d["entries"], dict) else d["entries"]
    for e in ents:
        if not isinstance(e, dict):
            print("非字典條目：", fp, type(e)); continue
        ss = e.get("sents") or []
        txt = [ (s.get("text", "") if isinstance(s, dict) else str(s)) for s in ss ]
        if not any(t.strip() for t in txt):
            emp.append((e["id"], e["kind"], (e.get("head") or "")[:40], len(ss)))
print("全書空條：", len(emp))
print(emp[:80])
rows = [json.loads(l) for l in open("data/entries.jsonl", encoding="utf-8")]
r = [x for x in rows if x["entry_id"] == "WZ060-045"][0]
print({k: r[k] for k in r if k not in ("text",)}, "| text=", repr(r["text"]))
i = [k for k, x in enumerate(rows) if x["entry_id"] == "WZ060-045"][0]
print("前一條:", rows[i-1]["entry_id"], rows[i-1]["text"][-60:])
print("後一條:", rows[i+1]["entry_id"], rows[i+1]["text"][:60])
