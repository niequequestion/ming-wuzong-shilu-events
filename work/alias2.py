import json, sys
sys.stdout.reconfigure(encoding="utf-8")
ps = json.load(open("data/persons.json", encoding="utf-8"))
for p in ps:
    if p["name"] in ("鍾鉻", "楊淳", "韓允亨", "吳世忠", "塔卜歹", "陳鳳翔", "惠王", "安王", "表桗", "楚王", "孔子", "太倉之神"):
        print(json.dumps({k: p[k] for k in ("id", "name", "type", "aliases", "note", "first_juan", "last_juan", "n_events")}, ensure_ascii=False))
evs = [json.loads(l) for l in open("data/events.jsonl", encoding="utf-8")]
P = {p["id"]: p for p in ps}
deity = sorted({P[r]["name"] for e in evs for r in e["main"] + e["other"] if any(k in P[r]["name"] for k in ("之神", "神", "后土", "城隍", "真武", "關王", "關帝", "龍王", "東嶽", "嶽"))})
print("名稱含神祇字樣的人物：", deity)
