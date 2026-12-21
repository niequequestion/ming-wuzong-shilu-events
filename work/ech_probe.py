# -*- coding: utf-8 -*-
import re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
src = Path("app/vendor/echarts.min.js").read_text(encoding="utf-8")
out = []
def show(pat, w=420, n=3):
    for m in list(re.finditer(pat, src))[:n]:
        out.append(f"--- {pat} @ {m.start()}\n" + src[max(0, m.start() - w): m.start() + w])
show(r"geoRoam\"", 500, 4)
show(r"function \w+\(e,t,n,i,o\)\{var a=n\.zoom", 600, 1)
show(r"updateCenterAndZoom|\.setCenterAndZoom", 500, 3)
show(r"new \w+\(\),this\._messageCenter", 300, 2)
show(r"_messageCenter=", 300, 3)
Path("work/ech_probe.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
