# -*- coding: utf-8 -*-
"""2026Q4 vs 2026Q3 资方结构变化。

口径：
- 数据源：2026年ABS发行台账-1204-定稿（簿记日 2026-01-08 至 2026-12-04）。
- 发行场所仅取上交所、深交所、银行间，剔除中保登及各类非标；资产类型不限制。
- 季度按簿记日归属；Q4 为 10-01 至 12-04 的部分季度。
- 指标为认购份额（亿元），同一机构多项目、多分层累加。
- 机构类型沿用 20261205_全资产资方结构对比/分类.py 的九类划分。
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
sys.path.insert(0, os.path.join(ROOT, "deliverables/analysis/20261205_全资产资方结构对比"))
from abs_common import normalize_investor_name  # noqa: E402
from 分类 import classify  # noqa: E402

LEDGER = os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1204-定稿.xlsx")
VENUES = ("上交所", "深交所", "银行间")
TYPES = ["银行", "理财子", "公募基金", "保险类", "券商自营", "券商资管/投顾/财富", "私募基金", "信托自持", "其他类"]
QUARTERS = ["Q3", "Q4"]


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=v)
    return v if isinstance(v, datetime) else None


def load():
    by_type = defaultdict(lambda: defaultdict(float))
    by_asset = defaultdict(lambda: defaultdict(float))
    by_asset_type = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    by_venue = defaultdict(lambda: defaultdict(float))
    inst = defaultdict(lambda: defaultdict(float))
    periods = defaultdict(set)
    for r in _rows():
        venue, d, name, amt, asset, proj = r
        q = f"Q{(d.month - 1) // 3 + 1}"
        if q not in QUARTERS:
            continue
        typ = classify(name)
        by_type[q][typ] += amt
        by_asset[q][asset] += amt
        by_asset_type[asset][q][typ] += amt
        by_venue[q][venue] += amt
        inst[name][q] += amt
        periods[q].add((proj, d.strftime("%Y-%m-%d")))
    return by_type, by_asset, by_asset_type, by_venue, inst, periods


def _rows():
    wb = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)
    ws = wb["总表"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
    idx = {h: i for i, h in enumerate(hdr)}
    for r in rows[1:]:
        venue = str(r[idx["发行场所"]] or "").strip()
        if venue not in VENUES:
            continue
        d = to_date(r[idx["簿记时间"]])
        if not d:
            continue
        name = normalize_investor_name(str(r[idx["认购机构"]] or "").strip())
        v = r[idx["认购份额"]]
        try:
            amt = float(v or 0)
        except (TypeError, ValueError):
            amt = 0.0
        yield venue, d, name, amt, str(r[idx["资产类型"]] or "").strip(), str(r[idx["项目名称"]] or "").strip()


def main():
    by_type, by_asset, by_asset_type, by_venue, inst, periods = load()
    tot = {q: sum(by_type[q].values()) for q in QUARTERS}

    rows = []
    for t in TYPES:
        a, b = by_type["Q3"][t], by_type["Q4"][t]
        rows.append({
            "机构类型": t,
            "Q3(亿元)": round(a, 4), "Q3占比": round(a / tot["Q3"] * 100, 2),
            "Q4(亿元)": round(b, 4), "Q4占比": round(b / tot["Q4"] * 100, 2),
            "占比变化(pp)": round((b / tot["Q4"] - a / tot["Q3"]) * 100, 2),
            "规模变化(亿元)": round(b - a, 4),
            "规模增速": round((b / a - 1) * 100, 1) if a else None,
        })
    rows.sort(key=lambda x: -x["Q4(亿元)"])
    _write("机构类型对比.csv", rows)

    # 券商系合并
    br = []
    for q in QUARTERS:
        s = by_type[q]["券商自营"] + by_type[q]["券商资管/投顾/财富"]
        br.append({"季度": q, "券商系合计": round(s, 4), "占比": round(s / tot[q] * 100, 2)})
    _write("券商系合并.csv", br)

    arows = []
    for asset in sorted(set(by_asset["Q3"]) | set(by_asset["Q4"]), key=lambda a: -(by_asset["Q3"][a] + by_asset["Q4"][a])):
        a, b = by_asset["Q3"][asset], by_asset["Q4"][asset]
        if a + b < 0.5:
            continue
        row = {"资产类型": asset, "Q3合计": round(a, 2), "Q4合计": round(b, 2), "变化": round(b - a, 2)}
        for t in TYPES:
            row[f"Q3_{t}"] = round(by_asset_type[asset]["Q3"][t], 2)
            row[f"Q4_{t}"] = round(by_asset_type[asset]["Q4"][t], 2)
        arows.append(row)
    _write("资产类型交叉.csv", arows)

    vrows = [{"场所": v, "Q3": round(by_venue["Q3"][v], 2), "Q4": round(by_venue["Q4"][v], 2)} for v in VENUES]
    _write("场所对比.csv", vrows)

    irows = []
    for name in sorted(inst, key=lambda n: -(inst[n]["Q3"] + inst[n]["Q4"])):
        a, b = inst[name]["Q3"], inst[name]["Q4"]
        if a + b < 0.3:
            continue
        irows.append({"机构": name, "类型": classify(name), "Q3": round(a, 4), "Q4": round(b, 4),
                      "变化": round(b - a, 4)})
    _write("机构明细.csv", irows)

    print(f"Q3 {tot['Q3']:.2f} 亿 / {len(periods['Q3'])} 期次；Q4 {tot['Q4']:.2f} 亿 / {len(periods['Q4'])} 期次（{(tot['Q4']/tot['Q3']-1)*100:+.1f}%）")
    print(f"{'类型':<16}{'Q3':>8}{'占比':>8}{'Q4':>8}{'占比':>8}{'pp':>8}{'增速':>9}")
    for r in rows:
        g = f"{r['规模增速']:+.1f}%" if r["规模增速"] is not None else "-"
        print(f"{r['机构类型']:<16}{r['Q3(亿元)']:>8.2f}{r['Q3占比']:>7.2f}%{r['Q4(亿元)']:>8.2f}{r['Q4占比']:>7.2f}%{r['占比变化(pp)']:>+8.2f}{g:>9}")
    print("券商系:", br)


def _write(name, rows):
    with open(os.path.join(BASE, name), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
