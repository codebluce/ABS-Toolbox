# -*- coding: utf-8 -*-
"""2024—2026 中金公司各条线投资情况。

口径：
- 仅统计认购机构标准名以“中金公司”开头的条线：自营、投顾、资管。
- 中金财富为独立法人（中金财富证券），单列观察，不计入三个条线。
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
LINES = ["自营", "投顾", "资管"]


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=v)
    return v if isinstance(v, datetime) else None


def main():
    amt = defaultdict(lambda: defaultdict(float))
    cnt = defaultdict(lambda: defaultdict(int))
    asset = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    venue = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    tsize = defaultdict(lambda: defaultdict(float))
    quarters = defaultdict(lambda: defaultdict(float))
    wealth = defaultdict(float)
    other = defaultdict(lambda: defaultdict(float))

    for year, path in FILES.items():
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        rows = list(ws.iter_rows(values_only=True))
        hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
        idx = {h: i for i, h in enumerate(hdr)}
        for r in rows[1:]:
            raw = str(r[idx["认购机构"]] or "").strip()
            if "中金" not in raw:
                continue
            name = normalize_investor_name(raw)
            try:
                a = float(r[idx["认购份额"]] or 0)
            except (TypeError, ValueError):
                a = 0.0
            if name.startswith("中金公司"):
                line = name.replace("中金公司", "").strip("（）()") or "未标注"
                amt[line][year] += a
                cnt[line][year] += 1
                asset[line][year][str(r[idx["资产类型"]] or "")] += a
                v = str(r[idx["发行场所"]] or "").strip() if "发行场所" in idx else "未标注"
                venue[line][year][v or "未标注"] += a
                try:
                    tsize[line][year] += float(r[idx["规模"]] or 0)
                except (TypeError, ValueError):
                    pass
                d = to_date(r[idx["簿记时间"]])
                if d:
                    quarters[line][str(d.year) + "Q" + str((d.month - 1) // 3 + 1)] += a
            elif name in ("中金财富", "中金财富证券"):
                wealth[year] += a
            else:
                other[name][year] += a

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
    _write("分条线.csv", rows_out)

    total = {"条线": "三个条线合计"}
    for y in (2024, 2025, 2026):
        total[f"{y}(亿元)"] = round(sum(amt[l][y] for l in lines), 4)
        total[f"{y}笔数"] = sum(cnt[l][y] for l in lines)
    total["三年合计(亿元)"] = round(sum(total[f"{y}(亿元)"] for y in (2024, 2025, 2026)), 4)
    total["2026较2025"] = round((total["2026(亿元)"] / total["2025(亿元)"] - 1) * 100, 1)
    _write("合计.csv", [total])

    arows = []
    for line in lines:
        for y in (2024, 2025, 2026):
            for k, v in asset[line][y].items():
                arows.append({"条线": line, "年份": y, "资产类型": k, "获配(亿元)": round(v, 4)})
    _write("分资产.csv", arows)

    vrows = []
    for line in lines:
        for y in (2024, 2025, 2026):
            for k, v in venue[line][y].items():
                vrows.append({"条线": line, "年份": y, "场所": k, "获配(亿元)": round(v, 4)})
    _write("分场所.csv", vrows)

    qrows = []
    for line in lines:
        for q in sorted(quarters[line]):
            qrows.append({"条线": line, "季度": q, "获配(亿元)": round(quarters[line][q], 4)})
    _write("分季度.csv", qrows)

    print(f"{'条线':<6}{'2024':>9}{'2025':>9}{'2026':>9}{'三年合计':>10}{'26vs25':>9}")
    for r in rows_out:
        g = f"{r['2026较2025']:+.1f}%" if r["2026较2025"] is not None else "-"
        print(f"{r['条线']:<6}{r['2024(亿元)']:>9.2f}{r['2025(亿元)']:>9.2f}{r['2026(亿元)']:>9.2f}{r['三年合计(亿元)']:>10.2f}{g:>9}")
    print(f"{'合计':<6}{total['2024(亿元)']:>9.2f}{total['2025(亿元)']:>9.2f}{total['2026(亿元)']:>9.2f}{total['三年合计(亿元)']:>10.2f}{total['2026较2025']:>+8.1f}%")
    print(f"\n观察：中金财富 {wealth[2024]:.2f} / {wealth[2025]:.2f} / {wealth[2026]:.2f} 亿（不计入）")
    for n, d in other.items():
        print(f"  其他：{n} {dict(d)}")

    print("\n2026 结构：")
    for line in lines:
        ta = sum(asset[line][2026].values())
        top = sorted(asset[line][2026].items(), key=lambda x: -x[1])[:3]
        print(f"  {line} 总{ta:.2f}: " + "、".join(f"{k} {v:.2f}" for k, v in top))


def _write(name, rows):
    with open(os.path.join(BASE, name), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
