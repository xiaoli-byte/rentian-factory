# -*- coding: utf-8 -*-
"""看 26栋 2F/3F 图框内的块：块里有没有文字、属性。"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "脚本")))
sys.argv = sys.argv[:1]
from sheets import SHEETS, msp, doc, inside
from collections import Counter
for key in ("26-2F-布置", "26-3F-布置"):
    b = SHEETS[key]
    for e in msp.query("INSERT"):
        p = e.dxf.insert
        if inside(p[0], p[1], b):
            blk = doc.blocks.get(e.dxf.name)
            cnt = Counter(x.dxftype() for x in blk)
            txt = [(x.dxftype(), x.dxf.get("text", "") if x.dxftype() != "MTEXT" else x.plain_text()) for x in blk if x.dxftype() in ("TEXT", "MTEXT", "ATTDEF")]
            att = [(a.dxf.tag, a.dxf.text) for a in e.attribs] if hasattr(e, "attribs") else []
            if e.dxf.name != "RRFSERFSEDSDGSFDGSDFSD":
                print(key, e.dxf.name, e.dxf.layer, cnt, txt, att, "scale", e.dxf.get("xscale", 1), e.dxf.get("rotation", 0))
