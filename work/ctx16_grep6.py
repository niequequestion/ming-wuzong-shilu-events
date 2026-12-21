import json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
want = {"WZ146-010","WZ059-035","WZ118-025"}
res = []
for line in (ROOT/"data"/"entries.jsonl").read_text(encoding="utf-8").splitlines():
    x = json.loads(line)
    if x["entry_id"] in want:
        res.append(f"【{x['entry_id']}】{x['date'].get('era','')}{x['date'].get('era_year','')}年{x['date'].get('month','')}月{x['date'].get('day','')}日\n{x['text'][:700]}")
Path("work/conflate_ctx5_16.txt").write_text("\n\n".join(res), encoding="utf-8")
print("ok")
