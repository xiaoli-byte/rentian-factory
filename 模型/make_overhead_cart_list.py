# -*- coding: utf-8 -*-
"""空中输送小车（天车）可运物料清单：按金蝶料号逐个判断能否装 600×400 周转箱走天车。

读 模型/wh28_kd.json（金蝶导出），写 布局规划/天车可运物料清单_<日期>.xlsx。
用法：python -X utf8 模型/make_overhead_cart_list.py
判定规则写在「说明」表里；箱内净尺寸 IN_L / IN_W 是假设值，换箱型后改这里重跑。
"""
import collections
import datetime
import json
import os
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "..", "布局规划")

BOX_L, BOX_W = 600, 400          # 周转箱外尺寸（无人仓方案现用箱型）
IN_L, IN_W = 560, 360            # 箱内净尺寸：假设值，待按实际周转箱确认

FONT = "微软雅黑"
HF = Font(name=FONT, bold=True, color="FFFFFF"); HFILL = PatternFill("solid", fgColor="2D5566")
TODO = PatternFill("solid", fgColor="FFE699"); TODOF = Font(name=FONT, bold=True, color="000000")
BOLD = Font(name=FONT, bold=True)
WRAP = Alignment(wrap_text=True, vertical="top")
FILL = {"不能走": PatternFill("solid", fgColor="F8CBAD"), "待确认": PatternFill("solid", fgColor="FFF2CC"),
        "另定规则": PatternFill("solid", fgColor="D9D9D9"), "可以走": PatternFill("solid", fgColor="E2EFDA")}

# 结论、类型：汇总表的公式按这些文字去数，改字要两边一起改
OK, ASK, NO, SEP = "可以走", "待确认", "不能走", "另定规则"
T_OK_DIM, T_OK_CAT = "尺寸核对过", "按品类判断"
T_EDGE, T_SOFT = "临界（看箱内净尺寸）", "软质料超箱（能否卷折）"
T_CARTON, T_BIG, T_BATT, T_CLOTH, T_CHEM = "外箱纸箱", "单件超箱", "电池", "布料卷", "化学品"
SEP_CATS = {"成品": "成品", "半成品": "半成品", "不良/报废/客退": "不良、报废、客退", "借用": "借用"}
ORDER = [(OK, T_OK_DIM), (OK, T_OK_CAT), (ASK, T_EDGE), (ASK, T_SOFT),
         (NO, T_CARTON), (NO, T_BIG), (NO, T_BATT), (NO, T_CLOTH), (NO, T_CHEM)] + [(SEP, v) for v in SEP_CATS.values()]
NOTE = {
    (OK, T_OK_DIM): "规格里写了尺寸，单件装得进箱内净尺寸",
    (OK, T_OK_CAT): "规格里没写尺寸，按品类判断（多是贴片料、元件、螺丝等小件）",
    (ASK, T_EDGE): f"单件超过假设的箱内净尺寸 {IN_L}×{IN_W}，但没超过 {BOX_L}×{BOX_W}，量过周转箱实际内尺寸才能定",
    (ASK, T_SOFT): "单件尺寸超箱，但是软质薄料（线、膜、布、皮料等），能不能卷或折由仓库确认",
    (NO, T_CARTON): "瓦楞外箱压平后超过周转箱，整托走货梯、地牛或 K1200",
    (NO, T_BIG): f"规格尺寸单件超过 {BOX_L}×{BOX_W}",
    (NO, T_BATT): "锂电池不从人和货架上方过，用专用车走地面（消防安全，不是 13485 的要求）",
    (NO, T_CLOTH): "卷料幅宽 1 m 以上，超箱",
    (NO, T_CHEM): "胶水、处理剂、润滑油等，易燃、怕泄漏",
}
for _v in SEP_CATS.values():
    NOTE[(SEP, _v)] = "不属于「仓库发料到产线」这条流，见说明表"
NOTE[(SEP, "不良、报废、客退")] = "不能和合格料走同一条流（8.3），不走天车"

CHEM = re.compile(r"胶水|粘接剂|粘合剂|硅胶水|酒精|清洗剂|清洁剂|稀释剂|油墨|润滑油|润滑脂|助焊|锡膏|红胶|洗板水|溶剂|处理剂|底涂"
                  r"|UV胶|瞬干|快干胶|502胶|固化剂|硬化剂|油漆|喷剂|脱模剂|白电油|天那水|异丙醇|黄胶|AB胶|硅油|防锈油|三防漆|开油水|去渍|抹机水")
CARTON = re.compile(r"外箱|纸箱|卡通箱|中箱|内箱|配件箱")
CARTON_NOT = re.compile(r"贴纸|标签|唛|条码|条形码|封箱|胶带|SN|P/N|隔板|内卡|刀卡|平卡|(?:纸箱|外箱)纸?护角", re.I)
SOFT_NAME = re.compile(r"FPC|软板|线|膜|袋|贴纸|标签|布|带|海绵|泡棉|棉|绒|网|绳|说明书|EVA|胶片|垫|皮|TPU|PU|SBR", re.I)
SOFT_SPEC = re.compile(r"FPC|柔性电路板|软板|切布|卷", re.I)
DIM = re.compile(r"(\d+(?:\.\d+)?)\s*[*xX×]\s*(\d+(?:\.\d+)?)(?:\s*[*xX×]\s*(\d+(?:\.\d+)?))?\s*(mm|cm|m)?", re.I)
SIZED = re.compile(r"尺寸|规格|外径|长宽|大小")


def dims(spec):
    """从规格文字里取单件尺寸（mm，从大到小）；只认前面有「尺寸」等字样或带 mm / cm 单位的。"""
    best = None
    for m in DIM.finditer(spec):
        unit = (m.group(4) or "").lower()
        sized = bool(SIZED.search(spec[max(0, m.start() - 14):m.start()]))
        if (not unit and not sized) or unit == "m":
            continue
        k = 10 if unit == "cm" else 1
        v = sorted((float(x) * k for x in m.group(1, 2, 3) if x), reverse=True)
        if v[0] > 3000:
            continue
        score = (2 if sized else 0) + (1 if unit else 0)
        if best is None or score > best[0]:
            best = (score, v)
    return best[1] if best else None


def fmt(v):
    return "×".join(f"{x:g}" for x in v)


def judge(name, cat, spec):
    """返回 (结论, 类型, 判定依据, 尺寸或 None)。"""
    if cat in SEP_CATS:
        return SEP, SEP_CATS[cat], f"类别是{SEP_CATS[cat]}", None
    if cat == "电池":
        return NO, T_BATT, "类别是电池", None
    if cat == "布料":
        return NO, T_CLOTH, "类别是布料", None
    m = CHEM.search(name)
    if m:
        return NO, T_CHEM, f"品名含「{m.group(0)}」", None
    m = CARTON.search(name)
    if m and not CARTON_NOT.search(name):
        v = dims(spec)
        if v and len(v) == 3:                   # 瓦楞箱压平后约 (长+宽)×(宽+高)
            flat = sorted((v[0] + v[1], v[1] + v[2]), reverse=True)
            if flat[0] <= IN_L and flat[1] <= IN_W:
                return OK, T_OK_DIM, f"箱子 {fmt(v)}，压平后约 {fmt(flat)}，装得下", v
            return NO, T_CARTON, f"品名含「{m.group(0)}」，箱子 {fmt(v)}，压平后约 {fmt(flat)}", v
        return NO, T_CARTON, f"品名含「{m.group(0)}」，压平后超箱", None
    v = dims(spec)
    if not v:
        return OK, T_OK_CAT, "规格没写尺寸", None
    a, b = v[0], (v[1] if len(v) > 1 else 0)
    if a <= IN_L and b <= IN_W:
        return OK, T_OK_DIM, f"规格尺寸 {fmt(v)}，单件装得下", v
    if (SOFT_NAME.search(name) or SOFT_SPEC.search(spec)) and (len(v) < 3 or v[2] < 10):   # 厚 10 mm 以上的当硬料
        return ASK, T_SOFT, f"规格尺寸 {fmt(v)} 超箱，软质料", v
    if a <= BOX_L and b <= BOX_W:
        return ASK, T_EDGE, f"规格尺寸 {fmt(v)}，超过箱内 {IN_L}×{IN_W}，未超 {BOX_L}×{BOX_W}", v
    return NO, T_BIG, f"规格尺寸 {fmt(v)}，超过 {BOX_L}×{BOX_W}", v


def head(ws, cols, widths, todo=()):
    ws.append(cols)
    for i, c in enumerate(cols, 1):
        cell = ws.cell(row=1, column=i)
        cell.fill, cell.font = (TODO, TODOF) if c in todo else (HFILL, HF)
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(i)].width = widths[i - 1]
    ws.row_dimensions[1].height = 32


def main():
    with open(os.path.join(HERE, "wh28_kd.json"), encoding="utf-8") as f:
        d = json.load(f)
    rows = []
    for s in d["skus"]:
        name, cat, spec = str(s[1] or "").strip(), str(s[2] or ""), str(s[17] or "").strip()
        res, typ, why, v = judge(name, cat, spec)
        v = (v or []) + [None] * 3
        rows.append([s[0], name, cat, res, typ, why, v[0], v[1], v[2], s[3], s[4], s[14], s[15], s[16], spec, s[18]])
    rank = {k: i for i, k in enumerate([(NO, T_CARTON), (NO, T_BIG), (NO, T_BATT), (NO, T_CLOTH), (NO, T_CHEM),
                                        (ASK, T_EDGE), (ASK, T_SOFT)] + [(SEP, v) for v in SEP_CATS.values()]
                                       + [(OK, T_OK_DIM), (OK, T_OK_CAT)])}
    rows.sort(key=lambda r: (rank[(r[3], r[4])], -(r[9] or 0), str(r[0])))
    n = len(rows)
    last = n + 1

    wb = Workbook()
    wb._named_styles["Normal"].font = Font(name=FONT, size=10)

    # ---------------- 说明
    ws = wb.active
    ws.title = "说明"
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 110
    info = [
        ("空中输送小车（天车）可运物料清单", None),
        ("用途", "逐个料号判断：能不能装进周转箱，由空中输送小车（天花板下走轨道、吊周转箱）从仓库送到产线。供仓库和供应商复核，不是最终结论。"),
        ("数据来源", f"金蝶云星空导出（模型/wh28_kd.json）。范围：{d['scope']}。出库次数统计期间：{d['period']}，单据截至 {d['bills_to']}。共 {n} 个料号。"),
        ("生成", f"{datetime.date.today():%Y-%m-%d}，脚本 模型/make_overhead_cart_list.py"),
        (None, None),
        ("假设（改了要重跑脚本）", None),
        ("周转箱外尺寸", f"{BOX_L}×{BOX_W} mm（无人仓方案现用箱型）"),
        ("箱内净尺寸", f"{IN_L}×{IN_W} mm —— 假设值，不是实测。选定周转箱后要按实际内尺寸改。"),
        (None, None),
        ("判定规则（按顺序，先命中先算）", None),
        ("1 另定规则", "类别是成品、半成品、不良 / 报废 / 客退、借用。成品和半成品是产线回仓的流，要和原料分开载具；不良、报废、客退不能和合格料同一条流（8.3）。"),
        ("2 不能走：电池", "类别是电池。锂电池不从人和货架上方过，用专用车走地面。这是消防安全的考虑，不是 13485 的要求。"),
        ("3 不能走：布料卷", "类别是布料。卷料幅宽 1 m 以上。"),
        ("4 不能走：化学品", "品名含胶水、AB 胶、UV 胶、快干胶、处理剂、润滑油等字样。易燃、怕泄漏。"),
        ("5 不能走：外箱纸箱", "品名含外箱、纸箱、卡通箱、中箱、内箱（贴纸、标签、隔板、内卡、纸箱护角除外，它们按尺寸判断）。瓦楞箱是压平成捆来料的，压平后约（长+宽）×（宽+高），超过周转箱；个别小箱压平后装得下的算可以走。"),
        ("6 按规格里的尺寸", f"规格文字里取得到单件尺寸的：长边 ≤ {IN_L} 且次长边 ≤ {IN_W} → 可以走（尺寸核对过）；"
                      f"超过箱内净尺寸但没超过 {BOX_L}×{BOX_W} → 待确认（临界）；超过 {BOX_L}×{BOX_W} → 不能走（单件超箱）；"
                      "超箱但是软质薄料（线、膜、袋、布、皮料、FPC 等，厚度 10 mm 以下）→ 待确认（能否卷折）。"),
        ("7 可以走：按品类判断", "规格里没写尺寸的，按品类算可以走。多是贴片料、电子元件、螺丝等小件，但没有逐个核对。"),
        (None, None),
        ("没有核对的", "① 重量：金蝶里没有重量，单箱是否超过机器人载重（海柔手册 30 kg，可定制 50 kg）没法判断。"
                  "② 一次发料的数量能不能装进一箱。③ 高度：只比了长和宽，没比箱子高度。"
                  "④ 规格文字里的尺寸是自动识别的，可能取错（例如取到了包装尺寸），请对照「规格」列。"),
        ("可以走的料还要满足", "按 GB/T 42061-2022（等同 ISO 13485:2016）：只发已检验放行的批次（7.4.3、7.5.8）；一箱只装一个工单的一个批次，箱号（周转箱上的 RFID 标签）绑定工单和批号，线边用 RFID 读取接收，不用手持 PDA（7.5.9）；"
                      "用带盖箱，轨道不从敞开的产品上方过（6.4.2、7.5.11）；电子料用防静电周转箱；标签、说明书按工单点数封箱发放；"
                      "无尘车间只送到车间外的物料入口，经缓冲间或传递窗进去。"),
        (None, None),
        ("怎么填", "「明细」表最右边三列黄色表头是给仓库填的：「仓库复核」下拉选 可以走 / 不能走；「单箱重量 kg」填装满一箱的大概重量；「备注」写原因。其余列不要改，汇总表的数字是按「结论」「类型」两列算的。"),
        ("填写示例（不是实测）", "料号 MJ-66C 硅胶面罩 → 仓库复核：不能走；单箱重量 kg：留空；备注：量过周转箱内长 555，装不下，改用加长箱。"),
    ]
    for k, v in info:
        ws.append([k, v])
    ws["A1"].font = Font(name=FONT, bold=True, size=14)
    for r in range(2, ws.max_row + 1):
        a, b = ws.cell(row=r, column=1), ws.cell(row=r, column=2)
        a.font, a.alignment, b.alignment = BOLD, WRAP, WRAP
        if a.value in ("周转箱外尺寸", "箱内净尺寸"):
            b.fill = TODO

    # ---------------- 明细
    wd = wb.create_sheet("明细")
    cols = ["料号", "名称", "类别", "结论", "类型", "判定依据", "长边 mm", "次长边 mm", "第三边 mm", "出库次数（近 12 个月）",
            "ABC", "单位", "所在仓库", "仓位", "规格", "物料属性", "仓库复核", "单箱重量 kg", "备注"]
    todo = ("仓库复核", "单箱重量 kg", "备注")
    head(wd, cols, [16, 30, 8, 9, 20, 44, 8, 8, 8, 10, 5, 6, 20, 16, 70, 9, 11, 10, 30], todo)
    for r in rows:
        wd.append(r)
    for i in range(2, last + 1):
        wd.cell(row=i, column=4).fill = FILL[wd.cell(row=i, column=4).value]
    wd.freeze_panes = "C2"
    wd.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{last}"
    dv = DataValidation(type="list", formula1='"可以走,不能走"', allow_blank=True)
    wd.add_data_validation(dv)
    dv.add(f"Q2:Q{last}")

    # ---------------- 汇总（公式按明细表数）
    wsum = wb.create_sheet("汇总", 1)
    head(wsum, ["结论", "类型", "料号数", "出库次数", "出库次数占比", "说明"], [10, 24, 9, 10, 12, 90])
    D, E, J, C = (f"明细!${c}$2:${c}${last}" for c in "DEJC")
    for res, typ in ORDER:
        r = wsum.max_row + 1
        wsum.append([res, typ, f"=COUNTIFS({D},$A{r},{E},$B{r})", f"=SUMIFS({J},{D},$A{r},{E},$B{r})", None, NOTE[(res, typ)]])
        wsum.cell(row=r, column=1).fill = FILL[res]
    first, end = 2, wsum.max_row
    tot = end + 1
    wsum.append(["合计", None, f"=SUM(C{first}:C{end})", f"=SUM(D{first}:D{end})", None, f"应等于明细表行数 {n}"])
    for r in range(first, tot + 1):
        wsum.cell(row=r, column=5, value=f"=IF($D${tot}=0,0,D{r}/$D${tot})").number_format = "0.0%"
        wsum.cell(row=r, column=3).number_format = wsum.cell(row=r, column=4).number_format = "#,##0"
    for c in range(1, 7):
        wsum.cell(row=tot, column=c).font = BOLD

    # 小计：四种结论
    r0 = tot + 2
    wsum.cell(row=r0, column=1, value="按结论小计").font = BOLD
    for k, res in enumerate((OK, ASK, NO, SEP), 1):
        r = r0 + k
        wsum.cell(row=r, column=1, value=res).fill = FILL[res]
        wsum.cell(row=r, column=3, value=f"=COUNTIFS({D},$A{r})").number_format = "#,##0"
        wsum.cell(row=r, column=4, value=f"=SUMIFS({J},{D},$A{r})").number_format = "#,##0"
        wsum.cell(row=r, column=5, value=f"=IF($D${tot}=0,0,D{r}/$D${tot})").number_format = "0.0%"

    # 按物料类别 × 结论（出库次数）
    r1 = r0 + 7
    cats = [c for c, _ in collections.Counter(r[2] for r in rows).most_common()]
    cats.sort(key=lambda c: -sum(r[9] or 0 for r in rows if r[2] == c))
    hdr = ["物料类别（出库次数）", None, OK, ASK, NO, SEP, "合计"]
    for c, v in enumerate(hdr, 1):
        cell = wsum.cell(row=r1, column=c, value=v)
        cell.fill, cell.font = HFILL, HF
    wsum.column_dimensions["G"].width = 10
    for k, cat in enumerate(cats, 1):
        r = r1 + k
        wsum.cell(row=r, column=1, value=cat)
        for c, res in zip("CDEF", (OK, ASK, NO, SEP)):
            wsum[f"{c}{r}"] = f'=SUMIFS({J},{C},$A{r},{D},"{res}")'
            wsum[f"{c}{r}"].number_format = "#,##0"
        wsum[f"G{r}"] = f"=SUM(C{r}:F{r})"
        wsum[f"G{r}"].number_format = "#,##0"
    wsum.freeze_panes = "A2"
    for r in range(2, tot):
        wsum.cell(row=r, column=6).alignment = WRAP

    wb.calculation.fullCalcOnLoad = True
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, f"天车可运物料清单_{datetime.date.today():%Y%m%d}.xlsx")
    tmp = out + ".tmp.xlsx"
    wb.save(tmp)
    os.replace(tmp, out)

    # 控制台：和汇总表公式同口径的数字，核对用
    total = sum(r[9] or 0 for r in rows)
    print(os.path.normpath(out))
    print("料号", n, "出库次数", total)
    for res, typ in ORDER:
        sel = [r for r in rows if r[3] == res and r[4] == typ]
        o = sum(r[9] or 0 for r in sel)
        print(f"  {res} | {typ}: 料号 {len(sel)}  出库 {o}  {o / total * 100:.1f}%")
    for res in (OK, ASK, NO, SEP):
        sel = [r for r in rows if r[3] == res]
        o = sum(r[9] or 0 for r in sel)
        print(f"  = {res}: 料号 {len(sel)}  出库 {o}  {o / total * 100:.1f}%")


if __name__ == "__main__":
    main()
