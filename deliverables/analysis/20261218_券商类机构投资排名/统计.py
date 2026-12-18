# -*- coding: utf-8 -*-
"""2026 年、2024—2026 年券商类机构投资中标规模排名。

口径：
- 数据源：2024年ABS发行台账、2025年ABS发行台账、2026年ABS发行台账-1211-定稿。
- 全资产类型、全场所（含中保登及各类非标），按认购份额（亿元）累加。
- 券商类机构按法人主体合并各条线：如中信证券含自营/投行/投顾/资管/财富，
  中金公司含自营/投顾/资管；中金财富（独立法人）、财通资管（用户确认与财通投行分列）
  单列；东证融汇归入东北证券（资管），安信资管归入国投证券（资管）。
- 2026 年截至 2026-12-11（最新台账），为年度不完整数据。
"""
import csv
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from abs_common import normalize_investor_name  # noqa: E402

FILES = {
    2024: os.path.join(ROOT, "deliverables/ledger/01_source/2024年ABS发行台账.xlsx"),
    2025: os.path.join(ROOT, "deliverables/ledger/01_source/2025年ABS发行台账.xlsx"),
    2026: os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1211-定稿.xlsx"),
}

# 标准机构名 -> (券商法人主体, 条线)
LINE_MAP = {
    "中信证券（自营）": ("中信证券", "自营"),
    "中信证券（投行）": ("中信证券", "投行"),
    "中信证券（投顾）": ("中信证券", "投顾"),
    "中信证券（资管）": ("中信证券", "资管"),
    "中信证券（财富）": ("中信证券", "财富"),
    "中金公司（自营）": ("中金公司", "自营"),
    "中金公司（投顾）": ("中金公司", "投顾"),
    "中金公司（资管）": ("中金公司", "资管"),
    "中金财富": ("中金财富", "中金财富（含自营）"),
    "中金财富证券": ("中金财富", "中金财富（含自营）"),
    "中信建投（投顾）": ("中信建投", "投顾"),
    "中信建投（投行）": ("中信建投", "投行"),
    "中信建投衍生品": ("中信建投", "衍生品"),
    "中信建投（机构部）": ("中信建投", "机构部"),
    "中信建投资管": ("中信建投", "资管"),
    "中信建投（自营）": ("中信建投", "自营"),
    "建投固收（投顾）": ("中信建投", "投顾"),
    "国泰海通（自营）": ("国泰海通", "自营"),
    "国泰海通（投行）": ("国泰海通", "投行"),
    "国泰海通（投顾）": ("国泰海通", "投顾"),
    "国泰海通（资管）": ("国泰海通", "资管"),
    "国泰君安衍生品": ("国泰海通", "衍生品"),
    "国泰君安客需": ("国泰海通", "客需"),
    "申万宏源（自营）": ("申万宏源", "自营"),
    "申万宏源（投顾）": ("申万宏源", "投顾"),
    "申万宏源": ("申万宏源", "未标注"),
    "申万宏源资管": ("申万宏源", "资管"),
    "申万宏源（投行）": ("申万宏源", "投行"),
    "中万宏源（自营）": ("申万宏源", "自营"),
    "申万证券（投顾）": ("申万宏源", "投顾"),
    "广发证券（自营）": ("广发证券", "自营"),
    "广发证券（投行）": ("广发证券", "投行"),
    "广发证券（投顾）": ("广发证券", "投顾"),
    "广发资管": ("广发证券", "资管"),
    "广发证券": ("广发证券", "未标注"),
    "华泰资管": ("华泰证券", "资管"),
    "华泰证券（自营）": ("华泰证券", "自营"),
    "华泰代销": ("华泰证券", "代销"),
    "华泰资管（自营）": ("华泰证券", "自营"),
    "国信证券": ("国信证券", "未标注"),
    "国信证券（自营）": ("国信证券", "自营"),
    "国信证券（投行）": ("国信证券", "投行"),
    "国信证券投行部": ("国信证券", "投行"),
    "招商证券": ("招商证券", "未标注"),
    "招商证券（投行）": ("招商证券", "投行"),
    "招商证券（自营）": ("招商证券", "自营"),
    "银河证券（自营）": ("银河证券", "自营"),
    "银河证券FICC": ("银河证券", "FICC"),
    "西部证券（自营）": ("西部证券", "自营"),
    "西部证券（投行）": ("西部证券", "投行"),
    "西部资管": ("西部证券", "资管"),
    "德邦证券（自营）": ("德邦证券", "自营"),
    "信达证券（自营）": ("信达证券", "自营"),
    "信达证券（投行）": ("信达证券", "投行"),
    "信达证券（投顾）": ("信达证券", "投顾"),
    "信达资管": ("信达证券", "资管"),
    "华宝证券资管": ("华宝证券", "资管"),
    "华宝证券（自营）": ("华宝证券", "自营"),
    "华宝证券": ("华宝证券", "未标注"),
    "中泰（自营）": ("中泰证券", "自营"),
    "国联民生（资管）": ("国联民生", "资管"),
    "国联民生（投行）": ("国联民生", "投行"),
    "国联证券（自营）": ("国联民生", "自营"),
    "国联证券资管": ("国联民生", "资管"),
    "国投证券（投行）": ("国投证券", "投行"),
    "国投证券（自营）": ("国投证券", "自营"),
    "国投资管（投行）": ("国投证券", "投行"),
    "安信资管": ("国投证券", "资管"),
    "财通证券（投行）": ("财通证券", "投行"),
    "财通（自营）": ("财通证券", "自营"),
    "财通证券固收": ("财通证券", "固收"),
    "财通（投行）": ("财通证券", "投行"),
    "财通资管（投行）": ("财通资管", "投行"),
    "财通资管": ("财通资管", "未标注"),
    "兴业证券（投行）": ("兴业证券", "投行"),
    "兴业证券（自营）": ("兴业证券", "自营"),
    "兴业证券": ("兴业证券", "未标注"),
    "光大证券（投行）": ("光大证券", "投行"),
    "光大证券": ("光大证券", "未标注"),
    "平安证券（自营）": ("平安证券", "自营"),
    "平安证券（投行）": ("平安证券", "投行"),
    "首创证券": ("首创证券", "未标注"),
    "首创证券（自营）": ("首创证券", "自营"),
    "首创证券（投行）": ("首创证券", "投行"),
    "国元证券（自营）": ("国元证券", "自营"),
    "国元证券": ("国元证券", "未标注"),
    "国开证券（投行）": ("国开证券", "投行"),
    "国开证券（自营）": ("国开证券", "自营"),
    "国开证券": ("国开证券", "未标注"),
    "华兴证券（自营）": ("华兴证券", "自营"),
    "东方证券（投行）": ("东方证券", "投行"),
    "东方证券": ("东方证券", "未标注"),
    "天风证券（自营）": ("天风证券", "自营"),
    "天风证券（投行）": ("天风证券", "投行"),
    "天风资管": ("天风证券", "资管"),
    "长城证券（投行）": ("长城证券", "投行"),
    "长城证券": ("长城证券", "未标注"),
    "世纪证券": ("世纪证券", "未标注"),
    "世纪证券（投行）": ("世纪证券", "投行"),
    "东吴证券": ("东吴证券", "未标注"),
    "财达证券": ("财达证券", "未标注"),
    "财达资管": ("财达证券", "资管"),
    "东方财富证券（自营）": ("东方财富证券", "自营"),
    "华福证券（投行）": ("华福证券", "投行"),
    "国金证券资管": ("国金证券", "资管"),
    "国金证券（自营）": ("国金证券", "自营"),
    "浙商证券（自营）": ("浙商证券", "自营"),
    "国新证券资管": ("国新证券", "资管"),
    "东证融汇": ("东北证券", "资管"),
}


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=v)
    return v if isinstance(v, datetime) else None


def main():
    amt = defaultdict(lambda: defaultdict(float))          # broker -> year -> amt
    line_amt = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))  # broker -> line -> year -> amt
    total_mkt = defaultdict(float)
    unmatched = defaultdict(float)

    for year, path in FILES.items():
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        rows = list(ws.iter_rows(values_only=True))
        hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
        idx = {h: i for i, h in enumerate(hdr)}
        for r in rows[1:]:
            raw = str(r[idx["认购机构"]] or "").strip()
            if not raw:
                continue
            d = to_date(r[idx["簿记时间"]])
            if not d or d.year != year:
                continue
            try:
                a = float(r[idx["认购份额"]] or 0)
            except (TypeError, ValueError):
                a = 0.0
            total_mkt[year] += a
            name = normalize_investor_name(raw)
            hit = LINE_MAP.get(name)
            if hit:
                broker, line = hit
                amt[broker][year] += a
                line_amt[broker][line][year] += a
            elif any(k in name for k in ("证券", "投行", "自营", "投顾", "资管", "财富", "机构部", "衍生品", "FICC", "固收", "代销")):
                unmatched[name] += a

    # 排名
    brokers = list(amt.keys())
    r2026 = sorted(brokers, key=lambda b: (-amt[b][2026], -sum(amt[b].values()), b))
    r3y = sorted(brokers, key=lambda b: (-sum(amt[b][y] for y in (2024, 2025, 2026)), -amt[b][2026], b))
    rank2026 = {b: i + 1 for i, b in enumerate(r2026)}
    rank3y = {b: i + 1 for i, b in enumerate(r3y)}

    def lines_of(b):
        items = sorted(line_amt[b].items(), key=lambda kv: -sum(kv[1].values()))
        return "、".join(k for k, d in items if sum(d.values()) > 0)

    out = []
    for b in r3y:
        a24, a25, a26 = amt[b][2024], amt[b][2025], amt[b][2026]
        out.append({
            "券商机构": b,
            "2024(亿元)": round(a24, 4),
            "2025(亿元)": round(a25, 4),
            "2026(亿元)": round(a26, 4),
            "2024-2026合计(亿元)": round(a24 + a25 + a26, 4),
            "2026排名": rank2026[b],
            "三年排名": rank3y[b],
            "包含条线": lines_of(b),
        })
    with open(os.path.join(BASE, "券商机构排名.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)

    lrows = []
    for b in r3y:
        for line, d in sorted(line_amt[b].items(), key=lambda kv: -sum(kv[1].values())):
            lrows.append({
                "券商机构": b, "条线": line,
                "2024(亿元)": round(d[2024], 4), "2025(亿元)": round(d[2025], 4),
                "2026(亿元)": round(d[2026], 4),
                "三年合计(亿元)": round(sum(d.values()), 4),
            })
    with open(os.path.join(BASE, "机构条线明细.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lrows[0].keys()))
        w.writeheader(); w.writerows(lrows)

    t26 = sum(amt[b][2026] for b in brokers)
    t3 = sum(sum(amt[b].values()) for b in brokers)
    print(f"券商类机构 {len(brokers)} 家；2026 合计 {t26:.2f} 亿元，2024-2026 合计 {t3:.2f} 亿元")
    print(f"全市场（全场所全资产）2024={total_mkt[2024]:.2f} 2025={total_mkt[2025]:.2f} 2026={total_mkt[2026]:.2f}")
    print("\n2026 排名 Top 20：")
    for b in r2026[:20]:
        print(f"  {rank2026[b]:>2} {b:<10}{amt[b][2026]:>8.2f}  {lines_of(b)}")
    print("\n2024-2026 排名 Top 20：")
    for b in r3y[:20]:
        print(f"  {rank3y[b]:>2} {b:<10}{sum(amt[b].values()):>8.2f}  {lines_of(b)}")
    if unmatched:
        print("\n未归入券商类但含券商关键词的机构（需确认）：")
        for k, v in sorted(unmatched.items(), key=lambda x: -x[1]):
            print(f"  {k} {v:.2f}")


if __name__ == "__main__":
    main()
