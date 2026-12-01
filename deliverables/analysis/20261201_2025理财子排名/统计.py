# -*- coding: utf-8 -*-
"""2025年理财子中标份额排名（分场所 + 三场所合并），口径与2026年统计一致。

口径：
1. 数据源：2025年ABS发行台账（簿记时间 2025-01-02 至 2025-12-30）。
2. 仅统计上交所、深交所、银行间，剔除中保登及各类非标。
3. 中标份额取"认购份额"（亿元），同一机构多项目、多分层累加。
4. 理财子：机构名含"理财"，排除"员工理财"（京东内部员工理财产品）和"理财定制"
   （未具名的定制理财占位，2025年1笔0.5亿元）；名称经 abs_common.normalize_investor_name 归一。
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

LEDGER = os.path.join(ROOT, "deliverables/ledger/01_source/2025年ABS发行台账.xlsx")
VENUES = ["银行间", "上交所", "深交所"]
EXCLUDE = {"员工理财", "理财定制"}


def load():
    wb = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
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

    # 分场所明细
    detail = []
    for v in VENUES:
        s = sum(wm[v].values())
        for i, (name, amt) in enumerate(sorted(wm[v].items(), key=lambda x: -x[1]), 1):
            detail.append({
                "场所": v, "排名": i, "理财子": name,
                "中标份额(亿元)": round(amt, 4),
                "占该场所全部获配": round(amt / total[v] * 100, 2),
                "占该场所理财子": round(amt / s * 100, 2),
                "涉及项目数": len(proj[v][name]),
            })
        detail.append({"场所": v, "排名": "", "理财子": "理财子合计",
                       "中标份额(亿元)": round(s, 4),
                       "占该场所全部获配": round(s / total[v] * 100, 2),
                       "占该场所理财子": 100.0, "涉及项目数": ""})
        detail.append({"场所": v, "排名": "", "理财子": "该场所全部机构合计",
                       "中标份额(亿元)": round(total[v], 4),
                       "占该场所全部获配": 100.0, "占该场所理财子": "", "涉及项目数": ""})
    with open(os.path.join(BASE, "分场所结果.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(detail[0].keys()))
        w.writeheader(); w.writerows(detail)

    # 合并排名
    amt = defaultdict(float); byv = defaultdict(lambda: defaultdict(float))
    for v in VENUES:
        for name, a in wm[v].items():
            amt[name] += a; byv[name][v] += a
    total_all = sum(total.values()); total_wm = sum(amt.values())
    combined = []
    for i, (name, a) in enumerate(sorted(amt.items(), key=lambda x: -x[1]), 1):
        combined.append({
            "排名": i, "理财子": name, "中标份额(亿元)": round(a, 4),
            "占全部机构获配": round(a / total_all * 100, 2),
            "占理财子合计": round(a / total_wm * 100, 2),
            "银行间": round(byv[name].get("银行间", 0), 4),
            "上交所": round(byv[name].get("上交所", 0), 4),
            "深交所": round(byv[name].get("深交所", 0), 4),
        })
    with open(os.path.join(BASE, "合并排名.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(combined[0].keys()))
        w.writeheader(); w.writerows(combined)

    print(f"三场所全部获配 {total_all:.2f} 亿，理财子 {total_wm:.2f} 亿（{total_wm/total_all*100:.1f}%），{len(combined)} 家")
    for v in VENUES:
        s = sum(wm[v].values())
        print(f"{v}: 全部 {total[v]:.2f}，理财子 {s:.2f}（{s/total[v]*100:.1f}%），{len(wm[v])} 家")
    for r in combined[:10]:
        print(r["排名"], r["理财子"], r["中标份额(亿元)"], r["占全部机构获配"])


if __name__ == "__main__":
    main()
