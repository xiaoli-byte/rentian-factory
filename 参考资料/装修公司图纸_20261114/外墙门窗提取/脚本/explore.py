# -*- coding: utf-8 -*-
"""看缓存：图层统计、柱框、外墙附近的长线、门窗图层的线、CH/LD/H 文字。环境变量 EX_SHEETS、EX_MODE。"""
import os, sys, json, math
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
KEYS = [k for k in os.environ.get("EX_SHEETS", "26-1F-原始").split(",") if k]
MODE = os.environ.get("EX_MODE", "summary")


def load(key):
    with open(os.path.join(HERE, "cache", key + ".json"), encoding="utf-8") as f:
        return json.load(f)


for key in KEYS:
    D = load(key)
    print("\n=====", key)
    print("图层(线)", Counter(s[4] for s in D["segs"]).most_common(30))
    print("图层(弧)", Counter(a[5] for a in D["arcs"]).most_common(10))
    print("块", Counter((i["name"], i["layer"]) for i in D["inserts"]).most_common(20))
    cols = [h for h in D["hatches"] if 0.3 <= h[2] - h[0] <= 0.9 and 0.3 <= h[3] - h[1] <= 0.9]
    print("柱框外包 lx %.3f–%.3f  ly %.3f–%.3f" % (min(c[0] for c in cols), max(c[2] for c in cols), min(c[1] for c in cols), max(c[3] for c in cols)))
    oth = [h for h in D["hatches"] if h not in cols]
    for h in oth:
        print("  其它填充", [round(v, 3) for v in h[:4]], h[4], h[5])
    if MODE in ("cols", "all"):
        for c in sorted(cols, key=lambda c: (c[1], c[0])):
            print("  柱 lx %.3f–%.3f ly %.3f–%.3f" % (c[0], c[2], c[1], c[3]))
    if MODE in ("texts", "all"):
        for t in sorted(D["texts"], key=lambda t: (t[1], t[0])):
            if -3 < t[0] < 31 and -3 < t[1] < 53:
                print("  T %7.3f %7.3f  %-30s %s h=%s" % (t[0], t[1], t[2][:40], t[3], t[4]))
    if MODE in ("lines", "all"):
        lay = os.environ.get("EX_LAYER")
        mn = float(os.environ.get("EX_MIN", "0.3"))
        rows = []
        for s in D["segs"]:
            if lay and s[4] != lay:
                continue
            L = math.hypot(s[2] - s[0], s[3] - s[1])
            if L < mn:
                continue
            if abs(s[0] - s[2]) < 0.003:
                rows.append(("V", round(s[0], 3), round(min(s[1], s[3]), 3), round(max(s[1], s[3]), 3), s[4], s[6]))
            elif abs(s[1] - s[3]) < 0.003:
                rows.append(("H", round(s[1], 3), round(min(s[0], s[2]), 3), round(max(s[0], s[2]), 3), s[4], s[6]))
            else:
                rows.append(("D", round(s[0], 3), round(s[1], 3), round(s[2], 3), round(s[3], 3), s[4], s[6]))
        for r in sorted(set(rows), key=lambda r: (r[0], r[1], r[2])):
            print("  ", r)
    if MODE in ("dims", "all"):
        for d in D["dims"]:
            print("  DIM", round(d["m"] or 0), d["text"], [round(v, 2) for v in d["p2"]] if d["p2"] else None, [round(v, 2) for v in d["p3"]] if d["p3"] else None, d["layer"])
