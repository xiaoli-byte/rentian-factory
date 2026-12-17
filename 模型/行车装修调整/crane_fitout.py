# -*- coding: utf-8 -*-
"""26栋1F 两排行车（仓储系统 layout.ts 的 CRANE26）× 洁净吊顶（CEIL26）对装修灯具的影响：匠芯 1F 天花布置图上的灯
全部改成吊顶上的吸顶洁净灯；行车跨里的灯只能用薄型 / 嵌入式（突出吊顶 ≤ 3 cm），压到高效送风口、回风柱的就近挪开。
12-16 甲方「注塑车间不做吊顶了」（洁净区保留，CEIL26.none）：洁净区的灯改洁净灯、贴梁底 / 楼板底装，最低点 ≥ CEIL26.low（4.35 m），仍然躲开送风口、回风柱。
出标注图 + crane_fitout.json（给 make_xlsx.py）+ 网页/campus-src/fit_adjust.json（三维页灯具图层按这里摆）。
12-02 用户「先不考虑空调，空调我们会自己定做」→ 只管灯；12-02 用户「按吸顶洁净灯重出」→ 本版（此前一版：跨里的灯装到 4.35 m 以上、贴梁底 / 板底）。
运行：python -X utf8 模型/行车装修调整/crane_fitout.py <输出目录>
灯的楼内坐标读 模型/天车装修调整/ceiling_items.json（export_ceiling_items.py 从匠芯 PDF 读出，误差约 0.1 m）。"""
import sys, os, json
from shapely.geometry import box
from shapely.ops import unary_union
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "天车装修调整"))
from fitlib import transform, F, fitz, W26, DPI, Image, ImageDraw   # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
g = {}
exec(open(os.environ.get("RT_WMS_DATA") or os.path.join(HERE, "..", "_wms_layout_data.py"), encoding="utf-8").read().replace("WMS = json", "import json\nWMS = json"), g)
WMS = g["WMS"]
K, CE = WMS["CRANE26"], WMS["CEIL26"]
OY = -WMS["B26"]["oy"]                     # 世界 y → 楼内 ly
CI = json.load(open(os.path.join(HERE, "..", "天车装修调整", "ceiling_items.json"), encoding="utf-8"))["26栋1F"]

SIDE = 0.2                                 # 行车跨：两条轨道外侧各让 0.2 m（端梁、车挡）
NONE = bool(CE.get("none"))                # 12-16 甲方「注塑车间不做吊顶了」（洁净区保留）：洁净区不吊顶，灯贴梁底 / 楼板底装，全部不低于 RAISE
RAISE = CE.get("low") or 4.35              # 行车跨里梁下的灯最低点 ≥ 4.35 m（主梁顶 4.18 m 以上留 0.15 m），贴梁底 / 板底；有吊顶时只用在行车 3 那一间
CEIL = CE["h"]                             # 洁净吊顶底面（不吊顶为 None）
PROTRUDE = 0.03                            # 跨里吊顶上的东西最多突出 3 cm（同高效送风口面板）
LOW = RAISE if NONE else round(CEIL - PROTRUDE, 2)   # 有吊顶 → 最低点 4.22 m；不吊顶 → 4.35 m
GIR_TOP = K["z"]["gir1"]                   # 行车主梁顶（估）
CLR = 0.1                                  # 灯离送风口、回风柱至少 0.1 m
HEPA = unary_union([box(x - 0.31, y + OY - 0.31, x + 0.31, y + OY + 0.31) for x, y in CE["hepa"]])
WRAP = unary_union([box(a, b + OY, c, d + OY) for a, b, c, d in CE["colWraps"]])
COLS = unary_union([box(*c) for c in WMS["COLS26"]])
CEIL_AREA = unary_union([box(a, b + OY, c, d + OY) for a, b, c, d in CE["rects"]])
BLOCK = unary_union([HEPA, WRAP, COLS])

cranes = []
for c in K["cranes"]:
    r0, r1 = c["rails"]
    y0, y1 = c["runway"][0] + OY, c["runway"][1] + OY
    cranes.append(dict(name=c["name"], t=c["t"], rails=[r0, r1], run=[y0, y1], travel=[c["travel"][0] + OY, c["travel"][1] + OY],
                       # 12-02 晚 行车跨的南北按行车实际走得到的范围（行程两头再加半个端梁）：行车 1 北头被洁净区北隔墙截住，北头物流区里的灯不算
                       env=box(r0 - SIDE, max(y0, c["travel"][0] + OY - c.get("car", K["car"]) / 2 - 0.05), r1 + SIDE, min(y1, c["travel"][1] + OY + c.get("car", K["car"]) / 2 + 0.05)),
                       posts=bool(c.get("posts")), brackets=[[b + OY for b in bs] for bs in c["brackets"]]))


def which(geom):
    for i, c in enumerate(cranes):
        if c["env"].intersects(geom):
            return i
    return None


def rect(x, y, w, h, pad=0.0):
    return box(x - w / 2 - pad, y - h / 2 - pad, x + w / 2 + pad, y + h / 2 + pad)


def free_spot(l):
    """灯压到送风口 / 回风柱 / 柱子（含 0.1 m）就就近挪：先沿灯长方向，再横着，0.05 m 一步，最多 1.5 m；挪完还要在吊顶范围里"""
    x, y, w, h = l["x"], l["y"], l["w"], l["h"]
    if not rect(x, y, w, h, CLR).intersects(BLOCK):
        return None
    along_x = w >= h
    steps = [i * 0.05 for i in range(1, 31)]
    cands = []
    for s in steps:
        for sg in (1, -1):
            cands.append((s, (x + sg * s, y) if along_x else (x, y + sg * s)))
            cands.append((s + 0.001, (x, y + sg * s) if along_x else (x + sg * s, y)))
    for _, (nx, ny) in sorted(cands, key=lambda c: c[0]):
        q = rect(nx, ny, w, h)
        if not rect(nx, ny, w, h, CLR).intersects(BLOCK) and CEIL_AREA.contains(q):
            return (round(nx, 2), round(ny, 2))
    return "无"


lamps = []
for l in CI["lamps"]:
    q = rect(l["x"], l["y"], l["w"], l["h"])
    ceil = CEIL_AREA.intersects(q)
    to = free_spot(l) if ceil else None                                  # 只有洁净吊顶上的灯要躲送风口、回风柱
    p = to if isinstance(to, tuple) else (l["x"], l["y"])
    k = which(rect(p[0], p[1], l["w"], l["h"]))
    cat = ("bay" if k is not None else "ceil") if ceil else ("raise" if k is not None else "keep")
    why = []
    if to:
        hit = rect(l["x"], l["y"], l["w"], l["h"], CLR)
        why = [n for n, gm in (("高效送风口", HEPA), ("回风柱", WRAP), ("柱子", COLS)) if hit.intersects(gm)]
    lamps.append(dict(x=l["x"], y=l["y"], w=l["w"], h=l["h"], typ=l["typ"], crane=k, cat=cat, to=to if isinstance(to, tuple) else None,
                      stuck=to == "无", why=why))
# 编号：先行车 1 跨、行车 2 跨，再跨外；同一组从北往南、从西往东
lamps.sort(key=lambda m: ({"bay": 0, "raise": 1, "ceil": 2, "keep": 3}[m["cat"]], m["crane"] if m["crane"] is not None else 9, -m["y"], m["x"]))
for i, m in enumerate(lamps, 1):
    m["no"] = "L%d" % i


# ---------------------------------------------------------------- 标注图
def draw(pdf, page, title, out):
    pg = fitz.open(pdf)[page - 1]
    P, Linv, _, _, _ = transform(pg, "26栋2F")          # 1F 柱网同 2F，对位借 2F 的柱子（同 export_ceiling_items.py）
    pix = pg.get_pixmap(dpi=DPI)
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).convert("RGBA")
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    s = abs(P(0, 1)[0] - P(0, 0)[0])
    rc = lambda q: [min(P(q[0], q[1])[0], P(q[2], q[3])[0]), min(P(q[0], q[1])[1], P(q[2], q[3])[1]),
                    max(P(q[0], q[1])[0], P(q[2], q[3])[0]), max(P(q[0], q[1])[1], P(q[2], q[3])[1])]
    for c in cranes:
        d.rectangle(rc(c["env"].bounds), fill=(240, 180, 0, 46), outline=(214, 140, 0, 255), width=4)
        for r in c["rails"]:
            d.line([P(r, c["run"][0]), P(r, c["run"][1])], fill=(60, 70, 80, 255), width=7)
        mid = P((c["rails"][0] + c["rails"][1]) / 2, (c["run"][0] + c["run"][1]) / 2)
        d.text((mid[0] - 230, mid[1] - 20), "%s %d t 跨" % (c["name"], c["t"]), font=F(40, True), fill=(176, 110, 0, 255))
    for gm in getattr(HEPA, "geoms", [HEPA]):
        d.rectangle(rc(gm.bounds), outline=(40, 110, 200, 255), width=4)
    for gm in getattr(WRAP, "geoms", [WRAP]):
        d.rectangle(rc(gm.bounds), fill=(110, 120, 130, 120))
    for m in lamps:
        x, y = P(m["x"], m["y"])
        R = 22
        col = {"bay": (200, 40, 40), "ceil": (230, 130, 20), "raise": (150, 30, 160), "keep": (120, 120, 120)}[m["cat"]]
        d.ellipse([x - R, y - R, x + R, y + R], outline=col + (255,), width=5)
        d.text((x + R, y - R - 10), m["no"], font=F(22, True), fill=col + (255,))
        if m["to"]:
            tx, ty = P(*m["to"])
            hw, hh = m["w"] / 2 * s, m["h"] / 2 * s
            a, b = P(m["to"][0] - m["w"] / 2, m["to"][1] - m["h"] / 2), P(m["to"][0] + m["w"] / 2, m["to"][1] + m["h"] / 2)
            d.rectangle([min(a[0], b[0]) - 3, min(a[1], b[1]) - 3, max(a[0], b[0]) + 3, max(a[1], b[1]) + 3], outline=(30, 150, 60, 255), width=5)
            d.line([x, y, tx, ty], fill=(30, 150, 60, 255), width=3)
    im = Image.alpha_composite(im, ov).convert("RGB")
    legend = [("行车跨", (240, 200, 90)), ("洁净区·跨里：洁净灯贴梁底 / 板底，最低点 ≥ %.2f m" % RAISE if NONE else "吊顶下·跨里：薄型 / 嵌入式洁净灯", (200, 40, 40)),
              ("洁净区·跨外：洁净灯贴梁底 / 板底" if NONE else "吊顶下·跨外：吸顶洁净灯", (230, 130, 20)),
              ("行车 3 房间：吊灯提高", (150, 30, 160)), ("照原设计", (120, 120, 120)), ("挪到这里", (30, 150, 60)), ("高效送风口", (40, 110, 200))]
    bar = Image.new("RGB", (im.width, 150), (30, 34, 44))
    bd = ImageDraw.Draw(bar)
    bd.text((30, 14), title, font=F(44, True), fill="white")
    x = 30
    for txt, col in legend:
        bd.rectangle([x, 98, x + 44, 126], fill=col)
        bd.text((x + 54, 90), txt, font=F(28), fill=(220, 224, 232))
        x += 54 + int(F(28).getlength(txt)) + 40
    res = Image.new("RGB", (im.width, im.height + 150), "white")
    res.paste(bar, (0, 0))
    res.paste(im, (0, 150))
    res.thumbnail((3600, 3600))
    res.save(out)


cnt = {c: sum(1 for m in lamps if m["cat"] == c) for c in ("bay", "ceil", "raise", "keep")}
nm = sum(1 for m in lamps if m["to"])
draw(W26, 11, ("26栋1F 天花布置图（匠芯 11-28 第 11 页）× 洁净区不吊顶 × 三台行车：洁净区行车跨里 %d、洁净区跨外 %d（都贴梁底 / 板底）、行车 3 房间吊灯提高 %d、照原设计 %d，%d 盏挪位" % (
    cnt["bay"], cnt["ceil"], cnt["raise"], cnt["keep"], nm)) if NONE else
     "26栋1F 天花布置图（匠芯 11-28 第 11 页）× 洁净吊顶 %.2f m × 三台行车：薄型 / 嵌入式 %d、吸顶洁净灯 %d、吊灯提高 %d、照原设计 %d，%d 盏挪位" % (
    CEIL, cnt["bay"], cnt["ceil"], cnt["raise"], cnt["keep"], nm), os.path.join(OUT, "26栋1F_灯具_行车.png"))

res = dict(cranes=[dict(name=c["name"], t=c["t"], rails=c["rails"], run=c["run"], travel=c["travel"], env=list(c["env"].bounds), posts=c["posts"]) for c in cranes],
           ceil=CEIL, none=NONE, protrude=PROTRUDE, low=LOW, raise_=RAISE, cnt=cnt, girder_top=GIR_TOP, hook=K["z"]["hook"], cls=CE.get("cls"), clr=CLR, src=CI["src"],
           lamps=lamps, lamp_total=len(CI["lamps"]), hepa=len(CE["hepa"]))
json.dump(res, open(os.path.join(OUT, "crane_fitout.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# 三维页灯具图层（fitout.ts）：按原灯位（两位小数）查挪到哪里、装多高（吸顶，灯面 = 吊顶底面），不画吊链
adj = {"26-1F": {"%.2f,%.2f" % (m["x"], m["y"]): [*(m["to"] or (m["x"], m["y"])), CEIL - 0.01 if m["cat"] in ("bay", "ceil") and not NONE else RAISE + 0.05]
                  for m in lamps if m["cat"] != "keep"}}
p = os.environ.get("RT_FIT_ADJ") or os.path.join(HERE, "..", "..", "网页", "campus-src", "fit_adjust.json")   # RT_FIT_ADJ：试跑时写到别处，不动三维页的数据
json.dump(adj, open(p + ".tmp", "w", encoding="utf-8"), ensure_ascii=False)
os.replace(p + ".tmp", p)
print("灯 %d：%s；挪位 %d（挪不开 %d）" % (len(lamps), cnt, nm, sum(m["stuck"] for m in lamps)))
for m in lamps:
    if m["to"] or m["stuck"]:
        print(" ", m["no"], m["x"], m["y"], "→", m["to"], m["why"], "跨" if m["crane"] is not None else "外")
