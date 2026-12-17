"""全套图纸合成一份 PDF：按专业分章、带书签（各分册原有书签挂在章下面）。deliver_all.mjs 调用。

用法：python -X utf8 模型/merge_all_pdf.py <全套图纸目录> <日期 YYYYMMDD> <输出 pdf>
目录里的文件按编号前缀归章（01建施_ 02装施_ …）；同一份图有多份（旧的被占用、带时间后缀）取最新的；
设计变更图纸不合进来（页面和建施重复），只收设计变更说明。旧版/ 子目录不看。
"""
import os
import re
import sys

import pymupdf

CH = [("01建施_", "建施 建筑施工图（砌墙、拆墙、门窗表）"),
      ("02装施_", "装施 装修全套图（原始平面、地面、天花、灯具、空调布置、设备定位、用电负荷）"),
      ("03电施_", "电施 配电系统图（配电、照明、插座）"),
      ("04暖施_", "暖施 空调通风系统图"),
      ("05水施_", "水施 给排水系统图"),
      ("06消施_", "消施 消防系统图（喷淋、火灾报警、消火栓、防排烟）"),
      ("07消防报建_", "消防报建底图 + 消防设计说明"),
      ("08管综_", "管综 管线综合图"),
      ("09设计变更_", "设计变更说明")]


def key(n):
    return re.sub(r"_\d{4}(\.\w+)$", r"\1", n)


def main():
    T, tag, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    names = [f for f in os.listdir(T) if f.lower().endswith(".pdf") and os.path.isfile(os.path.join(T, f)) and not f.startswith("00_")]
    out = pymupdf.open()
    toc = []
    for pre, title in CH:
        pick = {}
        for f in names:
            if not f.startswith(pre) or "变更图纸" in f:
                continue
            k = key(f)
            if k not in pick or os.path.getmtime(os.path.join(T, f)) > os.path.getmtime(os.path.join(T, pick[k])):
                pick[k] = f
        fs = sorted(pick.values(), key=lambda f: ("说明" in f, f))      # 消防报建：底图在前、说明在后；设计变更按编号
        if not fs:
            continue
        toc.append([1, title, out.page_count + 1])
        for f in fs:
            src = pymupdf.open(os.path.join(T, f))
            p0 = out.page_count
            out.insert_pdf(src)
            if len(fs) > 1:
                toc.append([2, os.path.splitext(f[len(pre):])[0], p0 + 1])
            for lvl, t, pg in src.get_toc():
                if pg >= 1:
                    toc.append([lvl + (2 if len(fs) > 1 else 1), t, p0 + pg])
            print("  %-12s %3d 页（第 %d–%d 页）%s" % (pre, src.page_count, p0 + 1, out.page_count, f[len(pre):]))
            src.close()
    out.set_toc(toc)
    out.set_metadata({"title": "稔田厂区（26栋、28栋）装修工程 全套图纸 %s" % tag})
    out.save(out_path, garbage=3, deflate=True)
    print("全套 PDF 共 %d 页，书签 %d 条" % (out.page_count, len(toc)))


if __name__ == "__main__":
    main()
