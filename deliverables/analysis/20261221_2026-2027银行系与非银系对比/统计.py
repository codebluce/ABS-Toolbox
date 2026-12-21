# -*- coding: utf-8 -*-
"""2026 年实际 vs 2027 年预计：发行规模与银行系（含理财子）/非银系结构对比。

口径：
- 数据源：2026年ABS发行台账-1218-定稿（簿记 2026-01-08 ~ 2026-12-17）。
- 范围：交易所（上交所+深交所）+ 银行间，全资产类型；排除中保登及各类非标。
- 2026 年发行规模：按项目（项目名称+簿记日期）去重取“规模”，合计 1603.11 亿元、164 期。
- 2026 年资方结构：沿用 2026-10-16 确认口径，按最终获配（认购份额，剔除明确自持/不出表）
  计算银行系（银行+理财子，含理财公司）与非银系占比；获配合计 1602.86 亿元
  （与发行规模差 0.25 亿元，为京东自持 1 笔，成本列“不出表”）。
- 2027 年预计（用户给定）：发行规模 1180 亿元；银行系占比 30%，非银系占比 70%。
"""
import csv
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from abs_common import normalize_investor_name  # noqa: E402

LEDGER = os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1218-定稿.xlsx")
VENUES = ("上交所", "深交所", "银行间")
WM_EXCLUDE = {"员工理财", "理财定制"}


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=v)
    return v if isinstance(v, datetime) else None


def classify(name):
    if name in WM_EXCLUDE:
        return "非银系"
    if "理财" in name:
        return "银行系"
    if "银行" in name or "农商" in name:
        return "银行系"
    return "非银系"


def d2(v):
    return Decimal(str(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def pct(a, b):
    if not b:
        return Decimal(0)
    return (Decimal(str(a)) / Decimal(str(b)) * Decimal(100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def main():
    wb = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)
    ws = wb["总表"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
    idx = {h: i for i, h in enumerate(hdr)}

    proj_size = {}
    proj_venue = {}
    alloc = defaultdict(Decimal)
    excluded_self = Decimal(0)
    dates = []

    for r in rows[1:]:
        d = to_date(r[idx["簿记时间"]])
        if not d or d.year != 2026:
            continue
        dates.append(d)
        venue = str(r[idx["发行场所"]] or "").strip()
        if venue not in VENUES:
            continue
        key = (str(r[idx["项目名称"]] or "").strip(), d.strftime("%Y-%m-%d"))
        proj_venue[key] = venue
        if key not in proj_size:
            try:
                proj_size[key] = float(r[idx["规模"]] or 0)
            except (TypeError, ValueError):
                proj_size[key] = 0.0
        raw = str(r[idx["认购机构"]] or "").strip()
        cost = str(r[idx["成本"]] or "")
        try:
            a = Decimal(str(round(float(r[idx["认购份额"]] or 0), 4)))
        except (TypeError, ValueError):
            a = Decimal(0)
        if any(t in raw + cost for t in ("自持", "不出表")):
            excluded_self += a
            continue
        if not raw or a <= 0:
            continue
        alloc[classify(normalize_investor_name(raw))] += a

    issue_scale = d2(sum(proj_size.values()))
    alloc_total = d2(alloc["银行系"] + alloc["非银系"])
    bank26 = d2(alloc["银行系"])
    nonbank26 = d2(alloc["非银系"])
    bank26_pct = pct(bank26, alloc_total)
    nonbank26_pct = pct(nonbank26, alloc_total)

    scale27 = Decimal("1180")
    bank27_pct = Decimal("30")
    nonbank27_pct = Decimal("70")
    bank27 = d2(scale27 * bank27_pct / 100)
    nonbank27 = d2(scale27 * nonbank27_pct / 100)

    rows_out = [
        {"年份": "2026年（截至12月17日）", "发行规模(亿元)": float(issue_scale),
         "获配合计(亿元)": float(alloc_total), "银行系占比(%)": float(bank26_pct),
         "非银系占比(%)": float(nonbank26_pct), "银行系金额(亿元)": float(bank26),
         "非银系金额(亿元)": float(nonbank26), "项目期数": len(proj_size)},
        {"年份": "2027年（预计）", "发行规模(亿元)": float(scale27),
         "获配合计(亿元)": float(scale27), "银行系占比(%)": float(bank27_pct),
         "非银系占比(%)": float(nonbank27_pct), "银行系金额(亿元)": float(bank27),
         "非银系金额(亿元)": float(nonbank27), "项目期数": ""},
    ]
    with open(os.path.join(BASE, "对比数据.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
        w.writeheader(); w.writerows(rows_out)

    scale_chg = d2(scale27 - issue_scale)
    scale_chg_pct = pct(scale_chg, issue_scale)
    bank_amt_chg = d2(bank27 - bank26)
    bank_amt_chg_pct = pct(bank_amt_chg, bank26)
    nonbank_amt_chg = d2(nonbank27 - nonbank26)
    nonbank_amt_chg_pct = pct(nonbank_amt_chg, nonbank26)

    summary = {
        "source": os.path.relpath(LEDGER, ROOT),
        "min_book_date": min(dates).strftime("%Y-%m-%d"),
        "max_book_date": max(dates).strftime("%Y-%m-%d"),
        "projects": len(proj_size),
        "issue_scale_2026": float(issue_scale),
        "alloc_total_2026": float(alloc_total),
        "excluded_self_2026": float(excluded_self),
        "bank26": float(bank26), "nonbank26": float(nonbank26),
        "bank26_pct": float(bank26_pct), "nonbank26_pct": float(nonbank26_pct),
        "scale27": float(scale27), "bank27_pct": float(bank27_pct), "nonbank27_pct": float(nonbank27_pct),
        "bank27": float(bank27), "nonbank27": float(nonbank27),
        "scale_change": float(scale_chg), "scale_change_pct": float(scale_chg_pct),
        "bank_amt_change": float(bank_amt_chg), "bank_amt_change_pct": float(bank_amt_chg_pct),
        "nonbank_amt_change": float(nonbank_amt_chg), "nonbank_amt_change_pct": float(nonbank_amt_chg_pct),
    }
    with open(os.path.join(BASE, "对比结果.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"2026年 发行规模 {issue_scale} 亿元（{len(proj_size)} 期），获配 {alloc_total} 亿元（剔除自持 {excluded_self} 亿元）")
    print(f"  银行系 {bank26} 亿元（{bank26_pct}%），非银系 {nonbank26} 亿元（{nonbank26_pct}%）")
    print(f"2027年预计 发行规模 {scale27} 亿元：银行系 {bank27} 亿元（{bank27_pct}%），非银系 {nonbank27} 亿元（{nonbank27_pct}%）")
    print(f"发行规模变化：{scale_chg} 亿元（{scale_chg_pct}%）")
    print(f"银行系金额变化：{bank_amt_chg} 亿元（{bank_amt_chg_pct}%）；占比 {bank26_pct}% → {bank27_pct}%")
    print(f"非银系金额变化：+{nonbank_amt_chg} 亿元（+{nonbank_amt_chg_pct}%）；占比 {nonbank26_pct}% → {nonbank27_pct}%")


if __name__ == "__main__":
    main()
