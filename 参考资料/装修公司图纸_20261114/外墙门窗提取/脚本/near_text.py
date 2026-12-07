# -*- coding: utf-8 -*-
"""列出文字附近（半径 NT_R）的所有线段和弧，看文字旁有没有引线 / 符号。环境变量 NT_SHEET、NT_PAT、NT_R。"""
import os, json, math, re
HERE = os.path.dirname(os.path.abspath(__file__))
key = os.environ["NT_SHEET"]; pat = os.environ.get("NT_PAT", "^H"); R = float(os.environ.get("NT_R", "0.6"))
with open(os.path.join(HERE, "cache", key + ".json"), encoding="utf-8") as f:
    C = json.load(f)
for t in C["texts"]:
    if not re.search(pat, t[2]):
        continue
    print("\n#", t[2], "at lx %.3f ly %.3f" % (t[0], t[1]), t[3])
    for s in C["segs"]:
        d = min(math.hypot(s[0] - t[0], s[1] - t[1]), math.hypot(s[2] - t[0], s[3] - t[1]))
        if d < R and s[4] not in ("01-原建筑墙、柱",):
            print("   seg %.3f,%.3f -> %.3f,%.3f  %s %s" % (s[0], s[1], s[2], s[3], s[4], s[6]))
    for a in C["arcs"]:
        if math.hypot(a[0] - t[0], a[1] - t[1]) < R + a[2]:
            print("   arc c %.3f,%.3f r %.3f %s" % (a[0], a[1], a[2], a[5]))
