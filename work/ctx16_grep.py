import json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
names = ["舒晟","劉吉","劉繹","劉聰","孫鎮","張璿","安貴榮","張澄","常在","賴鳳"]
pats = {n: re.compile(n) for n in names}
out = []
for line in (ROOT/"data"/"entries.jsonl").read_text(encoding="utf-8").splitlines():
    x = json.loads(line)
    t = x["text"]
    for n, p in pats.items():
        for m in p.finditer(t):
            s = max(0, m.start()-45); e = min(len(t), m.end()+45)
            out.append(f"{n}|{x['entry_id']}|{t[s:e]}")
Path("work/conflate_grep_16.txt").write_text("\n".join(out), encoding="utf-8")
print(len(out))
