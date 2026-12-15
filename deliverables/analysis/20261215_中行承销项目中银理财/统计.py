# -*- coding: utf-8 -*-
"""2026 年中国银行任联席承销商的项目中，中银理财累计中标规模。

口径：
- 数据源：2026年ABS发行台账-1211-定稿。
- 筛选：联席承销商字段含“中行”（台账对中国银行的统一简称，全表无“中国银行”全称）。
- 统计：认购机构标准名“中银理财”的认购份额合计；同项目多分层合并。
- 资产、场所不限，按项目名称+簿记日去重识别项目。
"""
import csv
import os
import sys
from collections import defaultdict

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from abs_common import normalize_investor_name  # noqa: E402

LEDGER = os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1211-定稿.xlsx")


def main():
    wb = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)
    ws = wb["总表"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
    idx = {h: i for i, h in enumerate(hdr)}

    proj = defaultdict(lambda: {"alloc": 0.0, "bz": 0.0, "bz_assets": set(), "size": 0.0,
                                "asset": "", "venue": "", "term": "", "lead": "", "bzrows": 0})
    for r in rows[1:]:
        lead = str(r[idx["联席承销商"]] or "")
        if "中行" not in lead:
            continue
        key = (str(r[idx["项目名称"]] or "").strip(), str(r[idx["簿记时间"]])[:10])
        d = proj[key]
        d["asset"] = str(r[idx["资产类型"]] or "")
        d["venue"] = str(r[idx["发行场所"]] or "")
        d["term"] = str(r[idx["期限"]] or "")
        d["lead"] = lead
        try:
            d["size"] = float(r[idx["规模"]] or 0)
        except (TypeError, ValueError):
            pass
        try:
            a = float(r[idx["认购份额"]] or 0)
        except (TypeError, ValueError):
            a = 0.0
        d["alloc"] += a
        if normalize_investor_name(str(r[idx["认购机构"]] or "").strip()) == "中银理财":
            d["bz"] += a
            d["bzrows"] += 1

    out = []
    for (name, date), d in sorted(proj.items(), key=lambda x: x[0][1]):
        out.append({
            "簿记日": date, "项目名称": name, "资产类型": d["asset"], "场所": d["venue"],
            "期限": d["term"], "项目规模(亿元)": d["size"],
            "该项目总获配(亿元)": round(d["alloc"], 4),
            "中银理财获配(亿元)": round(d["bz"], 4),
            "占该项目": round(d["bz"] / d["alloc"] * 100, 2) if d["alloc"] else None,
            "联席承销商": d["lead"],
        })
    with open(os.path.join(BASE, "明细.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)

    total = sum(x["中银理财获配(亿元)"] for x in out)
    size = sum(x["项目规模(亿元)"] for x in out)
    alloc = sum(x["该项目总获配(亿元)"] for x in out)
    n_part = sum(1 for x in out if x["中银理财获配(亿元)"] > 0)

    # 中银理财全年总量
    year_total = 0.0
    for r in rows[1:]:
        if normalize_investor_name(str(r[idx["认购机构"]] or "").strip()) == "中银理财":
            try:
                year_total += float(r[idx["认购份额"]] or 0)
            except (TypeError, ValueError):
                pass

    print(f"中行任联席承销商的项目 {len(out)} 个，合计发行规模 {size:.2f} 亿元")
    print(f"中银理财参与其中 {n_part} 个，累计获配 {total:.4f} 亿元")
    print(f"这些项目合计获配 {alloc:.2f} 亿元，中银理财占 {total/alloc*100:.1f}%")
    print(f"中银理财 2026 全年全量获配 {year_total:.2f} 亿元，本项占 {total/year_total*100:.1f}%")
    for x in out:
        print(f"  {x['簿记日']} {x['项目名称']:<24}{x['期限']:<10}规模{x['项目规模(亿元)']:>5} "
              f"中银理财{x['中银理财获配(亿元)']:>5.2f} 占{x['占该项目'] or 0:5.1f}%")


if __name__ == "__main__":
    main()
