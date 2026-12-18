# -*- coding: utf-8 -*-
"""2026 年、2024—2026 年券商类机构“优先级”投资中标规模排名。

口径：
- 数据源：2024年ABS发行台账、2025年ABS发行台账、2026年ABS发行台账-1211-定稿。
- 优先级：按公司现有优先分层口径，取台账“分层情况”为 优先A、优先级、优先A1、优先A2；
  不含优先B、中间级、次级、受益权、平层、结构化平层。
- 全资产类型、全场所（含中保登及各类非标），按认购份额（亿元）累加。
- 券商类机构按法人主体合并各条线，与 20261218_券商类机构投资排名 完全一致：
  中金财富并入中金公司，财通资管并入财通证券；东证融汇归入东北证券（资管），
  安信资管归入国投证券（资管）。
- 2026 年截至 2026-12-11（最新台账），为年度不完整数据。
"""
import csv
import importlib.util
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from abs_common import normalize_investor_name  # noqa: E402

# 复用主排名的券商条线映射，保证两套统计口径一致
_spec = importlib.util.spec_from_file_location(
    "broker_ranking_stats",
    os.path.join(ROOT, "deliverables/analysis/20261218_券商类机构投资排名/统计.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
LINE_MAP = _mod.LINE_MAP

FILES = {
    2024: os.path.join(ROOT, "deliverables/ledger/01_source/2024年ABS发行台账.xlsx"),
    2025: os.path.join(ROOT, "deliverables/ledger/01_source/2025年ABS发行台账.xlsx"),
    2026: os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1211-定稿.xlsx"),
}

PRIORITY_LAYERS = {"优先A", "优先级", "优先A1", "优先A2"}


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=v)
    return v if isinstance(v, datetime) else None


def main():
    amt = defaultdict(lambda: defaultdict(float))
    line_amt = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    layer_amt = defaultdict(lambda: defaultdict(float))
    total_mkt = defaultdict(float)
    total_pri = defaultdict(float)
    total_all = defaultdict(float)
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
            total_all[year] += a
            layer = str(r[idx["分层情况"]] or "").strip()
            if layer not in PRIORITY_LAYERS:
                continue
            total_pri[year] += a
            name = normalize_investor_name(raw)
            hit = LINE_MAP.get(name)
            if hit:
                broker, line = hit
                amt[broker][year] += a
                line_amt[broker][line][year] += a
                layer_amt[layer][year] += a
            elif any(k in name for k in ("证券", "投行", "自营", "投顾", "资管", "财富", "机构部", "衍生品", "FICC", "固收", "代销")):
                unmatched[name] += a

    brokers = list(amt.keys())
    r2026 = sorted(brokers, key=lambda b: (-amt[b][2026], -sum(amt[b].values()), b))
    r3y = sorted(brokers, key=lambda b: (-sum(amt[b].values()), -amt[b][2026], b))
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
    with open(os.path.join(BASE, "优先级券商机构排名.csv"), "w", encoding="utf-8-sig", newline="") as f:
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
    with open(os.path.join(BASE, "优先级机构条线明细.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lrows[0].keys()))
        w.writeheader(); w.writerows(lrows)

    t26 = sum(amt[b][2026] for b in brokers)
    t3 = sum(sum(amt[b].values()) for b in brokers)
    print(f"券商类机构 {len(brokers)} 家；优先级获配 2026={t26:.2f} 亿元，2024-2026={t3:.2f} 亿元")
    print(f"全市场优先级 2024={total_pri[2024]:.2f} 2025={total_pri[2025]:.2f} 2026={total_pri[2026]:.2f}，"
          f"三年={sum(total_pri.values()):.2f}")
    print(f"全市场全部 2024={total_mkt[2024]:.2f} 2025={total_mkt[2025]:.2f} 2026={total_mkt[2026]:.2f}")
    print(f"券商优先级占全市场优先级：2026={t26/total_pri[2026]*100:.2f}%，"
          f"三年={t3/sum(total_pri.values())*100:.2f}%")
    print(f"券商优先级占券商全部获配：2026={t26/279.71*100:.2f}%，三年={t3/837.08*100:.2f}%")
    print("券商优先级分层构成：", {l: {y: round(layer_amt[l][y], 2) for y in (2024, 2025, 2026)} for l in sorted(PRIORITY_LAYERS)})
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
