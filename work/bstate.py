# -*- coding: utf-8 -*-
"""批次進度登記：python -I work/bstate.py show | set N STATUS | agent N AGENTID | next K"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
FP = Path(__file__).resolve().parent / "batch_state.json"
st = json.loads(FP.read_text(encoding="utf-8"))
cmd = sys.argv[1] if len(sys.argv) > 1 else "show"
if cmd == "show":
    c = Counter(st["volumes"].values())
    run = sorted(int(k) for k, v in st["volumes"].items() if v in ("extracting", "fixing"))
    print(dict(c), "| 進行中:", run)
elif cmd == "set":
    st["volumes"][sys.argv[2]] = sys.argv[3]
    FP.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
elif cmd == "agent":
    st["agents"][sys.argv[2]] = sys.argv[3]
    FP.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
elif cmd == "next":       # 接下來 K 個待抽取的卷
    k = int(sys.argv[2])
    print([int(v) for v, s in sorted(st["volumes"].items(), key=lambda x: int(x[0])) if s == "pending"][:k])
elif cmd == "mark":
    # mark extracting 6 7 8 …
    for v in sys.argv[3:]:
        st["volumes"][v] = sys.argv[2]
    FP.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
