# -*- coding: utf-8 -*-
"""读缓存 + 楼内局部坐标换算。lx 从该栋西墙外皮往东，ly 从南墙外皮往北（m）。
一般图：图上左 = 北、下 = 西，y0 = 柱框最小 Y，x1 = 柱框最大 X，lx = (Y - y0)/1000，ly = (x1 - X)/1000。
26-后楼-* 两张图转了 180°（右 = 北、下 = 东），主楼画成一个填充框，见 frame_back()。"""
import os, pickle, math
HERE = os.path.dirname(os.path.abspath(__file__))


def load(key):
    with open(os.path.join(HERE, "cache", key + ".pkl"), "rb") as f:
        return pickle.load(f)


def cols_of(C):
    return [h for h in C["hatches"] if 300 <= h[2] - h[0] <= 900 and 300 <= h[3] - h[1] <= 900]


def frame_std(C, dlx=0.0, dly=0.0):
    cols = cols_of(C)
    y0 = min(c[1] for c in cols) + dlx * 1000
    x1 = max(c[2] for c in cols) - dly * 1000
    return lambda p: ((p[1] - y0) / 1000.0, (x1 - p[0]) / 1000.0)


def frame_back(C):
    """26-后楼：主楼填充框 X 441232~491302（南→北）、Y -858237(东)~-831187(西)。lx = (Ymax - Y)/1000，ly = (X - Xmin)/1000"""
    big = max(C["hatches"], key=lambda h: (h[2] - h[0]) * (h[3] - h[1]))
    X0, Ymax = big[0], big[3]
    return lambda p: ((Ymax - p[1]) / 1000.0, (p[0] - X0) / 1000.0)


def local(C, tf):
    """全部几何转成局部坐标，返回 dict(segs=[(lx0,ly0,lx1,ly1,layer,kind,blk,idx)], arcs=[(cx,cy,r,a0,a1,layer,blk,idx)] ...)
    弧的角度按局部坐标重新算（局部坐标系是世界坐标旋转出来的，角度只差一个常数，这里直接用端点重算）。"""
    out = dict(segs=[], arcs=[], texts=[], dims=[], hatches=[], inserts=[], circles=[])
    for s in C["segs"]:
        a, b = tf((s[0], s[1])), tf((s[2], s[3]))
        out["segs"].append((a[0], a[1], b[0], b[1]) + tuple(s[4:]))
    for a in C["arcs"]:
        c = tf((a[0], a[1]))
        r = a[2] / 1000.0
        # 端点（世界）
        p0 = (a[0] + a[2] * math.cos(math.radians(a[3])), a[1] + a[2] * math.sin(math.radians(a[3])))
        p1 = (a[0] + a[2] * math.cos(math.radians(a[4])), a[1] + a[2] * math.sin(math.radians(a[4])))
        out["arcs"].append(dict(c=c, r=r, p0=tf(p0), p1=tf(p1), layer=a[5], blk=a[6], idx=a[7], world=a[:5]))
    for t in C["texts"]:
        out["texts"].append((tf((t[0], t[1])), t[2], t[3], t[4]))
    for d in C["dims"]:
        out["dims"].append(dict(m=d["m"], p2=tf(d["p2"]) if d["p2"] else None, p3=tf(d["p3"]) if d["p3"] else None, text=d["text"]))
    for h in C["hatches"]:
        a, b = tf((h[0], h[1])), tf((h[2], h[3]))
        out["hatches"].append((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]), h[4], h[5]))
    for i in C["inserts"]:
        bb = i["bbox"]
        if bb:
            a, b = tf((bb[0], bb[1])), tf((bb[2], bb[3]))
            bb = (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))
        out["inserts"].append(dict(name=i["name"], layer=i["layer"], at=tf(i["at"]), bbox=bb, idx=i["idx"]))
    for c in C["circles"]:
        out["circles"].append((tf((c[0], c[1])), c[2] / 1000.0, c[3], c[4]))
    return out


def seg_hv(s, tol=0.005):
    """横 / 竖分类：('V', lx, ly0, ly1) 或 ('H', ly, lx0, lx1) 或 None（斜线）"""
    if abs(s[0] - s[2]) < tol:
        return ("V", (s[0] + s[2]) / 2, min(s[1], s[3]), max(s[1], s[3]))
    if abs(s[1] - s[3]) < tol:
        return ("H", (s[1] + s[3]) / 2, min(s[0], s[2]), max(s[0], s[2]))
    return None
