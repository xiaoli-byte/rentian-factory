"""26栋一层原料及供料门。旧快照更新与实测外窗裁切。"""
import json
from pathlib import Path

DELIVERY = "原材料仓进料门"
CONFIG = json.loads((Path(__file__).resolve().parents[1] / "无人仓储系统" /
                     "server/src/layout/material_doors.json").read_text(encoding="utf-8"))


def upgrade_snapshot(wms):
    """仅兼容原 1600 / 2400 两洞的内置快照。新布局由 layout.ts 生成。"""
    f = wms.get("FIRE26", {})
    if (f.get("feedDoorW"), f.get("doorW")) != (1.6, 2.4):
        return
    width = CONFIG["width"]
    h = f["doorH"] = f["feedDoorH"] = CONFIG["height"]
    for key in ("door", "feedDoor"):
        x, y, end, _ = f[key]
        left = x if key == "feedDoor" else round((x + end - width) / 2, 3)
        right = round(left + width, 3)
        for wall in f["walls"]:
            a, b, c, d = wall["rect"]
            if wall["side"] == "N" and b < y < d:
                if (a, c) == (x, end):
                    wall["z0"] = h
                wall["rect"] = [left if a == x else right if a == end else a, b,
                                left if c == x else right if c == end else c, d]
        f[key] = [left, y, right, y]
        f[key + "W"] = width
        start = 0 if key == "door" else 2
        at = round(y + f["t"] / 2 if key == "feedDoor" else y - f["t"] / 2 - width/2, 3)
        f["leaves"][start:start+2] = [[a, at, b, round(at + width / 2, 3), h]
                                      for a, b in ((left, round(left+.05, 3)), (round(right-.05, 3), right))]
    f["room"]["doors"] = [f["door"]]
    oy = next(b["oy"] for b in wms["buildings"] if b["id"] == "26栋")
    y = CONFIG["windowSouth"] + oy
    wms["XDOOR26"].append(dict(name=DELIVERY, name_en="Raw-material store delivery door",
                               rect=[26.83, y, 26.87, y+width], h=CONFIG["height"], wall="E"))
    wms["RAW26"]["route"] = [[x, y + width/2] for x in (29.5, 23.8)]


def trim_window(msp, sh, local, box):
    """仅缩短与门洞重叠的整幅东窗。修改导入副本，保留原始图和拆除图。"""
    inner, south, outer, cut = box
    north = CONFIG["windowNorth"]
    if abs(south - CONFIG["windowSouth"]) > .002 or not south < cut < north:
        return
    for e in msp:
        kind = e.dxftype()
        if kind == "LINE":
            pts = [e.dxf.start, e.dxf.end]
        elif kind == "LWPOLYLINE" and len(e) <= 5:
            pts = e.get_points("xy")
        else:
            continue
        xy = [local(sh, p[0], p[1]) for p in pts]
        if not xy or not all(inner-.002 <= x <= outer+.002 for x, y in xy):
            continue
        if abs(min(y for x, y in xy)-south) > .002 or abs(max(y for x, y in xy)-north) > .002:
            continue
        for i, (x, y) in enumerate(xy):
            if abs(y-south) < .002:
                if kind == "LINE":
                    setattr(e.dxf, ("start", "end")[i], sh.P(x, cut))
                else:
                    e[i] = (*sh.P(x, cut), *e[i][2:])
