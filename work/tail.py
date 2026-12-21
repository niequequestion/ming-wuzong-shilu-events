# -*- coding: utf-8 -*-
"""tail.py —— 把日誌尾部寫進 work/inspect_176.txt 供 Read 工具看（終端顯示中文會亂碼）：
python -I work/tail.py <文件> [行數=40] [每行最多字符=400]
"""
import sys
from pathlib import Path

fp = Path(sys.argv[1])
n = int(sys.argv[2]) if len(sys.argv) > 2 else 40
w = int(sys.argv[3]) if len(sys.argv) > 3 else 400
lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
out = [f"[{fp.name}] 共 {len(lines)} 行，末 {min(n, len(lines))} 行："]
for ln in lines[-n:]:
    out.append(ln if len(ln) <= w else ln[:w] + " …")
(Path(__file__).resolve().parent / "inspect_176.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("ok", len(lines))
