# -*- coding: utf-8 -*-
"""2026-12-03 簿记的耘睿系列 4 期项目（26-1、26-2、29-1、30-3）投资者中标排名。

口径：
- 数据源：2026年ABS发行台账-1204-定稿。
- 项目：本周（12/1-12/5）簿记的 4 期耘睿项目，每期 10 亿元。
- 指标：认购份额（亿元），同一投资者多分层累加；空白行（无认购份额）剔除。
- 机构名称经 abs_common.normalize_investor_name 归一。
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

LEDGER = os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1204-定稿.xlsx")
PROJECTS = ["耘睿26-1", "耘睿26-2", "耘睿29-1", "耘睿30-3"]

TYPE_MAP = {
    "易方达基金": "公募基金",
    "利曦基金": "私募基金",
    "交银理财": "理财子", "兴银理财": "理财子", "信银理财": "理财子",
    "平安理财": "理财子", "中银理财": "理财子",
    "黄河农商": "银行", "杭州联合银行": "银行",
    "建信信托": "信托",
    "中信证券（自营）": "券商自营", "中金公司（自营）": "券商自营",
    "中信建投衍生品": "券商自营", "德邦证券（自营）": "券商自营",
    "银河证券（自营）": "券商自营", "银河证券FICC": "券商自营",
    "广发证券（自营）": "券商自营", "国信证券（自营）": "券商自营",
    "国泰海通（自营）": "券商自营", "西部证券（自营）": "券商自营",
    "中金公司（投顾）": "券商投顾/资管/财富", "广发证券（投顾）": "券商投顾/资管/财富",
    "中金财富": "券商投顾/资管/财富", "中信证券（财富）": "券商投顾/资管/财富",
    "中信建投（机构部）": "券商投顾/资管/财富",
    "华泰资管": "券商投顾/资管/财富", "华宝证券资管": "券商投顾/资管/财富",
    "中金公司（资管）": "券商投顾/资管/财富",
}


def main():
    wb = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)
    ws = wb["总表"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
    idx = {h: i for i, h in enumerate(hdr)}

    per = defaultdict(lambda: defaultdict(float))
    tranche = defaultdict(lambda: defaultdict(float))
    dates = {}
    for r in rows[1:]:
        proj = str(r[idx["项目名称"]] or "").strip()
        if proj not in PROJECTS:
            continue
        dates[proj] = str(r[idx["簿记时间"]])[:10]
        inst = normalize_investor_name(str(r[idx["认购机构"]] or "").strip())
        amt = r[idx["认购份额"]]
        if not inst or amt in (None, ""):
            continue
        amt = float(amt)
        per[proj][inst] += amt
        tranche[inst][str(r[idx["分层情况"]]).strip()] += amt

    total = defaultdict(float)
    for proj in PROJECTS:
        for inst, a in per[proj].items():
            total[inst] += a
    grand = sum(total.values())

    out = []
    for i, (inst, a) in enumerate(sorted(total.items(), key=lambda x: -x[1]), 1):
        row = {"排名": i, "投资者": inst, "类型": TYPE_MAP.get(inst, "其他"),
               "合计(亿元)": round(a, 4), "占四期合计": round(a / grand * 100, 2)}
        for proj in PROJECTS:
            row[proj] = round(per[proj].get(inst, 0), 4)
        out.append(row)
    with open(os.path.join(BASE, "四期合并排名.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)

    per_out = []
    for proj in PROJECTS:
        s = sum(per[proj].values())
        for i, (inst, a) in enumerate(sorted(per[proj].items(), key=lambda x: -x[1]), 1):
            per_out.append({"项目": proj, "簿记日": dates[proj], "排名": i, "投资者": inst,
                            "类型": TYPE_MAP.get(inst, "其他"), "中标(亿元)": round(a, 4),
                            "占该项目": round(a / s * 100, 2)})
    with open(os.path.join(BASE, "单期排名.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(per_out[0].keys()))
        w.writeheader(); w.writerows(per_out)

    # 类型汇总
    by_type = defaultdict(float)
    for inst, a in total.items():
        by_type[TYPE_MAP.get(inst, "其他")] += a
    print(f"四期合计 {grand:.2f} 亿元，投资者 {len(total)} 家")
    print("--- 类型结构")
    for k, v in sorted(by_type.items(), key=lambda x: -x[1]):
        print(f"  {k:<14} {v:6.2f}  {v/grand*100:5.1f}%")
    print("--- 合并前10")
    for r in out[:10]:
        print(f"  {r['排名']:>2} {r['投资者']:<14} {r['类型']:<14} {r['合计(亿元)']:6.2f} {r['占四期合计']:5.1f}%")
    print("--- 分层")
    for inst in ("易方达基金", "中信证券（自营）"):
        print(' ', inst, dict(tranche[inst]))


if __name__ == "__main__":
    main()
