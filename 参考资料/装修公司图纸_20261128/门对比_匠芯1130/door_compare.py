# -*- coding: utf-8 -*-
"""pdf_doors.json 的门弧 → 门（单开 / 双开、墙向、洞口段），和我们 FLOORS 里的 doors_cad 逐樘对。
用法：python -X utf8 door_compare.py fu.py pdf_doors.json out.json"""
import json
import math
import sys

ns = {}
exec(open(sys.argv[1], encoding="utf-8").read(), ns)
FL = ns["FLOORS"]
cad_walls, cad_doors = ns["cad_walls"], ns["cad_doors"]
ARCS = json.load(open(sys.argv[2], encoding="utf-8"))


def axis(v):
    """端点相对门轴的方向：'x' / 'y'（不轴向返回 None）"""
    dx, dy = v
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return None
    if abs(dy) / L < 0.25:
        return "x"
    if abs(dx) / L < 0.25:
        return "y"
    return None


def door_lines(fl):
    out = []
    for h, at, a, b, t, typ in cad_walls(fl) or []:
        out.append((h, at, a, b))
    for d in cad_doors(fl):
        x0, y0, x1, y1 = d["seg"]
        if abs(y0 - y1) < 0.02:
            out.append((True, y0, min(x0, x1), max(x0, x1)))
        else:
            out.append((False, x0, min(y0, y1), max(y0, y1)))
    return out


def on_wall(lines, h, at, pos, tol=0.15, reach=0.35):
    return any(L[0] == h and abs(L[1] - at) < tol and L[2] - reach <= pos <= L[3] + reach for L in lines)


def analyze(fl, arcs):
    lines = door_lines(fl)
    for a in arcs:
        c = a["c"]
        a["ends"] = []
        for p in (a["p0"], a["p1"]):
            v = (p[0] - c[0], p[1] - c[1])
            a["ends"].append((axis(v), p, v))
    used = set()
    doors = []
    # 双开：两段弧的某个端点重合（合缝），门轴连线轴向
    for i, A in enumerate(arcs):
        if i in used:
            continue
        for j, B in enumerate(arcs):
            if j <= i or j in used:
                continue
            for ax_a, pa, va in A["ends"]:
                for ax_b, pb, vb in B["ends"]:
                    if ax_a and ax_a == ax_b and math.hypot(pa[0] - pb[0], pa[1] - pb[1]) < 0.12:
                        hh = A["c"], B["c"]
                        if ax_a == "x" and abs(hh[0][1] - hh[1][1]) < 0.1:
                            h, at = True, (hh[0][1] + hh[1][1]) / 2
                            s0, s1 = sorted((hh[0][0], hh[1][0]))
                        elif ax_a == "y" and abs(hh[0][0] - hh[1][0]) < 0.1:
                            h, at = False, (hh[0][0] + hh[1][0]) / 2
                            s0, s1 = sorted((hh[0][1], hh[1][1]))
                        else:
                            continue
                        # 开向：另一端（开着的那端）在墙哪边
                        other = [e for e in A["ends"] if e[0] != ax_a]
                        side = 0
                        if other:
                            v = other[0][2]
                            side = 1 if (v[1] if h else v[0]) > 0 else -1
                        doors.append(dict(kind="双开", h=h, at=round(at, 3), a=round(s0, 3), b=round(s1, 3), w=round(s1 - s0, 3),
                                          side=side, r=(A["r"], B["r"])))
                        used |= {i, j}
                        break
                if i in used:
                    break
            if i in used:
                break
    # 单开：闭合那端在墙上（我们的墙线 / 门线），另一端是开着的门扇
    for i, A in enumerate(arcs):
        if i in used:
            continue
        c = A["c"]
        cand = []
        for k, (ax_e, p, v) in enumerate(A["ends"]):
            if ax_e is None:
                continue
            h = ax_e == "x"
            at = c[1] if h else c[0]
            pos = (c[0] + p[0]) / 2 if h else (c[1] + p[1]) / 2
            cand.append((on_wall(lines, h, at, pos), k, h, at, p, v))
        good = [q for q in cand if q[0]]
        pick = good[0] if len(good) == 1 else None
        if pick is None and cand:
            pick = None
        if pick is None:
            doors.append(dict(kind="单开?", c=c, r=A["r"], ends=[(e[0], e[1]) for e in A["ends"]], note="墙向不定"))
            continue
        _, k, h, at, p, v = pick
        s = (c[0], p[0]) if h else (c[1], p[1])
        s0, s1 = sorted(s)
        ov = [e for e in A["ends"] if e is not A["ends"][k]][0]
        side = 1 if ((ov[2][1] if h else ov[2][0]) > 0) else -1
        doors.append(dict(kind="单开", h=h, at=round(at, 3), a=round(s0, 3), b=round(s1, 3), w=round(s1 - s0, 3), side=side, r=A["r"],
                          hinge=round(c[0] if h else c[1], 3)))
    # 我们的门
    ours = []
    for d in cad_doors(fl):
        x0, y0, x1, y1 = d["seg"]
        h = abs(y0 - y1) < 0.02
        ours.append(dict(id=d.get("id"), type=d.get("type"), h=h, at=round(y0 if h else x0, 3),
                         a=round(min(x0, x1) if h else min(y0, y1), 3), b=round(max(x0, x1) if h else max(y0, y1), 3)))
    for o in ours:
        o["w"] = round(o["b"] - o["a"], 3)
    # 配对：同向、墙线 0.25 内、段重叠或离得近（2 m 内）
    pairs, left = [], list(range(len(doors)))
    for o in ours:
        best = None
        for j in left:
            D = doors[j]
            if "h" not in D or D["h"] != o["h"] or abs(D["at"] - o["at"]) > 0.3:
                continue
            gap = max(D["a"] - o["b"], o["a"] - D["b"], 0)
            if gap > 2.5:
                continue
            score = gap + abs((D["a"] + D["b"]) / 2 - (o["a"] + o["b"]) / 2) * 0.1
            if best is None or score < best[0]:
                best = (score, j)
        if best:
            left.remove(best[1])
            pairs.append((o, doors[best[1]]))
        else:
            pairs.append((o, None))
    good = sum(1 for o, D in pairs if D is not None and abs(D["at"] - o["at"]) < 0.12 and abs((D["a"] + D["b"] - o["a"] - o["b"]) / 2) < 0.2)
    return pairs, [doors[j] for j in left], good, ours, doors


res = {}
for key, data in ARCS.items():
    fl = FL[key]
    rs = {k: analyze(fl, v) for k, v in data["variants"].items()}
    vk = max(rs, key=lambda k: rs[k][2])
    pairs, extra, good, ours, doors = rs[vk]
    res[key] = dict(pairs=pairs, extra=extra, variant=vk)
    print("=" * 20, key, "我们", len(ours), "匠芯", len(doors), "对上", good, "翻转", vk, "各向", {k: r[2] for k, r in rs.items()})
    for o, D in pairs:
        tag = o["type"] if o["type"] in ("单开", "双开") else o["type"][:10]
        if D is None:
            print(f"  [我们有、匠芯无] {o['id']:<16} {tag:<10} {'h' if o['h'] else 'v'} at {o['at']:6.2f}  {o['a']:6.2f}–{o['b']:6.2f}  w {o['w']:.2f}")
            continue
        dpos = ((D["a"] + D["b"]) - (o["a"] + o["b"])) / 2
        flag = "" if abs(D["w"] - o["w"]) < 0.06 and abs(dpos) < 0.1 and abs(D["at"] - o["at"]) < 0.1 else "  ◀"
        print(f"  {o['id']:<16} {tag:<10} {'h' if o['h'] else 'v'} at {o['at']:6.2f}|{D['at']:6.2f}  我们 {o['a']:6.2f}–{o['b']:6.2f} w {o['w']:.2f}"
              f"  | 匠芯 {D['kind']} {D['a']:6.2f}–{D['b']:6.2f} w {D['w']:.2f} 开向 {D['side']:+d}{flag}")
    for D in extra:
        if "h" in D:
            print(f"  [匠芯有、我们无] {D['kind']} {'h' if D['h'] else 'v'} at {D['at']:6.2f}  {D['a']:6.2f}–{D['b']:6.2f} w {D['w']:.2f} 开向 {D['side']:+d}")
        else:
            print(f"  [匠芯弧，墙向不定] c {D['c']} r {D['r']} ends {D['ends']}")
json.dump(res, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
