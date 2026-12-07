# -*- coding: utf-8 -*-
"""外墙门窗 → 26栋.json / 28栋.json + 立面展开核对图 + 平面核对图。
窗：detect.py 从墙线自动找（墙厚中间的平行线），CH / LD 文字就近配对；门 / 卷帘门 / 门洞、疑点：specs.py。
运行：python build.py（环境变量 BD_BUILDINGS=26栋,28栋）。"""
import os, sys, json, math, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from detect import load, detect_wall, mk_tr, wall_len
from specs import BUILDINGS

OUT = os.path.abspath(os.path.join(HERE, ".."))
WALLS = ("S", "E", "N", "W")


def r3(v):
    return None if v is None else round(float(v) + 0.0, 3)


def parse_chld(t):
    ch = re.search(r"CH\s*[:：]\s*(\d+)", t)
    ld = re.search(r"LD\s*[:：]\s*(\d+)", t)
    return (int(ch.group(1)) / 1000.0 if ch else None, int(ld.group(1)) / 1000.0 if ld else None)


def table(C):
    """原始平面图左下角的表：层高 / 主梁 / 副梁（局部坐标里：同一 lx 行、ly 更小 = 图上右边）"""
    res = {}
    for lab in ("层高", "主梁", "副梁"):
        for t in C["texts"]:
            if t[2] == lab:
                cand = [u for u in C["texts"] if abs(u[0] - t[0]) < 0.6 and 0 < t[1] - u[1] < 12 and re.match(r"^\d+\s*mm$", u[2])]
                if cand:
                    u = min(cand, key=lambda u: t[1] - u[1])
                    res[lab] = (int(re.match(r"^(\d+)", u[2]).group(1)) / 1000.0, u[2])
    return res


def text_wall(t, B):
    """CH/LD 文字归到最近的那面墙（按离外皮的距离），返回 (wall, s, d)"""
    best = None
    for w in WALLS:
        tr = mk_tr(B["prefix"], w)
        s, d = tr(t[0], t[1])
        L = wall_len(B["prefix"], w)
        if -1.0 <= s <= L + 1.0 and -2.2 <= d <= 1.8:
            if best is None or abs(d) < abs(best[2]):
                best = (w, s, d)
    return best


def build(bname):
    B = BUILDINGS[bname]
    out = dict(building=bname, shell=None, floors={}, porch=B.get("porch", []), notes=list(B["notes"]))
    thick = {w: set() for w in WALLS}
    report = []
    for fl, key in B["floors"].items():
        C = load(key)
        tab = table(C)
        F = dict(sheet=key, clear_h=tab.get("层高", (None,))[0], beam_main=tab.get("主梁", (None,))[0], beam_sec=tab.get("副梁", (None,))[0],
                 table_src={k: v[1] for k, v in tab.items()}, columns_on_walls={}, columns_on_walls_d={}, openings=[])
        dets = {w: detect_wall(C, B["prefix"], w) for w in WALLS}
        # CH/LD 文字 → 墙
        chld = {w: [] for w in WALLS}
        for t in C["texts"]:
            if re.search(r"(CH|LD)\s*[:：]", t[2]):
                tw = text_wall(t, B)
                if tw:
                    chld[tw[0]].append((tw[1], tw[2], t[2]))
                else:
                    report.append("!! %s %s 文字没归到任何墙: %s" % (bname, fl, t))
        for w in WALLS:
            R = dets[w]
            thick[w].add(round(R["inner"], 3))
            # 外皮线覆盖检查
            cov = sum(b - a for a, b in R["outer_iv"])
            wins_d0 = 0.0
            report.append("%s %s %s 墙长 %.2f 外皮线覆盖 %.2f 断开 %s 内皮 %.3f" % (bname, fl, w, R["L"], cov, R["gaps"], R["inner"]))
            F["columns_on_walls"][w] = [[r3(c[0]), r3(c[1])] for c in R["cols"]]
            F["columns_on_walls_d"][w] = [[r3(c[0]), r3(c[1]), r3(c[3])] for c in R["cols"]]
            wins = [x for x in R["wins"] if not any(sk[0] == fl and sk[1] == w and abs(sk[2] - x["s0"]) < 0.02 for sk in B["skip_windows"])]
            # 就近配对：距离从小到大，贪心
            pairs = []
            for i, x in enumerate(wins):
                c = (x["s0"] + x["s1"]) / 2
                for j, t in enumerate(chld[w]):
                    pairs.append((abs(t[0] - c), i, j))
            pairs.sort()
            used_w, used_t, match = set(), set(), {}
            for dist, i, j in pairs:
                if dist > 2.5 or i in used_w or j in used_t:
                    continue
                used_w.add(i); used_t.add(j); match[i] = j
            for j, t in enumerate(chld[w]):
                if j not in used_t:
                    report.append("   ?? %s %s %s 墙文字没配上窗: s=%.3f d=%.3f %s" % (bname, fl, w, t[0], t[1], t[2]))
            for i, x in enumerate(wins):
                nl = len(x["ds"])
                item = dict(wall=w, s0=r3(x["s0"]), s1=r3(x["s1"]), kind="窗", sill=None, height=None, src="", note="")
                notes = []
                if i in match:
                    t = chld[w][match[i]]
                    ch, ld = parse_chld(t[2])
                    item["sill"], item["height"], item["src"] = ld, ch, t[2]
                    if ch is None:
                        notes.append("文字只有 LD、没有 CH，窗高不详")
                    if ld is None:
                        notes.append("文字只有 CH、没有 LD，窗台不详")
                else:
                    notes.append("图上没有 CH / LD 文字，窗台、窗高不详")
                if nl != 2:
                    notes.append("墙中间只有 %d 条线" % nl)
                wn = [v for k, v in B["window_notes"].items() if k[0] == fl and k[1] == w and abs(k[2] - x["s0"]) < 0.02]
                notes += wn
                item["note"] = "；".join(notes)
                item["_w"] = round(x["s1"] - x["s0"], 3)
                F["openings"].append(item)
                report.append("   窗 %s %s %s %.3f–%.3f 宽 %.2f  %s  %s" % (bname, fl, w, x["s0"], x["s1"], x["s1"] - x["s0"], item["src"] or "（无文字）", item["note"]))
        for d in B["doors"].get(fl, []):
            item = dict(wall=d["wall"], s0=r3(d["s0"]), s1=r3(d["s1"]), kind=d["kind"], sill=d["sill"], height=d["height"], src=d["src"], note=d["note"])
            F["openings"].append(item)
            report.append("   %s %s %s %s %.3f–%.3f 宽 %.2f 高 %s" % (d["kind"], bname, fl, d["wall"], d["s0"], d["s1"], d["s1"] - d["s0"], d["height"]))
        order = {w: i for i, w in enumerate(WALLS)}
        F["openings"].sort(key=lambda o: (order[o["wall"]], o["s0"]))
        for o in F["openings"]:
            o.pop("_w", None)
        # 同一面墙上的洞口不能重叠
        for w in WALLS:
            ops = [o for o in F["openings"] if o["wall"] == w]
            for a, b in zip(ops, ops[1:]):
                if b["s0"] < a["s1"] - 0.005:
                    report.append("!! 洞口重叠 %s %s %s %s %s" % (bname, fl, w, a, b))
        out["floors"][fl] = F
    t = {w: sorted(v) for w, v in thick.items()}
    if all(len(v) == 1 for v in t.values()) and len({v[0] for v in t.values()}) == 1:
        tt = dict(t=t["S"][0])
    else:
        tt = {"t_" + w: (v[0] if len(v) == 1 else v) for w, v in t.items()}
    out["shell"] = dict(W=B["W"], D=B["D"], **tt)
    fn = os.path.join(OUT, bname + ".json")
    with open(fn, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    report.append("写出 " + fn)
    return out, report


# ---------------------------------------------------------------- 画图
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
FP = FontProperties(fname=r"C:\Windows\Fonts\msyh.ttc")
KCOL = {"窗": "tab:blue", "门": "tab:red", "卷帘门": "tab:orange", "门洞": "tab:purple", "其它": "magenta"}


def plot_elev(out, fn):
    """立面展开：南 → 东 → 北 → 西（从楼外看，逆时针绕一圈），两行：南+东、北+西；每层一条带"""
    W, D = out["shell"]["W"], out["shell"]["D"]
    fls = list(out["floors"])
    hs = [out["floors"][f]["clear_h"] for f in fls]
    gap = 0.6
    base = [sum(hs[:i]) + gap * i for i in range(len(hs))]
    H = base[-1] + hs[-1]
    rows = [("S", "E"), ("N", "W")]
    fig, axes = plt.subplots(2, 1, figsize=(44, 2 * (H + 4) * 44 / (W + D + 6) + 1.5), dpi=100)
    for ax, pair in zip(axes, rows):
        x0 = 0.0
        for w in pair:
            L = W if w in "SN" else D
            # 从楼外看：南墙 lx 左→右，东墙 ly 左→右，北墙 lx 右→左，西墙 ly 右→左
            rev = w in "NW"
            X = (lambda s, x0=x0, L=L, rev=rev: x0 + (L - s if rev else s))
            for fi, fl in enumerate(fls):
                F = out["floors"][fl]
                z0 = base[fi]; h = F["clear_h"]
                ax.add_patch(Rectangle((x0, z0), L, h, fill=False, ec="0.3", lw=0.8))
                ax.text(x0 + 0.1, z0 + h - 0.35, "%s  层高 %.2f / 主梁 %.2f / 副梁 %.2f" % (fl, h, F["beam_main"], F["beam_sec"]), fontproperties=FP, fontsize=7, color="0.3")
                for c in F["columns_on_walls"][w]:
                    a, b = sorted((X(c[0]), X(c[1])))
                    ax.add_patch(Rectangle((a, z0), b - a, h, color="0.85", lw=0))
                for o in F["openings"]:
                    if o["wall"] != w:
                        continue
                    a, b = sorted((X(o["s0"]), X(o["s1"])))
                    col = KCOL.get(o["kind"], "magenta")
                    sill = o["sill"]; hh = o["height"]
                    unknown = sill is None or hh is None
                    zz0 = z0 + (sill if sill is not None else 0.9)
                    zh = hh if hh is not None else (min(2.4, h - (zz0 - z0) - 0.2) if o["kind"] != "窗" else 1.8)
                    ax.add_patch(Rectangle((a, zz0), b - a, zh, fc=col, alpha=0.25 if not unknown else 0.08, ec=col, lw=1.0,
                                           ls="--" if unknown else "-", hatch="//" if unknown else None))
                    lab = "%.2f–%.2f" % (o["s0"], o["s1"])
                    ax.text((a + b) / 2, zz0 + zh + 0.08, lab, ha="center", va="bottom", fontsize=5.5, color=col)
                    if o["kind"] == "窗":
                        s2 = ("台%.2f 高%.2f" % (sill, hh)) if not unknown else ("台%s 高%s" % ("?" if sill is None else "%.2f" % sill, "?" if hh is None else "%.2f" % hh))
                    else:
                        s2 = "%s 高%s" % (o["kind"], "?" if hh is None else "%.2f" % hh)
                    ax.text((a + b) / 2, zz0 + zh / 2, s2, ha="center", va="center", fontsize=5.5, fontproperties=FP, color="k")
            nm = {"S": "南墙（从南看，左 = 西）", "E": "东墙（从东看，左 = 南）", "N": "北墙（从北看，左 = 东）", "W": "西墙（从西看，左 = 北）"}[w]
            ax.text(x0 + L / 2, -1.2, nm + "  长 %.2f m，标注为 s 坐标" % L, ha="center", fontproperties=FP, fontsize=10)
            # s 刻度
            for s in range(0, int(L) + 1, 5):
                ax.plot([X(s), X(s)], [-0.25, 0], color="k", lw=0.6)
                ax.text(X(s), -0.6, str(s), ha="center", fontsize=6)
            x0 += L + 3.0
        ax.set_xlim(-1, x0)
        ax.set_ylim(-1.8, H + 0.8)
        ax.set_aspect("equal")
        ax.axis("off")
    fig.suptitle("%s 外墙门窗 立面展开核对（实线 = 有尺寸；虚线斜纹 = 图上缺窗台或高度，按示意高度画；灰 = 外墙上的柱）" % out["building"], fontproperties=FP, fontsize=13)
    plt.tight_layout()
    plt.savefig(fn)
    plt.close(fig)


def plot_plan(out, fn, prefix, floors_keys, porch_key=None, single=None):
    """平面核对：和原图同方向（左 = 北、下 = 西）。CAD 线淡灰，外墙门窗彩色粗线（画在外皮外侧），柱深灰"""
    W, D = out["shell"]["W"], out["shell"]["D"]
    fls = [single] if single else list(out["floors"])
    fig, axes = plt.subplots(len(fls), 1, figsize=(26, 15 * len(fls)), dpi=90)
    if len(fls) == 1:
        axes = [axes]
    P = lambda lx, ly: (D - ly, lx)
    for ax, fl in zip(axes, fls):
        F = out["floors"][fl]
        C = load(F["sheet"])
        for s in C["segs"]:
            a = P(s[0], s[1]); b = P(s[2], s[3])
            if -6 < a[0] < D + 6 and -6 < a[1] < W + 6:
                ax.plot([a[0], b[0]], [a[1], b[1]], color="0.75", lw=0.4)
        for t in C["texts"]:
            if re.search(r"CH|LD|H ?:|H：|卷", t[2]):
                p = P(t[0], t[1])
                if -3 < p[0] < D + 3 and -3 < p[1] < W + 3:
                    ax.text(p[0], p[1], t[2], fontproperties=FP, fontsize=5, color="0.55")
        off = {"S": 0.35, "N": 0.35, "W": 0.35, "E": 0.35}
        for w in WALLS:
            for c in F["columns_on_walls_d"][w]:
                s0, s1, dd = c
                if w == "W":
                    r = (0, s0, dd, s1)
                elif w == "E":
                    r = (W - dd, s0, W, s1)
                elif w == "S":
                    r = (s0, 0, s1, dd)
                else:
                    r = (s0, D - dd, s1, D)
                a = P(r[0], r[1]); b = P(r[2], r[3])
                ax.add_patch(Rectangle((min(a[0], b[0]), min(a[1], b[1])), abs(b[0] - a[0]), abs(b[1] - a[1]), color="0.25"))
        for o in F["openings"]:
            w = o["wall"]; col = KCOL.get(o["kind"], "magenta")
            k = 0.35
            if w == "W":
                A, Bp = (-k, o["s0"]), (-k, o["s1"]); tx = (-1.6, (o["s0"] + o["s1"]) / 2)
            elif w == "E":
                A, Bp = (W + k, o["s0"]), (W + k, o["s1"]); tx = (W + 0.7, (o["s0"] + o["s1"]) / 2)
            elif w == "S":
                A, Bp = (o["s0"], -k), (o["s1"], -k); tx = ((o["s0"] + o["s1"]) / 2, -1.2)
            else:
                A, Bp = (o["s0"], D + k), (o["s1"], D + k); tx = ((o["s0"] + o["s1"]) / 2, D + 0.7)
            a = P(*A); b = P(*Bp)
            unknown = o["sill"] is None or o["height"] is None
            ax.plot([a[0], b[0]], [a[1], b[1]], color=col, lw=4, ls="--" if unknown else "-", solid_capstyle="butt")
            p = P(*tx)
            lab = "%s %.2f–%.2f" % (o["kind"], o["s0"], o["s1"])
            if o["kind"] == "窗":
                lab += "\n台%s 高%s" % ("?" if o["sill"] is None else "%.2f" % o["sill"], "?" if o["height"] is None else "%.2f" % o["height"])
            else:
                lab += "\n高%s" % ("?" if o["height"] is None else "%.2f" % o["height"])
            rot = 0 if w in "WE" else 90
            ax.text(p[0], p[1], lab, fontproperties=FP, fontsize=6.5, color=col, ha="center", va="center", rotation=rot)
        if porch_key and fl == "1F":
            for pc in out["porch"]:
                pts = pc["outline"] + [pc["outline"][0]]
                Q = [P(x, y) for x, y in pts]
                ax.plot([q[0] for q in Q], [q[1] for q in Q], color="tab:green", lw=1.5)
                for r in pc["columns"] + [pc["wing_wall"]]:
                    a = P(r[0], r[1]); b = P(r[2], r[3])
                    ax.add_patch(Rectangle((min(a[0], b[0]), min(a[1], b[1])), abs(b[0] - a[0]), abs(b[1] - a[1]), color="tab:green"))
                for r in pc["beams"]:
                    a = P(r[0], r[1]); b = P(r[2], r[3])
                    ax.add_patch(Rectangle((min(a[0], b[0]), min(a[1], b[1])), abs(b[0] - a[0]), abs(b[1] - a[1]), fill=False, ec="tab:green", lw=1))
                c = P(-2.0, 2.0)
                ax.text(c[0], c[1], "门廊 原顶 %.1f" % pc["ceiling_h"], fontproperties=FP, fontsize=8, color="tab:green", ha="center")
        ax.set_xlim(-3, D + 3); ax.set_ylim(-5.5 if porch_key else -3, W + 3)
        ax.set_aspect("equal")
        ax.set_xticks([D - v for v in range(0, int(D) + 1, 5)]); ax.set_xticklabels([str(v) for v in range(0, int(D) + 1, 5)])
        ax.set_xlabel("ly（左 = 北）", fontproperties=FP); ax.set_ylabel("lx（下 = 西）", fontproperties=FP)
        ax.set_title("%s %s（%s）外墙门窗平面核对：蓝 = 窗，红 = 门，橙 = 卷帘门，紫 = 门洞，虚线 = 缺窗台或高度；深灰 = 外墙柱；淡灰 = CAD 原线" % (out["building"], fl, F["sheet"]), fontproperties=FP, fontsize=12)
        ax.grid(True, lw=0.2)
    plt.tight_layout()
    plt.savefig(fn)
    plt.close(fig)


if __name__ == "__main__":
    SP = os.environ.get("BD_SCRATCH")
    for b in os.environ.get("BD_BUILDINGS", "26栋,28栋").split(","):
        out, rep = build(b)
        print("\n".join(rep))
        plot_elev(out, os.path.join(OUT, b + "_核对.png"))
        pk = "28-外墙" if out["porch"] else None
        plot_plan(out, os.path.join(OUT, b + "_平面核对.png"), BUILDINGS[b]["prefix"], None, porch_key=pk)
        if SP:
            for fl in out["floors"]:
                plot_plan(out, os.path.join(SP, "%s_%s_平面.png" % (b, fl)), BUILDINGS[b]["prefix"], None, porch_key=pk, single=fl)
        print("图已写出")
