# -*- coding: utf-8 -*-
"""watch_changes.py —— 等子智能體有新的落盤：python -I work/watch_changes.py [分鐘=9.5]

監視 data/review/conflate_review、data/review/geo_review、work/ 三處的文件修改時間（主控自己的暫存文件不算），
有任何新增或改動就立刻退出並列出；到時限仍無動靜則退出碼 1。用來判斷全體子智能體是否真的停擺。
"""
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIMIT = float(sys.argv[1]) if len(sys.argv) > 1 else 9.5
DIRS = [os.path.join(ROOT, "data", "review", "conflate_review"),
        os.path.join(ROOT, "data", "review", "geo_review"),
        os.path.join(ROOT, "work")]
IGNORE = ("inspect_176", "stall_check", "power_check", "watch_", "conflate_selfcheck.txt")


def snap():
    d = {}
    for top in DIRS:
        for fn in os.listdir(top):
            if fn.startswith(IGNORE):
                continue
            p = os.path.join(top, fn)
            if os.path.isfile(p):
                d[p] = os.path.getmtime(p)
    return d


base = snap()
t0 = time.time()
now = time.strftime("%H:%M:%S")
print(f"開始監視 {now}，基線 {len(base)} 個文件，最長 {LIMIT} 分鐘", flush=True)
while time.time() - t0 < LIMIT * 60:
    time.sleep(10)
    cur = snap()
    ch = [(p, m) for p, m in cur.items() if p not in base or m > base[p] + 0.5]
    if ch:
        for p, m in sorted(ch, key=lambda x: x[1]):
            print(f"{time.strftime('%H:%M:%S', time.localtime(m))}  {os.path.relpath(p, ROOT)}")
        print(f"有動靜：{len(ch)} 個文件在 {time.strftime('%H:%M:%S')} 前後更新")
        sys.exit(0)
print(f"到 {time.strftime('%H:%M:%S')} 仍無任何落盤（{int(time.time() - t0)} 秒）")
sys.exit(1)
