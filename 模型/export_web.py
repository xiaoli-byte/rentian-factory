# -*- coding: utf-8 -*-
"""网页素材：效果图转 JPG（网页/img）、GLB 转内嵌 glTF（.json，Artifact 不托管 .glb）、
从方案一 / 经济版询价清单取工程量（不含任何价格）并注入 网页/index.template.html → 网页/index.html 与 网页/稔田厂区翻新.html。
先运行 build_campus.py（RT_ACT=build,web RT_WEB=1 导出 GLB）、make_elevations.py、make_quantities.py、make_rfq_eco.py。
"""
import base64
import json
import os
import re
import struct
from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string, get_column_letter
from PIL import Image

ROOT = r"D:\稔田新办公楼"
IMG = os.path.join(ROOT, "效果图")
WEB = os.path.join(ROOT, "网页")
os.makedirs(os.path.join(WEB, "img"), exist_ok=True)

VIEWS = {"鸟瞰_西南": "aerial-sw", "鸟瞰_西北": "aerial-nw", "1栋_大门": "b1-gate", "宿舍_平台": "dorm",
         "2栋_外景": "b2-yard", "2栋_入口": "b2-entry"}
DEEP = {"大门_近景": "gate", "1栋_卸货口": "b1-dock", "平台_屋顶花园": "roof-garden"}
NIGHT = {"鸟瞰_西南": "aerial-sw", "1栋_大门": "b1-gate", "2栋_入口": "b2-entry", "大门_近景": "gate"}
ECO_EXTRA = {"大门_近景": "gate", "1栋_卸货口": "b1-dock"}


def jpg(src, dst, width=1600, q=80):
    im = Image.open(src).convert("RGB")
    if im.size[0] > width:
        im = im.resize((width, round(im.size[1] * width / im.size[0])), Image.LANCZOS)
    im.save(os.path.join(WEB, "img", dst), quality=q, optimize=True, progressive=True)


for cn, key in VIEWS.items():
    for folder, st in (("现状", "asis"), ("方案一", "s1"), ("方案二", "s2"), ("方案三", "s3"), ("经济版", "eco")):
        jpg(os.path.join(IMG, folder, "%s_%s.png" % (folder, cn)), "%s-%s.jpg" % (st, key))
for cn, key in DEEP.items():
    jpg(os.path.join(IMG, "方案一深化", "日景_%s.png" % cn), "s1-%s.jpg" % key)
for cn, key in NIGHT.items():
    jpg(os.path.join(IMG, "方案一深化", "夜景_%s.png" % cn), "night-%s.jpg" % key)
for cn, key in ECO_EXTRA.items():
    jpg(os.path.join(IMG, "经济版", "经济版_%s.png" % cn), "eco-%s.jpg" % key)
for cn, key in (("1栋西立面", "elev-b1"), ("2栋西立面", "elev-b2"), ("宿舍东立面", "elev-dorm")):
    jpg(os.path.join(IMG, "方案一深化", "立面_%s.png" % cn), "%s.jpg" % key, width=2600, q=82)
jpg(os.path.join(IMG, "总平面_俯视.png"), "siteplan.jpg", width=1400)

# ---------------- GLB → 内嵌 glTF（.json）
MD = os.path.join(WEB, "model")
for fn in sorted(os.listdir(MD)):
    if not fn.endswith(".glb"):
        continue
    data = open(os.path.join(MD, fn), "rb").read()
    magic, _, length = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF", fn
    off, js, binc = 12, None, None
    while off < length:
        clen, ctype = struct.unpack_from("<I4s", data, off)
        chunk = data[off + 8: off + 8 + clen]
        if ctype == b"JSON":
            js = json.loads(chunk.decode("utf-8"))
        elif ctype == b"BIN\x00":
            binc = chunk
        off += 8 + clen
    js["buffers"][0]["uri"] = "data:application/octet-stream;base64," + base64.b64encode(binc).decode("ascii")
    out = os.path.join(MD, fn[:-4] + ".json")
    with open(out + ".tmp", "w", encoding="utf-8") as f:
        json.dump(js, f, separators=(",", ":"), ensure_ascii=False)
    os.replace(out + ".tmp", out)
    print("model", os.path.basename(out), round(os.path.getsize(out) / 1e6, 2), "MB")


# ---------------- 工程量：读询价清单（只取工程量，不含任何价格），按 xlsx 公式求值
class Blank(float):
    def __new__(cls):
        return float.__new__(cls, 0.0)

    def __eq__(self, o):
        return o == "" or o == 0

    def __hash__(self):
        return 0


ws, cache = None, {}


def val(ref):
    ref = ref.replace("$", "")
    if ref not in cache:
        v = ws[ref].value
        if v is None:
            v = Blank()
        elif isinstance(v, str) and v.startswith("="):
            v = ev(v[1:])
        cache[ref] = v
    return cache[ref]


def rng(a, b):
    ca, ra = re.match(r"([A-Z]+)(\d+)", a.replace("$", "")).groups()
    cb, rb = re.match(r"([A-Z]+)(\d+)", b.replace("$", "")).groups()
    return [val("%s%d" % (get_column_letter(c), r)) for c in range(column_index_from_string(ca), column_index_from_string(cb) + 1)
            for r in range(int(ra), int(rb) + 1)]


num = lambda x: float(x) if isinstance(x, (int, float)) else 0.0
SUM = lambda *a: sum(sum(num(x) for x in v) if isinstance(v, list) else num(v) for v in a)
SUMPRODUCT = lambda a, b: sum(num(x) * num(y) for x, y in zip(a, b))
IF = lambda c, a, b: a if c else b
ROUND = lambda x, n: round(num(x), n)


def ev(f):
    f = re.sub(r"(\$?[A-Z]+\$?\d+):(\$?[A-Z]+\$?\d+)", lambda m: 'rng("%s","%s")' % m.groups(), f)
    f = re.sub(r'(?<![A-Za-z"])(\$?[A-Z]{1,2}\$?\d+)(?![\d"])', lambda m: 'val("%s")' % m.group(1), f)
    f = f.replace("<>", "!=").replace("=", "==").replace("!==", "!=")
    return eval(f)


def cell(r, c):
    v = val("%s%d" % (get_column_letter(c), r))
    return None if isinstance(v, Blank) or v == "" else v


B = ["1栋", "2栋", "宿舍", "底层平台", "货仓部", "场地"]


def read_rfq(fname):
    global ws, cache
    ws, cache = load_workbook(os.path.join(ROOT, "外墙翻新", fname))["询价清单"], {}
    rows, r = [], 5
    while isinstance(ws.cell(row=r, column=1).value, int):
        rows.append({
            "no": ws.cell(row=r, column=1).value, "cat": ws.cell(row=r, column=2).value,
            "item": ws.cell(row=r, column=3).value, "spec": ws.cell(row=r, column=4).value or "",
            "unit": ws.cell(row=r, column=5).value,
            "qty": {b: round(cell(r, 6 + k), 1) for k, b in enumerate(B) if cell(r, 6 + k)},
            "total": round(cell(r, 12), 1), "src": ws.cell(row=r, column=15).value or "",
            "note": ws.cell(row=r, column=16).value or "",
        })
        r += 1
    return rows


def tot(rows, prefixes):
    return round(sum(x["total"] for x in rows if any(x["item"].startswith(p) for p in prefixes)), 1)


s1 = read_rfq("方案一_外墙翻新询价清单.xlsx")
eco = read_rfq("经济版_外墙刷新询价清单.xlsx")
QTY = {
    "s1": {"file": "方案一_外墙翻新询价清单.xlsx", "rows": s1, "tiles": [
        {"label": "外立面施工面积", "value": tot(s1, ["外墙吊篮"]), "unit": "m²"},
        {"label": "真石漆（白 / 浅灰 / 暖灰 / 勒脚）", "value": tot(s1, ["外墙白色真石漆", "1F 浅灰真石漆", "宿舍阳台组暖灰", "深灰勒脚"]), "unit": "m²"},
        {"label": "铝板（窗带 / 楼梯塔 / 红线）", "value": tot(s1, ["深灰铝单板窗带", "楼梯塔", "开颜红竖线"]), "unit": "m²"},
        {"label": "更换门窗", "value": tot(s1, ["深灰断桥铝合金窗"]), "unit": "m²", "extra": "%d 樘" % tot(s1, ["同上（樘数）"])},
    ]},
    "eco": {"file": "经济版_外墙刷新询价清单.xlsx", "rows": eco, "tiles": [
        {"label": "外墙涂刷面积", "value": tot(eco, ["外墙吊篮"]), "unit": "m²"},
        {"label": "浅色涂料（白 / 浅灰 / 暖灰）", "value": tot(eco, ["外墙白色涂料", "1F 浅灰涂料", "宿舍阳台组暖灰"]), "unit": "m²"},
        {"label": "深色涂料（窗带 / 楼梯塔 / 勒脚 / 红线）", "value": tot(eco, ["2F、3F 深灰窗带", "楼梯塔", "深灰勒脚", "开颜红色竖线"]), "unit": "m²"},
        {"label": "保留原窗（只清洗）", "value": tot(eco, ["外窗清洗"]), "unit": "樘"},
    ]},
}
with open(os.path.join(WEB, "qty.json"), "w", encoding="utf-8") as f:
    json.dump(QTY, f, ensure_ascii=False)
old = os.path.join(WEB, "budget.json")                     # 旧的含价数据文件（已作废）
if os.path.exists(old):
    os.remove(old)

COLLIDE = open(os.path.join(WEB, "model", "collision.json"), encoding="utf-8").read()   # build_campus.py web 动作输出
html = open(os.path.join(WEB, "index.template.html"), encoding="utf-8").read().replace(
    "__QTY_JSON__", json.dumps(QTY, ensure_ascii=False)).replace("__COLLIDE_JSON__", COLLIDE)
for name in ("index.html", "稔田厂区翻新.html"):
    tmp = os.path.join(WEB, name + ".tmp")
    open(tmp, "w", encoding="utf-8", newline="").write(html)
    os.replace(tmp, os.path.join(WEB, name))
# 本地预览：加上 Artifact 发布时的 doctype 外壳，CSP 也仿 Artifact（只许 fetch 同目录文件，data: 地址不能 fetch）
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
       "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
       "img-src 'self' data: blob:; connect-src 'self'")
SHELL = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" '
         'content="width=device-width, initial-scale=1, viewport-fit=cover">'
         f'<meta http-equiv="Content-Security-Policy" content="{CSP}"><style>:root{{color-scheme:light}}'
         'body{margin:0;font:14px system-ui}img{max-width:100%}[hidden]{display:none!important}</style></head><body>')
with open(os.path.join(WEB, "_preview.html.tmp"), "w", encoding="utf-8", newline="") as f:
    f.write(SHELL + html + "</body></html>")
os.replace(os.path.join(WEB, "_preview.html.tmp"), os.path.join(WEB, "_preview.html"))
total = sum(os.path.getsize(os.path.join(WEB, "img", f)) for f in os.listdir(os.path.join(WEB, "img")))
print("images", len(os.listdir(os.path.join(WEB, "img"))), "MB", round(total / 1e6, 1))
for k, v in QTY.items():
    print(k, len(v["rows"]), [(t["label"], t["value"]) for t in v["tiles"]])
