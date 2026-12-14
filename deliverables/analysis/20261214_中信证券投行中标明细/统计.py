# -*- coding: utf-8 -*-
"""中信证券（投行）中标项目明细与规模。

口径：
- 认购机构标准名 = 中信证券（投行），台账原始写法“中信证券投行”。
  不含中信证券自营、投顾、资管、财富。
- 全资产类型、全场所（含非标），按认购份额（亿元）累加。
- 2026 年台账截至 2026-12-11。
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
TARGET = "中信证券（投行）"


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=v)
    return v if isinstance(v, datetime) else None


def load():
    detail = []
    yearly = defaultdict(lambda: {"amt": 0.0, "rows": 0, "projects": set()})
    for year, path in FILES.items():
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        rows = list(ws.iter_rows(values_only=True))
        hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
        idx = {h: i for i, h in enumerate(hdr)}
        for r in rows[1:]:
            if normalize_investor_name(str(r[idx["认购机构"]] or "").strip()) != TARGET:
                continue
            d = to_date(r[idx["簿记时间"]])
            try:
                amt = float(r[idx["认购份额"]] or 0)
            except (TypeError, ValueError):
                amt = 0.0
            proj = str(r[idx["项目名称"]] or "").strip()
            venue = str(r.get("发行场所") if False else r[idx.get("发行场所", 0)] or "").strip() if "发行场所" in idx else ""
            if venue == "上交送":
                venue = "上交所"
            mgr = str(r[idx["计划管理人"]] or "").strip() if "计划管理人" in idx else ""
            rec = {
                "年份": year,
                "簿记日": d.strftime("%Y-%m-%d") if d else "",
                "项目名称": proj,
                "资产类型": str(r[idx["资产类型"]] or ""),
                "发行场所": venue,
                "分层": str(r[idx["分层情况"]] or "").strip(),
                "期限": str(r[idx["期限"]] or ""),
                "项目规模(亿元)": r[idx["规模"]],
                "获配(亿元)": round(amt, 4),
                "计划管理人": mgr,
                "联席承销商": str(r[idx["联席承销商"]] or "") if "联席承销商" in idx else "",
                "中信角色": "计划管理人" if "中信证券" in mgr else "联席主承销商",
            }
            detail.append(rec)
            y = yearly[year]
            y["amt"] += amt
            y["rows"] += 1
            y["projects"].add(proj)
    return detail, yearly


def main():
    detail, yearly = load()
    detail.sort(key=lambda x: (x["年份"], x["簿记日"]))
    fields = list(detail[0].keys())
    with open(os.path.join(BASE, "明细_全量.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(detail)

    cur = [d for d in detail if d["年份"] == 2026]
    with open(os.path.join(BASE, "明细_2026.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(cur)

    print("== 年度趋势")
    for y in (2024, 2025, 2026):
        t = yearly[y]
        print(f"  {y}: {t['amt']:.4f} 亿, {t['rows']} 笔, {len(t['projects'])} 个项目")

    total = sum(d["获配(亿元)"] for d in cur)
    print(f"\n== 2026 合计 {total:.4f} 亿元, {len(cur)} 笔")
    for key in ("资产类型", "发行场所", "分层", "中信角色"):
        agg = defaultdict(float)
        for d in cur:
            agg[d[key]] += d["获配(亿元)"]
        print(f"  按{key}: " + "、".join(f"{k} {v:.3f}" for k, v in sorted(agg.items(), key=lambda x: -x[1])))

    print("\n== 2026 逐笔")
    for d in cur:
        print(f"  {d['簿记日']} {d['项目名称']:<24}{d['资产类型']:<12}{d['发行场所']:<5}{d['分层']:<5}{d['获配(亿元)']:>6.3f}  {d['中信角色']}")


if __name__ == "__main__":
    main()
