# -*- coding: utf-8 -*-
"""生成 data/review/conflate_review/out_01.json（第 01 份同名併人覆核裁定）"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data" / "review" / "conflate_review"
inp = json.loads((D / "in_01.json").read_text(encoding="utf-8"))

ZHOUS = {"WZ031-083.1", "WZ110-001.1", "WZ122-001.1"}  # 孝肅太皇太后周氏

notes = {
    "朱宸濠": "寧王朱宸濠一人：正德初乞復護衛、賂劉瑾得褒賞，屢肆請乞，十四年六月殺孫燧舉兵反、陷南康九江圍安慶，七月樵舍兵敗就擒，十四年十二月賜自盡（WZ194-011.1），前後一人。",
    "楊廷和": "楊廷和一人：自弘治十八年晉詹事翰林，正德三年劉瑾排之南京戶部尚書，旋召入閣，歷戶部尚書兼文淵閣、吏部尚書兼武英殿，終少師華蓋殿首輔，十六年三月定策迎立世宗，遷轉相承、父子妻喪諸事吻合，一人（「陽廷和」為原文形誤）。",
    "孝貞太皇太后": "卷一百五十九正德十三年二月己卯慈聖康壽太皇太后（憲宗皇后王氏）崩，此前朝賀、徽號及此後喪葬、祔廟、大祥禫祭諸條皆其事，歸一組；WZ110-001.1、WZ122-001.1 為孝肅太皇太后周氏（英宗皇后，弘治十七年已卒，葬裕陵）忌辰祭禮，其時王氏尚在世，顯係另一人；WZ031-083.1 原文追敘鄭旺案「在周太后宮」亦指周氏，故分出一組。WZ196-035.1 原文作「孝貞純皇帝忌辰」（「皇帝」當為「皇后」之訛），遣祭茂陵，仍為王氏身後忌辰祭，歸王氏組。",
    "李東陽": "李東陽一人：弘治末受遺輔政，正德七年十二月致仕（WZ095-055.1），十一年七月卒贈太師諡文正（WZ139-072.1），卒後僅潘辰附傳、楊廷和考滿引例追述（WZ181-019.1、WZ188-021.1），一人。",
    "崔元": "駙馬都尉崔元一人：歷充祭陵告廟代祭太廟諸使，正德十四年五月與賴義、顏頤壽齎書宣諭江西寧王（WZ174-047.1），九月又分守京城九門（WZ178-002.1），身份職事前後一致，一人（「崔兀」為形誤）。",
    "馬誠": "駙馬都尉馬誠一人（成化間尚宜興大長公主）：歷任祭陵告廟、代祭太廟，正德十三年公主薨後奏請墳地（WZ113-028.1）、賜屋安神主（WZ134-050.1），十四年正月謁陵歸感傷病卒（WZ170-011.1），卒後無事，一人。",
    "蔡震": "駙馬都尉蔡震一人：歷任祭陵告廟、護孝宗喪，正德五年八月午門外鞫劉瑾（WZ066-033.4），十四年九月分守京城九門（WZ178-002.1），職事一致，一人。",
    "彭澤": "彭澤（蘭州人）一人：自真定知府歷浙江副使、左參政、河南按察使、右僉都御史巡撫遼東、右副都御史巡撫保定，提督軍務平中原劉六劉七，總制四川討廖麻子喻思俸，升太子太保左都御史，復總督甘肅經略土魯番，十二年乞休獲准馳驛歸（WZ149-042.1），十三年王瓊構其哈密議和，勒為民（WZ160-011.1）。WZ108-065.1 稱「故都御史彭澤」，時澤方總制四川，「故」當訓「前任」而非已故，仍係一人；WZ159-007.4 薛鳳鳴案都御史彭澤被詰責具疏引咎亦其事。",
}

out = []
for p in inp:
    name, cls = p["name"], p["class"]
    evs = [e["ev"] for e in p["events"]]
    if name == "孝貞太皇太后":
        g_zhou = [e for e in evs if e in ZHOUS]
        g_wang = [e for e in evs if e not in ZHOUS]
        assert sorted(g_zhou + g_wang) == sorted(evs)
        out.append({
            "name": name, "class": cls, "verdict": "mixed",
            "groups": [
                {"label": "憲宗皇后王氏，慈聖康壽太皇太后，正德十三年二月崩，諡孝貞莊懿恭靖仁慈欽天輔聖純皇后",
                 "class": "女性", "evs": g_wang},
                {"label": "英宗皇后周氏，孝肅太皇太后，弘治十七年卒，正德間唯身後忌辰祭禮及追敘提及",
                 "class": "女性", "evs": g_zhou},
            ],
            "note": notes[name],
        })
    else:
        out.append({"name": name, "class": cls, "verdict": "one", "groups": [], "note": notes[name]})

fp = D / "out_01.json"
fp.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("written", fp, len(out), "entries")
