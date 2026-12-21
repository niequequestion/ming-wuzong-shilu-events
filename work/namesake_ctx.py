# -*- coding: utf-8 -*-
"""namesake_ctx.py —— 打印某條原文（供同名異人覆核時核對）：python -I work/namesake_ctx.py WZ012-034 [WZ012-035 …]"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
want = set(sys.argv[1:])
for line in (ROOT / "data" / "entries.jsonl").read_text(encoding="utf-8").splitlines():
    x = json.loads(line)
    if x["entry_id"] in want:
        d = x["date"]
        print(f"【{x['entry_id']}】{d.get('era', '')}{d.get('era_year', '')}年{d.get('month', '')}月{d.get('day', '')}日")
        print(x["text"])
        print()
