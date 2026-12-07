# -*- coding: utf-8 -*-
"""各张图的范围（从总览量出来的），读文字、实测表和尺寸标注。"""
import re, math
import ezdxf
DXF = r"D:\稔田新办公楼\参考资料\装修公司图纸_20261114\凯颜20261114.dxf"
SHEETS = {   # 名称: (x0, y0, x1, y1)
    "28-1F-原始": (197000, -628000, 265500, -579500), "28-2F-原始": (268300, -628000, 336800, -579500), "28-3F-原始": (339500, -628000, 408000, -579500),
    "28-1F-布置": (197000, -704500, 265500, -655500), "28-2F-布置": (268300, -704500, 336800, -655500), "28-3F-布置": (339500, -704500, 408000, -655500),
    "28-外墙": (410800, -741800, 532500, -655500),
    "26-1F-原始": (197000, -879500, 271800, -825500), "26-2F-原始": (274500, -879500, 348700, -825500), "26-3F-原始": (352000, -879500, 426200, -825500), "26-后楼-原始": (429200, -879500, 503700, -825500),
    "26-1F-布置": (197000, -954500, 271800, -901000), "26-2F-布置": (274500, -954500, 348700, -901000), "26-3F-布置": (352000, -954500, 426200, -901000), "26-后楼-布置": (429200, -954500, 503700, -901000),
    "26-1F-布置B": (197000, -1013000, 271800, -960000),
}
doc = ezdxf.readfile(DXF)
msp = doc.modelspace()


def plain(e):
    t = e.plain_text() if e.dxftype() == "MTEXT" else e.dxf.text
    return re.sub(r"\s+", " ", t).strip()


TEXTS = []
for e in msp.query("TEXT MTEXT"):
    p = e.dxf.insert
    h = e.dxf.get("char_height", 0) if e.dxftype() == "MTEXT" else e.dxf.get("height", 0)
    TEXTS.append((plain(e), p[0], p[1], h, e.dxf.layer))
DIMS = []
for e in msp.query("DIMENSION"):
    try:
        m = e.get_measurement()
    except Exception:
        m = e.dxf.get("actual_measurement", None)
    if hasattr(m, "magnitude"):
        m = m.magnitude
    p = e.dxf.get("defpoint", None)
    p2, p3 = e.dxf.get("defpoint2", None), e.dxf.get("defpoint3", None)
    DIMS.append(dict(m=m, text=e.dxf.get("text", ""), p=p, p2=p2, p3=p3, layer=e.dxf.layer, type=e.dimtype & 7, ang=e.dxf.get("angle", 0)))


def inside(x, y, b):
    return b[0] <= x <= b[2] and b[1] <= y <= b[3]


def sheet_of(x, y):
    for k, b in SHEETS.items():
        if inside(x, y, b):
            return k
    return None


if __name__ == "__main__":
    from collections import defaultdict, Counter
    by = defaultdict(list)
    for t in TEXTS:
        by[sheet_of(t[1], t[2])].append(t)
    print("不在任何一张图里的文字：", [(t[0], round(t[1]), round(t[2])) for t in by[None]][:12])
    for k, b in SHEETS.items():
        ts = by[k]
        tab = {}
        for lab in ("数量", "面积", "层高", "主梁", "副梁"):
            for t in ts:
                if t[0] == lab:
                    cand = [u for u in ts if abs(u[2] - t[2]) < 600 and 0 < u[1] - t[1] < 12000 and u[0] != lab]
                    if cand:
                        tab[lab] = min(cand, key=lambda u: u[1] - t[1])[0]
        title = [t[0] for t in ts if "平面" in t[0] or "建筑" in t[0]]
        other = Counter(t[0] for t in ts if not re.match(r"^(CH|LD|H ?:|SCALE|ARCH)", t[0]) and t[0] not in ("数量", "面积", "层高", "主梁", "副梁", "上", "下", "说明"))
        d = [x for x in DIMS if x["p"] is not None and inside(x["p"][0], x["p"][1], b)]
        big = sorted({round(x["m"]) for x in d if x["m"] and x["m"] > 20000}, reverse=True)[:10]
        print("\n==", k, "| 图名", sorted(set(title)), "| 表", tab, "| 文字", len(ts), "| 尺寸标注", len(d), "| 最大的几个尺寸", big)
        print("   ", [(a if n == 1 else "%s×%d" % (a, n)) for a, n in other.most_common(60)])
