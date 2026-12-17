"""全套图纸的 CAD 打成一个压缩包（12-16 用户「全套图纸的CAD有吗？」→「打包成一个压缩包」）。deliver_all.mjs 调用。

用法：python -X utf8 模型/zip_cad.py <全套图纸目录> <日期 YYYYMMDD> <输出 zip>
收目录里（不含 旧版/）所有 .dxf，按编号前缀分子文件夹放（01建施/、02装施/ …），文件名去掉前缀；
同一份图有多份（旧的被占用、带时间后缀）取最新的。文件名按 UTF-8 存（zipfile 对非 ASCII 名自动打 UTF-8 标志）。
"""
import os
import re
import sys
import zipfile


def main():
    T, tag, out = sys.argv[1], sys.argv[2], sys.argv[3]
    pick = {}
    for f in os.listdir(T):
        p = os.path.join(T, f)
        if not (f.lower().endswith(".dxf") and os.path.isfile(p)):
            continue
        k = re.sub(r"_\d{4}(\.\w+)$", r"\1", f)
        if k not in pick or os.path.getmtime(p) > os.path.getmtime(os.path.join(T, pick[k])):
            pick[k] = f
    n = 0
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for k in sorted(pick):
            f = pick[k]
            m = re.match(r"^(\d\d[^_]*)_(.*)$", f)
            arc = "稔田厂区全套图纸CAD_%s/%s/%s" % (tag, m.group(1), m.group(2)) if m else "稔田厂区全套图纸CAD_%s/%s" % (tag, f)
            z.write(os.path.join(T, f), arc)
            n += 1
    print("CAD 压缩包：%d 个 DXF，%.1f MB → %s" % (n, os.path.getsize(out) / 1048576.0, os.path.basename(out)))


if __name__ == "__main__":
    main()
