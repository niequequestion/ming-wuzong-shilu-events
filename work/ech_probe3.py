# -*- coding: utf-8 -*-
import re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
src = Path("app/vendor/echarts.min.js").read_text(encoding="utf-8")
out = []
def show(pat, before=200, after=1200, n=2):
    ms = list(re.finditer(pat, src))
    out.append(f"### {pat}: {len(ms)} 處")
    for m in ms[:n]:
        out.append(f"--- @ {m.start()}\n" + src[max(0, m.start() - before): m.start() + after])
show(r"zoomOnMouseWheel", 300, 1500, 3)
show(r"\"mousewheel\"", 400, 400, 4)
Path("work/ech_probe3.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
