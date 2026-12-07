# -*- coding: utf-8 -*-
"""把装修公司实测平面布置图读出来的楼上各层（参考资料/装修公司图纸_20261114/楼上布置提取/<楼层>.json）
合成一个 Python 数据文件 模型/cad_upper_data.py（CAD_UPPER = {...}），给 floors_upper.py 用。
写成 .py 而不是 .json：Blender 读不了 DLP 加密的文件，build_floors_upper.py 是 cat 管道拼进去的，数据也要能拼进去。
运行：python -X utf8 模型/make_cad_upper_data.py"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "参考资料", "装修公司图纸_20261114", "楼上布置提取")
OUT = os.path.join(HERE, "cad_upper_data.py")
KEYS = ["26栋2F", "26栋3F", "28栋2F", "28栋3F"]

data = {}
for k in KEYS:
    p = os.path.join(SRC, k + ".json")
    d = json.load(io.open(p, encoding="utf-8"))
    d.pop("texts", None)                                 # 原文文字很长，楼层数据用不着
    data[k] = d
body = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
assert "'''" not in body
src = ("# -*- coding: utf-8 -*-\n# 生成文件：python -X utf8 模型/make_cad_upper_data.py（来源：装修公司实测平面布置图 V.1 2026-11-13 的读图结果），不要手改\n"
       "import json\nCAD_UPPER = json.loads(r'''%s''')\n" % body)
compile(src, OUT, "exec")
io.open(OUT + ".tmp", "w", encoding="utf-8", newline="\n").write(src)
os.replace(OUT + ".tmp", OUT)
print("saved", OUT, {k: (len(v.get("rooms", [])), len(v.get("walls", [])), len(v.get("doors", [])) if "doors" in v else sum(len(r.get("doors", [])) for r in v["rooms"])) for k, v in data.items()})
