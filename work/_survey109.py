# -*- coding: utf-8 -*-
import json, sys, glob, os
sys.stdout.reconfigure(encoding='utf-8')
names = ['燕忠','叢蘭','馬昊','張淳','俞諫','彭澤','時源','王憲','石璠','閻勳','藍章','馬金','陳金','吳廷舉','周南','張澯','喬宇','湯沐','楊澤','劉台','畢昭','劉麟','蕭淵','張檄','王注','惲巍','黃如金','熊紀','宋冕','曹岐','蔣曙','王珝','陳玉','何棐','王守仁','陳霽','李淳','胡止','詹源','顧英','王倬','張潤','呂元夫','梁辰','靳貴','梁儲','費宏','蔣冕','毛澄','王璟','李遜學','譚祐','劉佶','晉王','鍾鋌','鍾鈵','陶琰','李鐸','鄧璋','楊廷和','張懋','韓邦奇','張思齊','汪正','周津','王秩','金獻民','張詡','張繹','王子謨','尚哈','阿都赤','吳經','楊軏','王浩八','石璠','王萱','何棐','胡汝礪']
for nm in names:
    ts = []
    for f in sorted(glob.glob('data/extracted/juan_09*.json')):
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        ents = d.get('entries')
        if not isinstance(ents, dict):
            continue
        for eid, rec in ents.items():
            for ev in rec['events']:
                for key in ('main', 'other'):
                    for p in ev.get(key, []):
                        if p.get('name') == nm:
                            ts.append((os.path.basename(f)[5:8], eid, key[:1], p.get('title', '')))
    if ts:
        print(nm, ts[-6:])
