# -*- coding: utf-8 -*-
"""批次調度：python -I work/orch.py plan | done-extract N | done-fix N [N…] | show

狀態（work/batch_state.json 的 volumes）：pending → extracting → extracted → fixing → clean
"""
import json
import os
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
FP = ROOT / "work" / "batch_state.json"
st = json.loads(FP.read_text(encoding="utf-8"))
st.setdefault("rounds", {})
T = st.get("target_concurrency") or 19
V = st["volumes"]


def save():
    FP.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def run(script, log):
    with open(ROOT / "work" / log, "w", encoding="utf-8") as fo:
        r = subprocess.run([sys.executable, "-I", f"pipeline/{script}"], cwd=ROOT, stdout=fo, stderr=subprocess.STDOUT,
                           env={**__import__("os").environ, "SHILU_UTF8": "1", "PYTHONIOENCODING": "utf-8"})
    if r.returncode != 0:
        tail = (ROOT / "work" / log).read_text(encoding="utf-8", errors="replace")[-600:]
        print(f"!! {script} 失敗：\n{tail}")
        return False
    return True


def unresolved(j):
    fp = ROOT / "data" / "review" / "fix_tasks" / f"juan_{j:03d}.json"
    if not fp.exists():
        return 0
    return json.loads(fp.read_text(encoding="utf-8"))["n_entries"]


def merge_sweep():
    return run("s5_merge.py", "b_s5.log") and run("s6_check_coverage.py", "b_s6.log")


def fixcheck(j):
    """補標文件自檢（與 s6 逐名裁定同口徑）：返回 (是否通過, 輸出)"""
    fp = ROOT / f"data/review/fixes/juan_{j:03d}.json"
    if not fp.exists():
        return False, "補標文件不存在"
    r = subprocess.run([sys.executable, "-I", "pipeline/s6_fixcheck.py", f"{j:03d}"], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return r.returncode == 0, (r.stdout or "") + (r.stderr or "")


def orphans():
    """標了 fixing／extracting 卻沒有登記子智能體的卷：沒有人在處理，要補派"""
    miss = sorted(int(k) for k, v in V.items() if v in ("fixing", "extracting") and not st.get("agents", {}).get(k))
    if miss:
        print(f"!! 沒有登記子智能體的卷（需補派或改回 extracted）：{miss}")


cmd = sys.argv[1]
if cmd == "show":
    from collections import Counter
    c = Counter(V.values())
    print(dict(c), "| rounds 合計", sum(st["rounds"].values()))
    orphans()
elif cmd == "plan":
    extracting = [int(k) for k, v in V.items() if v == "extracting"]
    fixing = [int(k) for k, v in V.items() if v == "fixing"]
    pending = sorted(int(k) for k, v in V.items() if v == "pending")
    backlog = sorted(int(k) for k, v in V.items() if v == "extracted")
    for j in backlog:
        if not (ROOT / f"data/review/fix_tasks/juan_{j:03d}.json").exists():
            V[str(j)] = "clean"          # 回查沒有未決項
    backlog = [j for j in backlog if V[str(j)] == "extracted"]
    # 抽取優先：抽取至少佔 extract_floor 個名額（全書人物表越早彙齊，事後重開的卷越少）；
    # 但有補標積壓時最多留 fix_reserve 個名額給補標，讓回查回饋不致中斷
    floor = min(T, int(st.get("extract_floor") or 8))
    reserve = min(int(st.get("fix_reserve") or 4), len(backlog))
    free = max(0, T - len(extracting) - len(fixing))
    want = min(free, len(pending), max(0, min(max(floor, T - len(fixing)), T - reserve) - len(extracting)))
    to_extract = pending[:want]
    to_fix = backlog[:max(0, free - len(to_extract))]
    for j in to_fix:
        V[str(j)] = "fixing"
        st["rounds"][str(j)] = st["rounds"].get(str(j), 0) + 1
    for j in to_extract:
        V[str(j)] = "extracting"
    if to_extract:                     # 派單前刷新這幾卷的人物詞表（注入全書已彙總的人物表）
        r = subprocess.run([sys.executable, "-I", "work/refresh_known.py", *[str(j) for j in to_extract]], cwd=ROOT, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        if r.returncode != 0:
            print("!! 詞表刷新失敗（不影響派單）：" + ((r.stdout or "") + (r.stderr or ""))[-400:])
    save()
    print(json.dumps({"fix": to_fix, "extract": to_extract, "running": len(extracting) + len(fixing) + len(to_fix) + len(to_extract)}))
    orphans()
elif cmd == "done-extract":
    ok_all = True
    for a in sys.argv[2:]:
        j = int(a)
        sf = ROOT / f"data/extracted/juan_{j:03d}.status.json"
        ok = sf.exists() and json.loads(sf.read_text(encoding="utf-8")).get("pass")
        if not ok:
            V[str(j)] = "failed"
            print(f"卷 {j}：單卷校驗未通過或無狀態文件")
            ok_all = False
    good = [int(a) for a in sys.argv[2:] if V[a] != "failed"]
    if good:
        if not merge_sweep():
            sys.exit(1)
        for j in good:
            n = unresolved(j)
            V[str(j)] = "clean" if n == 0 else "extracted"
            print(f"卷 {j}：抽取通過；回查未決 {n} 條")
    save()
elif cmd == "done-fix":
    vols = [int(a) for a in sys.argv[2:]]
    held = []                          # 補標文件自檢不過的卷：暫不套用，狀態仍是 fixing，讓補標員改完再報
    for j in list(vols):
        ok, out = fixcheck(j)
        if not ok:
            held.append(j)
            print(f"卷 {j}：!! 補標文件自檢未通過，暫不套用（狀態仍為 fixing）。要讓補標員修正的內容：")
            for ln in out.splitlines():
                if ln.strip() and ln.startswith(("未覆蓋", "未登記", "同一條", "任務清單", "    ", "  →")):
                    print("    " + ln.strip())
    vols = [j for j in vols if j not in held]
    if not vols:
        save()
        sys.exit(0)
    with open(ROOT / "work" / "b_s4b.log", "w", encoding="utf-8") as fo:
        r = subprocess.run([sys.executable, "-I", "pipeline/s4b_apply_fixes.py", *[str(j) for j in vols]], cwd=ROOT, stdout=fo,
                           stderr=subprocess.STDOUT, env={**__import__("os").environ, "SHILU_UTF8": "1", "PYTHONIOENCODING": "utf-8"})
    if r.returncode != 0:
        print("!! s4b 有問題：\n" + (ROOT / "work" / "b_s4b.log").read_text(encoding="utf-8", errors="replace")[-800:])
    bad = []
    for j in vols:                       # 套用後逐卷重跑單卷校驗（寫狀態文件）
        with open(ROOT / "work" / f"s4_chk_{j}.log", "w", encoding="utf-8") as fo:
            subprocess.run([sys.executable, "-I", "pipeline/s4_check_juan.py", f"{j:03d}"], cwd=ROOT, stdout=fo, stderr=subprocess.STDOUT,
                           env={**__import__("os").environ, "SHILU_UTF8": "1", "PYTHONIOENCODING": "utf-8"})
        sf = ROOT / f"data/extracted/juan_{j:03d}.status.json"
        if not (sf.exists() and json.loads(sf.read_text(encoding="utf-8")).get("pass")):
            bad.append(j)
            probs = json.loads(sf.read_text(encoding="utf-8")).get("problems", []) if sf.exists() else []
            V[str(j)] = "fixfail"
            print(f"卷 {j}：!! 補標套用後單卷校驗不過 → 標記 fixfail：" + "；".join(str(p)[:160] for p in probs[:3]))
    vols = [j for j in vols if j not in bad]
    if not vols:
        save()
        sys.exit(0)
    if not merge_sweep():
        sys.exit(1)
    for j in vols:
        n = unresolved(j)
        if n == 0:
            V[str(j)] = "clean"
        elif st["rounds"].get(str(j), 0) >= 3:
            V[str(j)] = "stuck"
        else:
            V[str(j)] = "extracted"      # 再派一輪
        print(f"卷 {j}：補標已套用；剩餘未決 {n} 條（第 {st['rounds'].get(str(j), 0)} 輪後）")
    save()
elif cmd == "resweep":
    # 全書跑完後用：已 clean 的卷若因全書人物表／地名表後來增大而又出現任務清單，重新打開
    back = [j for j in sorted(int(k) for k, v in V.items() if v in ("clean", "stuck"))
            if (ROOT / f"data/review/fix_tasks/juan_{j:03d}.json").exists()]
    for j in back:
        V[str(j)] = "extracted"
        st["rounds"][str(j)] = 0
    save()
    print(json.dumps({"reopened": back}))
else:
    print(__doc__)
