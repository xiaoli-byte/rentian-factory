# -*- coding: utf-8 -*-
"""楼上各层网页素材：GLB 转内嵌 glTF（.json，Artifact 不托管 .glb）、各层平面图转 JPG、生成本地预览用的 _preview.html。
先跑 build_floors_upper.py（FU_ACT 含 web）和 make_floor_plans.py，再运行：python 模型/export_floors_upper_web.py
发布：网页/楼上各层/index.html，root = 网页/楼上各层，附 model/*.json 和 img/*.jpg。
"""
import base64
import json
import os
import struct

from PIL import Image

ROOT = r"D:\稔田新办公楼"
WEB = os.path.join(ROOT, "网页", "楼上各层")
MD = os.path.join(WEB, "model")
IMG = os.path.join(ROOT, "效果图", "各层布局")
OUT_IMG = os.path.join(WEB, "img")
JPGS = {   # 源文件 → 网页文件名、宽度
    "平面_26栋2F.png": ("plan-26-2F.jpg", 1600), "平面_26栋3F.png": ("plan-26-3F.jpg", 1600),
    "平面_28栋2F.png": ("plan-28-2F.jpg", 1600), "平面_28栋3F.png": ("plan-28-3F.jpg", 1600),
    "楼层分配总览.png": ("overview.jpg", 1800),
    # 英文版（make_floor_plans.py 同时出）：网页切到 English 时换图
    "平面_26栋2F_en.png": ("plan-26-2F-en.jpg", 1600), "平面_26栋3F_en.png": ("plan-26-3F-en.jpg", 1600),
    "平面_28栋2F_en.png": ("plan-28-2F-en.jpg", 1600), "平面_28栋3F_en.png": ("plan-28-3F-en.jpg", 1600),
    "楼层分配总览_en.png": ("overview-en.jpg", 1800),
}


def glb_to_json(fn):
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


def main():
    for fn in sorted(os.listdir(MD)):
        if fn.endswith(".glb"):
            glb_to_json(fn)
    os.makedirs(OUT_IMG, exist_ok=True)
    for src, (dst, w) in JPGS.items():
        im = Image.open(os.path.join(IMG, src)).convert("RGB")
        if im.width > w:
            im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        im.save(os.path.join(OUT_IMG, dst), quality=84, optimize=True)
        print("img", dst, round(os.path.getsize(os.path.join(OUT_IMG, dst)) / 1e3), "KB")
    page = open(os.path.join(WEB, "index.html"), encoding="utf-8").read()
    # CSP 仿 Artifact：只许 fetch 同目录文件，data: 地址不能 fetch
    csp = ("default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
           "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
           "img-src 'self' data: blob:; connect-src 'self'")
    shell = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" '
             'content="width=device-width, initial-scale=1, viewport-fit=cover">'
             f'<meta http-equiv="Content-Security-Policy" content="{csp}"><style>:root{{color-scheme:light}}'
             'body{margin:0;font:14px system-ui}img{max-width:100%}[hidden]{display:none!important}</style></head><body>')
    with open(os.path.join(WEB, "_preview.html"), "w", encoding="utf-8") as f:
        f.write(shell + page + "</body></html>")
    print("preview", os.path.join(WEB, "_preview.html"))


if __name__ == "__main__":
    main()
