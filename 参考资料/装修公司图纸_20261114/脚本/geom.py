# -*- coding: utf-8 -*-
"""原始平面图里的柱子、外墙：读成楼内局部坐标（m）。局部坐标：lx 从西墙外皮往东，ly 从南墙外皮往北（图左 = 北，图下 = 西）。"""
import sys, math
from collections import Counter, defaultdict
import ezdxf
from ezdxf import bbox
sys.path.insert(0, r"C:\Users\admin\AppData\Local\Temp\claude\51138401fd4571dc\1c27b8e1-c75f-4b6c-8ccb-dc6d53722f63\scratchpad\dwg")
from sheets import SHEETS, doc, msp, inside

def ents(box):
    out = []
    for e in msp:
        try:
            t = e.dxftype()
            if t in ("LINE",):
                p = e.dxf.start
            elif t in ("LWPOLYLINE",):
                pts = e.get_points("xy"); p = pts[0] if pts else None
            elif t == "HATCH":
                p = None
                for path in e.paths:
                    vs = getattr(path, "vertices", None)
                    if vs: p = vs[0]; break
                    for ed in getattr(path, "edges", []):
                        if hasattr(ed, "start"): p = ed.start; break
                    if p: break
            elif t in ("INSERT", "TEXT", "MTEXT", "CIRCLE", "ARC"):
                p = e.dxf.insert if t in ("INSERT", "TEXT", "MTEXT") else e.dxf.center
            else:
                p = None
            if p is not None and inside(p[0], p[1], box):
                out.append(e)
        except Exception:
            pass
    return out

def hatch_boxes(es):
    """每条边界路径一个外包框（一个 HATCH 里可能装着所有柱子）"""
    res = []
    for e in es:
        if e.dxftype() != "HATCH":
            continue
        for path in e.paths:
            xs, ys = [], []
            vs = getattr(path, "vertices", None)
            if vs:
                xs += [v[0] for v in vs]; ys += [v[1] for v in vs]
            for ed in getattr(path, "edges", []):
                for q in ("start", "end"):
                    if hasattr(ed, q):
                        w = getattr(ed, q); xs.append(w[0]); ys.append(w[1])
            if xs:
                res.append((min(xs), min(ys), max(xs), max(ys), e.dxf.layer, e.dxf.get("pattern_name", "")))
    return res

for key in sys.argv[1:]:
    box = SHEETS[key]
    es = ents(box)
    print("\n==", key, len(es), Counter(e.dxf.layer for e in es).most_common(12))
    hb = hatch_boxes(es)
    cols = [h for h in hb if 300 <= h[2] - h[0] <= 900 and 300 <= h[3] - h[1] <= 900]
    print("hatches", len(hb), "柱子样的", len(cols), Counter((h[4], h[5]) for h in hb).most_common(6))
    # 外墙范围：取柱子范围（四角都有柱）
    x0 = min(c[0] for c in cols); x1 = max(c[2] for c in cols); y0 = min(c[1] for c in cols); y1 = max(c[3] for c in cols)
    print("柱子外包 %.0f × %.0f" % (x1 - x0, y1 - y0))
    # 局部坐标：ly = 图上从右往左（右 = 南），lx = 图上从下往上
    rows = defaultdict(list)
    for c in cols:
        cx, cy = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
        ly = (x1 - cx) / 1000.0; lx = (cy - y0) / 1000.0
        rows[round(lx, 1)].append((round(ly, 2), round((c[2] - c[0])), round((c[3] - c[1]))))
    for lx in sorted(rows):
        r = sorted(rows[lx])
        print("  lx %.2f：%d 根  ly = %s  尺寸(沿长×沿宽) %s" % (lx, len(r), [a[0] for a in r], sorted(set((a[1], a[2]) for a in r))))
