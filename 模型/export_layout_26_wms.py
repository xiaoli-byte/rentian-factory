# -*- coding: utf-8 -*-
"""把 layout_26.fire()（26栋1F 科孚注塑车间，按 1幢消防图排布）导出给无人仓储系统：
写 无人仓储系统/server/src/layout/plant26.ts（生成文件，勿手改）。后端 layout.ts 再换算成厂区世界坐标。
改了 layout_26.py 以后运行：python -X utf8 模型/export_layout_26_wms.py，再重新构建后端。

机台编号（11-16 起，29 台三排）：东排（上排）A01–A13、中排（下排）B01–B12、西排（第三排）C01–C04，各排从北往南。
此前：上排按图上顺序 A01–A13，下排科腾 B01–B07。
每台带 side：自动化单元（输送线、装箱、缓存架）在机台北侧 N 或南侧 S。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout_26  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "无人仓储系统", "server", "src", "layout", "plant26.ts")
r2 = lambda xs: [round(x, 3) for x in xs]


def main():
    lay = layout_26.fire()
    bad = layout_26.check_fire(lay, verbose=False)
    if bad:
        raise SystemExit("布局有碰撞：\n" + "\n".join(bad))
    up = [m for m in lay["machines"] if m["row"] == "上排"]
    low = [m for m in lay["machines"] if m["row"] == "下排"]
    third = [m for m in lay["machines"] if m["row"] == "第三排"]
    ids = {}
    # 11-16 三排：东排（上排）A、中排（下排）B、西排（第三排）C，各排从北往南编号。此前上排和第三排合编 A
    for letter, row in (("A", up), ("B", low), ("C", third)):
        # 12-03 预留位按 180T 实摆（status 未来增量）排在清单机台后面编号：清单里的机台编号不变（东排 A01–A08、中排 B01–B03），预留位接着往后编
        for i, m in enumerate(sorted(row, key=lambda q: (q.get("status") == "未来增量", q["rect"][0]))):
            ids[id(m)] = "%s%02d" % (letter, i + 1)
    machines = [dict(id=ids[id(m)], brand=m["brand"], ton=m["ton"], row=m["row"], moved=m["moved"], side=m["side"], inj=m.get("inj", "E"),
                     status=m.get("status", "现有"), rect=r2(m["rect"])) for m in sorted(up + low + third, key=lambda q: ids[id(q)])]
    rooms = [dict(name=r["name"], kind=r["kind"], note=r["note"], rect=r2(r["rect"]),
                  doors=[[d[0], round(d[1], 3), round(d[2], 3)] for d in r["doors"]], **({"racks": [r2(q) for q in r["racks"]]} if r.get("racks") else {}),
                  **({"benches": [[round(x, 3) for x in q] for q in r["benches"]]} if r.get("benches") else {}))
             for r in lay["rooms"]]   # 11-19 racks：模仓的模具架；11-21 benches：模具保养维修区的台子、柜子 [u0, v0, u1, v1, 高]
    zones = [dict(name=z["name"], kind=z["kind"], rect=r2(z["rect"]), slots=[r2(s) for s in z.get("slots", [])])
             for z in lay["zones"]]
    doors = [dict(wall=d["wall"], s0=d["s0"], s1=d["s1"], h=d["h"], name=d["name"], kind=d["kind"]) for d in lay["doors"]]
    data = dict(L=round(lay["L"], 3), D=round(lay["D"], 3), H=lay["H"], frame=lay["frame"], rows=lay["rows"],
                lanes={k: round(v, 3) for k, v in lay["lanes"].items()}, machines=machines, rooms=rooms, zones=zones,
                doors=doors, changes=lay["changes"])
    body = json.dumps(data, ensure_ascii=False, indent=1)
    ts = ("// 生成文件，勿手改：由 模型/export_layout_26_wms.py 从 模型/layout_26.py 的 fire()（26栋1F，按 1幢消防图排布）导出。\n"
          "// 平面坐标 (u, v)：u 沿长边从北端（模仓一侧）往南，v 从东墙往西，单位 m；rect = [u0, v0, u1, v1]。\n"
          "// 换算到 26栋楼内局部坐标：lx = frame.V0 - v（从西墙往东），ly = frame.U0 - u（从南墙往北）。\n"
          "// side：自动化单元（输送线、装箱、缓存架）在机台北侧 N（u0 一侧）或南侧 S（u1 一侧）。\n"
          "// status：现有 / 新增（这一批要买的）/ 未来增量（预留，以后买）/ 扩产新增（另加的 180T）。\n"
          "export interface P26Machine { id: string; brand: string; ton: string; row: string; moved: boolean; side: 'N' | 'S'; inj?: 'E' | 'W'; status: string; rect: number[] }\n"
          "export interface P26Room { name: string; kind: string; note: string; rect: number[]; doors: Array<[string, number, number]>; racks?: number[][]; benches?: number[][] }\n"
          "export interface P26Zone { name: string; kind: string; rect: number[]; slots: number[][] }\n"
          "export interface P26Door { wall: string; s0: number; s1: number; h: number; name: string; kind: string }\n"
          "export interface P26Row { standV: number; flow: 1 | -1; lane: 'visit' | 'logi' | 'west' | 'east'; off: number }\n"
          "export const PLANT26: {\n"
          "  L: number; D: number; H: number; frame: { U0: number; V0: number }; rows: Record<string, P26Row>; lanes: { visit?: number; logi: number; west?: number; east?: number };\n"
          "  machines: P26Machine[]; rooms: P26Room[]; zones: P26Zone[]; doors: P26Door[]; changes: string[];\n"
          "} = " + body + ";\n")
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(ts)
    os.replace(tmp, OUT)
    print("wrote", os.path.normpath(OUT), len(machines), "machines", len(rooms), "rooms")
    for m in machines:
        print(" ", m["id"], m["brand"], m["ton"], m["row"], m["side"], m["rect"])


if __name__ == "__main__":
    main()
