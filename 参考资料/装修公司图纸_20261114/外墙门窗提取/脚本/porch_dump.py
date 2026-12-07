# -*- coding: utf-8 -*-
"""28-外墙：列出西南角（lx -6~1.5, ly -3~8）的全部线、弧、填充、文字（楼内局部坐标）。"""
import os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "cache", "28-外墙.json"), encoding="utf-8") as f:
    C = json.load(f)
B = [float(v) for v in os.environ.get("PD_BOX", "-6,-3,1.5,8").split(",")]
ins = lambda x, y: B[0] <= x <= B[2] and B[1] <= y <= B[3]
for s in C["segs"]:
    if ins(s[0], s[1]) or ins(s[2], s[3]):
        L = math.hypot(s[2] - s[0], s[3] - s[1])
        if L >= float(os.environ.get("PD_MIN", "0.05")):
            print("seg %8.3f %8.3f -> %8.3f %8.3f  L%.3f %s %s" % (s[0], s[1], s[2], s[3], L, s[4], s[6][:12]))
for a in C["arcs"]:
    if ins(a[0], a[1]):
        print("arc", a[:6])
for h in C["hatches"]:
    if ins(h[0], h[1]):
        print("hatch", [round(v, 3) for v in h[:4]], h[4])
for t in C["texts"]:
    if ins(t[0], t[1]):
        print("text", t)
for d in C["dims"]:
    if d["p"] and ins(d["p"][0], d["p"][1]):
        print("dim", round(d["m"]), d["p2"], d["p3"])
