"""各专业共用的协调标高。H 从本层完成面算到安装包络最低点，单位 mm。"""
TRAY_UNDER = {"26栋1F": 3100, "26栋2F": 3100, "26栋3F": 3150,
              "28栋1F": 3900, "28栋2F": 3100, "28栋3F": 3150}
TRAY_SUPPORT = 40
TRAY_ACCESS = 300          # 项目上方操作空间，单层也预留
CRANE_BOTTOM = 4350
RAIL_TOP = 3000
RAIL_MIN = 3050
# 槽宽×槽高、五芯或4+1参考外径，采购前用拟选厂商样本复核有效内空及弯曲半径。
TRAY_SIZES = [(100, 50), (150, 75), (200, 100), (300, 100), (400, 100),
              (400, 150), (600, 150), (800, 150), (800, 200)]
CABLE_OD = {2.5: 12.5, 4: 14, 6: 15.5, 10: 18.5, 16: 21.5, 25: 26, 35: 28.5,
            50: 32, 70: 37, 95: 42, 120: 46, 150: 51, 185: 56, 240: 63}


def tray_bottom(key, pts):
    """注塑总柜西行段在柜侧抬升后整段高走，避免在行车投影内做高差。"""
    if key == "26栋1F" and min(p[0] for p in pts) < 19:
        return CRANE_BOTTOM
    return TRAY_UNDER[key]


def tray_note(key):
    if key == "26栋1F":
        return "桥架横担底 H3100，AP 西行及行车跨内 H4350"
    return "桥架横担底 H%d，顶上预留 %d" % (TRAY_UNDER[key], TRAY_ACCESS)


# 一般明装区基准。既有喷淋没有实测数据，不能用假定的高度代替。
_OPEN = {"26栋1F": (3600, 4360), "26栋2F": (3100, 3490),
         "26栋3F": (3150, 3490), "28栋1F": (3900, 4235),
         "28栋2F": (3060, 3400), "28栋3F": (3200, 3400)}
LEVELS = {key: (duct, TRAY_UNDER[key], pipe) for key, (duct, pipe) in _OPEN.items()}


def changes(it):
    """楼内坐标，分段变高的中心点。只在穿越不同标高带的直管段中留弯头。"""
    if it["key"] == "26栋1F" and it["sys"] == "给水 26-JL-1" and it["pts"][0][0] == 21.5:
        return [(21.50,41.40), (14.62,37.17)]
    return []


def water_tees(items):
    """同立管支路从器具画向立管。公共尾段只算一次，在支路表保留三通接入编号。"""
    from collections import defaultdict
    import re
    from shapely.geometry import LineString
    from shapely.ops import substring
    networks = defaultdict(list)
    for it in items:
        if it["grp"] == "水管":
            networks[it["key"], it["sys"], it["kind"], it["pts"][-1]].append(it)
    for branches in networks.values():
        if len(branches)<2:
            continue
        lines = {i["id"]:LineString(i["pts"]) for i in branches}
        # 排水先留足最长支管的全坡降。给水优先保留较大口径的公共段。
        roots = []
        for it in sorted(branches,key=lambda i:(i["h"],lines[i["id"]].length),reverse=True):
            line = lines[it["id"]]
            for main in roots:
                base = lines[main["id"]]
                shared = line.intersection(base).length
                cut = line.length-shared
                if shared < .001 or cut < .001:
                    continue
                tail = substring(line,cut,line.length)
                if tail.hausdorff_distance(substring(base,base.length-shared,base.length)) > .0005:
                    continue
                it["tee"] = main["id"]
                it["pts"] = [tuple(round(v,3) for v in p) for p in substring(line,0,cut).coords]
                it["L"] = round(cut,3)
                if it["kind"].startswith("排水"):
                    dn = it["h"]-round(line.length*26)
                    fall = round(cut*26)
                    it["hb"] += dn+fall-it["h"]
                    it["h"] = dn+fall
                    # 支路接入点与共用管同底，避免不同支路独立贴板造成反坡。
                    it["drop"] = main["hb"]-it["hb"]-round(shared*26)
                    if it["drop"] < 0:
                        raise ValueError((it["id"],"支管起点高于可用上界"))
                    it["label"] = re.sub(r"坡降约 [0-9]+","坡降约 %d"%fall,it["label"])
                it["label"] += " 接"+main["id"].split("-")[-1]
                break
            else:
                roots.append(it)
    return items


def split_service(it):
    """保持管线里程顺序，各段有独立编号。"""
    anchors = changes(it)
    if not anchors:
        return [it]
    from shapely.geometry import LineString, Point
    from shapely.ops import substring
    line = LineString(it["pts"])
    limits = [0]
    for p in map(Point, anchors):
        if line.distance(p) > .001:
            raise ValueError((it["id"], "变高点已脱离原管线"))
        limits.append(line.project(p))
    limits.append(line.length)
    out = []
    for i, (a,b) in enumerate(zip(limits,limits[1:])):
        if b-a < .1:
            raise ValueError((it["id"], "变高点顺序或距离错误"))
        out.append(dict(it, parent=it["id"], id=it["id"]+chr(97+i),
                        pts=list(substring(line,a,b).coords), L=round(b-a,2)))
    return out


def _constrain(bounds, pairs):
    """每个选项是 (上段, 下段, 底到最低所需高差)。同一连续段在所有交叉点共用底标高。"""
    while True:
        old, keep = bounds.copy(), []
        for alternatives in pairs:
            options = [opt for opt in alternatives if bounds[opt[0]][1] >= bounds[opt[1]][0]+opt[2]]
            if not options:
                return None
            keep.append(options)
            if len(options) == 1:
                i, j, delta = options[0]
                ai, bi = bounds[i]
                aj, bj = bounds[j]
                bounds[i] = (max(ai,aj+delta), bi)
                bounds[j] = (aj,min(bj,bi-delta))
        pairs = keep
        if old == bounds:
            break
    undecided = [(min(bounds[i][1]-bounds[j][0]-d for i,j,d in p), n)
                 for n,p in enumerate(pairs) if len(p)>1]
    if not undecided:
        return bounds, [opts[0] for opts in pairs]
    k = min(undecided)[1]
    for option in pairs[k]:
        result = _constrain(bounds.copy(), pairs[:k]+[[option]]+pairs[k+1:])
        if result:
            return result
    return None


def set_levels(items, crossings, slab, gap):
    """按各连续段的可用上下界排定。排水按实际坡降、桥架按确定横担底锁定，交叉优先保留原顺序。"""
    bounds = {}
    for it in items:
        low, high = it["floor_min"], slab-it["ct"]-it["hb"]
        if it["grp"] == "桥架" or it.get("wc_exhaust") or it.get("fixed_height"):
            high = min(it["min_bot"],high)
        if low>high:
            raise ValueError((it["id"],it["label"],"净高不足",low-high))
        bounds[it["id"]] = low,high
    pairs = []
    for q in crossings:
        a,b = q["a"],q["b"]
        dist = gap(a,b)
        # 排水不反坡。横支管最低点在立管，交叉处依据覆叠范围还原上游净高。
        rise = a["hb"]+a["ct"]+dist+b["hb"]-q["R"] if a["kind"].startswith("排水") else 0
        q["rise"] = rise
        opts = [(a["id"],b["id"],b["hb"]+dist-rise)]
        if b["grp"] != "桥架" and not a["kind"].startswith("排水"):
            opts.append((b["id"],a["id"],a["hb"]+dist))
        pairs.append(opts)
    # 如具备空间，在各系统固有预留之外，给板厚偏差再留最多 50 mm。
    # 同一层按共同上界求解，重力排水取本轮的最高可用点，不以反坡换净空。
    for spare in range(50, -1, -5):
        limits = {}
        for it in items:
            low, high = bounds[it["id"]]
            high = min(high, slab-it["ct"]-it["hb"]-spare-it.get("drop",0))
            if low > high:
                break
            if it["kind"].startswith("排水"):
                low = high
            limits[it["id"]] = low, high
        if len(limits) != len(items):
            continue
        result = _constrain(limits.copy(),pairs)
        if result:
            break
    else:
        result = None
    if not result:
        raise ValueError("%s 连续管段无可行标高，请调整分段或平面" % items[0]["key"])
    # 先保证全层板下余量、坡度和桥架操作带。再逐档扩大交叉余量，
    # 某一个受限交叉不能阻止其余交叉继续提高净距。
    pairs = [[option] for option in result[1]]
    for _ in range(6):
        for idx, [(u,l,delta)] in enumerate(pairs):
            candidate = pairs.copy()
            candidate[idx] = [(u,l,delta+5)]
            ok = _constrain(limits.copy(), candidate)
            if ok:
                pairs, result = candidate, ok
    # 给水三通优先同中心接驳。若两侧受净空限制，保留实际高差并列入变高表。
    mains = {it["id"]:it for it in items}
    for it in items:
        if not it.get("tee") or it["kind"]!="给水管":
            continue
        m = mains[it["tee"]]
        delta = (m["hb"]-it["hb"])//2
        coupled = [[(it["id"],m["id"],delta)],[(m["id"],it["id"],-delta)]]
        ok = _constrain(limits.copy(),pairs+coupled)
        if ok:
            result = ok
            pairs += coupled
    limits, pairs = result
    # 一个连续管段一个高度，按可选范围向分区基准靠拢，并尽量用 10 mm 整数。
    for it in sorted(items,key=lambda t: limits[t["id"]][1]-limits[t["id"]][0]):
        k = it["id"]
        a,b = limits[k]
        duct, tray, pipe = LEVELS[it["key"]]
        nominal = {"风管":it["min_bot"] or duct,"桥架":tray,
                   "水管":pipe-it["hb"],"冷媒":pipe-it["hb"]}[it["grp"]]
        opt = min(max((nominal+5)//10*10, a), b)
        if (a+9)//10 <= b//10:
            opt = min(max(opt,(a+9)//10*10),b//10*10)
        it["under"], it["top"] = opt,opt+it["hb"]
        limits[k] = opt,opt
        limits,_ = _constrain(limits,[[p] for p in pairs])
    for q,(upper,lower,delta) in zip(crossings,pairs):
        if upper != q["a"]["id"]:
            q["a"],q["b"] = q["b"],q["a"]
        a,b = q["a"],q["b"]
        q["upper_base"] = a["under"]+q["rise"]
        q["clear_gap"] = q["upper_base"]-b["top"]
        q["headroom"] = slab-a["top"]-a["ct"]
        if q["clear_gap"]<gap(a,b):
            raise ValueError((upper,lower,"交叉间距不足"))
