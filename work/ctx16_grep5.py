import json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
for name in ["唐錦"]:
    p = re.compile(name)
    for line in (ROOT/"data"/"entries.jsonl").read_text(encoding="utf-8").splitlines():
        x = json.loads(line)
        for m in p.finditer(x["text"]):
            s = max(0, m.start()-40); e = min(len(x["text"]), m.end()+40)
            print(f"{name}|{x['entry_id']}|{x['text'][s:e]}")
