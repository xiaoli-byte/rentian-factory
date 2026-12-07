# -*- coding: utf-8 -*-
"""CH/LD/H/卷闸门 文字里离外墙较远（>1.6 m）的，列出来（室内门窗，不进外墙清单，只在 notes 里提）。"""
import json, re, os
HERE = os.path.dirname(os.path.abspath(__file__))
SH = {"26": (27.05, 50.07), "28": (26.69, 49.07)}
for k in ["26-1F-原始", "26-2F-原始", "26-3F-原始", "28-1F-原始", "28-2F-原始", "28-3F-原始"]:
    with open(os.path.join(HERE, "cache", k + ".json"), encoding="utf-8") as f:
        C = json.load(f)
    W, D = SH[k[:2]]
    for t in C["texts"]:
        if not re.search(r"CH|LD|H ?:|H：|卷|门", t[2]):
            continue
        lx, ly = t[0], t[1]
        if not (-3 < lx < W + 3 and -3 < ly < D + 3):
            continue
        dmin = min(abs(lx), abs(W - lx), abs(ly), abs(D - ly))
        print(k, "lx %.2f ly %.2f  距外墙 %.2f" % (lx, ly, dmin), t[2], "  <-- 室内" if dmin > 1.6 else "")
