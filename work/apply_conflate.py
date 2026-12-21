# -*- coding: utf-8 -*-
"""apply_conflate.py —— 把「同名併人覆核」的裁定併入人工裁定文件：python -I work/apply_conflate.py [--dry]

讀 data/review/conflate_review/out_NN.json：verdict=mixed 的人物，第一組留在原號（並記下身份說明），
其餘各組按事件編號另立一號 → 寫進 data/review/person_overrides.json 的 split_at（每組一條 {"events": […], "class", "tag", "note"}）。
同一姓名有幾份裁定（按身份類別分批覆核）時，幾份的規則合在一張表裏，不能後一份蓋掉前一份。
事件編號（條號．事件序）以當前 data/events.jsonl 核對，對不上的列出來、不採納。

主控在三處修正覆核員的疏漏（都記在 person_overrides.json，重跑本程序自動生效；事件編號同樣要核對）：
  conflate_redirect  某一組就是人物表裏已有的同姓名人物 → 併入而不另立（to／to_class／to_tag 指定目標）
  conflate_move      覆核員漏列、因而默認留在原號的事件 → 挪到指定的組
  conflate_extra     覆核員沒有覆核到的組 → 按事件編號補列一組（可帶 main 給原號記身份說明，也可 to 併入既有的人物）
重跑時先去掉本程序上次生成的規則（note 以「同名覆核」「主控補列」開頭），再按最新的裁定重新生成；手寫的規則保留。
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
dry = "--dry" in sys.argv
OV = ROOT / "data" / "review" / "person_overrides.json"
ov = json.loads(OV.read_text(encoding="utf-8"))
valid = set()
for line in (ROOT / "data" / "events.jsonl").read_text(encoding="utf-8").splitlines():
    e = json.loads(line)
    valid.add(f"{e['entry_id']}.{e['k']}")


def tag_of(label):
    return (label or "").split("，")[0].split("、")[0].split("（")[0][:10]


def as_list(name):
    cur = ov.get("split_at", {}).get(name)
    if cur is None:
        return []
    return cur if isinstance(cur, list) else [cur]


def generated(rule):
    # 併回既有人物的規則，note 已換成主控的依據（「主控覆核：…」等），靠 generated 標記認；
    # 早期沒有標記的舊副本由下面的 leaked() 按內容認出，連同重複的規則一起清掉
    return str(rule.get("note", "")).startswith(("同名覆核", "主控補列")) or rule.get("generated") is True


def key_of(rule):
    return json.dumps({k: rule.get(k) for k in ("events", "juans", "since", "class", "tag", "to", "to_class", "to_tag", "note", "main")},
                      ensure_ascii=False, sort_keys=True)


gen = {}                      # 姓名 → 本程序生成的規則
n_rule = n_bad = n_person = n_move = n_extra = 0
for fp in sorted((ROOT / "data" / "review" / "conflate_review").glob("out_*.json")):
    for it in json.loads(fp.read_text(encoding="utf-8")):
        if it.get("verdict") != "mixed" or not it.get("groups"):
            continue
        name, cls, groups = it["name"], it["class"], it["groups"]
        for mv in ov.get("conflate_move") or []:          # 主控：漏列的事件挪進指定的組
            if mv.get("name") != name:
                continue
            tgt = next((g for g in groups if tag_of(g.get("label")) == mv.get("tag")), None)
            if tgt is None:
                print(f"! {name}：conflate_move 找不到目標組「{mv.get('tag')}」，未處理")
                continue
            for eid in mv.get("events") or []:
                if eid not in valid:
                    print(f"! {name}：conflate_move 的事件編號 {eid} 對不上當前事件表，未處理")
                    continue
                for g in groups:
                    if eid in (g.get("evs") or []):
                        g["evs"].remove(eid)
                tgt.setdefault("evs", []).append(eid)
                n_move += 1
        evs = [e for g in groups for e in g.get("evs") or []]
        miss = sorted(set(evs) - valid)
        if miss:
            n_bad += 1
            print(f"! {name}〔{cls}〕有 {len(miss)} 個事件編號對不上當前事件表（抽取結果改動過？），未採納：{miss[:6]}")
            continue
        rules = gen.setdefault(name, [])
        main = {"class": groups[0].get("class") or cls, "orig_class": cls,     # 原號的身份類別以覆核員的裁定為準
                "tag": tag_of(groups[0].get("label")), "note": f"同名覆核：{groups[0].get('label', '')}"}
        for i, g in enumerate(groups[1:], start=1):
            rule = {"events": list(g.get("evs") or []), "class": g.get("class") or cls, "tag": tag_of(g.get("label")),
                    "note": f"同名覆核（與{main['tag']}者同名之另一人）：{g.get('label', '')}"}
            for rd in ov.get("conflate_redirect") or []:   # 主控裁定：這一組就是表裏已有的同姓名人物，併入而不另立
                if rd.get("name") == name and rd.get("tag") == rule["tag"]:
                    rule["to"], rule["to_class"] = rd["to"], rd.get("to_class")
                    if rd.get("to_tag"):
                        rule["to_tag"] = rd["to_tag"]
                    rule["note"] = rd.get("note", rule["note"])      # 併回的組只記主控的依據，不再說是「另一人」
                    rule["generated"] = True
            if i == 1:
                rule["main"] = main
            rules.append(rule)
            n_rule += 1
        n_person += 1
for ex in ov.get("conflate_extra") or []:                 # 主控：補列覆核員沒有覆核到的組
    miss = sorted(set(ex.get("events") or []) - valid)
    if miss:
        print(f"! {ex.get('name')}：conflate_extra 有事件編號對不上當前事件表，未採納：{miss[:6]}")
        continue
    rule = {"events": list(ex.get("events") or []), "class": ex.get("class") or "另一人",
            "tag": (ex.get("tag") or tag_of(ex.get("label")))[:10], "note": f"主控補列：{ex.get('label', '')}"}
    for k in ("to", "to_class", "to_tag", "main"):
        if ex.get(k):
            rule[k] = ex[k]
    gen.setdefault(ex["name"], []).append(rule)
    n_extra += 1

RD = {(rd.get("name"), rd.get("tag"), rd.get("to")) for rd in ov.get("conflate_redirect") or []}


def leaked(name, rule):
    """舊版留下的併回規則副本：內容就是某條 conflate_redirect 所指的組（姓名、標籤、目標都相同），一律當作本程序生成的"""
    return bool(rule.get("to")) and (name, rule.get("tag"), rule.get("to")) in RD


sa = ov.setdefault("split_at", {})
n_dup = n_leaked = 0
for name in sorted(set(gen) | {n for n, v in sa.items() if any(generated(r) or leaked(n, r) for r in as_list(n))}):
    old = as_list(name)
    keep = [r for r in old if not generated(r) and not leaked(name, r)]
    n_leaked += sum(1 for r in old if leaked(name, r) and not generated(r))
    final = keep + sorted(gen.get(name, []), key=lambda r: 1 if r.get("to") else 0)   # 改掛到既有人物的規則排在後面
    seen, dedup = set(), []              # 內容相同的規則跑幾遍結果不變，只留一份
    for r in final:
        k = key_of(r)
        if k not in seen:
            seen.add(k)
            dedup.append(r)
    n_dup += len(final) - len(dedup)
    sa[name] = dedup
for name, tag, to in sorted(RD, key=str):                  # 每條 conflate_redirect 都應當用上（對應的組還在、併到了指定的目標）
    if not any(r.get("to") == to and r.get("tag") == tag and r.get("generated") for r in sa.get(name) or []):
        print(f"! conflate_redirect {name}〔{tag}〕→ {to} 沒有用上（覆核裁定裏已沒有這一組？）")
n_multi = sum(1 for v in gen.values() if sum(1 for r in v if r.get("main")) > 1)
print(f"混入別人的人物 {n_person} 人（其中同一姓名有多份裁定 {n_multi} 人），另立或改掛 {n_rule} 號；"
      f"主控補列 {n_extra} 組、組間挪動 {n_move} 個事件；事件編號對不上 {n_bad} 人；清掉舊版留下的併回副本 {n_leaked} 條、重複規則 {n_dup} 條")
if not dry:
    OV.write_text(json.dumps(ov, ensure_ascii=False, indent=1), encoding="utf-8")
    print("已寫入 person_overrides.json")
