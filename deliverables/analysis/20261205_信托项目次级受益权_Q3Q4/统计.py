# -*- coding: utf-8 -*-
"""2026Q3/Q4 四家机构在“信托作为原始权益人”项目中的次级/受益权获配。

口径：
- 数据源：2026年ABS发行台账-1204-定稿（簿记日 2026-01-08 至 2026-12-04）。
- 分层仅计“次级”和“受益权”，不计中间级、优先B、优先A、优先级。
- 项目原始权益人须为信托。耘睿、东樾、启赢系列为信托通道；东裕系列原始权益人为
  京东世纪贸易，金采为保理公司项目，尚乘为汽车融资租赁项目，均剔除。
- 机构：中信建投（机构部）、中信建投（投顾）、中信建投衍生品、粤财信托。
- 金额单位亿元。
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

LEDGER = os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1204-定稿.xlsx")
TARGET = {
    "中信建投（机构部）": "建投机构部",
    "中信建投（投顾）": "建投投顾",
    "中信建投衍生品": "建投衍生品",
    "粤财信托": "粤财信托",
}
TRUST_PROJECT_PREFIX = ("耘睿", "东樾", "启赢")
TRANCHE = ("次级", "受益权")


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=v)
    return v if isinstance(v, datetime) else None


def main():
    wb = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)
    ws = wb["总表"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
    idx = {h: i for i, h in enumerate(hdr)}

    detail = []
    for r in rows[1:]:
        name = normalize_investor_name(str(r[idx["认购机构"]] or "").strip())
        if name not in TARGET:
            continue
        d = to_date(r[idx["簿记时间"]])
        if not d:
            continue
        q = f"Q{(d.month - 1) // 3 + 1}"
        if q not in ("Q3", "Q4"):
            continue
        tranche = str(r[idx["分层情况"]] or "").strip()
        if tranche not in TRANCHE:
            continue
        proj = str(r[idx["项目名称"]] or "").strip()
        is_trust = any(k in proj for k in TRUST_PROJECT_PREFIX)
        try:
            amt = float(r[idx["认购份额"]] or 0)
        except (TypeError, ValueError):
            amt = 0.0
        detail.append({
            "季度": q, "簿记日": d.strftime("%Y-%m-%d"), "机构": TARGET[name],
            "分层": tranche, "项目": proj, "资产类型": str(r[idx["资产类型"]] or ""),
            "场所": str(r[idx["发行场所"]] or ""), "获配(亿元)": round(amt, 4),
            "信托原始权益人": "是" if is_trust else "否",
        })

    with open(os.path.join(BASE, "逐笔明细.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(detail[0].keys()))
        w.writeheader(); w.writerows(detail)

    agg = defaultdict(float)
    for x in detail:
        if x["信托原始权益人"] == "是":
            agg[(x["机构"], x["季度"])] += x["获配(亿元)"]

    out = []
    for inst in TARGET.values():
        q3, q4 = agg[(inst, "Q3")], agg[(inst, "Q4")]
        out.append({"机构": inst, "Q3(亿元)": round(q3, 4), "Q4(亿元)": round(q4, 4),
                    "变化(亿元)": round(q4 - q3, 4)})
    out.append({"机构": "合计", "Q3(亿元)": round(sum(x["Q3(亿元)"] for x in out), 4),
                "Q4(亿元)": round(sum(x["Q4(亿元)"] for x in out), 4),
                "变化(亿元)": round(sum(x["变化(亿元)"] for x in out), 4)})
    with open(os.path.join(BASE, "汇总.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)

    print(f"{'机构':<10}{'Q3':>8}{'Q4':>8}{'变化':>8}")
    for x in out:
        print(f"{x['机构']:<10}{x['Q3(亿元)']:>8.2f}{x['Q4(亿元)']:>8.2f}{x['变化(亿元)']:>+8.2f}")
    print("\n纳入明细：")
    for x in detail:
        if x["信托原始权益人"] == "是":
            print(f"  {x['季度']} {x['簿记日']} {x['机构']:<6} {x['分层']:<4} {x['项目']:<22} {x['获配(亿元)']:.3f}")


if __name__ == "__main__":
    main()
