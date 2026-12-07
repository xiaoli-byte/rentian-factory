# -*- coding: utf-8 -*-
"""列出某张图在某个局部坐标框里的线（横 / 竖 / 斜）、弧、文字、尺寸、填充、块。环境变量：
DU_SHEET 图名；DU_FRAME std / back / w28（28-外墙，加偏移 3.42 / 0.72）；DU_BOX lx0,ly0,lx1,ly1；
DU_OUT=1 只要楼外（去掉 W×D 楼体框里的）；DU_W / DU_D 楼外皮尺寸；DU_MIN 最短线长；DU_WHAT 逗号分隔 segs,arcs,texts,dims,hatch,ins"""
import os, math
from common import load, frame_std, frame_back, local, seg_hv

key = os.environ["DU_SHEET"]
C = load(key)
fr = os.environ.get("DU_FRAME", "std")
tf = frame_back(C) if fr == "back" else frame_std(C, 3.42, 0.72) if fr == "w28" else frame_std(C)
L = local(C, tf)
B = [float(v) for v in os.environ.get("DU_BOX", "-20,-20,60,80").split(",")]
W, D = float(os.environ.get("DU_W", "27.05")), float(os.environ.get("DU_D", "50.07"))
OUTONLY = os.environ.get("DU_OUT") == "1"
MIN = float(os.environ.get("DU_MIN", "0.05"))
WHAT = os.environ.get("DU_WHAT", "segs,arcs,texts,dims,hatch,ins").split(",")


def inb(x, y):
    if not (B[0] <= x <= B[2] and B[1] <= y <= B[3]):
        return False
    if OUTONLY and (-0.01 < x < W + 0.01 and -0.01 < y < D + 0.01):
        return False
    return True


if "segs" in WHAT:
    rows = []
    for s in L["segs"]:
        if not (inb(s[0], s[1]) or inb(s[2], s[3])):
            continue
        ln = math.hypot(s[2] - s[0], s[3] - s[1])
        if ln < MIN:
            continue
        hv = seg_hv(s)
        if hv:
            rows.append((hv[0], round(hv[1], 3), round(hv[2], 3), round(hv[3], 3), s[4], s[6][:14], s[7]))
        else:
            rows.append(("X", round(s[0], 3), round(s[1], 3), round(s[2], 3), s[4], s[6][:14], s[7], round(s[3], 3)))
    for r in sorted(set(rows), key=lambda r: (r[0], r[1], r[2])):
        if r[0] == "V":
            print("V lx=%7.3f ly %7.3f–%7.3f  %s %s #%s" % r[1:])
        elif r[0] == "H":
            print("H ly=%7.3f lx %7.3f–%7.3f  %s %s #%s" % r[1:])
        else:
            print("X (%7.3f,%7.3f)->(%7.3f,%7.3f) %s %s #%s" % (r[1], r[2], r[3], r[7], r[4], r[5], r[6]))
if "arcs" in WHAT:
    for a in L["arcs"]:
        if inb(*a["c"]):
            print("A c(%.3f,%.3f) r%.3f p0(%.3f,%.3f) p1(%.3f,%.3f) %s %s" % (a["c"][0], a["c"][1], a["r"], a["p0"][0], a["p0"][1], a["p1"][0], a["p1"][1], a["layer"], a["blk"][:14]))
if "texts" in WHAT:
    for t in L["texts"]:
        if inb(*t[0]):
            print("T (%.3f,%.3f) %s | %s h%.0f" % (t[0][0], t[0][1], t[1][:40], t[2], t[3]))
if "dims" in WHAT:
    for d in L["dims"]:
        if d["p2"] and (inb(*d["p2"]) or inb(*d["p3"])):
            print("D %.0f (%.3f,%.3f)-(%.3f,%.3f) %s" % (d["m"], d["p2"][0], d["p2"][1], d["p3"][0], d["p3"][1], d["text"]))
if "hatch" in WHAT:
    for h in L["hatches"]:
        if inb(h[0], h[1]) or inb(h[2], h[3]):
            print("HATCH [%.3f,%.3f,%.3f,%.3f] %s %s  %.3f×%.3f" % (h[0], h[1], h[2], h[3], h[4], h[5], h[2] - h[0], h[3] - h[1]))
if "ins" in WHAT:
    for i in L["inserts"]:
        if inb(*i["at"]):
            print("INS %s %s at(%.3f,%.3f) bbox %s" % (i["name"][:20], i["layer"], i["at"][0], i["at"][1], [round(v, 3) for v in i["bbox"]] if i["bbox"] else None))
