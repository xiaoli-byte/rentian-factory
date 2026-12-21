"""从本地出图工作副本提取六层的构件数据。输出仅写本地，不修改出图工作副本。"""

import argparse
import io
import json
import sys
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

import ezdxf
import sewing_schedule as sewing
from door_arcs import Plan

ROOT = Path(__file__).resolve().parents[2]


def verify_schedule(archive, schedule):
    """直接读交付版建施-03 的表格，不能静默套用旧的布局快照。"""
    with ZipFile(archive) as z:
        (path,) = [n for n in z.namelist() if "门窗表" in n and n.lower().endswith(".dxf")]
        doc = ezdxf.read(io.StringIO(z.read(path).decode("utf-8-sig")))
        (sheet,) = [n for n in z.namelist() if "新建墙体图" in n and n.lower().endswith(".dxf")]
        wall = ezdxf.read(io.StringIO(z.read(sheet).decode("utf-8-sig")))
        plan = Plan(wall)
    texts = list(doc.modelspace().query("TEXT"))
    # 12.20 版仍允许单独比选。新版必须在门窗表和墙图同时出现三个编号。
    listed = set(sewing.CODES).intersection(t.dxf.text for t in texts)
    if listed or sewing.FRAME in wall.layers:
        sewing.require(
            listed == set(sewing.CODES) and sewing.FRAME in wall.layers, "车缝观察窗的表与墙图不一致", listed
        )
        schedule.extend(sewing.rows())
    (heading,) = [
        e
        for e in texts
        if e.dxf.text == "编号"
        and any(i.dxf.text == "防火等级" and abs(i.dxf.insert.y - e.dxf.insert.y) < 0.01 for i in texts)
    ]
    x, y, _ = heading.dxf.insert
    col = sorted(
        [e for e in texts if abs(e.dxf.insert.x - x) < 0.01 and e.dxf.insert.y < y],
        key=lambda e: -e.dxf.insert.y,
    )
    counts = Counter()
    for it in col:
        row = sorted(
            [
                e
                for e in texts
                if e.dxf.insert.x >= x - 0.001 and abs(e.dxf.insert.y - it.dxf.insert.y) < 0.001
            ],
            key=lambda e: e.dxf.insert.x,
        )
        if len(row) < 7:
            continue
        fields = [e.dxf.text.strip() for e in row[:8]]
        if len(fields) == 7:
            fields.append("")
        code = fields[0]
        (expected,) = [r for r in schedule if r[0] == code]
        if fields != list(expected[:8]):
            raise ValueError(("与发图门窗表不一致", fields, expected))
        counts[code] += int(fields[5])
    if len(counts) != len(schedule):
        raise ValueError(("未匹配全部门窗表", len(counts), len(schedule)))
    return counts, plan


def check_sewing_plans(archive, windows):
    with ZipFile(archive) as z:
        for prefix, kind in (
            ("01建施", "新建墙体图"),
            ("01建施", "平面布置图"),
            ("10平面布置", "厂区平面布置图"),
        ):
            (name,) = [n for n in z.namelist() if prefix in n and kind in n and n.lower().endswith(".dxf")]
            doc = ezdxf.read(io.StringIO(z.read(name).decode("utf-8-sig")))
            sewing.verify_plan(doc.modelspace(), windows)
            print("已核对车缝三窗", name, flush=True)


def details(parts):
    """导览只取模型中实际存在的构件中心，不再维护一套固定的全厂坐标。"""
    result = {}
    for part in parts:
        a = part["props"]
        if a["layer"] not in ("window", "portal", "riser"):
            continue
        ref = a.get("ref") or a.get("code", "")
        if ref == "M1521" and "冲磁房" in part["name"]:
            ref = "demag"
        if ref not in {"J05", "R04", "R09", "C2810", "M1221b", "BL6028", "M1221a", "demag"}:
            continue
        bounds = [(min(p[i] for p in part["boxes"]), max(p[i + 3] for p in part["boxes"])) for i in (1, 2)]
        if ref == "M1221a" and bounds[0][1] - bounds[0][0] > bounds[1][1] - bounds[1][0]:
            continue
        if ref in result:
            raise ValueError((ref, "导览构件编号重复"))
        result[ref] = a.get("center") or [(start + end) / 2 for start, end in bounds]
    return result


def encode(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def prepare(source, archive, out, sewing_windows=False):
    sys.path.insert(0, str(source / "模型"))
    import height_table as ht

    if getattr(ht, "TRACK_ON", True):
        raise ValueError("请用本期不实施空轨的出图工作副本，不能混用旧版")
    import make_hvac_system as hv
    import make_mep_coord as mc
    import make_power_system as ps
    from architecture import Floor, cad, dc, finish
    from checks import verify
    from services import services

    out.mkdir(exist_ok=True, parents=True)
    for stale in ("release.json", "ready.json", "26-1F.equipment.glb", "28-1F.equipment.glb"):
        (out / stale).unlink(missing_ok=True)
    schedule = list(dc.schedule_rows())
    target, plan = verify_schedule(archive, schedule)
    notes = {row[0]: row[7] for row in schedule if row[7]}
    h, d, p = hv.get_design(), mc.get_design(), ps.get_design()
    if not h["W"].get("BRICK26"):
        raise ValueError("缺少注塑复合墙数据，请核对出图副本的布局快照")
    floors = {}
    counts = Counter()
    for key in dc.ORDER:
        f = Floor(key, h, d)
        f.arcs = plan.match(f)
        revision = key == "26栋2F" and sewing.CODES[0] in target
        f.fit(sewing_windows or revision, scheduled=revision)
        if revision:
            check_sewing_plans(archive, f.options)
        services(f, h, d, p)
        parts = [part.encode() for part in f.parts if part.boxes or part.faces or part.cylinders]
        for part in parts:
            attrs = part["props"]
            door = attrs.get("code") or attrs.get("door")
            if door in notes:
                attrs["scheduleNote"] = notes[door]
        code = key.replace("栋", "-")
        audit = verify(f, parts, d)
        counts.update(audit["schedule"])
        print(code, audit, flush=True)
        (out / (code + ".parts.json")).write_text(encode(parts), encoding="utf-8")
        floors[code] = dict(
            level=cad.FU.bld_levels(f.b)[key[-2:]],
            origin=f.origin,
            width=f.width,
            depth=f.depth,
            slab=f.slab,
            floor=finish.FLOOR_FIN[key],
            lamps=f.lamps,
            ac=f.ac,
            daylight=f.daylight,
            proposal=f.options,
            scheduled=revision,
            exposed=any(part["props"]["layer"] == "beams" for part in parts),
            details=details(parts),
            audit=audit,
        )
    plan.check()
    if counts != target:
        raise ValueError(("构件数量不符", counts - target, target - counts))
    # 仅选取实时场景的建筑接口及设备占位，不传整份台账。
    fields = (
        "PART26",
        "EXIT26",
        "CEIL26",
        "GOWN26",
        "CARGO26",
        "FIRE26",
        "XDOOR26",
        "XDOOR28",
        "WALL26",
        "STAIRS1F",
        "ROOMS28",
        "ROOMS26",
        "ESD28",
        "BAND26",
        "SEAL26",
    )
    data = dict(
        floors=floors, arcCount=len(plan.used), layout={k: h["W"][k] for k in fields}, schedule=target
    )
    (out / "release.json").write_text(encode(data), encoding="utf-8")
    print("已核对建施-03", len(target), "种", sum(counts.values()), "处")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, default=ROOT, help="发图时使用的项目根目录")
    ap.add_argument("--cad", type=Path, required=True, help="变更-04 原版或变更-05 会审版全套 CAD 压缩包")
    ap.add_argument("--out", type=Path, default=ROOT / ".local" / "fitout")
    ap.add_argument(
        "--sewing-windows", action="store_true", help="对变更-04 附加车缝借光比选。变更-05 依据门窗表自动建窗"
    )
    args = ap.parse_args()
    prepare(args.source.resolve(), args.cad.resolve(), args.out.resolve(), args.sewing_windows)
