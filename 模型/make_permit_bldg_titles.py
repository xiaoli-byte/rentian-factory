# -*- coding: utf-8 -*-
"""装修公司（匠芯）施工图 PDF：图名加栋号。

2026-12-10 报建审图意见：「现有图纸没有显示26栋与28栋，例如：一层平面图，需分别显示26栋一层平面图、28栋一层平面图」。
意见截图是匠芯 26栋图册的「一楼原始平面图」（设计单位盖了出图章的那一版）。匠芯两册图（26栋、28栋各一册）的图名都只写
「一楼××图」，不带栋号；我们自己出的 建施 / XF / 装施 三套图名本来就带栋号，不用动。
同日用户「要使用最新的现状图纸」：底图改用匠芯最新一版 11-30（询价包 附件1-1 / 1-2，26栋 68 页、28栋 52 页），不用 11-28 版。

本脚本直接改匠芯出的 PDF（文字是真字体，不是曲线），只改图名，其余内容一律不动：
  · 图下标题      「一楼原始平面图」→「26栋一层原始平面图」，字号不变；后面跟着 SCALE 的，新标题右端不动，往左加长
  · 图中大标题    28栋配电系统图页左上「二楼配电系统图一:」→「28栋二层配电系统图一:」，左端不动
  · 图签「图纸名称」格  有图下标题的改成和它一样的全名（26栋那册原来只写「原始平面图」，不带楼层）；没有的在原字前加栋号；放不下时缩字
  · 目录表里的图名（只在目录页）  「一楼平面布置图」→「26栋一层平面布置图」，左端对齐原位置
  图里的回路、电箱标注（如「二层总电箱AL」）不是图名，不改。
「楼」统一改成「层」（审图意见的写法，28栋目录本来也写「层」）；RT_KEEP_FLOOR_WORD=1 时保留原字。
另外：26栋那册的目录、设计说明、三张系统配电图，图签里项目和建设单位写的是别的项目（「冠标」「深圳市冠标自动化设备有限公司」，
套模板没改），顺手改成本册其他页的写法（「凯颜」「凯颜集团·稔田厂区」）；RT_KEEP_CLIENT=1 时不改。

做法：PyMuPDF 涂销（redaction）只删那几个字（不删线条、图片），再用宋体 / 黑体 / 雅黑原字体写回新字。页面带 /Rotate 270，
改之前先转成 0，改完转回去（取字、写字都按未旋转坐标）。

用法：
  python -X utf8 模型/make_permit_bldg_titles.py                      两册 11-30 版，出到 RT_OUT（默认 布局规划/报建图名加栋号_<日期>/）
  python -X utf8 模型/make_permit_bldg_titles.py <原.pdf> <栋号> <出.pdf>   换别的版本时用
PDF 由 Python 写出会被 DLP 加密，交付前另行明文写回。盖章版不能改：改完的 PDF 要交设计单位重新盖出图章。
"""
import os
import re
import sys
import tempfile

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATE = os.environ.get("RT_CAD_DATE") or __import__("datetime").date.today().isoformat()
TAG = DATE.replace("-", "")
SRC_DIR = os.environ.get("RT_SRC") or os.path.join(ROOT, "装修报价核对", "询价包_20261201（发送版）")
JOBS = [("附件1-1 26栋施工图_20261130.pdf", "26", "凯颜26栋施工图1130"), ("附件1-2 28栋施工图_20261130.pdf", "28", "凯颜28栋施工图1130")]
OUTDIR = os.environ.get("RT_OUT") or os.path.join(ROOT, "布局规划", "报建图名加栋号_%s" % TAG)
KEEP_FLOOR_WORD = os.environ.get("RT_KEEP_FLOOR_WORD") == "1"
KEEP_CLIENT = os.environ.get("RT_KEEP_CLIENT") == "1"

TITLE_RE = re.compile(r"^([一二三四五六七八九十])\s*([楼层])\s*(\S*(?:图|表|系统)[一二三四五六七八九十]?)$")   # 图名：以 图 / 表 / 系统 结尾（可带「一」「二」序号）
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
LABELS = {"图纸名称", "图纸编号", "图纸名称:", "图纸编号:"}
CLIENT_FIX = {"冠标": "凯颜", "深圳市冠标自动化设备有限公司": "凯颜集团·稔田厂区"}   # 26栋册套模板留下的别的项目名
WIN_FONTS = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts")


def say(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------------------- 字体：.ttc 拆出单个 .ttf（整本嵌进去再做子集）
_FONT = {}


def font_of(pdf_font):
    """按 PDF 里的字体名取同款系统字体 → (插入用的名字, 字体文件, pymupdf.Font)。"""
    n = pdf_font.replace(" ", "")
    if "YaHei" in n:
        key, src, idx = "RTYaHei", "msyh.ttc", 0
    elif "SimHei" in n:
        key, src, idx = "RTHei", "simhei.ttf", None
    else:                                                   # SimSun / NSimSun：宋体
        key, src, idx = "RTSong", "simsun.ttc", 0
    if key not in _FONT:
        path = os.path.join(WIN_FONTS, src)
        if idx is not None:
            from fontTools.ttLib import TTCollection
            cache = os.path.join(tempfile.gettempdir(), "rt_fonts")
            os.makedirs(cache, exist_ok=True)
            ttf = os.path.join(cache, "%s_%d.ttf" % (os.path.splitext(src)[0], idx))
            if not os.path.exists(ttf):
                TTCollection(path)[idx].save(ttf)
            path = ttf
        _FONT[key] = (key, path, pymupdf.Font(fontfile=path))
    return _FONT[key]


# ---------------------------------------------------------------------------- 取字
class Span(object):
    def __init__(self, s, line):
        self.text = s["text"].strip()
        self.size = s["size"]
        self.font = s["font"]
        self.bbox = pymupdf.Rect(s["bbox"])
        self.origin = s["origin"]
        c = s.get("color", 0)
        self.color = ((c >> 16 & 255) / 255.0, (c >> 8 & 255) / 255.0, (c & 255) / 255.0)
        d = line["dir"]
        self.vert = abs(d[1]) > 0.9 and d[1] > 0            # 未旋转坐标里字往 +y 排（匠芯的图都是这样，页面 /Rotate 270）
        self.horz = abs(d[0]) > 0.9 and d[0] > 0

    # 沿字的方向的起止、垂直方向的起止
    @property
    def a0(self):
        return self.bbox.y0 if self.vert else self.bbox.x0

    @property
    def a1(self):
        return self.bbox.y1 if self.vert else self.bbox.x1

    @property
    def c0(self):
        return self.bbox.x0 if self.vert else self.bbox.y0

    @property
    def c1(self):
        return self.bbox.x1 if self.vert else self.bbox.y1

    @property
    def cmid(self):
        return (self.c0 + self.c1) / 2


def spans_of(page):
    out = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                if s["text"].strip():
                    sp = Span(s, l)
                    if sp.vert or sp.horz:
                        out.append(sp)
    return out


def frame_end(page, vert):
    """图框外边线（粗线）在字方向上的位置：图签格的尽头。找不到就用页边留 40 pt。"""
    best = None
    for g in page.get_drawings():
        r = g["rect"]
        along, across = (r.height, r.width) if not vert else (r.width, r.height)   # vert：字沿 y，边线沿 x 长、y 向很薄
        if g["type"] != "s" and across < 4 and along > 300:
            pos = r.y0 if vert else r.x0
            best = pos if best is None else max(best, pos)
    lim = page.rect.height if vert else page.rect.width
    return best if best is not None and best > lim * 0.8 else lim - 40


def new_name(text, bld):
    m = TITLE_RE.match(text)
    if not m:
        return None
    return "%s栋%s%s%s" % (bld, m.group(1), m.group(2) if KEEP_FLOOR_WORD else "层", m.group(3))


# ---------------------------------------------------------------------------- 一页
def edit_page(page, bld, log):
    rot = page.rotation
    page.set_rotation(0)
    sp = spans_of(page)
    todo = []                                               # (要删的 span 列表, 新字, 字号, 起点（沿字方向）, 参照 span)

    def put(olds, text, mode, lo=None, hi=None):
        """mode：'end' 右端对齐到 hi；'start' 左端对齐原起点；'mid' 以原中点居中，限制在 lo～hi 内，放不下缩字。"""
        o = olds[0]
        _k, _p, f = font_of(o.font)
        size = o.size
        w = f.text_length(text, size)
        if mode == "end":
            start = hi - w
        elif mode == "start":
            start = o.a0
        else:
            if lo is not None and hi is not None and w > hi - lo:
                size = max(5.5, size * (hi - lo) / w)
                w = f.text_length(text, size)
            start = (o.a0 + o.a1) / 2 - w / 2
            if hi is not None and start + w > hi:
                start = hi - w
            if lo is not None and start < lo:
                start = lo
        todo.append((olds, text, size, start, w))

    titles = [s for s in sp if 11 <= s.size <= 14 and TITLE_RE.match(s.text)]          # 图下标题（11.9～12.1）
    heads = [s for s in sp if s.size > 14 and TITLE_RE.match(s.text)]                  # 图中大标题（21.2，28栋配电系统图页）
    for h in heads:
        colon = [s for s in sp if s.text in (":", "：") and abs(s.cmid - h.cmid) < 3 and -1 <= s.a0 - h.a1 < 6]
        nn = new_name(h.text, bld) + (colon[0].text if colon else "")
        put([h] + colon[:1], nn, "start")                                          # 左端不动，冒号跟着往后挪
        log.append("大标题 %s → %s" % (h.text, nn))
    sheet = None
    if titles:
        t = max(titles, key=lambda s: s.size)
        sheet = new_name(t.text, bld)
        scale = [s for s in sp if s.text.upper().startswith("SCALE") and abs(s.cmid - t.cmid) < 4 and -20 <= s.a0 - t.a1 < 40]
        if scale:
            s0 = min(s.a0 for s in scale)
            if s0 < t.a1:                                  # 原图标题末字压在 SCALE 上（26栋 给排水布置图）：删字会连带删掉「SC」，
                for s in scale:                            # 所以 SCALE 一起删、按原字体原位置重写；新标题退到 SCALE 前面
                    put([s], s.text, "start")
                log.append("比例 %s 原样重写（原图标题压在上面）" % scale[0].text)
            put([t], sheet, "end", hi=t.a1 if 0 <= s0 - t.a1 < 3 else s0 - 1.2)   # 右端不动（离 SCALE 远的贴过去，压着的退开），往左加长
        else:
            put([t], sheet, "mid")
        log.append("标题 %s → %s" % (t.text, sheet))
    # 图签「图纸名称」格
    labels = [s for s in sp if "Drawing Ti" in s.text]
    if labels:
        lb = labels[0]
        edge = frame_end(page, lb.vert)
        cell = [s for s in sp if s is not lb and s.vert == lb.vert and 7.5 <= s.size <= 9.6 and CJK_RE.search(s.text) and s.text not in LABELS
                and lb.c0 - 22 <= s.cmid <= lb.c1 + 8 and lb.a0 - 4 <= (s.a0 + s.a1) / 2 <= edge and s not in titles and s not in heads]
        if cell:
            name = sheet or new_name(cell[0].text, bld)          # 有图下标题用它；没有的（配电系统图页）在原字前加栋号
            if name:
                same_row = any(not (s.c1 < lb.c0 or s.c0 > lb.c1) for s in cell)     # 字和标签在同一行（右侧竖图签）
                lo = (lb.a1 + 2) if same_row else (lb.a0 - 2)
                put(cell, name, "mid", lo=lo, hi=edge - 2.5)
                log.append("图签 %s → %s" % (" / ".join(s.text for s in cell), name))
    # 目录表（只在目录页：有「图名:」表头 / DRAWING NAME 的页）
    if any(s.text.startswith("图名") or s.text == "DRAWING NAME" for s in sp):
        used = set(id(s) for olds, *_r in todo for s in olds)
        for s in sp:
            if id(s) not in used and 7.5 <= s.size <= 9.6 and TITLE_RE.match(s.text):
                nn = new_name(s.text, bld)
                put([s], nn, "start")
                log.append("目录 %s → %s" % (s.text, nn))
    # 套模板留下的别的项目名
    if not KEEP_CLIENT:
        for s in sp:
            if s.text in CLIENT_FIX:
                put([s], CLIENT_FIX[s.text], "mid")
                log.append("项目名 %s → %s" % (s.text, CLIENT_FIX[s.text]))
    if todo:
        for olds, *_r in todo:
            for o in olds:
                d = min(1.0, o.size * 0.12)
                r = pymupdf.Rect(o.bbox.x0 + d, o.bbox.y0 + 0.6, o.bbox.x1 - d, o.bbox.y1 - 0.6) if o.vert else \
                    pymupdf.Rect(o.bbox.x0 + 0.6, o.bbox.y0 + d, o.bbox.x1 - 0.6, o.bbox.y1 - d)
                page.add_redact_annot(r, fill=False, cross_out=False)
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)   # 只删字，线条图片不动
        for olds, text, size, start, w in todo:
            o = olds[0]
            key, path, _f = font_of(o.font)
            pt = pymupdf.Point(o.origin[0], start) if o.vert else pymupdf.Point(start, o.origin[1])
            page.insert_text(pt, text, fontsize=size, fontname=key, fontfile=path, rotate=270 if o.vert else 0, color=o.color)
    page.set_rotation(rot)
    return len(todo)


def process(src, bld, out):
    doc = pymupdf.open(src)
    n = 0
    for i, page in enumerate(doc):
        log = []
        n += edit_page(page, bld, log)
        say("  第 %2d 页：%s" % (i + 1, "；".join(log) if log else "不改"))
    doc.subset_fonts()
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    doc.save(out + ".tmp", garbage=3, deflate=True)
    doc.close()
    os.replace(out + ".tmp", out)
    say("saved", out, "改 %d 处" % n)


def main():
    if len(sys.argv) == 4:
        process(sys.argv[1], sys.argv[2], sys.argv[3])
        return
    for name, bld, stem in JOBS:
        say(name)
        process(os.path.join(SRC_DIR, name), bld, os.path.join(OUTDIR, "%s_图名加栋号_%s.pdf" % (stem, TAG)))


if __name__ == "__main__":
    main()
