# -*- coding: utf-8 -*-
"""2026-12-04 用户「全车间的产线可以摆放14-16米长，最低是需要14米长的产线。宽度和原尺寸一样。」→ 同日更正「你要么摆14米，要么摆16米」。
接 12-03 的 16 m 草图（make_lines16_sketch.py，用户标注过的 HEAD_EXT / OCCUPY / PLAN 都沿用），只出草图，不改 floors_upper / 三维页。
规则：
- 线长只有两种：16 m 放得下就 16，放不下就 14（不要中间长度）。线宽不变（1.4 m）。
- 位置尽量不动：西边两列南段线尾、北段线头能留在原处就留在原处，只在间距不够时挪。
- 同一排的两条线共用一根天车东西向支轨（overhead_routes.json），线头对齐；长度按两列里紧的那列定。
- 线头外：到障碍 ≥ 2.4 m（潜伏 AGV 线头区），接料台外端到障碍 ≥ 1.6 m；接料台长度不变、跟着线头走。
- 线尾：到刷胶房北墙留 1.6 m（12-02 用户 28栋2F「刷胶房的过道留1.6米就够了」，26栋3F 同样）；26栋3F / 28栋2F 线5 / 线7 尾 1.2 m（12-03 用户）；
  26栋2F 线3 / 线4 线尾 ly 27.2 不动（12-03 用户占物料暂放那次定的）；26栋2F 线5 改南北向后线尾到南墙 ≥ 1.2 m。
- 26栋2F 线5：车间（中）东西只有 14.5 m（墙到墙），线头接料台 + 线尾通道后最多约 12.3 m，到不了 14 → 改南北向，放车间（中）东边
  （柱子西边留给预留自动化产线成整块；不挡车缝车间进来的 2 m 门）。
**12-04 已按本草图改进模型（floors_upper.LINE_Y / CAD_ADD / STAGE26_S_Y / RES26_X1，天车 overhead_routes.json 已重排）**：
现在 floor_cad 读到的就是新线位，本脚本再跑会把新线位当「原来的线」，出的图不对；要看现状用 make_floor_plans / 三维页。
用法：RT_OUT=<png> python -X utf8 make_lines14_sketch.py → 默认 布局规划/产线14米或16米草图_20261204.png；同时打印清单。
"""
import io
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import floors_upper as F
import make_lines16_sketch as S

LMAX, LMIN = 16.0, 14.0
CZ = F.CHAIR_ZONE
HEAD_ZONE, STUB_LANE = S.HEAD_ZONE, S.STUB_LANE
GLUE_AISLE = 1.6       # 刷胶房过道
TAIL_MIN = 1.2         # 其它线尾通道
FLOORS = S.FLOORS
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

# 西边两列（南段线 S、北段线 N）：两列同排线头对齐
PAIRS = {"26栋3F": (["线1", "线3"], ["线2", "线4"]), "28栋2F": (["线1", "线3"], ["线2", "线4"])}
# 12-04 用户截图 26栋3F「右侧4条线换成14米的，多一些留着做过道」：线5–8 都 14 m。线5 / 7 线尾照 12-03 离返工区 1.2 不动，
# 省下的长度平分给中间横过道（线5 / 7 接料台外 → 线6 / 8 线尾）和北过道（线6 / 8 接料台外 → 电梯厅隔墙）
SHORT14 = {"26栋3F": (["线5", "线7"], ["线6", "线8"])}
# 26栋2F 线5 改南北向：东边柱子（lx 17.72–18.25）东面起椅背后留 0.45 m + 椅子 0.6
ROT26 = dict(col_face=18.25, back=0.45, ws_room="车间（中）", stub=0.65, tail_wall=25.17)
# 示意位置的固定设备，草图里挪开给线让位：(楼层, 设备, 原矩形) → 新矩形
# 28栋2F 西北角充磁机（11-24 我示意摆的）在线2 西边座位北头：14 + 14 m 时线2 接料台外端到它差 1 cm 不够 1.6 m，北移 0.1 m
DEV_MOVE = {("28栋2F", "高精密调压充磁机", (0.6, 41.6, 1.6, 42.4)): [0.6, 41.7, 1.6, 42.5]}


def pick(avail):
    """放得下的长度只取 16 或 14；14 都放不下返回 None。"""
    return LMAX if avail >= LMAX - 1e-6 else (LMIN if avail >= LMIN - 1e-6 else None)


_obstacles0 = S.obstacles


def _obstacles(fl, lines, stubs, ln):
    """S.obstacles 去掉让给产线的区（OCCUPY）；S.ns_clear 也走这里。"""
    occ = S.OCCUPY.get(fl.get("_key"), [])
    return [(n, r) for n, r in _obstacles0(fl, lines, stubs, ln) if n not in occ]


S.obstacles = _obstacles


def _dev_args(fl):
    sh = fl["shell"]
    t = sh.get("t", 0.2)
    return fl["col_rects"], fl["walls"], (t, sh["W"] - t, t, sh["D"] - t)


def load(key):
    fl = F.floor_cad(key)
    fl["_key"] = key
    # 线上 / 工位旁设备跟着线走：排线时只留固定设备（输送机、码垛、返工、CAD_DEV place），排完按新线位重摆（_devices）
    devs = F._devices(key, fl["lines"], *_dev_args(fl))
    n = len(devs)
    assert [d for d in fl["equip"][len(fl["equip"]) - n:]] == devs if n else True, key
    fl["_equip_base"] = fl["equip"][:len(fl["equip"]) - n] if n else list(fl["equip"])
    mv = lambda nm, q: list(DEV_MOVE.get((key, nm, tuple(round(v, 3) for v in q)), q))
    fl["_equip_base"] = [(nm, mv(nm, q)) for nm, q in fl["_equip_base"]]
    fl["_moved_dev"] = [(nm, list(k[2]), v) for k, v in DEV_MOVE.items() if k[0] == key for nm in [k[1]]]
    fl["equip"] = fl["_equip_base"] + [(nm, mv(nm, q)) for nm, q in F.CAD_DEV.get(key, {}).get("place", [])]
    lines = [ln for ln in fl["lines"] if not ln["name"].startswith("包装")]
    rt = json.load(io.open(S.ROUTES, encoding="utf-8"))["floors"].get(S.KEY[key], {})
    stubs = {st["line"]: list(st["stub"]) for st in rt.get("stations", []) if st.get("stub")}
    for ln in lines:
        ln["_orig"] = list(ln["rect"])
        if ln["name"] in stubs:
            ln["_stub0"] = list(stubs[ln["name"]])
    return fl, lines, stubs


def move(ln, stubs, y0, y1):
    """南北向线挪到 [y0, y1]，接料台跟线头。"""
    q = ln["rect"]
    dy = y1 - q[3]
    ln["rect"] = [q[0], round(y0, 3), q[2], round(y1, 3)]
    if ln["name"] in stubs:
        s = stubs[ln["name"]]
        stubs[ln["name"]] = [s[0], round(s[1] + dy, 3), s[2], round(s[3] + dy, 3)]


def stub_len(stubs, nm):
    s = stubs.get(nm)
    return (s[3] - s[1]) if s else 0.0


def north_need(stubs, nm):
    return max(HEAD_ZONE, stub_len(stubs, nm) + STUB_LANE)


def do_pairs(key, fl, lines, stubs, notes):
    s_names, n_names = PAIRS[key]
    by = {ln["name"]: ln for ln in lines}
    # 各列：南段线尾下限（刷胶房北墙 + 1.6）、北段线头上限（北边障碍 − 线头区 / 接料台 + 1.6）
    tail_min, head_max = [], []
    for sn, nn in zip(s_names, n_names):
        d, nm_, y = S.ns_clear(fl, lines, stubs, by[sn], False)
        tail_min.append((y + GLUE_AISLE, nm_))
        d2, nm2, y2 = S.ns_clear(fl, lines, stubs, by[nn], True)
        head_max.append((y2 - north_need(stubs, nn), nm2, y2))
    t0 = max(t for t, _ in tail_min)
    hN = min(h for h, _, _ in head_max)
    mid = max(HEAD_ZONE, max(stub_len(stubs, sn) for sn in s_names) + STUB_LANE)
    B = hN - mid - t0
    if B >= 2 * LMAX - 1e-6:
        LS = LN = LMAX
    elif B >= LMAX + LMIN - 1e-6:
        LS, LN = LMAX, LMIN
    else:
        LS = LN = LMIN                      # B < 28 时放不下，check 会标红
    # 位置：南段线尾、北段线头尽量留在原处（两列对齐，取原位），间距不够才挪
    curS = max(by[sn]["rect"][1] for sn in s_names)
    curN = max(by[nn]["rect"][3] for nn in n_names)
    tS = max(t0, min(curS, hN - mid - LS - LN))
    hNn = min(hN, max(curN, tS + LS + mid + LN))
    for sn in s_names:
        move(by[sn], stubs, tS, tS + LS)
    for nn in n_names:
        move(by[nn], stubs, hNn - LN, hNn)
    ms = lambda a, b: "不动" if abs(a - b) < 0.005 else f"{'北' if a > b else '南'}移 {abs(a - b):.2f}"
    notes.append(f"{key} 西边两列：两列共 {B:.1f} m 可排（尾到刷胶房 ≥ {GLUE_AISLE}、横过道 ≥ {mid:.2f}、线头区 ≥ {HEAD_ZONE}）"
                 f"→ 南段 {LS:.0f} + 北段 {LN:.0f}；南段线尾{ms(tS, curS)}，北段线头{ms(hNn, curN)}，横过道 {hNn - LN - tS - LS:.2f}")


def do_short14(key, fl, lines, stubs, notes):
    s_names, n_names = SHORT14[key]
    by = {ln["name"]: ln for ln in lines}
    for sn in s_names:                                   # 南段：线尾不动、线头退到 14 m
        q = by[sn]["rect"]
        move(by[sn], stubs, q[1], q[1] + LMIN)
    s_end = max(max(by[sn]["rect"][3], stubs[sn][3] if sn in stubs else 0) for sn in s_names)
    wall = min(S.ns_clear(fl, lines, stubs, by[nn], True)[2] for nn in n_names)    # 北边障碍（电梯厅隔墙）
    n_stub = max(stub_len(stubs, nn) for nn in n_names)
    gap = (wall - s_end - LMIN - n_stub) / 2
    for nn in n_names:
        move(by[nn], stubs, s_end + gap, s_end + gap + LMIN)
    notes.append(f"{key} 线5–8：都 14 m（用户 12-04）；线5 / 7 线尾不动，省下的平分成中间横过道 {gap:.2f} 和北过道 {gap:.2f}"
                 f"（线6 / 8 线头到隔墙 {gap + n_stub:.2f}）")


def do_head_ext(key, fl, lines, stubs, notes):
    """26栋2F 线3 / 线4：线尾 ly 27.2 不动，线头北伸进物料暂放；两条线头对齐，按紧的那条留够线头区。"""
    by = {ln["name"]: ln for ln in lines}
    grp = [by[n] for n in ("线3", "线4")]
    hmax = []
    for ln in grp:                         # 先伸到 16 m 再量北边还剩多少
        q = ln["rect"]
        r = S.head_ext(key, fl, ln, lines, stubs, q[3] - q[1])
        hmax.append((r["stop"] - north_need(stubs, ln["name"]), r["by"]))
    t = grp[0]["rect"][1]
    avail = min(h for h, _ in hmax) - t
    L = pick(avail) or LMIN
    for ln in grp:
        move(ln, stubs, t, t + L)
    stage = next(r for r in fl["rooms"] if r["name"] in S.OCCUPY.get(key, []))["rects"][0]
    left = stage[3] - max(stage[1], t + L + HEAD_ZONE)
    notes.append(f"26栋2F 线3 / 线4：线尾 ly {t:.1f} 不动，16 m 放不下（最多 {avail:.1f}，线4 线头离{min(hmax)[1]}要留 {HEAD_ZONE}）→ 两条都 {L:.0f} m，"
                 f"线头到 ly {t + L:.1f}；物料暂放北边还剩约 {left:.1f} m 一条（约 {left * (stage[2] - stage[0]):.0f} ㎡）")


def do_rot26(key, fl, lines, stubs, notes):
    """26栋2F 线5 东西向 → 南北向，放车间（中）东边柱子东面。"""
    ln = next(l for l in lines if l["name"] == "线5")
    room = next(r for r in fl["rooms"] if r["name"] == ROT26["ws_room"])
    north = max(q[3] for q in room["rects"])                     # 车间（中）北界（和电梯厅之间是地面划线）
    x0 = ROT26["col_face"] + ROT26["back"] + CZ
    w = ln["_orig"][3] - ln["_orig"][1]
    head = north - ROT26["stub"]
    L = pick(head - (ROT26["tail_wall"] + TAIL_MIN)) or LMIN
    ln["rect"] = [round(x0, 3), round(head - L, 3), round(x0 + w, 3), round(head, 3)]
    ln["_rot"] = True
    xm = x0 + w / 2
    stubs["线5"] = [round(xm - 0.35, 3), round(head, 3), round(xm + 0.35, 3), round(north, 3)]
    notes.append(f"26栋2F 线5：车间（中）东西墙到墙 14.5 m，留线头接料台和线尾通道后东西向最多约 12.3 m → 改南北向放东边柱子东面"
                 f"（lx {x0:.2f}–{x0 + w:.2f}），线头在北，{L:.0f} m")


def layout(key):
    fl, lines, stubs = load(key)
    notes = []
    if key == "26栋2F":
        do_head_ext(key, fl, lines, stubs, notes)
        do_rot26(key, fl, lines, stubs, notes)
    for ln in lines:                       # 已标注过的中间两列（线5 / 7 尾留 1.2、线6 / 8 贴电梯厅）照 12-03 的 PLAN
        ln.pop("_plan", None)
    S.apply_plan(key, fl, lines, stubs)
    if key in SHORT14:
        do_short14(key, fl, lines, stubs, notes)
    if key in PAIRS:
        do_pairs(key, fl, lines, stubs, notes)
    for ln in lines:                       # 其余：16.8 的线线头不动缩到 16
        q = ln["rect"]
        if not ln.get("_rot") and (q[3] - q[1]) > LMAX + 0.01:
            move(ln, stubs, q[3] - LMAX, q[3])
    fl["_stubs"] = stubs
    devs = F._devices(key, fl["lines"], *_dev_args(fl))                              # 按新线位重摆线上设备（place 里的照 DEV_MOVE 挪）
    fl["equip"] = fl["_equip_base"] + [(nm, list(DEV_MOVE.get((key, nm, tuple(round(v, 3) for v in q)), q))) for nm, q in devs]
    for nm, a, b in fl["_moved_dev"]:
        notes.append(f"{key} {nm}（示意位置）从 ly {a[1]:.1f} 挪到 {b[1]:.1f}，给线让位")
    return fl, lines, stubs, notes


def check(fl, lines, stubs, ln):
    """新位置：碰到的障碍、线头区、线尾通道。"""
    q = ln["rect"]
    body = [q[0] - CZ + 0.02, q[1] + 0.02, q[2] + CZ - 0.02, q[3] - 0.02]
    hits = [n for n, r in S.obstacles(fl, lines, stubs, ln) if S.inter(r, body)]
    hz = S.ns_clear(fl, lines, stubs, ln, True)            # 从接料台外端（没有就线头）量
    st = stubs.get(ln["name"])
    head_depth = round(hz[0] + (st[3] - q[3] if st else 0), 2) if hz else None
    tl = S.ns_clear(fl, lines, stubs, ln, False)
    return dict(hits=sorted(set(hits)), head=head_depth, stub_out=hz[0] if (hz and st) else None, head_by=hz[1] if hz else None,
                tail=tl[0] if tl else None, tail_by=tl[1] if tl else None)


def draw(ax, key, fl, lines, stubs, res):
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
            xs, ys = ([a, b], [c, c]) if hz else ([c, c], [a, b])
            ax.plot(xs, ys, color="#5a5f66", lw=1.4)
    for c in fl.get("col_rects", []):
        ax.add_patch(Rectangle((c[0], c[1]), c[2] - c[0], c[3] - c[1], fc="#30343a", ec="none"))
    for c in fl.get("cores", []):
        for r in c["rects"]:
            ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc="#cfd3d7", ec="#8a8f96", lw=0.6, hatch="//"))
    for ln in fl["lines"]:
        if ln["name"].startswith("包装"):
            q = ln["rect"]
            ax.add_patch(Rectangle((q[0], q[1]), q[2] - q[0], q[3] - q[1], fc="#d6dbe0", ec="#8a8f96", lw=0.6))
    for _n, r in fl.get("equip", []):
        ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc="#f3f4f5", ec="#7d838a", lw=0.5, zorder=6.5))
    for nm, a, b in fl.get("_moved_dev", []):
        ax.add_patch(Rectangle((a[0], a[1]), a[2] - a[0], a[3] - a[1], fill=False, ec="#c46a00", lw=0.7, ls=":", zorder=6.5))
        ax.annotate("", xy=((b[0] + b[2]) / 2, b[1]), xytext=((a[0] + a[2]) / 2, (a[1] + a[3]) / 2),
                    arrowprops=dict(arrowstyle="->", color="#c46a00", lw=0.8), zorder=7)
    for r in fl["rooms"]:                   # 让给产线的区
        if r["name"] in S.OCCUPY.get(key, []):
            for rr in r["rects"]:
                ax.add_patch(Rectangle((rr[0], rr[1]), rr[2] - rr[0], rr[3] - rr[1], fill=False, ec="#a51e2b", lw=1.2, ls="--", hatch="xx",
                                       alpha=0.3, zorder=2))
                ax.text(rr[2] - 0.1, rr[3] - 0.25, f"{r['name']} 让给 线3 / 线4", fontsize=6.8, color="#a51e2b", ha="right", va="top",
                        fontweight="bold", zorder=9)
    if key == "26栋2F":                     # 预留自动化产线剩下的那块
        rz = next(r for r in fl["rooms"] if r["name"] == "预留自动化产线")["rects"][0]
        x1 = next(l for l in lines if l["name"] == "线5")["rect"][0] - CZ - 0.45 - 0.53   # 椅背后 0.45、柱子 0.53
        ax.add_patch(Rectangle((rz[0], rz[1]), x1 - rz[0], rz[3] - rz[1], fill=False, ec="#2f7d4a", lw=1.1, ls="--", zorder=2))
        ax.text((rz[0] + x1) / 2, (rz[1] + rz[3]) / 2, f"预留自动化产线\n约 {(x1 - rz[0]) * (rz[3] - rz[1]):.0f} ㎡（原 151）", fontsize=7.5,
                color="#2f7d4a", ha="center", va="center", fontweight="bold", zorder=9)
    for ln in lines:
        o = ln["_orig"]
        s0 = ln.get("_stub0")
        if s0 and s0 != stubs.get(ln["name"]):
            ax.add_patch(Rectangle((s0[0], s0[1]), s0[2] - s0[0], s0[3] - s0[1], fill=False, ec="#8a8f96", lw=0.6, ls=":", zorder=4))
        ax.add_patch(Rectangle((o[0], o[1]), o[2] - o[0], o[3] - o[1], fill=False, ec="#6b7078", lw=0.9, ls="--", zorder=4))
    for nm, st in stubs.items():
        ax.add_patch(Rectangle((st[0], st[1]), st[2] - st[0], st[3] - st[1], fc="#9aa0a6", ec="#5a5f66", lw=0.5, zorder=6))
    for ln in lines:
        q = ln["rect"]
        L = q[3] - q[1]
        r = res[ln["name"]]
        bad = min(abs(L - LMIN), abs(L - LMAX)) > 0.01 or r["hits"]
        fc = "#e0414f" if bad else ("#3b74c9" if L >= LMAX - 0.01 else "#2a9d8f")
        for x0 in (q[0] - CZ, q[2]):
            ax.add_patch(Rectangle((x0, q[1]), CZ, L, fc=fc, alpha=0.13, ec="none", zorder=3))
        ax.add_patch(Rectangle((q[0], q[1]), q[2] - q[0], L, fc=fc, ec="#1f3f66", lw=0.8, alpha=0.9, zorder=5))
        xm = (q[0] + q[2]) / 2
        ax.annotate("", xy=(xm, q[3] + 0.9), xytext=(xm, q[3] - 0.2), arrowprops=dict(arrowstyle="-|>", color="#1f3f66", lw=1.0), zorder=7)
        o = ln["_orig"]
        Lo = (o[3] - o[1]) if not ln.get("_rot") else (o[2] - o[0])
        tag = f"{ln['name']}\n{L:.1f} m" + ("" if abs(Lo - L) < 0.05 else f"\n(原 {Lo:.1f})")
        ax.text(xm, q[3] - 1.0, tag, fontsize=7.4, color="white", ha="center", va="top", fontweight="bold", zorder=9,
                bbox=dict(boxstyle="round,pad=0.2", fc=fc, ec="none", alpha=0.97))
        # 线尾通道、线头区：尺寸
        for kind in ("tail", "head"):
            d = r[kind]
            if d is None or d > 6:
                continue
            need = TAIL_MIN if kind == "tail" else HEAD_ZONE
            c_ = "#2f7d4a" if d >= need - 0.005 else "#c46a00"
            ya, yb = (q[1] - d, q[1]) if kind == "tail" else (q[3], q[3] + d)
            xd = q[2] + 0.25 if kind == "tail" else q[0] - 0.25              # 线尾通道标在右边、线头区标在左边
            ax.plot([xd, xd], [ya, yb], color=c_, lw=1.3, zorder=8)
            for yy in (ya, yb):
                ax.plot([xd - 0.15, xd + 0.15], [yy, yy], color=c_, lw=1.0, zorder=8)
            ax.text(xd + (0.2 if kind == "tail" else -0.2), (ya + yb) / 2, f"{d:.2f}", fontsize=6.6, color=c_, va="center",
                    ha="left" if kind == "tail" else "right", fontweight="bold", zorder=9)
    ax.set_xlim(-0.8, sh["W"] + 0.8)
    ax.set_ylim(-0.8, sh["D"] + 0.8)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(key, fontsize=15, fontweight="bold", pad=6)
    ax.text(sh["W"] / 2, sh["D"] + 0.5, "北 ↑", fontsize=8, ha="center", color="#6b7078")


def main():
    out = os.environ.get("RT_OUT") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "布局规划", "产线14米或16米草图_20261204.png")
    fig = plt.figure(figsize=(26, 17.5), dpi=140)
    fig.suptitle("楼上产线 14 m / 16 m 草图（16 m 放得下就 16，放不下就 14；线宽 1.4 不变；2026-12-04，只是草图，模型 / 三维页未改）",
                 fontsize=19, fontweight="bold", y=0.985)
    rows, notes_all = [], []
    for i, key in enumerate(FLOORS):
        fl, lines, stubs, notes = layout(key)
        res = {ln["name"]: check(fl, lines, stubs, ln) for ln in lines}
        ax = fig.add_axes([0.01 + i * 0.247, 0.21, 0.235, 0.73])
        draw(ax, key, fl, lines, stubs, res)
        notes_all += notes
        for ln in lines:
            rows.append((key, ln, res[ln["name"]]))
    leg = fig.add_axes([0.01, 0.005, 0.98, 0.195])
    leg.axis("off")
    for x, fc, txt in ((0.0, "#3b74c9", "16 m"), (0.05, "#2a9d8f", "14 m"), (0.10, "#e0414f", "放不下 / 碰到东西")):
        leg.add_patch(Rectangle((x, 0.88), 0.012, 0.07, fc=fc, transform=leg.transAxes))
        leg.text(x + 0.015, 0.915, txt, va="center", fontsize=11, transform=leg.transAxes)
    leg.add_patch(Rectangle((0.22, 0.88), 0.012, 0.07, fill=False, ls="--", ec="#6b7078", transform=leg.transAxes))
    leg.text(0.235, 0.915, "现在的线", va="center", fontsize=11, transform=leg.transAxes)
    leg.add_patch(Rectangle((0.29, 0.88), 0.012, 0.07, fc="#9aa0a6", transform=leg.transAxes))
    leg.text(0.305, 0.915, "天车接料台（跟线头走，长度不变）", va="center", fontsize=11, transform=leg.transAxes)
    leg.text(0.47, 0.915, f"↑ = 线头；浅色 = 两边坐人 0.6 m；线左边数字 = 线头区、右边 = 线尾通道 m（线头区要 ≥ {HEAD_ZONE}，接料台外 ≥ {STUB_LANE}，"
             f"刷胶房过道 {GLUE_AISLE}，其它线尾 ≥ {TAIL_MIN}）", va="center", fontsize=10.5, color="#555", transform=leg.transAxes)
    Ls = [round(ln["rect"][3] - ln["rect"][1], 1) for _k, ln, _r in rows]
    n16 = sum(1 for L in Ls if L >= LMAX - 0.01)
    n14 = sum(1 for L in Ls if abs(L - LMIN) < 0.01)
    c0 = [f"共 {len(rows)} 条线：16 m {n16} 条，14 m {n14} 条" + ("" if n16 + n14 == len(rows) else f"，其它长度 {len(rows) - n16 - n14} 条（标红）")]
    for key in FLOORS:
        c0.append(f"  {key}：" + "   ".join(f"{ln['name']} {ln['rect'][3] - ln['rect'][1]:.0f}" for k, ln, _r in rows if k == key))
    c1 = ["这次改的："] + [f"  {n}" for n in notes_all]
    c1.append("  其余照 12-03 草图：16.8 的线头不动缩到 16；28栋2F 线5 / 7 尾留 1.2、线6 / 8 北移贴电梯厅；28栋3F 三条 16 不变")
    c2 = ["没核的：天车支轨要跟着线头重排（灯 / 空调避让没算）；线上设备沿线重摆；座位数、消防疏散、需求表面积"]
    leg.text(0.0, 0.78, "\n".join(c0), va="top", fontsize=10.2, transform=leg.transAxes, linespacing=1.45)
    leg.text(0.33, 0.78, "\n".join(c1 + [""] + c2), va="top", fontsize=10.2, transform=leg.transAxes, linespacing=1.45)
    fig.savefig(out, dpi=140, facecolor="white")
    print("OUT", out)
    for n in notes_all:
        print("NOTE", n)
    for k, ln, r in rows:
        q = ln["rect"]
        print(k, ln["name"], [round(v, 2) for v in q], "L", round(q[3] - q[1], 2), "head", r["head"], r["head_by"], "stub_out", r["stub_out"],
              "tail", r["tail"], r["tail_by"], "HITS" if r["hits"] else "", r["hits"])


if __name__ == "__main__":
    main()
