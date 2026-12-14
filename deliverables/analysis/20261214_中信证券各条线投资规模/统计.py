# -*- coding: utf-8 -*-
"""2024—2026 中信证券各条线累计投资规模。

口径：
- 仅统计认购机构属于“中信证券”的条线；中信建投、中信银行、中信信托、中信资管
  （中金公司）等不同法人主体单列观察项，不计入。
- 条线按台账名称后缀识别：投行、自营、投顾、资管、财富。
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
LINES = ["投行", "自营", "投顾", "资管", "财富"]


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=v)
    return v if isinstance(v, datetime) else None


def main():
    amt = defaultdict(lambda: defaultdict(float))   # line -> year -> amount
    cnt = defaultdict(lambda: defaultdict(int))
    proj = defaultdict(lambda: defaultdict(set))
    venue = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    yearly_all = defaultdict(float)
    cross = defaultdict(lambda: defaultdict(float))  # 观察项：其他中信系主体

    for year, path in FILES.items():
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        rows = list(ws.iter_rows(values_only=True))
        hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
        idx = {h: i for i, h in enumerate(hdr)}
        for r in rows[1:]:
            raw = str(r[idx["认购机构"]] or "").strip()
            if "中信" not in raw:
                continue
            name = normalize_investor_name(raw)
            try:
                a = float(r[idx["认购份额"]] or 0)
            except (TypeError, ValueError):
                a = 0.0
            if name.startswith("中信证券"):
                line = name.replace("中信证券", "").strip("（）()")
                line = line or "未标注"
                amt[line][year] += a
                cnt[line][year] += 1
                proj[line][year].add(str(r[idx["项目名称"]] or ""))
                v = str(r[idx["发行场所"]] or "").strip() if "发行场所" in idx else "未标注"
                venue[line][year][v or "未标注"] += a
                yearly_all[year] += a
            elif name in ("中信建投（投行）", "中信建投（自营）", "中信建投（投顾）", "中信建投资管",
                          "中信建投（机构部）", "中信建投衍生品"):
                cross["中信建投证券"][year] += a
            elif name == "中信银行":
                cross["中信银行"][year] += a
            elif name == "中信信托":
                cross["中信信托"][year] += a
            elif name == "中信资管":
                cross["中金公司资管（中信资管）"][year] += a

    lines = [l for l in LINES if l in amt] + [l for l in amt if l not in LINES]
    rows_out = []
    for line in lines:
        row = {"条线": line}
        for y in (2024, 2025, 2026):
            row[f"{y}(亿元)"] = round(amt[line][y], 4)
            row[f"{y}笔数"] = cnt[line][y]
        row["三年合计(亿元)"] = round(sum(amt[line][y] for y in (2024, 2025, 2026)), 4)
        row["2026较2025"] = (round((amt[line][2026] / amt[line][2025] - 1) * 100, 1)
                           if amt[line][2025] else None)
        rows_out.append(row)
    rows_out.sort(key=lambda x: -x["三年合计(亿元)"])
    with open(os.path.join(BASE, "分条线.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
        w.writeheader(); w.writerows(rows_out)

    total = {"条线": "合计"}
    for y in (2024, 2025, 2026):
        total[f"{y}(亿元)"] = round(yearly_all[y], 4)
        total[f"{y}笔数"] = sum(cnt[l][y] for l in lines)
    total["三年合计(亿元)"] = round(sum(yearly_all.values()), 4)
    total["2026较2025"] = round((yearly_all[2026] / yearly_all[2025] - 1) * 100, 1) if yearly_all[2025] else None
    with open(os.path.join(BASE, "合计.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(total.keys()))
        w.writeheader(); w.writerow(total)

    vrows = []
    for line in lines:
        for y in (2024, 2025, 2026):
            for v, a in venue[line][y].items():
                vrows.append({"条线": line, "年份": y, "场所": v, "获配(亿元)": round(a, 4)})
    with open(os.path.join(BASE, "分场所.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(vrows[0].keys()))
        w.writeheader(); w.writerows(vrows)

    crows = []
    for name, d in cross.items():
        crows.append({"主体": name, **{f"{y}(亿元)": round(d[y], 4) for y in (2024, 2025, 2026)},
                      "三年合计(亿元)": round(sum(d[y] for y in (2024, 2025, 2026)), 4)})
    crows.sort(key=lambda x: -x["三年合计(亿元)"])
    with open(os.path.join(BASE, "其他中信系主体.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(crows[0].keys()))
        w.writeheader(); w.writerows(crows)

    print(f"{'条线':<8}{'2024':>9}{'2025':>9}{'2026':>9}{'三年合计':>10}{'26vs25':>9}")
    for r in rows_out:
        g = f"{r['2026较2025']:+.1f}%" if r["2026较2025"] is not None else "-"
        print(f"{r['条线']:<8}{r['2024(亿元)']:>9.2f}{r['2025(亿元)']:>9.2f}{r['2026(亿元)']:>9.2f}{r['三年合计(亿元)']:>10.2f}{g:>9}")
    print(f"{'合计':<8}{total['2024(亿元)']:>9.2f}{total['2025(亿元)']:>9.2f}{total['2026(亿元)']:>9.2f}{total['三年合计(亿元)']:>10.2f}{total['2026较2025']:+.1f}%")
    print("\n观察项（其他中信系主体，未计入）：")
    for c in crows:
        print(f"  {c['主体']:<22}{c['2024(亿元)']:>8.2f}{c['2025(亿元)']:>8.2f}{c['2026(亿元)']:>8.2f}{c['三年合计(亿元)']:>9.2f}")


if __name__ == "__main__":
    main()
