# -*- coding: utf-8 -*-
"""28栋仓库规划用的金蝶数据摘要（只读）：从金蝶单据 JSON 重算出库频次和 ABC，写 模型/wh28_kd.json。

范围（2026-11-06）：只看 KY 开头的仓；电子类、电池类仓（KY / OL / LTV / 不带前缀的）也算进来。
统计期 2025-11 至 2026-10，口径同《开颜医疗器械仓库数据表_金蝶_20261106.xlsx》的「说明」页：
出库 = 生产领料、生产补料、委外领料、销售出库、其他出库、采购退料，一行分录算 1 次；ABC 按范围内出库次数累计 80% / 95%。

用法：python -X utf8 模型/wh28_kd_extract.py <kd_bills 目录> <kd_data_inventory_KY.json> <仓库数据表.xlsx>
单据和库存 JSON 是 11-05 用 kdro.py 只读拉的（会话临时目录）；仓库数据表只读，不改。
"""
import collections
import json
import os
import re
import sys

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "wh28_kd.json")
M0, M1 = "2025-11", "2026-10"

# 新仓里的类别（同类不同货主的仓合并）
GROUP = {
    "KY电子仓": "电子", "OL电子仓": "电子", "LTV电子仓": "电子", "电子仓": "电子",
    "KY电池仓": "电池", "OL电池仓": "电池", "电池仓": "电池", "电池暂存供应商仓": "电池",
    "KY线材仓": "线材", "KY塑胶仓": "塑胶", "KY硅胶仓": "硅胶", "KY五金仓": "五金",
    "KY包材仓": "包材", "KY包材仓1仓": "包材", "KY成品仓": "成品", "KY半成品仓": "半成品", "KY布料仓": "布料",
    "KY报废仓": "不良/报废/客退", "KY生产不良品仓": "不良/报废/客退", "KY客退品暂存仓": "不良/报废/客退", "KY借用仓": "借用",
}
OUT_FORMS = [("PRD_PickMtrl", "FStockId.FName", "FActualQty"), ("PRD_FeedMtrl", "FStockId.FName", "FActualQty"),
             ("SUB_PickMtrl", "FStockId.FName", "FActualQty"), ("SAL_OUTSTOCK", "FStockID.FName", "FRealQty"),
             ("STK_MisDelivery", "FStockId.FName", "FQty"), ("PUR_MRB", "FSTOCKID.FName", "FRMREALQTY")]
IN_FORMS = [("STK_InStock", "FStockId.FName"), ("PRD_INSTOCK", "FStockId.FName"), ("STK_MISCELLANEOUS", "FSTOCKID.FName"),
            ("PRD_ReturnMtrl", "FStockId.FName"), ("SAL_RETURNSTOCK", "FStockId.FName")]


def in_scope(w):
    return bool(w) and (w in GROUP or w.startswith("KY"))


def group(w):
    return GROUP.get(w, w)


def main(bills, inv_path, xlsx):
    load = lambda n: json.load(open(os.path.join(bills, n + ".json"), encoding="utf-8"))
    out = collections.Counter(); outg = collections.defaultdict(collections.Counter)
    ing = collections.Counter(); pickg = collections.Counter(); months = collections.defaultdict(set)
    outq = collections.Counter()
    for form, wf, qf in OUT_FORMS:
        for r in load(form):
            if not (M0 <= r["FDate"][:7] <= M1) or not in_scope(r[wf]):
                continue
            g, m = group(r[wf]), r["FMaterialId.FNumber"]
            out[m] += 1; outg[g][m] += 1; months[m].add(r["FDate"][:7]); outq[m] += r.get(qf) or 0
            if form == "PRD_PickMtrl":
                pickg[g] += 1
    # 最近出 / 入库日期：单据拉到 2026-11-05，统计期以后的几天也算（11 月出过库的就不算呆滞）
    last_out, last_in, in_n = {}, {}, collections.Counter()
    for form, wf, qf in OUT_FORMS:
        for r in load(form):
            if in_scope(r[wf]) and r["FDate"][:7] >= M0 and r["FDate"][:4] < "2100":
                m, d = r["FMaterialId.FNumber"], r["FDate"][:10]
                if d > last_out.get(m, ""):
                    last_out[m] = d
    for form, wf in IN_FORMS:
        for r in load(form):
            if not in_scope(r[wf]) or r["FDate"][:7] < M0 or r["FDate"][:4] >= "2100":
                continue
            m, d = r["FMaterialId.FNumber"], r["FDate"][:10]
            if d > last_in.get(m, ""):
                last_in[m] = d
            if r["FDate"][:7] <= M1:
                ing[group(r[wf])] += 1; in_n[m] += 1
    total = sum(out.values()); acc = 0; abc = {}
    for m, c in out.most_common():
        prev = acc; acc += c
        abc[m] = "A" if prev < 0.8 * total else ("B" if prev < 0.95 * total else "C")
    main_g = {m: max(((g, outg[g][m]) for g in outg if m in outg[g]), key=lambda t: t[1])[0] for m in out}

    stock = collections.defaultdict(set)
    qty_ok, qty_bad = collections.Counter(), collections.Counter()
    whs, locs, unit = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), {}
    for r in json.load(open(inv_path, encoding="utf-8")):
        w = r["FStockId.FName"]
        q = r["FBaseQty"] or 0
        if in_scope(w) and q:
            m = r["FMaterialId.FNumber"]
            stock[group(w)].add(m)
            if r["FStockStatusId.FName"] == "可用":
                qty_ok[m] += q
            else:
                qty_bad[m] += q
            whs[m][w] += q
            if r["FStockLocId.FF100001.FNumber"]:
                locs[m]["%s:%s" % (w, r["FStockLocId.FF100001.FNumber"])] += q
            unit[m] = r.get("FBaseUnitId.FName") or ""
    stock_g = {}
    for g, ms in stock.items():
        for m in ms:
            stock_g.setdefault(m, g)

    wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    rows = list(wb["物料频次"].iter_rows(values_only=True)); ix = {k: i for i, k in enumerate(rows[0])}
    info = {r[ix["料号"]]: (r[ix["名称"]] or "", r[ix["形态初判(按名称)"]] or "") for r in rows[1:]}
    info2 = {r[ix["料号"]]: (r[ix["规格"]] or "", r[ix["物料属性"]] or "") for r in rows[1:]}
    # 仓位：仓位明细里的在用仓位（范围内的仓）
    bins = collections.defaultdict(lambda: dict(bins=0, shelf=0, pallet=0, stage=0, other=0, bays=set()))
    for r in list(wb["仓位明细"].iter_rows(values_only=True))[1:]:
        if not in_scope(r[0]):
            continue
        b = bins[group(r[0])]; b["bins"] += 1
        t = r[2] or ""
        b["shelf" if t.startswith("货架") else "pallet" if t == "卡板区" else "stage" if t.startswith("暂放") else "other"] += 1
        mm = re.match(r"^([A-Za-z]*\d+)-(\d+)", str(r[1]))
        if mm:
            b["bays"].add((r[0], mm.group(1), int(mm.group(2))))

    groups = {}
    for g in sorted(set(outg) | set(stock), key=lambda g: -sum(outg[g].values())):
        prim = [m for m in outg[g] if main_g[m] == g]
        o = sum(outg[g].values())
        b = bins.get(g)
        groups[g] = dict(
            out=o, share=round(o / total, 4), pick=pickg[g], inn=ing[g], skus_out=len(outg[g]),
            A=sum(abc[m] == "A" for m in prim), B=sum(abc[m] == "B" for m in prim), C=sum(abc[m] == "C" for m in prim),
            outA=sum(c for m, c in outg[g].items() if abc[m] == "A"), outB=sum(c for m, c in outg[g].items() if abc[m] == "B"),
            outC=sum(c for m, c in outg[g].items() if abc[m] == "C"),
            stock_skus=len(stock[g]), stock_no_out=sum(m not in out for m in stock[g]),
            bins=b["bins"] if b else 0, bins_shelf=b["shelf"] if b else 0, bins_pallet=b["pallet"] if b else 0,
            bins_stage=b["stage"] if b else 0, bins_other=b["other"] if b else 0, bays=len(b["bays"]) if b else 0)
    skus = []
    for m in sorted(set(out) | set(stock_g), key=lambda m: (-out.get(m, 0), m)):    # 次数相同按料号排，每次跑结果一样
        nm, shape = info.get(m, ("", ""))
        spec, attr = info2.get(m, ("", ""))
        top = lambda c: "；".join(k for k, _ in c.most_common(5))
        skus.append([m, nm, main_g.get(m) or stock_g.get(m), out.get(m, 0), abc.get(m, "无出库"), shape,
                     len(months.get(m, ())), m in stock_g, round(outq.get(m, 0), 2),
                     last_out.get(m, ""), last_in.get(m, ""), in_n.get(m, 0), round(qty_ok.get(m, 0), 2), round(qty_bad.get(m, 0), 2),
                     unit.get(m, ""), top(whs.get(m, collections.Counter())), top(locs.get(m, collections.Counter())), spec, attr])
    data = dict(scope="KY 开头的仓 + 电子类、电池类仓（2026-11-06）", period=f"{M0} 至 {M1}", total=total,
                bills_to="2026-11-05", inventory_at="2026-11-05",
                groups=groups, sku_cols=["料号", "名称", "类别", "出库次数", "ABC", "形态初判", "出库月数", "有库存", "出库数量",
                                         "最近出库", "最近入库", "入库次数", "可用库存", "其他状态库存", "单位", "所在仓库", "仓位", "规格", "物料属性"],
                skus=skus)
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, OUT)
    print("wrote", OUT, "出库", total, "料号", len(skus), {g: (v["out"], v["A"]) for g, v in groups.items()})


if __name__ == "__main__":
    main(*sys.argv[1:4])
