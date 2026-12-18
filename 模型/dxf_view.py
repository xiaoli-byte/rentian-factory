# -*- coding: utf-8 -*-
"""DXF 保存前对准视图：把模型空间的实际范围写进文件，打开时直接显示全图。

ezdxf 新建的文件，初始视图停在原点、高 1 m，图形范围是 ±1e20 的空值；我们的图都画在原点几百米以外，
浩辰 / AutoCAD 打开后只看到一片空白，要手动 ZOOM E 才出来（2026-12-08 用户反馈「打开没有任何内容」）。
各个出 DXF 的脚本在 saveas 前调 fit_view(doc)。
"""
from ezdxf import bbox

ASPECT = 1.5   # 视图按宽:高 = 1.5 的窗口留足宽度；绘图区更宽的屏幕只是两边多留白（ezdxf 自带 zoom 按 2:1 估，宽幅目录图在窄窗口里会被裁掉一截）


def fit_view(doc, margin=1.05):
    msp = doc.modelspace()
    ext = bbox.extents(msp, fast=True)
    if not ext.has_data:
        return
    # 保存时 ezdxf 用模型空间布局的 extmin / extmax 覆盖表头 $EXTMIN / $EXTMAX，两处一起写
    msp.dxf.extmin = ext.extmin
    msp.dxf.extmax = ext.extmax
    doc.header["$EXTMIN"] = ext.extmin
    doc.header["$EXTMAX"] = ext.extmax
    height = max(ext.size.y, ext.size.x / ASPECT) * margin
    doc.set_modelspace_vport(height, (ext.center.x, ext.center.y))   # *Active 视口对准全图
    if any(view.dxf.name.startswith("WC-") for view in doc.views) and not doc.views.has_entry("ALL-PLANS"):
        doc.views.new("ALL-PLANS", dxfattribs=dict(center=(ext.center.x, ext.center.y),
                                                  width=height*ASPECT, height=height))
