# -*- coding: utf-8 -*-
"""28栋搬迁前呆滞料清单（11-06「先清呆滞再核」）：写 布局规划/28栋搬迁前呆滞料清单_<日期>.xlsx，给仓库逐个填处理意见。
由 warehouse_28.py 调用（数据同 模型/wh28_kd.json：范围 KY 开头的仓 + 电子类、电池类仓；单据到 2026-11-05，库存是 11-05 的即时库存）。

分级
- 呆滞一类：有库存，2025-11-01 到 2026-11-05 没出过库，也没入过库（一年没动）→ 优先评审：退供应商 / 报废 / 留样
- 呆滞二类：有库存，一年没出过库，但 2026-05-01 以后入过库 → 可能是新品备料，先问 PMC、采购
- 呆滞三类：有库存，一年没出过库，入库在 2025-11 到 2026-04 之间
- 慢动：有库存，一年里出过库，但 2026-05-01 以后没再出过
不拉价格，所以没有金额；金额要财务另外按料号补。
"""
import collections
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "布局规划", "28栋搬迁前呆滞料清单_20261106.xlsx")
HF = Font(bold=True, color="FFFFFF"); HFILL = PatternFill("solid", fgColor="2D5566")
TODO = PatternFill("solid", fgColor="FFE699"); TODOF = Font(bold=True, color="000000")
WRAP = Alignment(wrap_text=True, vertical="top")
TIERS = ["呆滞一类", "呆滞二类", "呆滞三类", "慢动"]
ADVICE = {"呆滞一类": "一年没进没出：默认不搬，退供应商 / 报废 / 留样", "呆滞二类": "近半年进过料、一直没出：默认不搬，请 PMC 先确认是不是新品备料",
          "呆滞三类": "半年以上前进过料、之后没出：默认不搬", "慢动": "出过库，但近半年没出：默认搬，减少库存或并箱，放 ACR C 区"}
CHOICES = "退供应商,报废,转样品/留样,保留搬迁,待定"


def sheet(wb, title, cols, widths, todo=(), first=False):
    ws = wb.active if first else wb.create_sheet(title)
    ws.title = title
    ws.append(cols)
    for i, c in enumerate(cols, 1):
        cell = ws.cell(row=1, column=i)
        cell.fill, cell.font = (TODO, TODOF) if c in todo else (HFILL, HF)
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(i)].width = widths[i - 1] if i - 1 < len(widths) else 12
    ws.freeze_panes = "D2"
    return ws


KEEP = {"保留搬迁", "待定"}            # 重核时算「要搬」的意见；没填的另算两种情形（都搬 / 都清）
DROP = {"退供应商", "报废", "转样品/留样"}


def read(path):
    """读回仓库填好的清单（两页：呆滞料、慢动料）。按表头找列，列顺序变了也行。
    返回 {料号: 意见}（没填的是 ""）和问题列表（看不懂的意见、重复料号等）。"""
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=True, data_only=True)
    got, bad = {}, []
    for ws in wb.worksheets:
        if not (ws.title.startswith("呆滞料") or ws.title.startswith("慢动料")):
            continue
        it = ws.iter_rows(values_only=True)
        head = [str(h).strip() if h is not None else "" for h in next(it)]
        if "料号" not in head or "处理意见" not in head:
            bad.append("「%s」页找不到「料号」或「处理意见」列" % ws.title)
            continue
        ic, io = head.index("料号"), head.index("处理意见")
        for n, r in enumerate(it, 2):
            code = str(r[ic]).strip() if ic < len(r) and r[ic] is not None else ""
            if not code:
                continue
            v = str(r[io]).strip() if io < len(r) and r[io] is not None else ""
            if v and v not in KEEP | DROP:
                bad.append("「%s」第 %d 行 %s 的意见「%s」不是下拉里的选项，按没填算" % (ws.title, n, code, v))
                v = ""
            if code in got and got[code] != v:
                bad.append("%s 在清单里出现两次，意见不一样（%s / %s），按后一个算" % (code, got[code] or "没填", v or "没填"))
            got[code] = v
    if not got:
        bad.append("清单里一行都没读到（是不是选错文件了）")
    return got, bad


def write(SKU, stock_class, GRP, KD):
    if os.path.exists(OUT):                     # 仓库可能正在原文件上填，不覆盖
        print("呆滞料清单已存在，不覆盖：", OUT, "（要重出用 --new-list）")
        return None
    return _write(SKU, stock_class, GRP, KD)


def renew(SKU, stock_class, GRP, KD):
    """重出空白清单：旧的改名 _旧版_<时分>.xlsx 留着"""
    import datetime
    if os.path.exists(OUT):
        old = OUT[:-5] + "_旧版_%s.xlsx" % datetime.datetime.now().strftime("%H%M")
        os.replace(OUT, old)
        print("旧清单改名：", old)
    return _write(SKU, stock_class, GRP, KD)


def _write(SKU, stock_class, GRP, KD):
    rows = collections.defaultdict(list)
    for s in SKU:
        c = stock_class(s)
        if c in TIERS:
            rows[c].append(s)
    order = list(GRP)
    key = lambda s: (order.index(s["cat"]) if s["cat"] in order else 99, s["code"])
    wb = Workbook()
    ws = sheet(wb, "说明", ["项目", "内容"], [16, 110], first=True)
    for r in [
        ("用途", "搬迁到稔田前先清呆滞料，再按留下来的料重核 28栋仓库够不够放（11-06）。"),
        ("默认（以统计为准）", "11-06 定：以这份统计为准——「呆滞料」页的料默认不搬（退供应商 / 报废 / 留样由仓库按流程办），"
                           "「慢动料」页的料默认搬，放 ACR 的 C 区。仓库、PMC、采购只需要在例外的料上填：呆滞料里还要用的选「保留搬迁」，"
                           "慢动料里不要的选退供应商 / 报废 / 转样品/留样。呆滞二类（近半年进过料）可能是新品备料，请 PMC 先看一遍。"),
        ("数据", "金蝶云星空只读导出：%s；单据到 %s，库存是 %s 的即时库存。范围同《28栋仓库分区与货位方案_20261106.xlsx》。" % (KD["scope"], KD["bills_to"], KD["inventory_at"])),
        ("分级", "；".join("%s = %s" % (t, ADVICE[t]) for t in TIERS)),
        ("没有金额", "这次没拉价格，所以没有库存金额；要按金额排先后，请财务按料号补单价。"),
        ("不良状态库存", "「其他状态库存」是金蝶里非「可用」状态的数量（来料不良、生产不良等），这部分走不良品 / 报废流程。"),
        ("填法", "「处理意见」下拉选：%s。选「保留搬迁」的料会放进 ACR 的 C 区或西侧层板，重核时算进去。" % CHOICES.replace(",", " / ")),
        ("怎么交回", "填完整份文件发回就行，文件名可以改。不要删列、不要改「料号」那一列；列的顺序挪了没关系。"
                     "没填的按上面的默认算（呆滞不搬、慢动搬）。"),
        ("重核", "收到后运行 python -X utf8 模型/warehouse_28.py --list <填好的清单>：在《28栋仓库分区与货位方案》的「容量核对」页底部加一行按清单重核的结果，"
                 "另出「清单填写情况」页（每类各填了多少、哪些意见看不懂）。"),
    ]:
        ws.append(r)
    for r in ws.iter_rows(min_row=2):
        for c in r:
            c.alignment = WRAP

    ws = sheet(wb, "按类别汇总", ["类别", "有库存料号"] + TIERS + ["在用", "呆滞合计", "呆滞占有库存料号", "有不良状态库存的料号"], [14, 10, 10, 10, 10, 10, 10, 10, 12, 14])
    for g in order:
        lst = [s for s in SKU if s["cat"] == g and s["stock"]]
        if not lst:
            continue
        c = collections.Counter(stock_class(s) for s in lst)
        dead = c["呆滞一类"] + c["呆滞二类"] + c["呆滞三类"]
        ws.append([g, len(lst)] + [c[t] for t in TIERS] + [c["在用"], dead, dead / len(lst), sum(1 for s in lst if s["qty_bad"])])
        ws.cell(row=ws.max_row, column=9).number_format = "0%"
    n = ws.max_row
    ws.append(["合计"] + ["=SUM(%s2:%s%d)" % (get_column_letter(i), get_column_letter(i), n) for i in range(2, 9)] + ["=H%d/B%d" % (n + 1, n + 1),
                                                                                                                  "=SUM(J2:J%d)" % n])
    ws.cell(row=n + 1, column=9).number_format = "0%"
    for c in ws[n + 1]:
        c.font = Font(bold=True)

    cols = ["分级", "类别", "料号", "名称", "规格", "物料属性", "单位", "可用库存", "其他状态库存", "所在仓库", "仓位（前 5）", "最近入库", "近12月入库次数",
            "建议", "处理意见", "处理人", "备注"]
    dv_cols = []
    for title, tiers in (("呆滞料（一年没出库）", TIERS[:3]), ("慢动料（近半年没出库）", TIERS[3:])):
        cc = cols if title.startswith("呆滞") else cols[:11] + ["最近出库", "近12月出库次数", "ABC", "最近入库"] + cols[13:]
        ws = sheet(wb, title, cc, [9, 9, 18, 26, 30, 7, 6, 10, 10, 14, 26, 11, 9, 9, 11, 30, 12, 10, 20],
                   todo=("处理意见", "处理人", "备注"))
        for t in tiers:
            for s in sorted(rows[t], key=key):
                base = [t, s["cat"], s["code"], s["name"], s["spec"], s["attr"], s["unit"], s["qty_ok"], s["qty_bad"], s["whs"], s["locs"]]
                mid = [s["last_in"], s["in_n"]] if title.startswith("呆滞") else [s["last_out"], s["out"], s["abc"], s["last_in"]]
                ws.append(base + mid + [ADVICE[t], None, None, None])
        last = ws.max_row
        ci = cc.index("处理意见") + 1
        for col in range(ci, ci + 3):
            for r in range(2, last + 1):
                ws.cell(row=r, column=col).fill = TODO
        dv = DataValidation(type="list", formula1='"%s"' % CHOICES, allow_blank=True)
        dv.add("%s2:%s%d" % (get_column_letter(ci), get_column_letter(ci), max(2, last)))
        ws.add_data_validation(dv)
        ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(cc)), max(1, last))
        dv_cols.append((title, last - 1))
    tmp = OUT + ".tmp.xlsx"
    wb.save(tmp)
    os.replace(tmp, OUT)
    cnt = {t: len(rows[t]) for t in TIERS}
    print("wrote", OUT, cnt)
    return cnt
