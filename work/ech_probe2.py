# -*- coding: utf-8 -*-
import re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
src = Path("app/vendor/echarts.min.js").read_text(encoding="utf-8")
out = []
def show(pat, before=200, after=900, n=2):
    for m in list(re.finditer(pat, src))[:n]:
        out.append(f"--- {pat} @ {m.start()}\n" + src[max(0, m.start() - before): m.start() + after])
show(r"prototype\._initEvents=function", 50, 1300, 1)
show(r"prototype\.off=function\(t,e\)\{return this\._messageCenter", 300, 300, 1)
show(r"function \w+\(t,e,n\)\{var i=\"string\"==typeof t\?t:t\.type", 100, 900, 2)
Path("work/ech_probe2.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
