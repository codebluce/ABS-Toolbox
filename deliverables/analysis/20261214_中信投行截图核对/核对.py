# -*- coding: utf-8 -*-
"""将用户提供的投资台账截图与 1211 定稿台账逐条核对。

截图 16 条，列出项目名、评级、成本（%）、认购份额（亿元）；
台账取认购机构=中信证券（投行）的全部记录。
"""
import csv
import os
import sys

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from abs_common import normalize_investor_name  # noqa: E402

LEDGER = os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1211-定稿.xlsx")

# 人工从截图录入
SHOT = [
    ("赊销白条", "东道17-3", "AAA", 1.95, 1.30),
    ("信托金条", "25东樾1秋樾（续发）", "AA+", 2.20, 0.10),
    ("信托企业主贷", "尚赢2-5", "AA+", 1.95, 0.04),
    ("信托金条", "耘睿21-2（续发）", "AAA", 1.60, 0.30),
    ("小贷企业主贷", "盛赢3-6", "AAA", 1.70, 0.26),
    ("信托金条", "耘睿21-4（续发）", "AA+", 1.85, 0.05),
    ("信托金条", "东樾3-10", "AA+", 1.70, 0.05),
    ("小贷企业主贷", "盛赢3-7", "AA+", 1.80, 0.13),
    ("赊销白条", "东裕11号叔裕", "AA+", 1.72, 0.11),
    ("金条&白取混发", "东樾4号春樾（4-1）", "AAA", 1.62, 0.25),
    ("金条&白取混发", "东樾4号夏樾（4-2）", "AAA", 1.65, 0.40),
    ("金条&白取混发", "2026东樾4号2期（东樾4-4）", "AA+", 1.85, 0.10),
    ("赊销白条", "26东裕9号一期", "AAA", 1.78, 0.40),
    ("信托企业主贷", "启赢3-5", "AAA", 1.95, 0.60),
    ("金条&白取混发", "2026东樾4号5期（东樾4-7）", "AAA", 1.90, 0.80),
    ("信托企业主贷", "启赢3-6", "AAA", 2.00, 0.50),
]


def load():
    wb = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)
    ws = wb["总表"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
    idx = {h: i for i, h in enumerate(hdr)}
    out = []
    for r in rows[1:]:
        if normalize_investor_name(str(r[idx["认购机构"]] or "").strip()) != "中信证券（投行）":
            continue
        out.append({
            "项目名称": str(r[idx["项目名称"]] or "").strip(),
            "资产类型": str(r[idx["资产类型"]] or ""),
            "评级": str(r[idx["评级"]] or ""),
            "成本%": round(float(r[idx["成本"]] or 0) * 100, 4),
            "获配": float(r[idx["认购份额"]] or 0),
            "分层": str(r[idx["分层情况"]] or "").strip(),
            "场所": str(r[idx["发行场所"]] or ""),
            "簿记日": str(r[idx["簿记时间"]])[:10],
        })
    return out


def main():
    led = load()
    ledm = {x["项目名称"]: x for x in led}
    shotm = {x[1]: x for x in SHOT}
    rows = []
    for asset, name, rating, cost, amt in SHOT:
        l = ledm.get(name)
        rows.append({
            "项目名称": name,
            "截图获配": amt, "台账获配": round(l["获配"], 4) if l else "",
            "金额差": round(l["获配"] - amt, 4) if l else "",
            "截图评级": rating, "台账评级": l["评级"] if l else "",
            "截图成本%": cost, "台账成本%": l["成本%"] if l else "",
            "结论": "一致" if l and abs(l["获配"] - amt) < 1e-9 else ("台账为整数金额" if l else "台账缺失"),
        })
    for l in led:
        if l["项目名称"] not in shotm:
            rows.append({
                "项目名称": l["项目名称"], "截图获配": "", "台账获配": round(l["获配"], 4),
                "金额差": "", "截图评级": "", "台账评级": l["评级"],
                "截图成本%": "", "台账成本%": l["成本%"],
                "结论": "仅台账有",
            })
    with open(os.path.join(BASE, "逐条核对.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    s = sum(x[4] for x in SHOT); l_total = sum(x["获配"] for x in led)
    print(f"截图 {len(SHOT)} 条 {s:.2f} 亿元；台账 {len(led)} 条 {l_total:.4f} 亿元；差 {l_total - s:+.4f}")
    print(f"共有项目金额差合计 {sum(r['金额差'] for r in rows if r['金额差'] != ''):+.4f}")
    print("仅台账有：", [l["项目名称"] for l in led if l["项目名称"] not in shotm])


if __name__ == "__main__":
    main()
