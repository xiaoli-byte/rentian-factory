# -*- coding: utf-8 -*-
"""看几个块里有什么（文字、图元统计）。BI_BLOCKS 逗号分隔。"""
import os
from collections import Counter
import ezdxf
DXF = r"D:\稔田新办公楼\参考资料\装修公司图纸_20261114\凯颜20261114.dxf"
doc = ezdxf.readfile(DXF)
for name in os.environ.get("BI_BLOCKS", "SXFC,DSDASZ,FSSDC,DSCFR").split(","):
    b = doc.blocks.get(name)
    if b is None:
        print(name, "无"); continue
    es = list(b)
    print("==", name, len(es), Counter((e.dxftype(), e.dxf.layer) for e in es).most_common(8))
    for e in es:
        if e.dxftype() in ("TEXT", "MTEXT", "ATTDEF", "ATTRIB"):
            t = e.plain_text() if e.dxftype() == "MTEXT" else e.dxf.get("text", "")
            print("   text:", t)
        if e.dxftype() == "INSERT":
            print("   sub-insert:", e.dxf.name)
    try:
        from ezdxf import bbox
        bb = bbox.extents(es)
        print("   extents", bb.extmin, bb.extmax, "size", bb.size)
    except Exception as ex:
        print("   bbox err", ex)
