# -*- coding: utf-8 -*-
"""系统图册的公共画法：A3 图纸空间（单位 mm）的图框、图签、文字、表格、分栏说明。

make_power_system.py（电施）、make_water_system.py（水施）各自带了一份同样的图框代码；2026-12-15 出暖施时抽成这个模块，
新图册（make_hvac_system.py 起）用它，旧的两个脚本没有回头改。图签的写法和 make_fitout_set.front_dxf、make_cad_dxf.frame_cd 一致：
建设单位、工程名称、图名、图号、比例、日期、阶段、专业 + 设计 / 校对 / 审核 / 审定空格 + 出图章空框。
"""
import os
import re

OWNER = "深圳市开颜医疗器械有限公司"
PROJECT = "稔田厂区（26栋、28栋）装修工程"


def tw(s, h):
    """黑体、宽度因子 0.8 的估算长度：DXF 字高是大写字母高，一个汉字（含全角符号）实际宽约 1.12 h，半角约 0.6 h"""
    return sum(h * (1.12 if ord(c) > 0x7F else 0.6) for c in s)


def wrap_tok(s, h, maxw):
    """按宽度折行：数字、字母、符号连成的一段不拆开，行首不放标点"""
    out, cur = [], ""
    for t in re.findall(r"[A-Za-z0-9./×+\-%≈≤≥～–·³]+|.", s):
        if cur and tw(cur + t, h) > maxw and t not in "，。；、）》：」 %":
            out.append(cur.rstrip())
            cur = "" if t == " " else t
        else:
            cur += t
    if cur.strip():
        out.append(cur.rstrip())
    return out


class Book:
    def __init__(self, date, disc, layers=()):
        import ezdxf
        from ezdxf.enums import TextEntityAlignment as TA
        self.TA, self.date, self.disc = TA, date, disc
        self.doc = ezdxf.new("R2010", setup=True, units=ezdxf.units.MM)
        self.doc.header["$INSUNITS"] = 4
        self.doc.styles.add("RT_HEI", font="simhei.ttf")
        for nm, col, lw in (("稔田-图框", 7, 50), ("稔田-图框细线", 7, 18), ("稔田-说明", 7, 18), ("图-文字", 7, 18), ("图-表格", 8, 13), ("图-线", 7, 25),
                            ("图-箱", 5, 30), ("图-假设", 1, 18), ("图-分层", 8, 13)) + tuple(layers):
            self.doc.layers.add(nm, color=col, lineweight=lw)
        self.msp = self.doc.modelspace()
        self.frames = []

    # ---- 基本图元
    def T(self, s, x, y, h, align=None, lay="图-文字", maxw=None, rot=0):
        if maxw:
            while tw(s, h) > maxw and h > 1.2:
                h -= 0.05
        if not str(s).strip():                                   # 空格子不留空文字实体（CAD 审查会当成零长度文字报）
            return h
        t = self.msp.add_text(s, height=h, rotation=rot, dxfattribs=dict(layer=lay, style="RT_HEI", width=0.8))
        t.set_placement((x, y), align=align or self.TA.BOTTOM_LEFT)
        return h

    def L(self, pts, lay="图-线", close=False):
        self.msp.add_lwpolyline(pts, close=close, dxfattribs=dict(layer=lay))

    def R(self, x0, y0, x1, y1, lay="稔田-图框细线"):
        self.L([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], lay, True)

    def arrow(self, a, b, lay="图-线", size=1.6):
        """a → b 的线，b 端带箭头（只支持横平竖直）"""
        self.L([a, b], lay)
        dx, dy = (b[0] - a[0]), (b[1] - a[1])
        if abs(dx) >= abs(dy):
            sgn = 1 if dx > 0 else -1
            self.L([(b[0] - sgn * size, b[1] + size * 0.45), b, (b[0] - sgn * size, b[1] - size * 0.45)], lay)
        else:
            sgn = 1 if dy > 0 else -1
            self.L([(b[0] + size * 0.45, b[1] - sgn * size), b, (b[0] - size * 0.45, b[1] - sgn * size)], lay)

    # ---- 一张 A3
    def sheet(self, no, title, scale="—"):
        TA = self.TA
        i = len(self.frames)
        fx0, fy0 = i * 460.0, 0.0
        fx1, fy1 = fx0 + 420, 297.0
        self.R(fx0, fy0, fx1, fy1)
        ix0, iy0, ix1, iy1 = fx0 + 25, 5.0, fx1 - 5, fy1 - 5
        self.R(ix0, iy0, ix1, iy1, "稔田-图框")
        th = 30.0
        ty = iy0 + th
        stamp_w, sign_w = 50.0, 46.0
        mx1 = ix1 - stamp_w - sign_w
        mw = mx1 - ix0
        hr = th / 2
        self.L([(ix0, ty), (ix1, ty)], "稔田-图框")

        def cell(x, y, w, h, k, v, hv=3.4):
            self.R(x, y, x + w, y + h)
            self.T(k, x + 1.5, y + h - 1.2, 2.0, TA.TOP_LEFT, "稔田-说明")
            if v:
                self.T(v, x + w / 2, y + h * 0.42, hv, TA.MIDDLE_CENTER, "稔田-说明", maxw=w - 3)
        x = ix0
        for k, v, f in (("建设单位", OWNER, 0.30), ("工程名称", PROJECT, 0.32), ("图名", title, 0.38)):
            cell(x, iy0 + hr, mw * f, hr, k, v)
            x += mw * f
        x = ix0
        for k, v, f in (("图号", no, 0.18), ("比例", scale, 0.18), ("日期", self.date, 0.20), ("阶段", "施工图", 0.18), ("专业", self.disc, 0.26)):
            cell(x, iy0, mw * f, hr, k, v)
            x += mw * f
        for j, k in enumerate(("设计", "校对", "审核", "审定")):
            y = iy0 + th - (j + 1) * th / 4
            self.R(mx1, y, mx1 + sign_w, y + th / 4)
            self.msp.add_line((mx1 + 12, y), (mx1 + 12, y + th / 4), dxfattribs=dict(layer="稔田-图框细线"))
            self.T(k, mx1 + 6, y + th / 8, 2.2, TA.MIDDLE_CENTER, "稔田-说明")
        self.R(ix1 - stamp_w, iy0, ix1, ty)
        self.T("设计单位出图章 / 注册章", ix1 - stamp_w / 2, ty - 2.2, 2.2, TA.TOP_CENTER, "稔田-说明")
        self.frames.append((no, title, (fx0, fy0, fx1, fy1)))
        return ix0 + 6, ty + 5, ix1 - 6, iy1 - 5

    # ---- 常用版式
    def index(self, area, heading, sheets, foot):
        """图纸目录：sheets = [(图号, 图名, 比例)]"""
        TA = self.TA
        x0, y0, x1, y1 = area
        self.T("%s  %s" % (OWNER, PROJECT), (x0 + x1) / 2, y1 - 4, 5.6, TA.MIDDLE_CENTER)
        self.T(heading, (x0 + x1) / 2, y1 - 14, 4.8, TA.MIDDLE_CENTER)
        cw = [24, 112, 14, 20]
        xs = [x0 + 100]
        for w in cw:
            xs.append(xs[-1] + w)
        rh, y = 6.4, y1 - 24
        for row in [("图号", "图名", "图幅", "比例")] + [(a, b, "A3", sc) for a, b, sc in sheets]:
            self.R(xs[0], y - rh, xs[-1], y)
            for j, v in enumerate(row):
                if j:
                    self.msp.add_line((xs[j], y - rh), (xs[j], y), dxfattribs=dict(layer="稔田-图框细线"))
                self.T(v, xs[j] + 1.5, y - rh / 2, 2.7, TA.MIDDLE_LEFT, maxw=cw[j] - 2.5)
            y -= rh
        for i, t in enumerate(foot):
            self.T(t, x0 + 6, y0 + 4.6 * (len(foot) - 1 - i) + 4, 2.7, maxw=x1 - x0 - 10)

    def flow(self, area, heading, paras, ncol=3, fh=2.5):
        """分栏说明：paras = [("h" 小标题 / "p" 正文, 文字)]，放不下缩字号；返回最后用的字号"""
        TA = self.TA
        cwid = (area[2] - area[0] - 7 * (ncol - 1)) / ncol
        cols = [(area[0] + k * (cwid + 7), area[1], area[0] + k * (cwid + 7) + cwid, area[3] - 9) for k in range(ncol)]
        if heading:
            self.T(heading, (area[0] + area[2]) / 2, area[3] - 3, 4.8, TA.MIDDLE_CENTER)
        while True:
            lines = []
            for kind, t in paras:
                h = fh * (1.15 if kind == "h" else 1.0)
                lines += [(kind, ln, h) for ln in wrap_tok(t, h, cwid / 1.05)]
            placed, ci, y, ok = [], 0, cols[0][3], True
            for kind, ln, h in lines:
                dy = h * (1.75 if kind == "h" else 1.45)
                if y - dy < cols[ci][1]:
                    ci += 1
                    if ci >= len(cols):
                        ok = False
                        break
                    y = cols[ci][3]
                y -= dy
                placed.append((cols[ci][0], y, ln, h))
            if ok or fh <= 1.6:
                break
            fh -= 0.1
        for x, y, ln, h in placed:
            self.T(ln, x, y, h)
        return fh, ok

    def table(self, x0, x1, ytop, heads, cw, rows, rh=6.0, hh=2.1, left=(), red=None, maxlines=1):
        """表格：cw 是各列相对宽度；rows 每行一个 list；left = 左对齐的列号；red(row) → True 时整行红字。返回表底 y"""
        TA = self.TA
        k = (x1 - x0) / float(sum(cw))
        cw = [w * k for w in cw]
        xs = [x0]
        for w in cw:
            xs.append(xs[-1] + w)
        y = ytop
        self.R(xs[0], y - rh, xs[-1], y, "图-表格")
        for j, v in enumerate(heads):
            self.T(v, (xs[j] + xs[j + 1]) / 2, y - rh / 2, hh + 0.1, TA.MIDDLE_CENTER, maxw=cw[j] - 1.5)
        y -= rh
        for row in rows:
            lay = "图-假设" if (red and red(row)) else "图-文字"
            self.R(xs[0], y - rh, xs[-1], y, "图-表格")
            for j, v in enumerate(row[:len(heads)]):
                v = "" if v is None else str(v)
                if j in left:
                    h_ = hh
                    lns = wrap_tok(v, h_, (cw[j] - 2.4) / 1.05)            # 估算宽度比实际窄 3% 左右，留余量
                    while len(lns) > maxlines and h_ > 1.45:
                        h_ -= 0.05
                        lns = wrap_tok(v, h_, (cw[j] - 2.4) / 1.05)
                    lns = lns[:maxlines + 1]
                    for i, ln in enumerate(lns):
                        self.T(ln, xs[j] + 1.2, y - rh / 2 + (0.5 * (len(lns) - 1) - i) * h_ * 1.4, h_, TA.MIDDLE_LEFT, lay, maxw=cw[j] - 2)
                else:
                    self.T(v, (xs[j] + xs[j + 1]) / 2, y - rh / 2, hh, TA.MIDDLE_CENTER, lay, maxw=cw[j] - 2)
            y -= rh
        for j in range(1, len(xs) - 1):
            self.msp.add_line((xs[j], ytop), (xs[j], y), dxfattribs=dict(layer="图-表格"))
        return y

    def save(self, path):
        import ezdxf
        import dxf_view
        dxf_view.fit_view(self.doc)
        self.doc.saveas(path + ".tmp")
        ezdxf.readfile(path + ".tmp")
        os.replace(path + ".tmp", path)
        return self.frames
