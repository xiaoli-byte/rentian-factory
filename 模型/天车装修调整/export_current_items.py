# -*- coding: utf-8 -*-
"""12-16 天车要躲的天花设备、管线按「现行设计」取（全套图纸_20261216 的暖施、电施、水施、消施、管综同一套数据），写 ceiling_items_现行.json，
给 make_overhead_routes.py 用（环境变量 RT_OH_CEIL 指到这份；不指时仍用匠芯 11-28 / 11-24 读出来的 ceiling_items.json）。

用户 12-16「你是不是没有参考现有的布局」：ceiling_items.json 是匠芯旧图（11-28 天花图、11-24 空调图）读的，天花机位置和现行暖施不一样
（例如 28栋2F 无尘车间的天花机现行在 lx 4.61，匠芯图上在 lx 6.59），也没有净化送风口和风管。这份改成：
  · 灯：仍取 ceiling_items.json（现行灯具布置图、照明平面图的灯位也是这一份）；
  · 天花机：现行暖施（make_hvac_system.get_design() 的 indoor），带状态：保留 / 待定（无尘车间里的，等级定为洁净室后取消）；取消的不要；
  · 净化高效送风口：现行暖施的 hepa（0.6 × 0.6，图上是均布示意）；
  · 管线：现行管综 make_mep_coord.collect() 的全部管线（新风、排风、净化送回风、冷媒冷凝水、桥架、喷淋、给排水），给排线算「顺着管线走」的代价；
  · 匠芯图上的空调管（pipes）不再用，现行冷媒管在管线里。
运行：python -X utf8 模型/天车装修调整/export_current_items.py"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import make_mep_coord as MC        # noqa: E402

OUT = os.path.join(HERE, "ceiling_items_现行.json")
FLOORS = ("26栋2F", "26栋3F", "28栋2F")
HEPA_W = 0.6                        # 高效送风口（带高效箱）按 0.6 × 0.6，同暖施图

old = json.load(io.open(os.path.join(HERE, "ceiling_items.json"), encoding="utf-8"))
D = MC.collect()
import make_hvac_system as HV      # noqa: E402  collect() 里已经算过，get_design() 有缓存
HD = HV.get_design()
clean_of = {v: k for k, v in MC.CLEAN_FLOOR.items()}
out = {"_说明": "现行设计（全套图纸_20261216 同一套数据）里天车要躲的东西，楼内局部坐标 m。export_current_items.py 生成：灯取匠芯灯位（现行灯具图同），"
                "天花机、高效送风口取现行暖施，管线取现行管综。"}
for key in FLOORS:
    o = old[key]
    cf = HD["floors"][key]["cf"]
    ac = [dict(x=round(u["x"], 3), y=round(u["y"], 3), no=u["no"], st=u.get("st") or "保留") for u in cf["indoor"] if u.get("st") != "取消"]
    cid = clean_of.get(key)
    hepa = [dict(x=round(p[0], 3), y=round(p[1], 3), w=HEPA_W) for p in HD["cducts"][cid]["hepa"]] if cid else []
    mep = [dict(kind=it["kind"], pts=[list(p) for p in it["pts"]], w=round(it["w"], 3)) for it in D["items"].get(key, [])]
    out[key] = dict(src="灯：%s；天花机、高效送风口：现行暖施；管线：现行管综" % o.get("src", "匠芯天花图"), ceiling=o.get("ceiling", True), grid=o.get("grid"),
                    lamps=o["lamps"], ac=ac, hepa=hepa, pipes=[], mep=mep)
    print(key, "灯 %d，天花机 %d（待定 %d），高效送风口 %d，管线 %d 段" % (len(o["lamps"]), len(ac), sum(1 for a in ac if a["st"] == "待定"), len(hepa), len(mep)))
io.open(OUT + ".tmp", "w", encoding="utf-8", newline="\n").write(json.dumps(out, ensure_ascii=False, indent=1))
os.replace(OUT + ".tmp", OUT)
print("saved", OUT)
