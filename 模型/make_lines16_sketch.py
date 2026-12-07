# -*- coding: utf-8 -*-
"""2026-12-03 用户「先把所有产线按照16米的尺寸来，超出的我看怎么调整，先给我草图平面图就好」。
只出草图，不改 floors_upper / 三维页。规则：线头不动（南北向线头在北、26栋2F 线5 线头在西），线尾伸缩到 16 m；
伸出去的那段（连两边各 CHAIR_ZONE 坐人）碰到别的线 / 座位 / 设备 / 柱 / 墙 / 楼梯电梯 / 堆货区就算超出，标红；
只是压进通道的标橙（能放下但占通道）。包装台不算产线。
用法：RT_OUT=<png> python -X utf8 make_lines16_sketch.py → 默认 布局规划/产线统一16米草图_20261203.png；同时打印清单。
"""
import io
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import floors_upper as F

L16 = 16.0
CZ = F.CHAIR_ZONE
FLOORS = ["26栋2F", "26栋3F", "28栋2F", "28栋3F"]
HEAD_ZONE = 2.4     # 12-02 厂商：潜伏 AGV 要送到的线头区双通道 2.4 m
STUB_LANE = F.AGV_LANE   # 接料台外端到对面至少 1.6 m（AGV 单行）
WALK = 0.9          # 线尾到墙 / 设备留的走人宽度
ROUTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "网页", "campus-src", "overhead_routes.json")
KEY = {"26栋2F": "26-2F", "26栋3F": "26-3F", "28栋2F": "28-2F", "28栋3F": "28-3F"}
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False


def inter(a, b, e=0.01):
    return a[0] < b[2] - e and a[2] > b[0] + e and a[1] < b[3] - e and a[3] > b[1] + e


HEAD_EXT = {("26栋2F", "线3"), ("26栋2F", "线4")}     # 12-03 用户截图「这里去占用物料暂放区域」：线尾不动，线头往北加长
OCCUPY = {"26栋2F": ["物料暂放（裁切）"]}                # 这些区让给线（不算障碍）


# 12-03 用户截图 26栋3F：线6 / 线8「往北边挪，尽量贴近电梯厅」；线5 / 线7 线尾「只需要1.2m就好」
# (楼层, [线], 方式, 值)：tail = 16 m 后整组往南挪到线尾离障碍 值 m（取组里最紧的那条，两条线头对齐）；
# north = 16 m 后整组往北挪到接料台外端（没有接料台就线头）顶到北边障碍 - 值。按顺序做，后面的用前面挪过的位置。
PLAN = [("26栋3F", ["线5", "线7"], "tail", 1.2), ("26栋3F", ["线6", "线8"], "north", 0.0),
        ("28栋2F", ["线5", "线7"], "tail", 1.2), ("28栋2F", ["线6", "线8"], "north", 0.0)]   # 12-03 用户「28栋2F 也按 26栋3F 这样排」


def obstacles(fl, lines, stubs, ln):
    """ln 以外的障碍：别的线连座位、别的线接料台、不是这条线的设备、柱、楼梯电梯、堆货区 / 砌墙房间、墙、外墙。"""
    q = ln["rect"]
    sh = fl["shell"]
    t = sh.get("t", 0.2)
    own_big = [q[0] - CZ - 0.05, q[1] - 0.05, q[2] + CZ + 0.05, q[3] + 0.05]
    if ln.get("_orig"):
        o = ln["_orig"]
        own_big = [min(own_big[0], o[0] - CZ - 0.05), min(own_big[1], o[1] - 0.05), max(own_big[2], o[2] + CZ + 0.05), max(own_big[3], o[3] + 0.05)]
    obs = []
    for o in lines:
        if o is ln:
            continue
        r = o["rect"]
        obs.append((o["name"], [r[0] - CZ, r[1], r[2] + CZ, r[3]] if (r[3] - r[1]) > (r[2] - r[0]) else [r[0], r[1] - CZ, r[2], r[3] + CZ]))
        if o["name"] in stubs:
            obs.append((o["name"] + " 接料台", stubs[o["name"]]))
    obs += [(n_, r) for n_, r in fl.get("equip", []) if not inter(r, own_big)]
    obs += [("柱子", c) for c in fl.get("col_rects", [])]
    obs += [(c["name"], r) for c in fl.get("cores", []) for r in c["rects"]]
    for r in fl["rooms"]:
        if r["kind"] == "store" or (r["kind"] not in ("passage", "corridor", "work", "clean") and F.room_walled(fl, r)):
            obs += [(r["name"], rr) for rr in r["rects"]]
    for w in fl.get("walls", []):
        if isinstance(w, (list, tuple)) and len(w) >= 5:
            hz, c, a, b, th = w[0], w[1], w[2], w[3], w[4]
            obs.append(("墙", [a, c - th / 2, b, c + th / 2] if hz else [c - th / 2, a, c + th / 2, b]))
    obs += [("外墙", [-1, -1, sh["W"] + 1, t]), ("外墙", [-1, sh["D"] - t, sh["W"] + 1, sh["D"] + 1])]
    return obs


def ns_clear(fl, lines, stubs, ln, north):
    """南北向线 ln（含两侧座位）往北 / 往南到最近障碍：(距离, 挡住的, 障碍边 y)；往北从接料台外端量。"""
    q = ln["rect"]
    st = stubs.get(ln["name"])
    if north:
        y0 = max(q[3], st[3]) if st else q[3]
        far = [q[0] - CZ, y0, q[2] + CZ, fl["shell"]["D"] + 1]
    else:
        y0 = q[1]
        far = [q[0] - CZ, -1, q[2] + CZ, y0]
    best = None
    for n_, r in obstacles(fl, lines, stubs, ln):
        if inter(r, far):
            y = max(r[1], y0) if north else min(r[3], y0)
            d = (y - y0) if north else (y0 - y)
            if best is None or d < best[0]:
                best = (round(d, 2), n_, y)
    return best


def apply_plan(key, fl, lines, stubs):
    for fk, names, how, val in PLAN:
        if fk != key:
            continue
        grp = [ln for ln in lines if ln["name"] in names]
        for ln in grp:                                    # 先在原线头处定成 16 m
            q = ln["rect"]
            ln["_orig"] = list(q)
            ln["rect"] = [q[0], q[3] - L16, q[2], q[3]]
            ln["_plan"] = how
        if how == "tail":
            dy = -min(ns_clear(fl, lines, stubs, ln, False)[0] - val for ln in grp)
        else:
            dy = min(ns_clear(fl, lines, stubs, ln, True)[0] - val for ln in grp)
        for ln in grp:
            q = ln["rect"]
            ln["rect"] = [q[0], q[1] + dy, q[2], q[3] + dy]
            ln["_dy"] = round(dy, 2)
            if ln["name"] in stubs:
                s = stubs[ln["name"]]
                ln["_stub0"] = list(s)
                stubs[ln["name"]] = [s[0], s[1] + dy, s[2], s[3] + dy]


def plan_res(fl, lines, stubs, ln):
    q0, n = ln["_orig"], ln["rect"]
    hn = ns_clear(fl, lines, stubs, ln, True)
    ts = ns_clear(fl, lines, stubs, ln, False)
    return dict(name=ln["name"], ns=True, rect=q0, new=list(n), cur=round(q0[3] - q0[1], 2), avail=L16, over=0.0, by=ts[1], aisles=[],
                stop=ts[2], rem=ts[0], need=None, tight=False, mode="plan", how=ln["_plan"], dy=ln["_dy"],
                head_rem=hn[0], head_by=hn[1], head_stop=hn[2], stub0=ln.get("_stub0"))


def head_ext(key, fl, ln, lines, stubs, cur):
    """线尾不动、线头往北加长到 16 m；接料台跟着线头走；量线头 / 接料台外端到北边障碍还剩多少。"""
    q = list(ln["rect"])
    sh = fl["shell"]
    dy = L16 - cur
    new = [q[0], q[1], q[2], q[1] + L16]
    st = stubs.get(ln["name"])
    st_new = [st[0], st[1] + dy, st[2], st[3] + dy] if st else None
    occ = OCCUPY.get(key, [])
    obs = []
    for o in lines:
        if o is ln:
            continue
        r = o["rect"]
        obs.append((o["name"], [r[0] - CZ, r[1], r[2] + CZ, r[3]]))
        if o["name"] in stubs:
            obs.append((o["name"] + " 接料台", stubs[o["name"]]))
    own_big = [q[0] - CZ - 0.05, q[1] - 0.05, q[2] + CZ + 0.05, q[3] + 0.05]
    obs += [(n_, r) for n_, r in fl.get("equip", []) if not inter(r, own_big)]
    obs += [("柱子", c) for c in fl.get("col_rects", [])]
    obs += [(c["name"], r) for c in fl.get("cores", []) for r in c["rects"]]
    for r in fl["rooms"]:
        if r["name"] in occ:
            continue
        if r["kind"] == "store" or (r["kind"] not in ("passage", "corridor", "work", "clean") and F.room_walled(fl, r)):
            obs += [(r["name"], rr) for rr in r["rects"]]
    for w in fl.get("walls", []):
        if isinstance(w, (list, tuple)) and len(w) >= 5:
            hz, c, a, b, th = w[0], w[1], w[2], w[3], w[4]
            obs.append(("墙", [a, c - th / 2, b, c + th / 2] if hz else [c - th / 2, a, c + th / 2, b]))
    obs.append(("外墙", [-1, sh["D"] - sh.get("t", 0.2), sh["W"] + 1, sh["D"] + 1]))
    far = [q[0] - CZ, q[3], q[2] + CZ, sh["D"] + 1]
    stop, by = None, None
    for n_, r in obs:
        if inter(r, far):
            u = max(r[1], q[3])
            if stop is None or u < stop:
                stop, by = u, n_
    avail = stop - q[1]
    over = max(0.0, round(L16 - avail, 2))
    rem = round(stop - new[3], 2) if over == 0 else None
    st_rem = round(stop - st_new[3], 2) if (st_new and over == 0) else None
    tight = (rem is not None and rem < HEAD_ZONE - 0.005) or (st_rem is not None and st_rem < STUB_LANE - 0.005)
    return dict(name=ln["name"], ns=True, rect=q, new=new, cur=round(cur, 2), avail=round(min(avail, L16), 2), over=over, by=by,
                aisles=[], stop=stop, rem=rem, need=HEAD_ZONE, tight=tight, mode="head", dy=round(dy, 2), stub_new=st_new, st_rem=st_rem)


def analyse(key):
    fl = F.floor_cad(key)
    lines = [ln for ln in fl["lines"] if not ln["name"].startswith("包装")]
    sh = fl["shell"]
    t = sh.get("t", 0.2)
    rt = json.load(io.open(ROUTES, encoding="utf-8"))["floors"].get(KEY[key], {})
    stubs = {st["line"]: st["stub"] for st in rt.get("stations", []) if st.get("stub")}
    fl["_stubs"] = stubs
    apply_plan(key, fl, lines, stubs)
    res = []
    for ln in lines:
        q = list(ln["rect"])
        ns = (q[3] - q[1]) > (q[2] - q[0])
        cur = (q[3] - q[1]) if ns else (q[2] - q[0])
        own = [q[0] - CZ, q[1], q[2] + CZ, q[3]] if ns else [q[0], q[1] - CZ, q[2], q[3] + CZ]
        own_big = [own[0] - 0.05, own[1] - 0.05, own[2] + 0.05, own[3] + 0.05]
        if ln.get("_plan"):
            res.append(plan_res(fl, lines, stubs, ln))
            continue
        if (key, ln["name"]) in HEAD_EXT:        # 12-03 用户：线尾不动，线头往北伸进物料暂放
            res.append(head_ext(key, fl, ln, lines, stubs, cur))
            continue
        if ns:                                   # 线头在北 q[3]，往南伸
            new = [q[0], q[3] - L16, q[2], q[3]]
            strip = [q[0] - CZ, q[3] - L16, q[2] + CZ, q[1]]      # 新加的那段（含座位）
        else:                                    # 线头在西 q[0]，往东伸
            new = [q[0], q[1], q[0] + L16, q[3]]
            strip = [q[2], q[1] - CZ, q[0] + L16, q[3] + CZ]
        obs = []
        for o in lines:
            if o is ln:
                continue
            r = o["rect"]
            ons = (r[3] - r[1]) > (r[2] - r[0])
            obs.append((o["name"], [r[0] - CZ, r[1], r[2] + CZ, r[3]] if ons else [r[0], r[1] - CZ, r[2], r[3] + CZ]))
            if o["name"] in stubs:
                obs.append((o["name"] + " 接料台", stubs[o["name"]]))
        for n_, r in fl.get("equip", []):
            if not inter(r, own_big):
                obs.append((n_, r))
        for c in fl.get("col_rects", []):
            obs.append(("柱子", c))
        for c in fl.get("cores", []):
            for r in c["rects"]:
                obs.append((c["name"], r))
        for r in fl["rooms"]:
            if r["kind"] == "store" or (r["kind"] not in ("passage", "corridor", "work", "clean") and F.room_walled(fl, r)):
                for rr in r["rects"]:
                    obs.append((r["name"], rr))
        for w in fl.get("walls", []):
            if not isinstance(w, (list, tuple)) or len(w) < 5:
                continue
            hz, c, a, b, th = w[0], w[1], w[2], w[3], w[4]
            obs.append(("墙", [a, c - th / 2, b, c + th / 2] if hz else [c - th / 2, a, c + th / 2, b]))
        # 外墙
        obs += [("外墙", [-1, -1, sh["W"] + 1, t]), ("外墙", [-1, sh["D"] - t, sh["W"] + 1, sh["D"] + 1]),
                ("外墙", [-1, -1, t, sh["D"] + 1]), ("外墙", [sh["W"] - t, -1, sh["W"] + 1, sh["D"] + 1])]
        # 找新段里离现在线尾最近的障碍
        stop, by = None, None
        far = [q[0] - CZ, -1, q[2] + CZ, q[1]] if ns else [q[2], q[1] - CZ, sh["W"] + 1, q[3] + CZ]   # 线尾往外一直到外墙
        if cur < L16 - 0.01:
            for n_, r in obs:
                if not inter(r, far):
                    continue
                u = r[3] if ns else r[0]          # 障碍靠线尾那一边
                u = min(u, q[1]) if ns else max(u, q[2])
                if stop is None or (ns and u > stop) or (not ns and u < stop):
                    stop, by = u, n_
        if stop is None:
            avail = L16
        else:
            avail = (q[3] - stop) if ns else (stop - q[0])
        over = max(0.0, round(L16 - avail, 2))
        # 新段压进的通道
        aisles = []
        if cur < L16 - 0.01:
            for r in fl["rooms"]:
                if r["kind"] in ("passage", "corridor"):
                    for rr in r["rects"]:
                        body = [q[0], strip[1], q[2], strip[3]] if ns else [strip[0], q[1], strip[2], q[3]]
                        if inter(rr, body):
                            aisles.append(r["name"])
                            break
        rem = round(avail - L16, 2) if (stop is not None and over == 0) else None   # 加长后线尾到挡住的东西还剩多少
        need = None
        if stop is not None:
            if by and by.endswith("接料台"):
                need = STUB_LANE
            elif by in [o["name"] for o in lines]:
                need = HEAD_ZONE
            else:
                need = WALK
        tight = rem is not None and rem < need - 0.005
        res.append(dict(name=ln["name"], ns=ns, rect=q, new=new, cur=round(cur, 2), avail=round(min(avail, L16), 2),
                        over=over, by=by, aisles=sorted(set(aisles)), stop=stop, rem=rem, need=need, tight=tight))
    return fl, res


def draw(ax, key, fl, res):
    sh = fl["shell"]
    ax.add_patch(Rectangle((0, 0), sh["W"], sh["D"], fill=False, lw=2.2, ec="#30343a"))
    for r in fl["rooms"]:
        for rr in r["rects"]:
            fc = {"passage": "#fbf1c8", "corridor": "#fbf1c8", "store": "#e9e2d6"}.get(r["kind"], "none")
            ax.add_patch(Rectangle((rr[0], rr[1]), rr[2] - rr[0], rr[3] - rr[1], fc=fc, ec="#b8bcc2", lw=0.6))
        big = max(r["rects"], key=lambda x: (x[2] - x[0]) * (x[3] - x[1]))
        if r["kind"] not in ("clean", "work") and (big[2] - big[0]) * (big[3] - big[1]) > 6:
            ax.text((big[0] + big[2]) / 2, (big[1] + big[3]) / 2, r["name"], fontsize=6.5, color="#8a8f96",
                    ha="center", va="center", rotation=90 if (big[3] - big[1]) > 2.2 * (big[2] - big[0]) else 0)
    for w in fl.get("walls", []):
        if isinstance(w, (list, tuple)) and len(w) >= 5:
            hz, c, a, b = w[0], w[1], w[2], w[3]
            if hz:
                ax.plot([a, b], [c, c], color="#5a5f66", lw=1.4)
            else:
                ax.plot([c, c], [a, b], color="#5a5f66", lw=1.4)
    for c in fl.get("col_rects", []):
        ax.add_patch(Rectangle((c[0], c[1]), c[2] - c[0], c[3] - c[1], fc="#30343a", ec="none"))
    for c in fl.get("cores", []):
        for r in c["rects"]:
            ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc="#cfd3d7", ec="#8a8f96", lw=0.6, hatch="//"))
    for ln in fl["lines"]:
        if ln["name"].startswith("包装"):
            q = ln["rect"]
            ax.add_patch(Rectangle((q[0], q[1]), q[2] - q[0], q[3] - q[1], fc="#d6dbe0", ec="#8a8f96", lw=0.6))
    moved = {r["name"]: r["stub_new"] for r in res if r.get("mode") == "head"}
    for nm, st in fl.get("_stubs", {}).items():
        if nm in moved:
            ax.add_patch(Rectangle((st[0], st[1]), st[2] - st[0], st[3] - st[1], fill=False, ec="#8a8f96", lw=0.6, ls=":", zorder=4))
            st = moved[nm]
        if st:
            ax.add_patch(Rectangle((st[0], st[1]), st[2] - st[0], st[3] - st[1], fc="#9aa0a6", ec="#5a5f66", lw=0.5, zorder=4))
    for r in fl["rooms"]:                       # 让给产线的区：红斜线
        if r["name"] in OCCUPY.get(key, []):
            for rr in r["rects"]:
                ax.add_patch(Rectangle((rr[0], rr[1]), rr[2] - rr[0], rr[3] - rr[1], fill=False, ec="#a51e2b", lw=1.4, ls="--", hatch="xx",
                                       alpha=0.35, zorder=2))
                ax.text(rr[2] - 0.1, rr[3] - 0.25, f"{r['name']} 让给 线3 / 线4", fontsize=7, color="#a51e2b", ha="right", va="top",
                        fontweight="bold", zorder=9)
    for r in res:
        q, n = r["rect"], r["new"]
        ns = r["ns"]
        hm = r.get("mode") == "head"
        pm = r.get("mode") == "plan"
        if pm and r.get("stub0"):
            s0 = r["stub0"]
            ax.add_patch(Rectangle((s0[0], s0[1]), s0[2] - s0[0], s0[3] - s0[1], fill=False, ec="#8a8f96", lw=0.6, ls=":", zorder=4))
        # 现在的线：灰虚框
        ax.add_patch(Rectangle((q[0], q[1]), q[2] - q[0], q[3] - q[1], fill=False, ec="#6b7078", lw=0.9, ls="--", zorder=4))
        # 16 m 能放下的部分：蓝；超出：红
        if pm:
            ok, bad = list(n), None
        elif hm:
            ok1 = q[1] + r["avail"]
            ok = [n[0], n[1], n[2], ok1]
            bad = [n[0], ok1, n[2], n[3]] if r["over"] > 0 else None
        elif ns:
            ok0 = q[3] - r["avail"]
            ok = [n[0], ok0, n[2], n[3]]
            bad = [n[0], n[1], n[2], ok0] if r["over"] > 0 else None
        else:
            ok1 = q[0] + r["avail"]
            ok = [n[0], n[1], ok1, n[3]]
            bad = [ok1, n[1], n[2], n[3]] if r["over"] > 0 else None
        ax.add_patch(Rectangle((ok[0], ok[1]), ok[2] - ok[0], ok[3] - ok[1], fc="#3b74c9", ec="#1f4f99", lw=0.8, alpha=0.85, zorder=5))
        if bad:
            ax.add_patch(Rectangle((bad[0], bad[1]), bad[2] - bad[0], bad[3] - bad[1], fc="#e0414f", ec="#a51e2b", lw=0.8, alpha=0.9, zorder=6))
        # 座位带
        if ns:
            for x0 in (n[0] - CZ, n[2]):
                ax.add_patch(Rectangle((x0, n[1]), CZ, n[3] - n[1], fc="#3b74c9", alpha=0.12, ec="none", zorder=3))
        # 线头箭头
        hy = n[3] if (hm or pm) else q[3]
        if ns:
            ax.annotate("", xy=((q[0] + q[2]) / 2, hy + 0.9), xytext=((q[0] + q[2]) / 2, hy - 0.2),
                        arrowprops=dict(arrowstyle="-|>", color="#1f4f99", lw=1.0), zorder=7)
        # 标签
        if pm:
            mv = f"整条{'北' if r['dy'] > 0 else '南'}移 {abs(r['dy']):.2f}"
            tag = f"{r['name']}\n{r['cur']:.1f}→16\n{mv}"
            col = "#1f4f99"
            xm = (n[0] + n[2]) / 2
            st_ = fl.get("_stubs", {}).get(r["name"])
            y0 = max(n[3], st_[3]) if st_ else n[3]
            if r["head_rem"] > 0.05:
                ax.plot([xm, xm], [y0, r["head_stop"]], color="#2f7d4a", lw=1.6, zorder=8)
                ax.text(n[2] + 0.12, (y0 + r["head_stop"]) / 2, f"{r['head_rem']:.2f}", fontsize=6.8, color="#2f7d4a", va="center",
                        fontweight="bold", zorder=9)
            else:
                ax.text(n[2] + 0.12, y0 - 0.1, "贴墙", fontsize=6.8, color="#2f7d4a", va="top", fontweight="bold", zorder=9)
        elif hm:
            tag = f"{r['name']}\n{r['cur']:.1f}→16\n线头北移 {r['dy']:.1f}" + (f"\n超 {r['over']:.1f} m" if r["over"] > 0 else "")
            col = "#a51e2b" if r["over"] > 0 else ("#c46a00" if r["tight"] else "#1f4f99")
        elif r["over"] > 0:
            tag = f"{r['name']}\n{r['cur']:.1f}→16\n超 {r['over']:.1f} m"
            col = "#a51e2b"
        elif r["cur"] > L16 + 0.01:
            tag = f"{r['name']}\n{r['cur']:.1f}→16\n缩 {r['cur'] - L16:.1f} m"
            col = "#1f4f99"
        elif r["cur"] < L16 - 0.01:
            tag = f"{r['name']}\n{r['cur']:.1f}→16\n" + (f"尾剩 {r['rem']:.1f} m" if r["rem"] is not None else "放得下")
            col = "#c46a00" if r["tight"] else "#1f4f99"
        else:
            tag = f"{r['name']}\n16 不变"
            col = "#1f4f99"
        # 线尾剩余间距：尺寸线
        if r["rem"] is not None and r["stop"] is not None:
            c_ = "#c46a00" if r["tight"] else "#2f7d4a"
            if hm:
                xm = (n[0] + n[2]) / 2
                ax.plot([xm, xm], [n[3], r["stop"]], color=c_, lw=1.6, zorder=8)
                for yy in (r["stop"], n[3]):
                    ax.plot([xm - 0.35, xm + 0.35], [yy, yy], color=c_, lw=1.2, zorder=8)
                ax.text(n[2] + 0.12, (r["stop"] + n[3]) / 2, f"{r['rem']:.2f}", fontsize=6.8, color=c_, va="center", fontweight="bold", zorder=9)
            elif ns:
                xm = (n[0] + n[2]) / 2
                ax.plot([xm, xm], [r["stop"], n[1]], color=c_, lw=1.6, zorder=8)
                for yy in (r["stop"], n[1]):
                    ax.plot([xm - 0.35, xm + 0.35], [yy, yy], color=c_, lw=1.2, zorder=8)
                ax.text(n[2] + 0.15, (r["stop"] + n[1]) / 2, f"{r['rem']:.2f}", fontsize=6.8, color=c_, va="center", fontweight="bold", zorder=9)
            else:
                ym = (n[1] + n[3]) / 2
                ax.plot([n[2], r["stop"]], [ym, ym], color=c_, lw=1.6, zorder=8)
                ax.text((n[2] + r["stop"]) / 2, n[3] + 0.2, f"{r['rem']:.2f}", fontsize=6.8, color=c_, ha="center", fontweight="bold", zorder=9)
        if ns:
            ax.text((n[0] + n[2]) / 2, hy - 1.0, tag, fontsize=7.2, color="white", ha="center", va="top", rotation=0,
                    fontweight="bold", zorder=9, bbox=dict(boxstyle="round,pad=0.2", fc=col, ec="none", alpha=0.95))
        else:
            ax.text(n[0] + 1.0, (n[1] + n[3]) / 2, tag.replace("\n", " "), fontsize=7.2, color="white", ha="left", va="center",
                    fontweight="bold", zorder=9, bbox=dict(boxstyle="round,pad=0.2", fc=col, ec="none", alpha=0.95))
    ax.set_xlim(-0.8, sh["W"] + 0.8)
    ax.set_ylim(-0.8, sh["D"] + 0.8)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(key, fontsize=15, fontweight="bold", pad=6)
    ax.text(sh["W"] / 2, sh["D"] + 0.5, "北 ↑", fontsize=8, ha="center", color="#6b7078")


def hm_txt(k, r):
    if r.get("mode") == "plan":
        d = f"整条{'北' if r['dy'] > 0 else '南'}移 {abs(r['dy']):.2f}"
        h = "贴墙" if r["head_rem"] <= 0.05 else f"{r['head_rem']:.2f}"
        return f"  {k} {r['name']}：{r['cur']:.1f}→16，{d}，线尾剩 {r['rem']:.2f}，接料台外 {h}（{r['head_by']}）"
    t = f"  {k} {r['name']}：{r['cur']:.1f}→16，线头北移 {r['dy']:.1f}（占物料暂放），头剩 {r['rem']:.2f}"
    if r.get("st_rem") is not None:
        t += f" / 接料台外 {r['st_rem']:.2f}"
    return t


def main():
    out = os.environ.get("RT_OUT") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "布局规划", "产线统一16米草图_20261203.png")
    fig = plt.figure(figsize=(26, 17.5), dpi=140)
    fig.suptitle("楼上产线统一 16 m 草图（线头不动、线尾伸缩；26栋2F 线3 / 4 线头北移占物料暂放；26栋3F、28栋2F 线5 / 7 南移尾留 1.2、线6 / 8 北移贴电梯厅；2026-12-03，只是草图，模型未改）", fontsize=20, fontweight="bold", y=0.985)
    rows = []
    for i, key in enumerate(FLOORS):
        fl, res = analyse(key)
        ax = fig.add_axes([0.01 + i * 0.247, 0.20, 0.235, 0.74])
        draw(ax, key, fl, res)
        for r in res:
            rows.append((key, r))
    # 说明 + 清单
    leg = fig.add_axes([0.01, 0.005, 0.98, 0.185])
    leg.axis("off")
    leg.add_patch(Rectangle((0.0, 0.86), 0.012, 0.08, fc="#3b74c9", transform=leg.transAxes))
    leg.text(0.015, 0.90, "16 m 放得下的部分", va="center", fontsize=11, transform=leg.transAxes)
    leg.add_patch(Rectangle((0.10, 0.86), 0.012, 0.08, fc="#e0414f", transform=leg.transAxes))
    leg.text(0.115, 0.90, "超出（压到别的线 / 座位 / 柱 / 墙 / 设备）", va="center", fontsize=11, transform=leg.transAxes)
    leg.add_patch(Rectangle((0.26, 0.86), 0.012, 0.08, fill=False, ls="--", ec="#6b7078", transform=leg.transAxes))
    leg.text(0.275, 0.90, "现在的线", va="center", fontsize=11, transform=leg.transAxes)
    leg.add_patch(Rectangle((0.32, 0.86), 0.012, 0.08, fc="#9aa0a6", transform=leg.transAxes))
    leg.text(0.335, 0.90, "天车接料台（线头外，不动）", va="center", fontsize=11, transform=leg.transAxes)
    leg.text(0.47, 0.90, f"浅蓝 = 两边坐人 0.6 m；↑ = 线头（不动）；绿 / 橙数字 = 加长后线尾到前面东西还剩多少 m\n（对着别的线头要 ≥ {HEAD_ZONE}，"
             f"对着接料台 ≥ {STUB_LANE}，对着墙 / 设备 ≥ {WALK}；不够标橙）", va="center", fontsize=10.5, color="#555", transform=leg.transAxes)
    over = [(k, r) for k, r in rows if r["over"] > 0]
    tight = [(k, r) for k, r in rows if r["over"] == 0 and r["tight"]]
    fit = [(k, r) for k, r in rows if r["over"] == 0 and not r["tight"] and r["cur"] < L16 - 0.01]
    shrink = [(k, r) for k, r in rows if r["cur"] > L16 + 0.01]
    same = [(k, r) for k, r in rows if abs(r["cur"] - L16) <= 0.01]
    col = [[], [], []]
    col[0].append(f"① 放不下 {len(over)} 条（红）")
    for k, r in over:
        col[0].append(f"  {k} {r['name']}：{r['cur']:.1f}→16，放得下 {r['avail']:.1f}，超 {r['over']:.1f} m（顶{r['by']}；留 {r['need']} 通道共差 {r['over'] + r['need']:.1f}）")
    col[1].append(f"② 放得下但把前面堵了 {len(tight)} 条（橙）")
    for k, r in tight:
        col[1].append(hm_txt(k, r) if r.get("mode") in ("head", "plan") else f"  {k} {r['name']}：{r['cur']:.1f} → 16，线尾到 {r['by']} 只剩 {r['rem']:.2f} m（要 ≥ {r['need']}）")
    col[1].append(f"③ 加长后没问题 {len(fit)} 条")
    for k, r in fit:
        col[1].append(hm_txt(k, r) if r.get("mode") in ("head", "plan") else f"  {k} {r['name']}：{r['cur']:.1f} → 16" + (f"，线尾剩 {r['rem']:.2f} m" if r["rem"] is not None else ""))
    col[2].append(f"④ 要缩短 {len(shrink)} 条（16.8 → 16，线尾退 0.8 m）")
    col[2].append("  " + "、".join(f"{k} {r['name']}" for k, r in shrink))
    col[2].append(f"⑤ 已经是 16 m {len(same)} 条")
    col[2].append("  " + "、".join(f"{k} {r['name']}" for k, r in same))
    h = (len(col[0]) + 1) // 2
    col = [col[0][:h], [" "] + col[0][h:], col[1], col[2]]
    for j, (x, c) in enumerate(zip((0.0, 0.255, 0.505, 0.775), col)):
        leg.text(x, 0.75, "\n".join(c), va="top", fontsize=10.5, transform=leg.transAxes, linespacing=1.45)
    fig.savefig(out, dpi=140, facecolor="white")
    print("OUT", out)
    for k, r in rows:
        print(k, r["name"], r["cur"], "avail", r["avail"], "over", r["over"], "by", r["by"], "rem", r["rem"], "need", r["need"], "tight", r["tight"])


if __name__ == "__main__":
    main()
