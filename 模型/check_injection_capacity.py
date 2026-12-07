# -*- coding: utf-8 -*-
"""26栋 1F 注塑车间能放几台注塑机（2026-11-16「先核能放几台」）。只是核容量，不改现行布局（layout_26.py / plant26.ts 不动）。
背景：生产经理的用电表列了 16 台，加未来增量 5 台、老板要加的 8 台 180T，共 29 台；现行布局东墙一排 13 台。
做法：沿用现行布局的规矩，把机台一台台往里排，碰到柱子、房间、通道、出口净空就往南挪，排不下为止：
  · 机身尺寸按注塑部草图（layout_26.UPPER）；草图里没有的吨位（250T、130T、立式 80T）是我估的，见 SIZE；
  · 台与台之间 1.5 m（草图的间距），自动化单元（输送线、装箱位、满箱缓存架）放在机台北侧的空当里，位置算法同 layout_26.check_fire；
  · 参观通道（v 10–12）、物流通道（v 18.3–20.3）各 2 m 不动，南北两头各留一条横通道给 AMR 和地牛；
  · 柱子 0.5 × 0.5（消防图），机身和单元都不压柱；西墙两个出口前留净空和进出的路。
三排：东排（靠东墙，现有那一排的位置，进深够放 450T）、中排（两条通道之间，进深约 5.9 m，放得下 180T）、西排（靠西墙，进深约 5.9 m）。
运行：python -X utf8 模型/check_injection_capacity.py   → 打印结果，出图 布局规划/26栋1F注塑机容量核对_YYYYMMDD.png
"""
import datetime
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layout_26 as L26  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "布局规划", "26栋1F注塑机容量核对_%s.png" % datetime.date.today().strftime("%Y%m%d"))
LAY = L26.fire()
HALL_U, HALL_V = L26.HALL_U, L26.HALL_V                     # 42.4 × 26.6
COLS = [(L26.FU0 - ly, L26.FV0 - lx) for lx, ly in L26.FIRE_COLS]     # 柱中心 (u, v)
ROOM = {r["name"]: r["rect"] for r in LAY["rooms"]}
ZONE = {z["name"]: z["rect"] for z in LAY["zones"]}
ZONE["模具周转区"] = (6.2, 16.6, 24.0, 18.3)                # 11-16 以前模具周转区在车间里的位置（选了「只挪模具周转区」以后，layout_26 里它已经挪进修模间）
GAP = 1.5                                                   # 台间距（注塑部草图）
U_N, U_S = 2.0, 40.7                                        # 南北横通道以内（AMR 横通道中线 u 1.0 / 41.7）
VISIT = (0.0, 10.0, HALL_U, 12.0)
LOGI = (0.0, 18.3, HALL_U, 20.3)

# 机身 (宽 沿 u, 长 沿 v)。前 6 种来自注塑部草图；后 3 种草图里没有，是估的（按相邻吨位推）
SIZE = {
    "住友 450T": (1.7, 8.4), "住友 350T": (1.7, 7.9), "住友 180T": (1.3, 5.2), "日精 180T": (1.33, 5.43),
    "住友 120T": (1.2, 4.7), "震雄 120T": (1.2, 4.6),
    "住友 250T": (1.5, 6.6), "住友 130T": (1.2, 4.7), "百赞立式 80T": (1.5, 2.2),
}
GUESS = ("住友 250T", "住友 130T", "百赞立式 80T")

# 生产经理表 16 台 + 未来增量 5 台 + 老板 8 台（后两项都按 180T）
NEED = (["住友 450T", "住友 350T", "住友 250T", "日精 180T"] + ["住友 180T"] * 5 + ["住友 130T"] * 2 + ["震雄 120T"] * 3 + ["百赞立式 80T"] * 2
        + ["住友 180T"] * 5 + ["住友 180T"] * 8)
assert len(NEED) == 29

# 三排：机身从哪一端起、缓存架 standV、输送方向、单元离机身、机身最长多少
BANDS = {
    "东排": dict(v0=1.0, stand=9.6, flow=1, off=0.55, lmax=8.4),          # 现有那一排
    "中排": dict(v0=12.3, stand=17.75, flow=1, off=0.5, lmax=5.6),         # 参观通道和物流通道之间
    "西排": dict(v1=26.0, stand=20.7, flow=-1, off=0.55, lmax=5.6),        # 靠西墙，离墙 0.6 m
}


def boxes(kind, band, u0):
    """这台机的机身和自动化单元 [(名称, (u0, v0, u1, v1))]"""
    w, l = SIZE[kind]
    b = BANDS[band]
    if "v0" in b:
        v0, v1 = b["v0"], b["v0"] + l
        mold = v0 + 0.66 * l
    else:
        v0, v1 = b["v1"] - l, b["v1"]
        mold = v1 - 0.66 * l
    f, st = b["flow"], b["stand"]
    uc = u0 - b["off"]
    box_v = st - f * 0.85
    c0, ce = mold - f * 0.5, box_v - f * 0.4
    out = [("机身", (u0, v0, u0 + w, v1)),
           ("输送线", (uc - 0.28, min(c0, ce), uc + 0.28, max(c0, ce))),
           ("装箱位", (uc - 0.45, box_v - 0.42, uc + 0.45, box_v + 0.42)),
           ("缓存架", (uc - 0.47, st - 0.35, uc + 0.47, st + 0.35))]
    return out


def ov(a, b, e=0.0):
    return a[0] < b[2] - e and b[0] < a[2] - e and a[1] < b[3] - e and b[1] < a[3] - e


def blocked(kind, band, u0, keepout):
    for name, r in boxes(kind, band, u0):
        if r[0] < U_N or r[2] > U_S or r[1] < 0.35 or r[3] > HALL_V - 0.35:
            return "出界"
        for cu, cv in COLS:
            if ov(r, (cu - 0.25, cv - 0.25, cu + 0.25, cv + 0.25), -0.05):
                return "柱"
        for kname, k in keepout:
            if ov(r, k, 0.001):
                return kname
    return None


def pack(band, kinds, keepout, u_from=None, stop=False):
    """从北往南排；放不下的返回在 rest 里。stop=True：遇到第一台放不下的就停（找最好的排法时用）。"""
    placed, rest = [], []
    u = (u_from if u_from is not None else U_N)
    first = True
    for i, kind in enumerate(kinds):
        if stop and rest:
            rest += kinds[i:]
            break
        w, l = SIZE[kind]
        if l > BANDS[band]["lmax"] + 1e-6:
            rest.append(kind)
            continue
        u0 = u + (BANDS[band]["off"] + 0.47 if first else GAP)        # 第一台：北侧留出单元的位置
        ok = False
        while u0 + w <= U_S + 1e-6:
            if not blocked(kind, band, u0, keepout):
                ok = True
                break
            u0 = round(u0 + 0.02, 2)
        if not ok:
            rest.append(kind)
            continue
        placed.append((kind, round(u0, 2)))
        u = u0 + w
        first = False
    return placed, rest


def best_east(big, keep):
    """东排：三台大机（只有这一排放得下）插在哪几个位置能排得最多。大机和柱子互相让位置，顺序不同能差一两台。"""
    from itertools import combinations, permutations
    fill, n = "住友 180T", 14
    best = None
    for pos in combinations(range(n), len(big)):
        for perm in permutations(big):
            seq = [fill] * n
            for p, k in zip(pos, perm):
                seq[p] = k
            placed, _ = pack("东排", seq, keep, stop=True)
            if sum(1 for k, _u in placed if k in big) < len(big):
                continue
            score = (len(placed), -(placed[-1][1] + SIZE[placed[-1][0]][0]))
            if best is None or score > best[0]:
                best = (score, placed)
    return best[1]


def scenario(name, note, rooms, staging, m_from=None):
    """rooms：西侧还留着的房间名；staging：模具周转区留不留在原位。"""
    keep_common = [("参观通道", VISIT), ("物流通道", LOGI)]
    # 西墙两个出口：净空（3 m 深）加上到物流通道的那一段都不放东西
    exits = [("%s的路" % n, (ZONE[n][0], 20.3, ZONE[n][2], HALL_V)) for n in ("卷帘门净空", "装卸口净空")]
    keep_w = keep_common + exits + [(n, ROOM[n]) for n in rooms]
    keep_m = keep_common + ([("模具周转区", ZONE["模具周转区"])] if staging else [])
    todo = list(NEED)
    big = [k for k in todo if SIZE[k][1] > 5.6]                         # 只有东排放得下
    mid = [k for k in todo if 5.0 < SIZE[k][1] <= 5.6]
    small = [k for k in todo if SIZE[k][1] <= 5.0]
    res = {}
    res["东排"] = EAST
    left = list(mid) + small
    for k, _u in EAST:                                                  # 东排用掉的 180T 从清单里划掉（日精那台留给中排）
        if k not in big:
            left.remove(k)
    res["中排"], r2 = pack("中排", sorted(left, key=lambda k: -SIZE[k][1]), keep_m, u_from=m_from)
    res["西排"], r3 = pack("西排", sorted(r2, key=lambda k: SIZE[k][1]), keep_w)      # 西排先放短的
    n = sum(len(v) for v in res.values())
    # 清单排完以后，西排、中排还能再放几台 180T
    more_w, _ = pack("西排", [k for k, _u in res["西排"]] + ["住友 180T"] * 14, keep_w)
    more_m, _ = pack("中排", [k for k, _u in res["中排"]] + ["住友 180T"] * 14, keep_m, u_from=m_from)
    spare = (len(more_w) - len(res["西排"])) + (len(more_m) - len(res["中排"])) if not r3 else 0
    return dict(name=name, note=note, rows=res, rest=r3, n=n, rooms=rooms, staging=staging, spare=spare)


EAST = best_east([k for k in NEED if SIZE[k][1] > 5.6], [("参观通道", VISIT), ("物流通道", LOGI)])


SCEN = [
    scenario("① 房间和模具周转区都不动", "中排只能用模具周转区以南那一段", ["模仓", "修模间"], True, m_from=ZONE["模具周转区"][2]),
    scenario("② 模具周转区挪走", "模仓、修模间不动；中排排满", ["模仓", "修模间"], False),
    scenario("③ 模仓、修模间也搬出车间", "西排两个出口之间排满", [], False),
]


def report():
    print("车间 %.1f × %.1f m = %.0f m²；要放 %d 台。台距 %.1f m，通道 2 m。估的尺寸：%s" % (
        HALL_U, HALL_V, HALL_U * HALL_V, len(NEED), GAP, "、".join("%s %g×%g" % (k, *SIZE[k]) for k in GUESS)))
    for s in SCEN:
        print("\n%s（%s）：放得下 %d 台，%s" % (s["name"], s["note"], s["n"], "还差 %d 台" % len(s["rest"]) if s["rest"] else "29 台都放得下"))
        for band, pl in s["rows"].items():
            if pl:
                print("  %s %2d 台：u %.2f–%.2f  %s" % (band, len(pl), pl[0][1], pl[-1][1] + SIZE[pl[-1][0]][0],
                                                     "、".join("%s@%.2f" % (k.split(" ")[-1], u) for k, u in pl)))
            else:
                print("  %s 0 台" % band)
        if s["rest"]:
            from collections import Counter
            print("  放不下：" + "、".join("%s ×%d" % kv for kv in Counter(s["rest"]).items()))
        if s["spare"]:
            print("  清单排完以后还能再放 %d 台 180T" % s["spare"])
        print("  每台占车间面积约 %.0f m²" % (HALL_U * HALL_V / s["n"]))


def selfcheck():
    """现行布局那 13 台用同一套检查应该无碰撞；各方案里机身之间、机身和别的单元之间不重叠。"""
    assert not L26.check_fire(LAY, verbose=False)
    for s in SCEN:
        ms = [(band, kind, u0, boxes(kind, band, u0)) for band, pl in s["rows"].items() for kind, u0 in pl]
        for i in range(len(ms)):
            for j in range(i + 1, len(ms)):                     # 不同机台的任何两个部件都不能重叠（同一台的输送线和装箱位本来就接在一起）
                for n1, r1 in ms[i][3]:
                    for n2, r2 in ms[j][3]:
                        assert not ov(r1, r2, 0.001), (s["name"], ms[i][:3], n1, ms[j][:3], n2)
    print("\n自检：现行布局用正式的碰撞检查无问题；三个方案里各台之间没有重叠")


def draw():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, axes = plt.subplots(len(SCEN), 1, figsize=(15, 9.6 * len(SCEN) / 1.0 * 0.62), dpi=110)
    for ax, s in zip(axes, SCEN):
        ax.set_xlim(-4.2, HALL_U + 4.2); ax.set_ylim(HALL_V + 0.6, -0.6); ax.set_aspect("equal"); ax.axis("off")
        ax.add_patch(Rectangle((0, 0), HALL_U, HALL_V, fc="#fbfbfa", ec="#333", lw=1.4))
        for nm, r, c in (("参观通道 2 m", VISIT, "#e4f1e4"), ("物流通道 2 m", LOGI, "#e4f1e4")):
            ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc=c, ec="none"))
            ax.text(21.2, (r[1] + r[3]) / 2, nm, ha="center", va="center", fontsize=8, color="#4a7a4a")
        for u0, u1 in ((0, U_N), (U_S, HALL_U)):
            ax.add_patch(Rectangle((u0, 10.0), u1 - u0, 10.3, fc="#e4f1e4", ec="none"))
        for nm in ("卷帘门净空", "装卸口净空"):
            r = ZONE[nm]
            ax.add_patch(Rectangle((r[0], 20.3), r[2] - r[0], HALL_V - 20.3, fc="#fde8e6", ec="#d9534f", lw=0.6, ls="--"))
            ax.text((r[0] + r[2]) / 2, 23.6, nm.replace("净空", "\n进出"), ha="center", va="center", fontsize=7, color="#b03a36")
        for nm in s["rooms"]:
            r = ROOM[nm]
            ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc="#e9e6f5", ec="#6b5fb5", lw=0.9))
            ax.text((r[0] + r[2]) / 2, (r[1] + r[3]) / 2, nm, ha="center", va="center", fontsize=9, color="#4b4290")
        if s["staging"]:
            r = ZONE["模具周转区"]
            ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc="#f3ecd6", ec="#a8924a", lw=0.6))
            ax.text((r[0] + r[2]) / 2, (r[1] + r[3]) / 2, "模具周转区", ha="center", va="center", fontsize=7, color="#7d6a2a")
        for nm, r in (("楼梯 / 货梯", (-3.6, 13.0, 0.0, HALL_V)), ("走廊", (-3.6, 0.0, 0.0, 13.0)), ("电房", (HALL_U, 0.0, HALL_U + 3.6, 8.8)), ("楼梯", (HALL_U, 17.6, HALL_U + 3.6, HALL_V))):
            ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc="#eeeeee", ec="#999", lw=0.6))
            ax.text((r[0] + r[2]) / 2, (r[1] + r[3]) / 2, nm, ha="center", va="center", fontsize=7, color="#666", rotation=90)
        for cu, cv in COLS:
            ax.add_patch(Rectangle((cu - 0.25, cv - 0.25), 0.5, 0.5, fc="#222", ec="none", zorder=5))
        for band, pl in s["rows"].items():
            for kind, u0 in pl:
                bs = boxes(kind, band, u0)
                r = bs[0][1]
                big = kind.split(" ")[-1]
                fc = "#9db8d9" if band == "东排" else "#f2b56b"
                ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc=fc, ec="#333", lw=0.6, zorder=3))
                ax.text((r[0] + r[2]) / 2, (r[1] + r[3]) / 2, big, ha="center", va="center", fontsize=6.3, rotation=90, zorder=4)
                for n_, q in bs[1:]:
                    ax.add_patch(Rectangle((q[0], q[1]), q[2] - q[0], q[3] - q[1], fc="#c9c9c9" if n_ != "缓存架" else "#7fbf7f", ec="none", zorder=2))
        txt = "%s：放得下 %d 台" % (s["name"], s["n"]) + ("，还差 %d 台" % len(s["rest"]) if s["rest"] else "（29 台都放得下）")
        if s["spare"]:
            txt += "，排完还能再放 %d 台 180T" % s["spare"]
        elif not s["rest"]:
            txt += "，没有余量"
        ax.set_title(txt + "    东排 %d · 中排 %d · 西排 %d    %s" % (len(s["rows"]["东排"]), len(s["rows"]["中排"]), len(s["rows"]["西排"]), s["note"]),
                     fontsize=11, loc="left")
        ax.text(-3.9, -0.2, "北 ←", fontsize=8, color="#666"); ax.text(HALL_U + 1.2, -0.2, "→ 南", fontsize=8, color="#666")
        ax.text(21.2, -0.25, "东墙", ha="center", fontsize=8, color="#666"); ax.text(21.2, HALL_V + 0.45, "西墙", ha="center", fontsize=8, color="#666")
    fig.suptitle("26栋 1F 注塑车间能放几台（%s 核对，不是定稿布局）：台距 %.1f m、通道 2 m、避开柱子；蓝 = 东排（现有那一排的位置），橙 = 新增的两排，灰 / 绿 = 输送线、装箱位、缓存架"
                 % (datetime.date.today().isoformat(), GAP), fontsize=10.5, x=0.01, ha="left", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp.png"
    fig.savefig(tmp)
    os.replace(tmp, OUT)
    print("\n图：", OUT)


if __name__ == "__main__":
    report()
    selfcheck()
    draw()
