"""读建施新建墙体图的门扇开启弧。DXF 中六层平铺，图上方向为楼内坐标逆时针转 90°。"""

from collections import defaultdict
import math

from geometry import Run


class Plan:
    def __init__(self, doc):
        self.arcs = list(doc.modelspace().query('ARC[layer=="稔田-门"]'))
        self.used = set()

    def match(self, floor):
        # 同张图的门轴只差一个图框平移量。按半径和可开方向筛选，避免用固定图框坐标。
        candidates = defaultdict(list)
        openings = []
        for door in floor.doors:
            if "平开" not in door["kind"]:
                continue
            openings.append((door, 2 if "双扇" in door["kind"] else 1))
        for door in floor.fd["doors"]:
            x, y, u, v = door["seg"]
            if any(
                left <= x < u <= right and abs(y - v) < 0.001 and min(abs(y - a), abs(y - b)) < 0.06
                for left, a, right, b in floor.upper_showers
            ):
                openings.append((door, 1))
        for door, n in openings:
            r = Run.segment(door["seg"], 0.01)
            for end, t in enumerate([r.a, r.b]):
                x, y = r.xy(t, 0)
                for arc in self.arcs:
                    a = arc.dxf
                    if (
                        abs((a.end_angle - a.start_angle) % 360 - 90) > 0.01
                        or abs(a.radius - (r.b - r.a) * 1000 / n) > 1
                    ):
                        continue
                    # 半开时的径向向量在墙长方向指向洞内，法向分量决定往哪侧开。
                    rad = math.radians(a.start_angle + ((a.end_angle - a.start_angle) % 360) / 2)
                    dx, dy = math.sin(rad), -math.cos(rad)
                    along, normal = (dx, dy) if r.horizontal else (dy, dx)
                    if (along < 0) != bool(end):
                        continue
                    offset = round(a.center.x + y * 1000), round(a.center.y - x * 1000)
                    candidates[offset].append((tuple(door["seg"]), end, 1 if normal > 0 else -1, arc))
        if not candidates:
            raise ValueError((floor.key, "没有匹配图上门轴"))
        origin = max(candidates, key=lambda xy: len(candidates[xy]))
        result = {}
        for door, n in openings:
            seg = tuple(door["seg"])
            pairs = [(e, sign, arc) for q, e, sign, arc in candidates[origin] if q == seg]
            if not pairs and door["room"] in ("楼梯间", "工具间"):
                # 原状梯间按实测门位及进入梯间方向，工具间按卫生间详图的斜门扇。
                continue
            if len(pairs) != n or len({s for _, s, _ in pairs}) != 1 or len({e for e, _, _ in pairs}) != n:
                raise ValueError((floor.key, "平面门弧与门窗表不符", door, pairs))
            for _, _, arc in pairs:
                if arc in self.used:
                    raise ValueError("重复使用同一门弧")
                self.used.add(arc)
            result[seg] = (pairs[0][1], bool(pairs[0][0]))
        return result

    def check(self):
        if self.used != set(self.arcs):
            raise ValueError(("未找到对应构件的门弧", len(self.arcs) - len(self.used)))
        print("已匹配新建墙体图门弧", len(self.used), "段（含风淋设备门）")
