# -*- coding: utf-8 -*-
"""2026年 金条&白取混发（混池）资产 优先A档 发行成本区间。

口径：
- 数据源：2026年ABS发行台账-1127-定稿，簿记时间 2026-01-08 至 2026-11-27。
- 资产类型 = "金条&白取混发"（用户口径的混池）。
- 分层 = 优先A（含台账中带尾空格的"优先A "，同一档）。
- 发行成本取"成本"列（票面利率）；ALL-IN 成本为含通道费的综成本，另列。
- 同一项目多行（不同认购机构）只取一次。
"""
import csv
import os
import statistics
from collections import defaultdict

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
LEDGER = os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1127-定稿.xlsx")
ASSET = "金条&白取混发"


def main():
    wb = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)
    ws = wb["总表"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
    idx = {h: i for i, h in enumerate(hdr)}

    seen = {}
    for r in rows[1:]:
        if str(r[idx["资产类型"]] or "").strip() != ASSET:
            continue
        if str(r[idx["分层情况"]] or "").strip() != "优先A":
            continue
        key = (str(r[idx["项目名称"]]).strip(), str(r[idx["簿记时间"]])[:10])
        if key in seen:
            continue
        allin = r[idx["ALL-IN成本"]]
        seen[key] = {
            "簿记日": key[1],
            "月份": key[1][:7],
            "项目": key[0],
            "场所": str(r[idx["发行场所"]] or "").strip(),
            "期限": str(r[idx["期限"]] or "").strip(),
            "发行规模(亿元)": float(r[idx["规模"]] or 0),
            "优先A占比": float(r[idx["分层占比"]] or 0),
            "优先A发行额(亿元)": round(float(r[idx["规模"]] or 0) * float(r[idx["分层占比"]] or 0), 4),
            "票面成本": round(float(r[idx["成本"]]), 6),
            "ALL-IN成本": allin if isinstance(allin, (int, float)) else str(allin),
            "评级": str(r[idx["评级"]] or "").strip(),
        }

    recs = sorted(seen.values(), key=lambda x: x["簿记日"])
    with open(os.path.join(BASE, "明细.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(recs[0].keys()))
        w.writeheader()
        w.writerows(recs)

    costs = [r["票面成本"] for r in recs]
    wavg = sum(r["票面成本"] * r["优先A发行额(亿元)"] for r in recs) / sum(r["优先A发行额(亿元)"] for r in recs)

    print(f"样本 {len(recs)} 期，优先A发行额合计 {sum(r['优先A发行额(亿元)'] for r in recs):.2f} 亿元")
    print(f"票面成本区间 {min(costs)*100:.2f}% – {max(costs)*100:.2f}%")
    print(f"简单均值 {statistics.mean(costs)*100:.3f}%，中位数 {statistics.median(costs)*100:.3f}%，规模加权 {wavg*100:.3f}%")

    for key in ("场所", "期限", "月份"):
        print(f"--- 按{key}")
        g = defaultdict(list)
        for r in recs:
            g[r[key]].append(r["票面成本"])
        for k, v in sorted(g.items()):
            print(f"  {k:<12} n={len(v):<3} {min(v)*100:.2f}% – {max(v)*100:.2f}%  均值 {statistics.mean(v)*100:.2f}%")

    # 档位分布
    print("--- 档位分布")
    dist = defaultdict(int)
    for c in costs:
        dist[round(c * 100, 2)] += 1
    for k in sorted(dist):
        print(f"  {k:.2f}%  {dist[k]} 期")


if __name__ == "__main__":
    main()
