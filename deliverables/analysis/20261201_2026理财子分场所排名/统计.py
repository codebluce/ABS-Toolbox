# -*- coding: utf-8 -*-
"""2026年银行间/上交所/深交所理财子中标份额排名。

口径：
1. 数据源：2026年ABS发行台账-1127-定稿（簿记时间 2026-01-08 至 2026-11-27）。
2. 仅统计发行场所为上交所、深交所、银行间的项目，剔除中保登及各类非标。
3. 中标份额取"认购份额"（亿元），同一机构多项目、多分层累加。
4. 理财子识别：机构名含"理财"且不是"员工理财"（京东内部员工理财产品，非理财公司）；
   机构名称先经 abs_common.normalize_investor_name 归一（如"重庆农商理财"并入"渝农商理财"）。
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

LEDGER = os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1127-定稿.xlsx")
VENUES = ["银行间", "上交所", "深交所"]
EXCLUDE = {"员工理财"}


def load():
    wb = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)
    ws = wb["总表"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
    idx = {h: i for i, h in enumerate(hdr)}
    total = defaultdict(float)
    wm = defaultdict(lambda: defaultdict(float))
    proj = defaultdict(lambda: defaultdict(set))
    for r in rows[1:]:
        venue = str(r[idx["发行场所"]] or "").strip()
        if venue not in VENUES:
            continue
        inst = normalize_investor_name(str(r[idx["认购机构"]] or "").strip())
        try:
            amt = float(r[idx["认购份额"]] or 0)
        except (TypeError, ValueError):
            amt = 0.0
        total[venue] += amt
        if "理财" in inst and inst not in EXCLUDE:
            wm[venue][inst] += amt
            proj[venue][inst].add(str(r[idx["项目名称"]] or ""))
    return total, wm, proj


def main():
    total, wm, proj = load()
    out = []
    for v in VENUES:
        s = sum(wm[v].values())
        ranked = sorted(wm[v].items(), key=lambda x: -x[1])
        for i, (name, amt) in enumerate(ranked, 1):
            out.append({
                "场所": v,
                "排名": i,
                "理财子": name,
                "中标份额(亿元)": round(amt, 4),
                "占该场所全部获配": round(amt / total[v] * 100, 2),
                "占该场所理财子": round(amt / s * 100, 2),
                "涉及项目数": len(proj[v][name]),
            })
        out.append({
            "场所": v, "排名": "", "理财子": "理财子合计",
            "中标份额(亿元)": round(s, 4),
            "占该场所全部获配": round(s / total[v] * 100, 2),
            "占该场所理财子": 100.0, "涉及项目数": "",
        })
        out.append({
            "场所": v, "排名": "", "理财子": "该场所全部机构合计",
            "中标份额(亿元)": round(total[v], 4),
            "占该场所全部获配": 100.0, "占该场所理财子": "",
            "涉及项目数": "",
        })

    with open(os.path.join(BASE, "结果.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    for v in VENUES:
        s = sum(wm[v].values())
        print(f"{v}: 全部 {total[v]:.2f} 亿, 理财子 {s:.2f} 亿 ({s/total[v]*100:.1f}%), 家数 {len(wm[v])}")
        for i, (name, amt) in enumerate(sorted(wm[v].items(), key=lambda x: -x[1])[:5], 1):
            print(f"   {i}. {name} {amt:.3f}")


if __name__ == "__main__":
    main()
