# -*- coding: utf-8 -*-
"""2025 vs 2026 投资机构类型结构对比（不限资产类型，仅限三场所）。

口径：
- 发行场所仅取上交所、深交所、银行间，剔除中保登及各类非标；资产类型不限制。
- 2026 年截至 12 月 4 日定稿台账；2025 年同时给出全年与"截至 12 月 4 日"同期两个口径。
- 指标为认购份额（亿元），同一机构多项目、多分层累加。
- 机构类型见 分类.py，共 9 类。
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
sys.path.insert(0, BASE)
from abs_common import normalize_investor_name  # noqa: E402
from 分类 import classify  # noqa: E402

FILES = {
    2025: os.path.join(ROOT, "deliverables/ledger/01_source/2025年ABS发行台账.xlsx"),
    2026: os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1204-定稿.xlsx"),
}
VENUES = ("上交所", "深交所", "银行间")
TYPES = ["银行", "理财子", "公募基金", "保险类", "券商自营", "券商资管/投顾/财富", "私募基金", "信托自持", "其他类"]
CUT_2025 = datetime(2025, 12, 4)


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=v)
    return v if isinstance(v, datetime) else None


def load():
    """返回 {口径: {类型: 金额}}，口径为 2025全年 / 2025同期 / 2026。"""
    by_type = defaultdict(lambda: defaultdict(float))
    by_asset_type = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    by_venue_type = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    inst = defaultdict(lambda: defaultdict(float))
    unknown = set()

    for year, path in FILES.items():
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        rows = list(ws.iter_rows(values_only=True))
        hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
        idx = {h: i for i, h in enumerate(hdr)}
        for r in rows[1:]:
            venue = str(r[idx["发行场所"]] or "").strip()
            if venue not in VENUES:
                continue
            d = to_date(r[idx["簿记时间"]])
            name = normalize_investor_name(str(r[idx["认购机构"]] or "").strip())
            v = r[idx["认购份额"]]
            try:
                amt = float(v or 0)
            except (TypeError, ValueError):
                amt = 0.0
            typ = classify(name)
            if typ is None:
                unknown.add(name)
                typ = "其他类"
            asset = str(r[idx["资产类型"]] or "").strip()
            buckets = [str(year)]
            if year == 2025 and d and d <= CUT_2025:
                buckets.append("2025同期")
            for b in buckets:
                by_type[b][typ] += amt
                by_asset_type[b][asset][typ] += amt
                by_venue_type[b][venue][typ] += amt
                inst[b][name] += amt
    return by_type, by_asset_type, by_venue_type, inst, unknown


def main():
    by_type, by_asset_type, by_venue_type, inst, unknown = load()
    if unknown:
        print("未分类（归入其他类）:", unknown)

    periods = ["2025", "2025同期", "2026"]
    totals = {p: sum(by_type[p].values()) for p in periods}

    rows = []
    for typ in TYPES:
        r = {"机构类型": typ}
        for p in periods:
            r[f"{p}(亿元)"] = round(by_type[p][typ], 4)
            r[f"{p}占比"] = round(by_type[p][typ] / totals[p] * 100, 2)
        r["占比变化(pp)"] = round(r["2026占比"] - r["2025同期占比"], 2)
        r["规模增速"] = round((by_type["2026"][typ] / by_type["2025同期"][typ] - 1) * 100, 1) if by_type["2025同期"][typ] else None
        rows.append(r)
    rows.sort(key=lambda x: -x["2026(亿元)"])
    with open(os.path.join(BASE, "机构类型对比.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    print(f"2025全年 {totals['2025']:.2f} 亿；2025同期 {totals['2025同期']:.2f} 亿；2026 {totals['2026']:.2f} 亿")
    print(f"{'类型':<16}{'25同期':>9}{'占比':>8}{'26':>9}{'占比':>8}{'pp':>8}{'增速':>9}")
    for r in rows:
        g = f"{r['规模增速']:+.1f}%" if r["规模增速"] is not None else "-"
        print(f"{r['机构类型']:<16}{r['2025同期(亿元)']:>9.2f}{r['2025同期占比']:>7.2f}%{r['2026(亿元)']:>9.2f}{r['2026占比']:>7.2f}%{r['占比变化(pp)']:>+8.2f}{g:>9}")

    # 资产 × 类型
    aout = []
    for asset in sorted(by_asset_type["2026"], key=lambda a: -(by_asset_type["2026"][a].values().__iter__().__length_hint__() if False else sum(by_asset_type["2026"][a].values()))):
        t26 = sum(by_asset_type["2026"][asset].values())
        t25 = sum(by_asset_type["2025同期"][asset].values())
        if t26 + t25 < 1:
            continue
        row = {"资产类型": asset, "2025同期合计": round(t25, 2), "2026合计": round(t26, 2)}
        for typ in TYPES:
            row[f"25同期_{typ}"] = round(by_asset_type["2025同期"][asset][typ], 2)
            row[f"26_{typ}"] = round(by_asset_type["2026"][asset][typ], 2)
        aout.append(row)
    with open(os.path.join(BASE, "资产类型交叉.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(aout[0].keys()))
        w.writeheader(); w.writerows(aout)

    # 场所 × 类型
    vout = []
    for v in VENUES:
        row = {"场所": v}
        for p in periods:
            row[f"{p}合计"] = round(sum(by_venue_type[p][v].values()), 2)
        for typ in TYPES:
            row[f"25同期_{typ}"] = round(by_venue_type["2025同期"][v][typ], 2)
            row[f"26_{typ}"] = round(by_venue_type["2026"][v][typ], 2)
        vout.append(row)
    with open(os.path.join(BASE, "场所类型交叉.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(vout[0].keys()))
        w.writeheader(); w.writerows(vout)

    # 机构明细
    iout = []
    for name in sorted(set(inst["2025同期"]) | set(inst["2026"]), key=lambda n: -(inst["2025同期"][n] + inst["2026"][n])):
        a, b = inst["2025同期"][name], inst["2026"][name]
        if a + b < 0.01:
            continue
        iout.append({"机构": name, "类型": classify(name), "2025同期": round(a, 4), "2026": round(b, 4),
                     "变化": round(b - a, 4)})
    with open(os.path.join(BASE, "机构明细.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(iout[0].keys()))
        w.writeheader(); w.writerows(iout)

    with open(os.path.join(BASE, "机构分类清单.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["机构类型", "机构", "2025同期", "2026"])
        for typ in TYPES:
            for r in iout:
                if r["类型"] == typ:
                    w.writerow([typ, r["机构"], r["2025同期"], r["2026"]])

    print("\n--- 场所")
    for v in VENUES:
        a = sum(by_venue_type["2025同期"][v].values()); b = sum(by_venue_type["2026"][v].values())
        print(f"  {v:<6}{a:>9.2f} → {b:>9.2f}  {(b/a-1)*100:+.1f}%")


if __name__ == "__main__":
    main()
