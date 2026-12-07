# -*- coding: utf-8 -*-
"""26栋注塑车间网页素材：GLB 转内嵌 glTF（.json，Artifact 不托管 .glb）、效果图和平面对照图转 JPG、
生成本地预览用的 _preview.html（给 index.html 加上 doctype 外壳，和 Artifact 发布时一样）。
先跑 build_injection_26.py（INJ_ACT 含 web）和 make_injection_26_plans.py，再运行：python 模型/export_injection_26_web.py
发布：网页/26栋注塑车间/index.html，root = 网页/26栋注塑车间，附 model/*.json 和 img/*.jpg。
"""
import base64
import json
import os
import struct

from PIL import Image

ROOT = r"D:\稔田新办公楼"
WEB = os.path.join(ROOT, "网页", "26栋注塑车间")
IMG = os.path.join(ROOT, "效果图", "26栋注塑车间")
MD = os.path.join(WEB, "model")
OUT_IMG = os.path.join(WEB, "img")

JPGS = {   # 源文件 → 网页文件名、宽度
    "平面对照_按图原样vs消防图版.png": ("plan-compare.jpg", 2000),
    "鸟瞰_右下门口.png": ("aerial-se.jpg", 1600),
    "鸟瞰_左下门口.png": ("aerial-sw.jpg", 1600),
    "鸟瞰_上排机台.png": ("aerial-n.jpg", 1600),
    "人视_参观通道.png": ("eye-visit.jpg", 1600),
    "人视_物流通道.png": ("eye-logistics.jpg", 1600),
    "人视_上排机台.png": ("eye-top-row.jpg", 1600),
    "仓库_鸟瞰.png": ("warehouse.jpg", 1600),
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
    # CSP 仿 Artifact：只许 fetch 同目录文件，data: 地址不能 fetch（线上曾因此载不出模型）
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
