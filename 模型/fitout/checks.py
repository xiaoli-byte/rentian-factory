"""在导出前核对模型实体、立面开孔、通顶回风柱以及桥架改线。"""

from collections import Counter

from shapely.geometry import box


def check(ok, *detail):
    if not ok:
        raise ValueError(detail)


def verify(f, parts, design):
    from geometry import Run

    props = [o["props"] for o in parts]
    counts = Counter(p["code"] for p in props if "code" in p and p["layer"] != "leaf")
    leaves = Counter(p["code"] for p in props if p["layer"] == "leaf")
    for d in f.doors:
        n = 2 if "双扇" in d["kind"] else 1 if "单扇" in d["kind"] else 0
        check(leaves[d["code"]] == n * counts[d["code"]], f.key, d["code"], "门扇数")
        if d["code"].startswith(("FLS", "HLS")):
            continue
        door = Run.segment(d["seg"], 0.06)
        free = box(*door.rect_at(door.a + 0.065, door.b - 0.065))
        for part in parts:
            if part["props"]["layer"] not in ("panel", "shell", "core", "backing", "fabric", "wet"):
                continue
            for m, x, y, z, u, v, h in part["boxes"]:
                if h > 0.10 and z < d["h"] / 1000 - 0.01:
                    check(
                        free.intersection(box(x, y, u, v)).area < 1e-6,
                        f.key,
                        "堵门",
                        d["code"],
                        part["name"],
                        m,
                    )
    proposals = [p for p in props if p["layer"] == "proposal"]
    check(len(proposals) == len(f.options), f.key, "借光窗与附加方案数量不符")
    if f.options:
        from shapely.geometry import LineString

        check(
            f.key == "26栋2F"
            and len(proposals) == 3
            and all(p.get("code") == (p["ref"] if f.scheduled else None) for p in proposals),
            f.key,
            "车缝窗与本版门窗表不符",
        )
        for w in f.options:
            r = Run.segment(w["seg"], w["depth"])
            opening = box(*r.rect_at(r.a, r.b))
            check(all(opening.distance(box(*q)) >= 0.59 for q in f.cols), w["ref"], "距柱不足")
            check(all(not opening.intersects(box(*q)) for _, q in f.fl["equip"]), w["ref"], "洞口与机位相交")
            for it in design["items"][f.key]:
                if (
                    it.get("pts")
                    and len(it["pts"]) >= 2
                    and it["under"] < w["top"] * 1000
                    and it["top"] > w["sill"] * 1000
                ):
                    path = LineString(it["pts"]).buffer(it["w"] / 2)
                    check(not opening.intersects(path), w["ref"], "洞口与管线相交", it["id"])
    for w in f.windows + f.options:
        r = Run.segment(w["seg"], 0.02)
        # 中央整幅透光区不得有旧墙、叶片、切到洞口的板缝或腰梁。
        face = box(*r.rect_at(r.a + 0.065, r.b - 0.065))
        for part in parts:
            if part["props"]["layer"] not in ("fabric", "panel", "backing", "portal"):
                continue
            for m, x, y, z, u, v, h in part["boxes"]:
                if h > w["sill"] + 0.01 and z < w["top"] - 0.01:
                    check(
                        face.intersection(box(x, y, u, v)).area < 1e-6,
                        f.key,
                        "堵窗",
                        w["seg"],
                        part["name"],
                        m,
                    )
    returns = [p for p in props if p["layer"] == "riser"]
    if f.jq:
        check(len(returns) == 8 and len({p["ref"] for p in returns}) == 8, f.key, "回风柱数量或编号")
        check(
            {p["ref"] for p in props if p["layer"] == "window"} == {f"J{i:02}" for i in range(1, 12)},
            f.key,
            "固定观察窗编号",
        )
        for p in returns:
            check(p["head"] > 2.8 and p["port"], f.key, "回风柱未接通", p)
            free = box(*p["clear"])
            check(
                abs(free.area - 0.72) < 1e-6
                and all(free.intersection(box(*q)).area < 0.0001 for q in f.cols),
                f.key,
                p["ref"],
                "柱前净空压结构柱",
            )
    else:
        check(not returns, f.key, "非洁净层不应有回风柱")
    if f.key == "28栋2F":
        check(len(set(f.joints)) == 4 and len(f.joints) == 4, "接窗未对齐", f.joints)
        check(all(p["head"] == 2.86 for p in returns), "回风柱接管未按变更后高度")
    if f.key == "26栋1F":
        check(sum(p.get("member") == "GZ3" for p in props) == 3, "GZ3")
        check(sum(p.get("member") == "GZ1" for p in props) == 12, "GZ1")
        check({p["head"] for p in props if p["layer"] == "beams"} == {4.41, 4.85}, f.key, "原结构梁底")
        check(len(f.ac) == 17 and not f.zones, "注塑区空调或顶面版本不对")
    if f.key == "28栋3F":
        changed = [
            it for it in design["items"][f.key] if it.get("new_seg") and "28-3AP1" in it.get("feeds", ())
        ]
        check(
            changed and all(it["under"] == 2760 and it["w"] == 0.15 for it in changed),
            "未采用变更-04 合槽桥架",
        )
    area = sum(p["area"] for p in props if p["layer"] == "floor")
    check(abs(area - f.inside.area) < 0.05, f.key, "地面分区缺失或重叠", area, f.inside.area)
    return dict(
        schedule=counts,
        leaves=sum(leaves.values()),
        lamps=len(f.lamps),
        ac=len(f.ac),
        returns=len(returns),
        ports=f.joints,
        floorArea=round(area, 2),
    )
