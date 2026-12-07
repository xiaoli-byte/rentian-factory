# -*- coding: utf-8 -*-
"""把装修公司实测原始平面图读出来的外墙门窗（参考资料/装修公司图纸_20261114/外墙门窗提取/26栋.json、28栋.json）
嵌进 模型/build_campus.py 的 CAD_FACADE（Blender 读不了 DLP 加密的文件，build_campus.py 是 cat 管道拼进去的，数据只能写在脚本里）。
运行：python -X utf8 模型/make_cad_facade_block.py"""
import io
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "参考资料", "装修公司图纸_20261114", "外墙门窗提取")
P = os.path.join(HERE, "build_campus.py")
NAME = {"26栋": "1栋", "28栋": "2栋"}          # 厂区模型里 26栋 = 1栋、28栋 = 2栋
TYP_WIN = {"26栋": (1.15, 2.16), "28栋": (1.0, 2.04)}   # 本栋外墙窗的典型窗台 / 窗高（图上 CH / LD 最常见的值）

data = {}
for b, m in NAME.items():
    d = json.load(io.open(os.path.join(SRC, b + ".json"), encoding="utf-8"))
    floors = {}
    for f, fd in d["floors"].items():
        ops = []
        for o in fd.get("openings", []):
            if o.get("wall") not in ("W", "E", "S", "N") or o.get("s1") is None or o.get("s0") is None:
                continue
            q = {k: o.get(k) for k in ("wall", "s0", "s1", "kind", "sill", "height", "src", "note")}
            # 图上没标的（28栋西墙的窗、28栋所有门）按同栋典型值补，note 里写明
            kind = q.get("kind") or "窗"
            if kind == "窗" and (q["sill"] is None or q["height"] is None):
                ts, th = TYP_WIN[b]
                q["sill"] = ts if q["sill"] is None else q["sill"]
                q["height"] = th if q["height"] is None else q["height"]
                q["note"] = ((q.get("note") or "") + "；窗台 / 窗高图上没标，按本栋典型 %.2f / %.2f" % (ts, th)).lstrip("；")
            elif kind != "窗" and q["height"] is None:
                q["height"] = 2.2 if kind == "门" else (3.0 if f == "1F" else 3.4)
                q["note"] = ((q.get("note") or "") + "；洞口高图上没标，按 %.1f m 估" % q["height"]).lstrip("；")
            if kind == "门洞" and f == "1F" and q["wall"] == "W" and q["height"] <= 3.2 and 2.5 <= q["s1"] - q["s0"] <= 3.0:
                q["kind"] = "卷帘门"                          # 26栋 1F 西北卷帘门（图上只有门高，按宽高判断）
            if kind == "门洞" and f == "1F" and q["wall"] == "W" and q["height"] >= 4.0:
                q["kind"] = "卷帘门"                          # 26栋 1F 西侧装卸口（高 4.7）→ cad_ops 画成装卸口
            if kind == "门" and f == "1F" and q["wall"] == "W" and b == "28栋":
                q["note"] = ((q.get("note") or "") + "；玻璃门（门廊下进楼梯厅）").lstrip("；")
            ops.append(q)
        floors[f] = {"openings": ops}
    data[m] = {"floors": floors}
body = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
raw = io.open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n")
block = ("# ==== CAD 外墙门窗 BEGIN（make_cad_facade_block.py 生成，不要手改）\nCAD_FACADE = json.loads(r'''%s''')\n# ==== CAD 外墙门窗 END" % body)
if "# ==== CAD 外墙门窗 BEGIN" in s:
    s = re.sub(r"# ==== CAD 外墙门窗 BEGIN.*?# ==== CAD 外墙门窗 END", lambda _m: block, s, flags=re.S)
else:
    assert s.count("\nCAD_FACADE = {}\n") == 1
    s = s.replace("\nCAD_FACADE = {}\n", "\n" + block + "\n")
out = s.replace("\n", "\r\n") if crlf else s
compile(out, P, "exec")
io.open(P + ".tmp", "w", encoding="utf-8", newline="").write(out)
os.replace(P + ".tmp", P)
print("ok", {m: {f: len(v["openings"]) for f, v in d_["floors"].items()} for m, d_ in data.items()})
