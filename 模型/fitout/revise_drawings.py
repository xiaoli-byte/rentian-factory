"""将变更 04 发图包和同一批三维比选模型合成变更 05 建筑会审稿。原文件只读。"""

import argparse
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

import pymupdf as pdf
from sewing_cad import PAGES, convert_entry
from sewing_schedule import DATE, KEY, require, validate

TAG = DATE.replace("-", "")
CAD_DIR = f"稔田厂区全套图纸CAD_{TAG}_变更05会审"
FULL = f"00_稔田厂区全套图纸_{TAG}_变更05会审.pdf"
DETAIL = f"26栋二层车缝隔墙观察窗定位及立面_变更-05_{TAG}"
SHORT = f"01_26栋二层车缝观察窗_变更05会审及改图_{TAG}.pdf"
INDEX = [
    (1, "建施"),
    (24, "装施"),
    (62, "电施"),
    (113, "暖施"),
    (134, "水施"),
    (150, "消施"),
    (171, "消防报建"),
    (192, "管综"),
    (206, "设计变更"),
]


def check_base(src):
    require(len(src) == 223 and not src.is_encrypted, "合订本不符，请使用变更 04 的 223 页发图版")
    chapters = [(p, s) for l, s, p in src.get_toc() if l == 1]
    require(
        len(chapters) == len(INDEX)
        and all(p == a and s.startswith(b) for (p, s), (a, b) in zip(chapters, INDEX)),
        "图册目录或起始页与 12.20 发图版不符",
    )
    require("变更-04" in src[-1].get_text(), "缺少变更-04")


def save_books(folder, doc, anchors):
    # 各分册按总图的原有范围分发，避免读者另外拼页。历史变更说明留在合订本。
    folder.mkdir()
    for i, ((start, disc), (end, _)) in enumerate(pairwise(INDEX), 1):
        book = pdf.open()
        book.insert_pdf(doc, from_page=start - 1, to_page=end - 2)
        book.set_toc(
            [[1, n + "  变更 05 会审", p - start + 1] for p, n in sorted(anchors.items()) if start <= p < end]
        )
        title = f"{i:02}{disc}_稔田厂区_{TAG}_变更05会审"
        book.set_metadata({"title": title})
        book.save(folder / (title + ".pdf"), garbage=3, deflate=True)
        book.close()


def searchable_tags(doc, path, fr, pg):
    """CAD 渲染器输出字形轮廓。给实际印出的窗号添加重合的可检索文本层。"""
    import ezdxf
    from ezdxf import bbox
    from sewing_cad import inside
    from sewing_schedule import CODES

    page = doc[0]
    sx = page.rect.width / (fr[2] - fr[0])
    sy = page.rect.height / (fr[3] - fr[1])
    for e in ezdxf.readfile(path).modelspace().query("TEXT"):
        v = e.dxf.text
        if not inside(e, fr) or not re.fullmatch(r"GC-0[123](?: +3600×1600)?", v):
            continue
        box = bbox.extents([e])
        x = (box.extmin.x - fr[0]) * sx
        y = (fr[3] - box.extmin.y) * sy
        size = e.dxf.height * sy / 0.72
        if size > 0:
            page.insert_text((x, y), v, fontsize=size, render_mode=3)
    for code in CODES:
        require(page.search_for(code), pg, code, "窗号不可检索")


def revise(source, cad, full, model, out, workers=3):
    import ezdxf
    from sewing_detail import detail_sheet
    from sewing_schedule import verify_plan

    sys.path.insert(0, str(source / "模型"))
    import make_permit_walls as walls
    from make_fire_dxf import _render_one

    model = json.loads((model / "ready.json").read_text(encoding="utf-8"))
    win = model["floors"][KEY]["proposal"]
    validate(win)
    require(model["floors"]["26-1F"]["exposed"], "请用已核对注塑原顶的六层模型")
    doc = pdf.open(full)
    check_base(doc)
    require(not out.exists(), "请指定新目录，保留原发图包和已有输出", out)
    out.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=out.parent, prefix=".drawing05-") as td:
        tmp = Path(td)
        drawings = tmp / "CAD"
        rendered = tmp / "修订图页"
        drawings.mkdir()
        rendered.mkdir()
        jobs = {}
        locations = None
        with ZipFile(cad) as z:
            files = [n for n in z.namelist() if n.endswith(".dxf")]
            require(len(files) == 29, "需要 29 份发图版 DXF")
            for name in files:
                _, discipline, file = Path(name).parts
                require(re.fullmatch(r"\d\d[\u4e00-\u9fff]+", discipline), "专业名异常")
                original = z.read(name)
                path = drawings / (discipline + "_" + file)
                changed = convert_entry(original, name, path, win, walls.glass_symbol)
                if not changed:
                    require(original == path.read_bytes(), "未改图纸有差异", file)
                    continue
                name05 = re.sub(r"_202612(?:17|19)\.dxf$", f"_{TAG}.dxf", path.name)
                path = path.rename(path.with_name(name05))
                for pg, (no, fr) in changed.items():
                    require(pg not in jobs, "图号重叠", no, pg)
                    jobs[pg] = (str(path), no, fr)
                    if pg == 12:
                        locations = verify_plan(ezdxf.readfile(path).modelspace(), win)
                print("核验", name05, list(changed), flush=True)
        require(set(jobs) == set(PAGES.values()) | {1, 2, 3, 4, 23} and locations, "缺少改图", sorted(jobs))
        detail = drawings / ("09设计变更_" + DETAIL + ".dxf")
        detail_sheet(detail, locations, win)
        jobs[224] = (str(detail), "变更-05", (0, 0, 420, 297))
        archive = tmp / ("00_" + CAD_DIR + ".zip")
        with ZipFile(archive, "x", ZIP_DEFLATED, compresslevel=6) as z:
            for p in sorted(drawings.glob("*.dxf")):
                disc, base = p.name.split("_", 1)
                z.write(p, CAD_DIR + "/" + disc + "/" + base)
        with ZipFile(archive) as z:
            require(len(z.namelist()) == 30 and not z.testzip(), "CAD 压缩包错误")
        toc = doc.get_toc()
        with ProcessPoolExecutor(max_workers=workers) as pool:
            pending = {n: pool.submit(_render_one, *v) for n, v in jobs.items()}
            for pg in sorted(pending):
                no, blob = pending[pg].result()
                page = pdf.open(stream=blob, filetype="pdf")
                require(
                    len(page) == 1
                    and abs(page[0].rect.width - 1190) < 2
                    and abs(page[0].rect.height - 841) < 2,
                    "图幅不符",
                    no,
                )
                if pg in (0, 4, 12, 18, 224):
                    searchable_tags(page, jobs[pg][0], jobs[pg][2], pg)
                    blob = page.tobytes(garbage=3, deflate=True)
                if pg == 224:
                    (tmp / ("09设计变更_" + DETAIL + ".pdf")).write_bytes(blob)
                else:
                    (rendered / (no + ".pdf")).write_bytes(blob)
                if pg:
                    if pg <= 223:
                        doc.delete_page(pg - 1)
                    doc.insert_pdf(page, start_at=pg - 1)
                print("已渲染", no, pg, flush=True)
        anchors = {p: n for p, (_, n, _) in jobs.items() if p}
        # 书签保持原分册顺序及图号。消防报建底图本已有二级书签。
        extra = []
        for p, no in anchors.items():
            lvl = 3 if 171 <= p < 186 else 2
            extra.append([lvl, no + "   " + ("车缝隔墙观察窗定位及立面" if p == 224 else "变更 05 会审"), p])
        doc.set_toc(sorted(toc + extra, key=lambda t: t[2]))
        doc.set_metadata(
            {"title": "稔田厂区全套图纸 · 变更 05 会审稿 · " + DATE, "subject": "26 栋二层车缝隔墙观察窗"}
        )
        save_books(tmp / "分册", doc, anchors)
        doc.save(tmp / FULL, garbage=3, deflate=True)
        extract = pdf.open()
        pages = [224, 12, 18, 4, 23, 2, 3, 1]
        for p in pages:
            extract.insert_pdf(doc, from_page=p - 1, to_page=p - 1)
        titles = [
            "车缝隔墙观察窗定位及立面",
            "新建墙体图",
            "平面布置图",
            "门窗表",
            "各层高度控制表",
            "设计说明（一）",
            "设计说明（二）",
            "图纸目录",
        ]
        extract.set_toc([[1, anchors[p] + "  " + s, i] for i, (p, s) in enumerate(zip(pages, titles), 1)])
        extract.set_metadata({"title": "26 栋二层车缝隔墙观察窗 · 变更 05 会审稿"})
        extract.save(tmp / SHORT, garbage=3, deflate=True)
        extract.close()
        doc.close()
        with pdf.open(tmp / FULL) as result, pdf.open(full) as original:
            require(len(result) == 224 and result.get_toc()[-1][2] == 224, "合订本未完整保存")
            for p in (4, 12, 18, 224):
                require(all(result[p - 1].search_for(f"GC-{i:02d}") for i in (1, 2, 3)), p, "合订本缺窗号")
            for i, p in enumerate(result, 1):
                if i not in anchors:
                    require(original[i - 1].read_contents() == p.read_contents(), "非修订页面内容有变化", i)
                else:
                    require(
                        p.read_contents() and p.get_pixmap(matrix=pdf.Matrix(0.25, 0.25)).color_count() > 4,
                        "修订页缺失",
                        i,
                    )
        tmp.rename(out)
    print("完成", out, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for name, helptext in (
        ("source", "出图项目根目录"),
        ("cad", "12.20 发图版 CAD 压缩包"),
        ("pdf", "12.20 合订本"),
        ("model", "带三窗的模型准备目录"),
        ("out", "新的输出目录"),
    ):
        ap.add_argument("--" + name, type=Path, required=True, help=helptext)
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    revise(
        a.source.resolve(), a.cad.resolve(), a.pdf.resolve(), a.model.resolve(), a.out.resolve(), a.workers
    )
