# -*- coding: utf-8 -*-
"""28栋 2F / 3F 平面布置图 → 结构化 JSON + 核对图。
几何来源：extract_cache.py 生成的缓存（局部坐标 m）；房间、门的划分在 floor_specs.py 里按 CAD 线逐条定。
运行：BF_FLOORS=28栋2F,28栋3F python build_floor.py（默认两层都跑）。"""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import walls_auto as WA
from floor_specs import SPECS

OUT_DIR = os.path.abspath(os.path.join(HERE, ".."))
SHELL = dict(W=26.69, D=49.07, t=0.2)
IN = (0.2, 0.2, 26.49, 48.87)      # 外墙内皮


def r3(v):
    return round(float(v) + 0.0, 3)


def R(lst):
    return [r3(v) for v in lst]


def rect_area(r):
    return max(0.0, r[2] - r[0]) * max(0.0, r[3] - r[1])


def in_rects(p, rects, tol=1e-6):
    return any(r[0] - tol <= p[0] <= r[2] + tol and r[1] - tol <= p[1] <= r[3] + tol for r in rects)


def overlap_area(rs):
    s = 0.0
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            w = min(a[2], b[2]) - max(a[0], b[0]); h = min(a[3], b[3]) - max(a[1], b[1])
            if w > 1e-6 and h > 1e-6:
                s += w * h
    return s


def door_sides(seg, d=0.13):
    x0, y0, x1, y1 = seg
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    if abs(x0 - x1) < 1e-6:      # 竖向门洞（在南北走向的墙上）→ 法线沿 x
        return (mx - d, my), (mx + d, my)
    return (mx, my - d), (mx, my + d)


def on_boundary(seg, rects):
    a, b = door_sides(seg)
    return in_rects(a, rects) != in_rects(b, rects)


def inside_both(seg, rects):
    a, b = door_sides(seg)
    return in_rects(a, rects) and in_rects(b, rects)


def cut_walls(walls, doors, tol=0.16):
    out = []
    for w in walls:
        pieces = [w]
        for d in doors:
            seg = d["seg"]
            vert_d = abs(seg[0] - seg[2]) < 1e-6
            new = []
            for p in pieces:
                vert_w = abs(p["a"][0] - p["b"][0]) < 1e-6
                if vert_w != vert_d:
                    new.append(p); continue
                if vert_w:
                    if abs(p["a"][0] - seg[0]) > max(tol, p["t"] / 2 + 0.02):
                        new.append(p); continue
                    lo, hi = sorted((p["a"][1], p["b"][1])); dl, dh = sorted((seg[1], seg[3]))
                else:
                    if abs(p["a"][1] - seg[1]) > max(tol, p["t"] / 2 + 0.02):
                        new.append(p); continue
                    lo, hi = sorted((p["a"][0], p["b"][0])); dl, dh = sorted((seg[0], seg[2]))
                if dh <= lo + 1e-6 or dl >= hi - 1e-6:
                    new.append(p); continue
                for a, b in ((lo, dl), (dh, hi)):
                    if b - a >= 0.04:
                        q = dict(p)
                        if vert_w:
                            q["a"] = [p["a"][0], a]; q["b"] = [p["a"][0], b]
                        else:
                            q["a"] = [a, p["a"][1]]; q["b"] = [b, p["a"][1]]
                        new.append(q)
            pieces = new
        out += pieces
    return out


def seg_in_zone(w, z):
    return all(z[0] - 1e-6 <= q[0] <= z[2] + 1e-6 and z[1] - 1e-6 <= q[1] <= z[3] + 1e-6 for q in (w["a"], w["b"]))


def has_center_line(D, w, segs):
    """玻璃隔断：两条边线中间还有一条线"""
    vert = abs(w["a"][0] - w["b"][0]) < 1e-6
    lo, hi = (sorted((w["a"][1], w["b"][1])) if vert else sorted((w["a"][0], w["b"][0])))
    c = w["a"][0] if vert else w["a"][1]
    cov = 0.0
    for s in segs:
        if (s[0] == "V") != vert:
            continue
        if abs(s[1] - c) <= 0.004:
            cov += max(0.0, min(hi, s[3]) - max(lo, s[2]))
    return cov >= 0.5 * (hi - lo)


def build(fname):
    S = SPECS[fname]
    D = WA.load(S["sheet"])
    # ---------- 墙 ----------
    leaf_like = []
    for p in D["prims"]:
        if p["k"] == "pline" and not p["blk"] and len(p["pts"]) == 5:
            b = WA.bbox(p["pts"])
            w, h = b[2] - b[0], b[3] - b[1]
            if min(w, h) <= 0.05 and 0.5 <= max(w, h) <= 1.0:
                leaf_like.append(b)
    excl = [tuple(b) for b in S.get("exclude", [])] + leaf_like
    segs = WA.segments(D, exclude_boxes=excl)
    allsegs = WA.segments(D)
    cands = [c for c in WA.pair(segs) if not WA.is_shell(c)]
    walls = []
    for c in cands:
        k, a, b, lo, hi = c
        if (hi - lo) < 0.6 * (b - a):
            continue
        w = WA.to_wall(c)
        walls.append(w)
    walls = [w for w in walls if not any(seg_in_zone(w, z) for z in S.get("drop", []))]
    for w in walls:
        if w["t"] <= 0.031:
            w["type"] = "其它"
            w["note"] = "隔断（厚 %.2f）" % w["t"]
        elif has_center_line(D, w, allsegs):
            w["type"] = "玻璃"
        else:
            w["type"] = "隔墙"
    for w in S.get("add_walls", []):
        walls.append(dict(w))
    doors = S["doors"]
    walls = cut_walls(walls, [d for d in doors if d.get("cut", True)])
    walls = [w for w in walls if math.hypot(w["b"][0] - w["a"][0], w["b"][1] - w["a"][1]) >= 0.06]
    for w in walls:   # 很短的墙垛（门框边、柱边）不判玻璃
        if w["type"] == "玻璃" and math.hypot(w["b"][0] - w["a"][0], w["b"][1] - w["a"][1]) <= 0.12:
            w["type"] = "隔墙"
    # 合并同线、同厚、首尾相接的墙
    walls.sort(key=lambda w: (abs(w["a"][0] - w["b"][0]) < 1e-6, w["a"][0] if abs(w["a"][0] - w["b"][0]) < 1e-6 else w["a"][1], w["t"], min(w["a"][0], w["b"][0]) + min(w["a"][1], w["b"][1])))
    merged = []
    for w in walls:
        if merged:
            m = merged[-1]
            vm = abs(m["a"][0] - m["b"][0]) < 1e-6; vw = abs(w["a"][0] - w["b"][0]) < 1e-6
            if vm == vw and m["t"] == w["t"] and m.get("type") == w.get("type") and m.get("note") == w.get("note"):
                if vm and abs(m["a"][0] - w["a"][0]) < 1e-6 and abs(max(m["a"][1], m["b"][1]) - min(w["a"][1], w["b"][1])) < 0.003:
                    m["b"] = [m["a"][0], max(w["a"][1], w["b"][1])]; continue
                if (not vm) and abs(m["a"][1] - w["a"][1]) < 1e-6 and abs(max(m["a"][0], m["b"][0]) - min(w["a"][0], w["b"][0])) < 0.003:
                    m["b"] = [max(w["a"][0], w["b"][0]), m["a"][1]]; continue
        merged.append(dict(w, a=list(w["a"]), b=list(w["b"])))
    walls = merged
    # ---------- 房间 ----------
    rooms = []
    for rm in S["rooms"]:
        rects = rm["rects"]
        ov = overlap_area(rects)
        area = sum(rect_area(r) for r in rects) - ov
        ds = [d for d in doors if on_boundary(d["seg"], rects)]
        item = dict(name=rm["name"], label_area=rm.get("label_area"), label_at=R(rm["label_at"]) if rm.get("label_at") else None,
                    rects=[R(r) for r in rects], calc_area=r3(area), enclosed=rm["enclosed"],
                    doors=[R(d["seg"]) for d in ds], door_types=[d["type"] for d in ds])
        if rm.get("note"):
            item["note"] = rm["note"]
        if ov > 1e-6:
            print("!! 房间内部矩形重叠", rm["name"], ov)
        rooms.append(item)
    cores = []
    for c in S["cores"]:
        rects = c["rects"]
        ds = [d for d in doors if on_boundary(d["seg"], rects)]
        inner = [d for d in doors if inside_both(d["seg"], rects)]
        item = dict(name=c["name"], kind=c["kind"], rects=[R(r) for r in rects], doors=[R(d["seg"]) for d in ds], door_types=[d["type"] for d in ds])
        if inner:
            item["inner_doors"] = [R(d["seg"]) for d in inner]
            item["inner_door_types"] = [d["type"] for d in inner]
        if c.get("label_area") is not None:
            item["label_area"] = c["label_area"]
            item["calc_area"] = r3(sum(rect_area(r) for r in rects))
        if c.get("note"):
            item["note"] = c["note"]
        cores.append(item)
    # 门没挂到任何房间 / 核心的
    for d in doors:
        hit = [r["name"] for r in rooms if R(d["seg"]) in r["doors"]] + [c["name"] for c in cores if R(d["seg"]) in c["doors"] or R(d["seg"]) in c.get("inner_doors", [])]
        if not hit:
            print("!! 门没挂上", d)
    # ---------- 桌椅、设备 ----------
    def room_of(p):
        hits = [r for r in rooms if in_rects(p, r["rects"])]
        hits += [dict(name=c["name"], calc_area=sum(rect_area(q) for q in c["rects"])) for c in cores if in_rects(p, c["rects"])]
        if not hits:
            return None
        return max(hits, key=lambda r: r["calc_area"])["name"]

    tables = []
    for t in S.get("tables", []):
        c = ((t[0] + t[2]) / 2, (t[1] + t[3]) / 2)
        tables.append(dict(rect=R(t), room=room_of(c)))
    furniture = []
    for f in S.get("furniture", []):
        r = f["rect"]
        c = ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
        item = dict(type=f["type"], rect=R(r), room=room_of(c))
        if f.get("name"):
            item["name"] = f["name"]
        furniture.append(item)
    bmap = S.get("furniture_blocks", {})
    for ins in D["inserts"]:
        if ins["name"] in bmap and ins["bbox"]:
            typ, nm = bmap[ins["name"]]
            r = ins["bbox"]
            c = ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
            item = dict(type=typ, rect=R(r), room=room_of(c), block=ins["name"])
            if nm:
                item["name"] = nm
            furniture.append(item)
    furniture.sort(key=lambda f: (f["type"], f["rect"][1], f["rect"][0]))
    equip = []
    for e in S.get("equip", []):
        item = {k: (R(v) if k in ("rect", "seg") else v) for k, v in e.items()}
        equip.append(item)
    # ---------- 文字 ----------
    texts = []
    for t in sorted(D["texts"], key=lambda t: (-t[1], t[0])):
        if t[2].startswith(("CH:", "LD:")):
            continue
        texts.append([r3(t[0]), r3(t[1]), t[2], t[3]])
    texts += S.get("extra_texts", [])
    cols = sorted([R(c) for c in D["columns"]], key=lambda c: (c[1], c[0]))
    out = dict(floor=fname, sheet=S["sheet"], shell=SHELL, columns=cols, cores=cores, rooms=rooms,
               walls=[dict(a=R(w["a"]), b=R(w["b"]), t=r3(w["t"]), type=w["type"], **({"note": w["note"]} if w.get("note") else {}),
                           **({"single_line": True} if w.get("single_line") else {})) for w in walls],
               tables=tables, furniture=furniture, equip=equip, texts=texts, notes=S["notes"])
    fn = os.path.join(OUT_DIR, fname + ".json")
    with open(fn, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("写出", fn)
    # ---------- 报告 ----------
    print("%-22s %8s %8s %7s %s" % ("房间", "图上", "计算", "差", "门"))
    for r in rooms:
        la = r["label_area"]
        diff = ("%+.1f%%" % ((r["calc_area"] - la) / la * 100)) if la else ""
        print("%-22s %8s %8.2f %7s %d %s" % (r["name"], la, r["calc_area"], diff, len(r["doors"]), r["door_types"]))
    for c in cores:
        print("核心 %-10s 门 %s %s 内门 %d" % (c["name"], c["doors"], c["door_types"], len(c.get("inner_doors", []))))
    # 覆盖检查（0.05 m 栅格）
    step = 0.05
    nx = int((IN[2] - IN[0]) / step); ny = int((IN[3] - IN[1]) / step)
    allr = [q for r in rooms for q in r["rects"]] + [q for c in cores for q in c["rects"]]
    unc = 0; cells = []
    for i in range(nx):
        x = IN[0] + (i + 0.5) * step
        for j in range(ny):
            y = IN[1] + (j + 0.5) * step
            if not in_rects((x, y), allr, tol=0):
                unc += 1; cells.append((i, j))
    print("未覆盖面积 %.2f m²" % (unc * step * step))
    if cells:
        # 粗略列出未覆盖的块
        from collections import defaultdict
        seen = set(); blocks = []
        cs = set(cells)
        for c0 in cells:
            if c0 in seen:
                continue
            stack = [c0]; seen.add(c0); comp = []
            while stack:
                c = stack.pop(); comp.append(c)
                for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    n = (c[0] + d[0], c[1] + d[1])
                    if n in cs and n not in seen:
                        seen.add(n); stack.append(n)
            if len(comp) * step * step >= 0.05:
                xs = [c[0] for c in comp]; ys = [c[1] for c in comp]
                blocks.append((len(comp) * step * step, IN[0] + min(xs) * step, IN[0] + (max(xs) + 1) * step, IN[1] + min(ys) * step, IN[1] + (max(ys) + 1) * step))
        for b in sorted(blocks, reverse=True)[:15]:
            print("   未覆盖 %.2f m²  lx %.2f–%.2f ly %.2f–%.2f" % b)
    # 房间之间重叠（不同房间，非包含关系的报出来）
    for i, a in enumerate(rooms):
        for b in rooms[i + 1:]:
            s = 0.0
            for ra in a["rects"]:
                for rb in b["rects"]:
                    w = min(ra[2], rb[2]) - max(ra[0], rb[0]); h = min(ra[3], rb[3]) - max(ra[1], rb[1])
                    if w > 1e-6 and h > 1e-6:
                        s += w * h
            if s > 0.02:
                print("   房间重叠 %s / %s  %.2f m²" % (a["name"], b["name"], s))
    return out, D


if __name__ == "__main__":
    import check_plot
    for f in os.environ.get("BF_FLOORS", "28栋2F,28栋3F").split(","):
        out, D = build(f)
        check_plot.plot(out, D, os.path.join(OUT_DIR, f + "_核对.png"))
