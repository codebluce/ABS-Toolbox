# -*- coding: utf-8 -*-
"""核对 2026年12月 / 2027年1月即将兑付项目与平安理财历史持仓的重叠。

口径：
1. 平安理财持仓取 2024、2025、2026 三本发行台账"总表"中认购机构=平安理财的记录，
   按项目名称汇总认购份额（同一项目多分层合并）。
2. 兑付清单以用户提供的项目简称为准，按项目系列 + 期次做名称归一化匹配。
3. 金额单位亿元。
"""
import csv
import os
import re

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
LEDGERS = [
    ("2024", os.path.join(ROOT, "deliverables/ledger/01_source/2024年ABS发行台账.xlsx")),
    ("2025", os.path.join(ROOT, "deliverables/ledger/01_source/2025年ABS发行台账.xlsx")),
    ("2026", os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1127-定稿.xlsx")),
]

PA_ALIASES = {"平安理财", "平银理财"}  # 平银理财为2024年台账中的旧称

MATURITY = [
    ("12月", "东樾1号夏樾", "25东樾1夏樾"),
    ("12月", "荟享22号4期", "荟享22-4"),
    ("12月", "耘睿20号1期", "耘睿20-1"),
    ("12月", "东樾1号秋樾", "25东樾1秋樾（续发）"),
    ("12月", "京诺1号1期", "京诺1号1期"),
    ("12月", "2025东樾2号1期", "25东樾2-1"),
    ("12月", "荟享19号2期", "荟享19-2（续发）"),
    ("12月", "荟享23号3期", "荟享23-3"),
    ("12月", "荟享19号3期", "荟享19-3（续发）"),
    ("1月", "京惠2号1期", "京惠2-1"),
    ("1月", "荟享19号4期", "荟享19-4（续发）"),
    ("1月", "荟享23号1期", "荟享23-1"),
    ("1月", "荟享23号2期", "荟享23-2"),
    ("1月", "2025东樾3号1期", "25东樾3-1"),
]


def load_positions():
    pos = {}
    meta = {}
    for year, path in LEDGERS:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        rows = list(ws.iter_rows(values_only=True))
        hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
        idx = {h: i for i, h in enumerate(hdr)}
        for r in rows[1:]:
            inst = str(r[idx["认购机构"]] or "").strip()
            if inst not in PA_ALIASES:
                continue
            proj = str(r[idx["项目名称"]] or "").strip()
            try:
                amt = float(r[idx["认购份额"]] or 0)
            except (TypeError, ValueError):
                amt = 0.0
            pos[(year, proj)] = pos.get((year, proj), 0.0) + amt
            meta[(year, proj)] = {
                "date": str(r[idx["簿记时间"]])[:10],
                "term": str(r[idx["期限"]] or ""),
                "asset": str(r[idx["资产类型"]] or ""),
                "venue": str(r[idx.get("发行场所", 0)] or ""),
                "size": r[idx["规模"]],
            }
    return pos, meta


def main():
    pos, meta = load_positions()
    out = []
    for month, label, ledger_name in MATURITY:
        hits = [(y, p, a) for (y, p), a in pos.items() if p == ledger_name]
        amt = sum(h[2] for h in hits)
        year = hits[0][0] if hits else ""
        m = meta.get((year, ledger_name), {}) if hits else {}
        out.append({
            "兑付月份": month,
            "兑付清单项目": label,
            "台账项目": ledger_name,
            "台账年份": year,
            "簿记日": m.get("date", ""),
            "期限": m.get("term", ""),
            "资产类型": m.get("asset", ""),
            "发行场所": m.get("venue", ""),
            "平安理财获配(亿元)": round(amt, 4),
            "是否重叠": "是" if hits else "否",
        })

    with open(os.path.join(BASE, "结果.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    overlap = [r for r in out if r["是否重叠"] == "是"]
    print("兑付清单项目数:", len(out))
    print("重叠项目数:", len(overlap))
    print("重叠获配合计(亿元):", round(sum(r["平安理财获配(亿元)"] for r in overlap), 4))
    for r in out:
        print(r["兑付月份"], r["兑付清单项目"], r["台账项目"], r["平安理财获配(亿元)"], r["是否重叠"])


if __name__ == "__main__":
    main()
