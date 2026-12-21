# -*- coding: utf-8 -*-
"""第二輪補標（卷一至卷五）：逐條裁定結果寫入 data/review/fixes/juan_NNN.json。"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "data" / "review" / "fixes"


def obj(patch, eid):
    for f in patch["fixes"]:
        if f.get("entry") == eid:
            return f
    f = {"entry": eid}
    patch["fixes"].append(f)
    return f


def ext(f, key, vals):
    cur = f.setdefault(key, [])
    for v in vals:
        if v not in cur:
            cur.append(v)


DOC = {   # 文書事件：皇帝為行禮主體 → 列 main（emperor=true）
    "WZ001-008": ("皇太子", "祭", "喪禮儀注中上（皇太子）哭臨、奠祭大行皇帝，為行禮主體，依文書規範補入 main"),
    "WZ001-026": ("皇太子", "謁", "即位儀注中上（皇太子）謁告几筵、朝皇太后、御奉天殿即位，為行禮主體"),
    "WZ002-008": ("皇帝", "受", "尊謚議文儀注中上御門視議文、命撰諡冊，為行禮主體"),
    "WZ002-019": ("皇帝", "祭", "上尊諡冊寶儀注中上親告几筵、隨輿送冊寶，為行禮主體"),
    "WZ005-045": ("皇帝", "祭", "奉祧儀注中上素服詣拜位奠帛獻酒，為行禮主體"),
    "WZ005-052": ("皇帝", "祭", "發引祔享儀注中上行祭禮，為行禮主體"),
}

ADD = {   # 條 → (地名, 說明)
    "WZ001-029": (["南京", "浙江", "山東", "河南"], "即位詔條款點名：南京工部燒窯蘆柴、浙江杭嘉湖等府分、山東河南州縣寄養馬匹"),
    "WZ001-035": (["大同", "延綏"], "宣府夜不收加糧係「如大同、延綏例」，二鎮為所涉地方"),
    "WZ001-038": (["江西"], "「移文江西等處廣求術士」，江西為所涉地方"),
    "WZ002-019": (["華蓋殿", "金水橋"], "儀注逐到之處：百官立金水橋南；華蓋殿為行禮所經殿宇"),
    "WZ002-027": (["山東", "河南"], "馬價銀分發大同、山東、河南買馬"),
    "WZ002-082": (["朝鮮"], "議中以朝鮮、安南朝貢以時與占城相比較，為所涉地方"),
    "WZ002-101": (["浙江", "山東"], "南京及浙江等布政司開報鑄數；山東盜鑄充軍者取至局"),
    "WZ002-103": (["宣府"], "「邇者宣府警報」為薦舉緣由所涉地方；「浙江左參政韓福」係官銜不記"),
    "WZ003-030": (["河南", "山東"], "北直隸、河南、山東派納密雲等驛口糧"),
    "WZ003-032": (["山東", "河南"], "於北直隸、山東、河南買驘"),
    "WZ003-061": (["河南"], "崇王「分封於河南汝寧」"),
}
SKIP = {  # 條 → ([候選名], 說明)
    "WZ002-018": (["許天錫"], "「宜天錫之曰」撞字，非人名"),
    "WZ002-097": (["令給驛"], "「令給驛以還」為給驛傳之命，非地名"),
    "WZ002-098": (["南京"], "「南京吏科」「南京工科」係官銜，地名不記"),
    "WZ002-103": (["浙江"], "「浙江左參政韓福」係官銜，地名不記"),
    "WZ003-063": (["忠義左衛"], "忠義左衛係衛所番號（改為泰陵衞），非事件發生地；地點已記泰陵"),
    "WZ004-016": (["四川", "乃賜馳驛"], "「四川涪州人」係傳主籍貫不記；「乃賜馳驛」非地名"),
    "WZ004-024": (["廣西"], "先祖「降廣西南寧衛指揮使」係履歷背景，非事件發生地"),
    "WZ004-088": (["江西"], "「江西豐城縣人」係傳主籍貫不記"),
    "WZ005-005": (["南京"], "「南京給事中戴銑」係官銜，地名不記"),
    "WZ005-010": (["舊侍衛"], "「舊侍衛」係人員身分，非地名"),
    "WZ005-018": (["令各衛"], "「令各衛…」為指令語，非地名"),
    "WZ005-077": (["延綏"], "「延綏副總兵」係官銜，地名不記"),
}
REMOVE = {  # 條 → (刪 other, 刪 persons_new, 說明)
    "WZ002-099": (["應那卜堅參"], ["應那卜堅參"], "「陳應那卜堅參等」係陳應、那卜堅參二人並舉，原誤合為一人，刪之"),
}

for j in range(1, 6):
    fp = FIX / f"juan_{j:03d}.json"
    patch = json.loads(fp.read_text(encoding="utf-8"))
    pre = f"WZ{j:03d}-"
    for eid, (title, act, why) in DOC.items():
        if not eid.startswith(pre):
            continue
        f = obj(patch, eid)
        reason = f.pop("skip", "")
        f.setdefault("event", 1)
        ext(f, "add_main", [{"name": "朱厚照", "as": "上", "title": title, "action": act}])
        if reason:
            ext(f, "skip_candidates", ["朱祁鎮", "英宗"])
        f["note"] = "；".join(x for x in [f.get("note", ""), why, reason] if x)
    for eid, (pls, why) in ADD.items():
        if not eid.startswith(pre):
            continue
        f = obj(patch, eid)
        f.setdefault("event", 1)
        ext(f, "add_places", pls)
        f["note"] = "；".join(x for x in [f.get("note", ""), why] if x)
    for eid, (names, why) in SKIP.items():
        if not eid.startswith(pre):
            continue
        f = obj(patch, eid)
        ext(f, "skip_candidates", names)
        f["note"] = "；".join(x for x in [f.get("note", ""), why] if x)
    for eid, (ro, rn, why) in REMOVE.items():
        if not eid.startswith(pre):
            continue
        f = obj(patch, eid)
        ext(f, "remove_other", ro)
        ext(f, "remove_persons_new", rn)
        f["note"] = "；".join(x for x in [f.get("note", ""), why] if x)
    fp.write_text(json.dumps(patch, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"卷 {j} 補標文件：{len(patch['fixes'])} 條")
