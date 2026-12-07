# -*- coding: utf-8 -*-
"""局部核对图（自己看用）：ZC_FLOOR=28栋2F ZC_BOX=lx0,ly0,lx1,ly1 ZC_OUT=xxx.png"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_plot
from floor_specs import SPECS
f = os.environ.get("ZC_FLOOR", "28栋2F")
out = json.load(open(os.path.join(HERE, "..", f + ".json"), encoding="utf-8"))
D = json.load(open(os.path.join(HERE, "cache", SPECS[f]["sheet"] + ".json"), encoding="utf-8"))
box = [float(v) for v in os.environ["ZC_BOX"].split(",")]
check_plot.plot(out, D, os.environ["ZC_OUT"], box=box, scale=float(os.environ.get("ZC_SCALE", "1.0")), dpi=int(os.environ.get("ZC_DPI", "90")))
