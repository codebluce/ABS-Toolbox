# -*- coding: utf-8 -*-
"""2026Q4 vs Q3 信托作为原始权益人的发行规模。

两个口径：
A. 京东系（本公司 ABS）：原始权益人为信托、且基础资产或权益人含"京东"，
   取自同业发行底稿（截至 2026-11-29），并补入台账 12/3 簿记的四期耘睿（40 亿）。
B. 全市场：同业发行底稿中原始权益人名称含"信托"的全部项目（截至 2026-11-29）。
季度按簿记时间归属；金额为发行规模（亿元）。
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
from peer_issuance_panel import normalize_trust_originator  # noqa: E402

PEER = os.path.join(ROOT, "deliverables/dashboards/03_source/peer_issuance/同业发行完整已录底稿_20261129.xlsx")
# 台账 12/3 簿记、同业底稿尚未收录的四期耘睿（耘睿系列原始权益人为外贸信托）
LATE = [("2026-12-03", "耘睿26-1", 10.0, "外贸信托"), ("2026-12-03", "耘睿26-2", 10.0, "外贸信托"),
        ("2026-12-03", "耘睿29-1", 10.0, "外贸信托"), ("2026-12-03", "耘睿30-3", 10.0, "外贸信托")]


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=v)
    return v if isinstance(v, datetime) else None


def main():
    wb = openpyxl.load_workbook(PEER, read_only=True, data_only=True)
    ws = wb["2026同业发行底稿"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = [str(x).strip().replace("\n", "") if x is not None else "" for x in rows[0]]
    idx = {h: i for i, h in enumerate(hdr)}

    jd = defaultdict(float); jdc = defaultdict(int); jdt = defaultdict(lambda: defaultdict(float))
    mk = defaultdict(float); mkc = defaultdict(int); mkt = defaultdict(lambda: defaultdict(float))
    for r in rows[1:]:
        d = to_date(r[idx["簿记时间"]])
        if not d:
            continue
        q = f"Q{(d.month - 1) // 3 + 1}"
        if q not in ("Q3", "Q4"):
            continue
        orig = str(r[idx["原始权益人/发起机构"]] or "").strip()
        if "信托" not in orig:
            continue
        try:
            amt = float(r[idx["规模(亿)"]] or 0)
        except (TypeError, ValueError):
            amt = 0.0
        name = normalize_trust_originator(orig)
        mk[q] += amt; mkc[q] += 1; mkt[q][name] += amt
        base = str(r[idx["基础资产"]] or "")
        if "京东" in orig or "京东" in base:
            jd[q] += amt; jdc[q] += 1; jdt[q][name] += amt

    for d, proj, amt, trust in LATE:
        jd["Q4"] += amt; jdc["Q4"] += 1; jdt["Q4"][trust] += amt

    out = []
    for scope, amt, cnt, byt in (("京东系", jd, jdc, jdt), ("全市场", mk, mkc, mkt)):
        for q in ("Q3", "Q4"):
            out.append({"口径": scope, "季度": q, "发行规模(亿元)": round(amt[q], 2), "期数": cnt[q]})
        out.append({"口径": scope, "季度": "差额(Q4-Q3)",
                    "发行规模(亿元)": round(amt["Q4"] - amt["Q3"], 2), "期数": cnt["Q4"] - cnt["Q3"]})
    with open(os.path.join(BASE, "汇总.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)

    trows = []
    for trust in sorted(set(jdt["Q3"]) | set(jdt["Q4"]), key=lambda x: -(jdt["Q3"][x] + jdt["Q4"][x])):
        trows.append({"信托": trust, "Q3": round(jdt["Q3"][trust], 2), "Q4": round(jdt["Q4"][trust], 2),
                      "差额": round(jdt["Q4"][trust] - jdt["Q3"][trust], 2)})
    with open(os.path.join(BASE, "京东系分信托.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(trows[0].keys()))
        w.writeheader(); w.writerows(trows)

    print("京东系: Q3 %.2f亿/%d期 → Q4 %.2f亿/%d期, 差 %+.2f亿 (%.1f%%)" % (
        jd["Q3"], jdc["Q3"], jd["Q4"], jdc["Q4"], jd["Q4"] - jd["Q3"], (jd["Q4"] / jd["Q3"] - 1) * 100))
    print("全市场: Q3 %.2f亿/%d期 → Q4 %.2f亿/%d期, 差 %+.2f亿 (%.1f%%)" % (
        mk["Q3"], mkc["Q3"], mk["Q4"], mkc["Q4"], mk["Q4"] - mk["Q3"], (mk["Q4"] / mk["Q3"] - 1) * 100))
    print("京东系分信托:", trows)


if __name__ == "__main__":
    main()
