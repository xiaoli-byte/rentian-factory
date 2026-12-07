# -*- coding: utf-8 -*-
"""读「地面标高」等块的属性文字（原顶 / 梁高 / 次梁），以及块里的 TEXT，转成各图局部坐标。"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "脚本")))
sys.argv = sys.argv[:1]
from sheets import SHEETS, msp, sheet_of

frames = {}
for k in ("26-1F-原始", "26-2F-原始", "26-3F-原始", "28-1F-原始", "28-2F-原始", "28-3F-原始", "28-外墙"):
    with open(os.path.join(HERE, "cache", k + ".json"), encoding="utf-8") as f:
        C = json.load(f)
    frames[k] = (C["y0"], C["x1"])
for e in msp.query("INSERT"):
    p = e.dxf.insert
    k = sheet_of(p[0], p[1])
    if k not in frames:
        continue
    y0, x1 = frames[k]
    vals = [(a.dxf.tag, a.dxf.text) for a in e.attribs]
    sub = []
    try:
        for v in e.virtual_entities():
            if v.dxftype() in ("TEXT", "MTEXT", "ATTDEF"):
                sub.append(v.dxf.text if v.dxftype() != "MTEXT" else v.plain_text())
    except Exception:
        pass
    if vals or sub:
        print(k, e.dxf.name[:20], "lx %.3f ly %.3f" % ((p[1] - y0) / 1000, (x1 - p[0]) / 1000), vals, sub[:4])
