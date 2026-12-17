# -*- coding: utf-8 -*-
"""卫生间洁具、隔断（蹲位、小便斗、洗手台、隔板、隔间门）：从匠芯 11-28 施工图 DXF 的平面布置图取出来，换成楼内局部坐标，
写 模型/卫生间_匠芯1128.json，给 make_cad_dxf.py 画进各层平面图（实测底图的卫生间里是空的，只有墙）。

2026-12-17 用户「我们的图纸卫生间都没标注好，蹲位、隔板、吊顶 高度这些」。
做法：匠芯的平面布置图是在实测底图上画的，同一套柱子；每张图用柱子填充算出图框（同 make_cad_dxf.Sheet._frame_of / to_local），
按卫生间标注（男卫 / 卫生间）找到那张图，只取卫生间范围内 toilet 图层的线和洁具块（蹲便器、小便斗），不要墙、门、文字。
楼层按标注旁边的房间名认：28栋 2F 旁边有茶水间、3F 旁边有验货区 / 工具间、1F 是「卫生间 S:18.5」；26栋 2F 是「卫生间 S:20」、3F 是男卫 / 女卫。
运行：python -X utf8 模型/export_toilets.py
"""
import json
import math
import os
import re
import sys

import ezdxf
from ezdxf import disassemble

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_cad_dxf as M  # noqa: E402

SRC = {"26栋": os.path.join(ROOT, "参考资料", "装修公司图纸_20261128", "凯颜26栋施工图1128.dxf"),
       "28栋": os.path.join(ROOT, "参考资料", "装修公司图纸_20261128", "凯颜28栋施工图1128.dxf")}
OUT = os.path.join(HERE, "卫生间_匠芯1128.json")
# 各层卫生间范围（局部坐标，墙内皮附近，往外放 0.05）：只取落在里面的洁具和隔断。28栋2F / 3F 男卫东墙边的小便斗到 lx 17.5，范围到茶水间西墙
CLIP = {"26栋2F": [12.48, 46.04, 17.98, 49.89], "26栋3F": [12.48, 46.04, 17.98, 49.89],
        "28栋1F": [12.43, 45.14, 17.77, 48.87], "28栋2F": [12.43, 45.14, 17.73, 48.87], "28栋3F": [12.43, 45.14, 17.73, 48.87]}
# 各间卫生间：rects = 这间的范围（数蹲位 / 小便斗），label = 标注放的空处（过道，局部坐标），None 不标
ROOMS = {
    "26栋2F": [dict(name="卫生间", rects=[[12.48, 46.04, 17.98, 49.89]], label=[12.7, 47.45, 15.9, 48.5])],
    "26栋3F": [dict(name="女卫", rects=[[12.48, 46.04, 14.87, 49.89]], label=[13.9, 46.2, 14.8, 49.7]),
               dict(name="男卫", rects=[[14.87, 47.26, 17.98, 49.89]], label=[16.35, 47.4, 17.45, 49.7]),
               dict(name="卫生间前室", rects=[[14.87, 46.04, 17.98, 47.26]], label=None)],
    # 28栋1F 的洗手间在布局里是个房间，房间名、面积已经标在中间（lx 15.1 一带）：这里不再写名字（name 空），标注放西半边过道
    "28栋1F": [dict(name="", rects=[[12.43, 45.14, 17.77, 48.87]], label=[12.65, 46.6, 14.35, 47.5])],
    "28栋2F": [dict(name="女卫", rects=[[12.43, 45.14, 14.82, 48.87]], label=[13.88, 45.3, 14.78, 48.75]),
               dict(name="男卫", rects=[[14.82, 45.14, 17.05, 46.215], [14.82, 46.215, 17.73, 48.87]], label=[16.25, 46.35, 17.1, 48.75])],
    "28栋3F": [dict(name="女卫", rects=[[12.43, 45.14, 14.88, 48.87]], label=[13.92, 45.3, 14.84, 48.75]),
               dict(name="男卫", rects=[[14.88, 45.14, 17.11, 46.215], [14.88, 46.215, 17.79, 48.87]], label=[16.3, 46.35, 17.15, 48.75])],
}
# 顶棚（匠芯 11-28 天花布置图上卫生间的引线标注）：28栋 三层都是「CH 3000 / 600*600无尘板天花」，26栋 二、三层是「白色乳胶漆」（不吊顶）
CEIL = {"26栋": dict(text="不吊顶，原顶白色乳胶漆", h=None), "28栋": dict(text="600×600 无尘板吊顶", h=3.0)}
# 厕位隔断（匠芯图只画了位置，没写高度；12-17 按常规做法定）：抗倍特板，隔板及隔间门上沿 1.95 m = 板高 1.8 m + 下沿离地 0.15 m，隔间门宽 0.6 m
PART = dict(text="厕位隔断：抗倍特板，隔板 / 隔间门高 1800、下沿离地 150（上沿 H+1.950），隔间门宽 600", top=1.95, h=1.8, gap=0.15, door=0.6)
# 洁具块：匠芯图上的块名 → 种类
BLOCK_KIND = {"RRFSERFSEDSDGSFDGSDFSD": "蹲便器", "A$C73CF756B": "小便斗"}
SKIP_LAYERS = {"01-原建筑墙、柱", "01-原建筑墙、柱填充", "01-原建筑门窗", "03-平面门", "I-04-文字标注", "7-标注符号", "1-设备管道",
               "02-新建墙尺寸", "05-灯具尺寸", "06-灯控开关", "06-灯控连线", "C-顶面灯具、灯带"}
TAKE_LAYERS = {"toilet", "03-平面家具", "03-家具"}


def floor_of(bld, label, near):
    tx = " ".join(near)
    if bld == "28栋":
        if "验货" in tx or "工具间" in tx:
            return "28栋3F"
        if "茶水" in tx:
            return "28栋2F"
        if label.startswith("卫生间") and "18.5" in tx:
            return "28栋1F"
    else:
        if label.startswith("卫生间") and re.search(r"S:20", tx):
            return "26栋2F"
        if label.startswith("男卫"):
            return "26栋3F"
    return None


def main():
    out = {}
    for bld, f in SRC.items():
        doc = ezdxf.readfile(f)
        msp = list(doc.modelspace())
        anchors = [(e, M.anchor(e)) for e in msp]
        labels = []
        for e in msp:
            if e.dxftype() in ("TEXT", "MTEXT"):
                t = (e.dxf.text if e.dxftype() == "TEXT" else e.plain_text()).strip()
                if re.match(r"(男卫|卫生间)", t):
                    labels.append((t, e.dxf.insert))
        for t, p in labels:
            reg = [e for e, a in anchors if a is not None and p.x - 12000 <= a[0] <= p.x + 50000 and p.y - 30000 <= a[1] <= p.y + 12000]
            try:
                xr, yb = M.Sheet._frame_of(reg)
            except Exception:
                continue
            sh = type("S", (), {})()
            sh.xr, sh.yb = xr, yb
            L = lambda x, y: M.to_local(sh, x, y)
            near = []
            for e in reg:
                if e.dxftype() in ("TEXT", "MTEXT"):
                    q = L(e.dxf.insert.x, e.dxf.insert.y)
                    if 11.5 <= q[0] <= 21.5 and 44 <= q[1] <= 50.5:
                        near.append((e.dxf.text if e.dxftype() == "TEXT" else e.plain_text()).strip())
            key = floor_of(bld, t, near)
            if not key:
                continue
            c = CLIP[key]
            inside = lambda q: c[0] - 0.05 <= q[0] <= c[2] + 0.05 and c[1] - 0.05 <= q[1] <= c[3] + 0.05
            fixtures, segs = [], []
            for e in reg:
                if e.dxf.layer in SKIP_LAYERS or e.dxftype() in ("TEXT", "MTEXT", "DIMENSION", "HATCH"):
                    continue
                kind = BLOCK_KIND.get(e.dxf.name) if e.dxftype() == "INSERT" else None
                if not kind and e.dxf.layer not in TAKE_LAYERS:
                    continue
                a = M.anchor(e)
                if a is None or not inside(L(a[0], a[1])):
                    continue
                prims = list(disassemble.recursive_decompose([e])) if e.dxftype() == "INSERT" else [e]
                pl = []
                for pr in disassemble.to_primitives(prims):
                    vs = [L(v.x, v.y) for v in pr.vertices()]
                    if len(vs) >= 2 and all(inside(q) for q in vs):
                        pl.append([[round(q[0], 3), round(q[1], 3)] for q in vs])
                if kind:
                    xs = [q[0] for s in pl for q in s]
                    ys = [q[1] for s in pl for q in s]
                    if xs:
                        fixtures.append(dict(kind=kind, box=[round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)]))
                segs += pl
            # 同一层有好几张图（平面、插座、电…）都画了卫生间：取线最多的那张
            if len(segs) > len(out.get(key, {}).get("segs", [])):
                out[key] = dict(src="%s（匠芯 11-28）" % os.path.basename(f), clip=c, fixtures=fixtures, segs=segs)
    for k in sorted(out):
        v = out[k]
        n = {}
        for fx in v["fixtures"]:
            n[fx["kind"]] = n.get(fx["kind"], 0) + 1
        rooms = []
        for r in ROOMS[k]:
            cnt = {}
            for fx in v["fixtures"]:
                b = fx["box"]
                cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
                if any(q[0] <= cx <= q[2] and q[1] <= cy <= q[3] for q in r["rects"]):
                    cnt[fx["kind"]] = cnt.get(fx["kind"], 0) + 1
            rooms.append(dict(r, count=cnt))
        v["rooms"] = rooms
        v["ceil"] = CEIL[k[:3]]
        v["part"] = PART
        print(k, "线", len(v["segs"]), "洁具", n, "；".join("%s %s" % (r["name"], r["count"]) for r in rooms))
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
