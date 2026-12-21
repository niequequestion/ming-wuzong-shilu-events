import json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
want = {"WZ027-013","WZ034-034"}
res = []
for line in (ROOT/"data"/"entries.jsonl").read_text(encoding="utf-8").splitlines():
    x = json.loads(line)
    if x["entry_id"] in want:
        res.append(f"【{x['entry_id']}】{x['date'].get('era','')}{x['date'].get('era_year','')}年{x['date'].get('month','')}月{x['date'].get('day','')}日\n{x['text']}")
for name in ["仲本","王桓"]:
    p = re.compile(name)
    for line in (ROOT/"data"/"entries.jsonl").read_text(encoding="utf-8").splitlines():
        x = json.loads(line)
        for m in p.finditer(x["text"]):
            s = max(0, m.start()-40); e = min(len(x["text"]), m.end()+40)
            res.append(f"{name}|{x['entry_id']}|{x['text'][s:e]}")
Path("work/conflate_ctx4_16.txt").write_text("\n\n".join(res), encoding="utf-8")
print("ok")
