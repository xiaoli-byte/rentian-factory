# -*- coding: utf-8 -*-
"""全图文字里搜关键字，标出在哪张图。环境变量 GT_PAT。"""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "脚本")))
sys.argv = sys.argv[:1]
from sheets import TEXTS, sheet_of
pat = os.environ.get("GT_PAT", "卷|门|吊装")
for t in TEXTS:
    if re.search(pat, t[0]):
        print(sheet_of(t[1], t[2]), round(t[1]), round(t[2]), t[0][:60], t[4])
