# -*- coding: utf-8 -*-
"""读几张图里块的属性文字（「地面标高」块的 原顶 / 梁高 等）和块内文字，按世界坐标存 cache/attribs.pkl。"""
import os, sys, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "脚本")))
sys.argv = sys.argv[:1]
from sheets import SHEETS, msp, sheet_of

KEYS = {"26-1F-布置B", "26-后楼-原始", "26-后楼-布置", "28-外墙", "28-1F-原始"}
rows = []
for e in msp.query("INSERT"):
    p = e.dxf.insert
    k = sheet_of(p[0], p[1])
    if k not in KEYS:
        continue
    vals = [(a.dxf.tag, a.dxf.text, float(a.dxf.insert[0]), float(a.dxf.insert[1])) for a in e.attribs]
    sub = []
    try:
        for v in e.virtual_entities():
            if v.dxftype() in ("TEXT", "MTEXT", "ATTDEF"):
                q = v.dxf.insert
                sub.append((v.dxf.text if v.dxftype() != "MTEXT" else v.plain_text(), float(q[0]), float(q[1])))
    except Exception:
        pass
    if vals or sub:
        rows.append(dict(sheet=k, name=e.dxf.name, at=(float(p[0]), float(p[1])), attribs=vals, texts=sub))
with open(os.path.join(HERE, "cache", "attribs.pkl"), "wb") as f:
    pickle.dump(rows, f)
for r in rows:
    print(r["sheet"], r["name"][:20], [round(v) for v in r["at"]], [(a[0], a[1]) for a in r["attribs"]], [t[0] for t in r["texts"]][:5])
