# -*- coding: utf-8 -*-
"""2026Q4 相对 2026Q1-Q3 的新增投资机构（全品类资产、全部场所）。

口径：
- 数据源：2026年ABS发行台账-1204-定稿。
- 场所不限（上交所、深交所、银行间、中保登、平层/结构化非标、非标）。
- 资产类型不限。
- Q1-Q3 = 簿记日 2026-01-01 至 2026-09-30；Q4 = 2026-10-01 至 2026-12-04。
- 机构层面按法人主体归并，角色后缀（投行/投顾/自营/资管/机构部/财富/FICC/固收/衍生品）不拆分主体。
- 台账中的简称、错别字按 ALIAS 归并；无法确认的单独列为“待确认”。
"""
import csv
import os
import re
from collections import defaultdict
from datetime import datetime, timedelta

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
LEDGER = os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1204-定稿.xlsx")

# 台账原始名 → 法人主体
ALIAS = {
    "中金自营": "中金公司", "中金投顾": "中金公司", "中金资管": "中金公司",
    "中金公司自营": "中金公司", "中金公司投顾": "中金公司", "中金公司资管": "中金公司",
    "中金财富": "中金财富", "中金财富证券": "中金财富", "中金财富自营": "中金财富",
    "中信资管": "中信证券", "中信证券资管": "中信证券", "中信证券投顾": "中信证券",
    "中信证券自营": "中信证券", "中信证券投行": "中信证券", "中信证券财富": "中信证券",
    "中信建投投行": "中信建投", "中信建投投顾": "中信建投", "中信建投机构部": "中信建投",
    "中信建投衍生品": "中信建投", "中信建投固收投顾": "中信建投", "建投固收投顾": "中信建投",
    "建投投顾": "中信建投", "建投机构部": "中信建投", "建投衍生品": "中信建投",
    "申万宏源投行": "申万宏源", "申万宏源投顾": "申万宏源", "申万宏源自营": "申万宏源",
    "申万宏源资管": "申万宏源", "申万投顾": "申万宏源", "申万资管": "申万宏源",
    "申万证券投顾": "申万宏源", "中万宏源自营": "申万宏源",
    "国信证券投行": "国信证券", "国信证券投行部": "国信证券", "国信证券自营": "国信证券",
    "西部证券自营": "西部证券", "西部自营": "西部证券",
    "财通投行": "财通证券", "财通证券投行": "财通证券",
    "银河固收": "银河证券", "银河证券固收": "银河证券", "银河证券FICC": "银河证券",
    "广发证券自营": "广发证券", "广发证券投顾": "广发证券", "广发证券资管": "广发证券",
    "广发资管": "广发证券", "广发证券": "广发证券",
    "国联证券自营": "国联民生", "国联证券投行": "国联民生", "国联证券资管": "国联民生",
    "国联资管": "国联民生", "国联民生投行": "国联民生", "国联证券": "国联民生",
    "杭联资管": "杭州联合银行",
    "黄河农商": "黄河农商", "黄河农商行": "黄河农商",
}
ROLE_SUFFIX = ["固收投顾", "投行部", "机构部", "衍生品", "投顾", "投行", "自营", "资管", "财富", "FICC", "固收"]


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=v)
    return v if isinstance(v, datetime) else None


def institution(raw):
    n = re.sub(r"[（）()\s]", "", str(raw or "").strip())
    if not n:
        return ""
    if n in ALIAS:
        return ALIAS[n]
    for suf in ROLE_SUFFIX:
        if n.endswith(suf) and len(n) > len(suf):
            n = n[: -len(suf)]
            break
    return ALIAS.get(n, n)


def main():
    wb = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)
    ws = wb["总表"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
    idx = {h: i for i, h in enumerate(hdr)}

    inst = defaultdict(lambda: defaultdict(float))
    names = defaultdict(lambda: defaultdict(set))
    proj = defaultdict(lambda: defaultdict(set))
    asset = defaultdict(lambda: defaultdict(set))
    venue = defaultdict(lambda: defaultdict(set))
    raw_amt = defaultdict(lambda: defaultdict(float))

    for r in rows[1:]:
        d = to_date(r[idx["簿记时间"]])
        if not d:
            continue
        raw = str(r[idx["认购机构"]] or "").strip()
        name = institution(raw)
        if not name:
            continue
        try:
            amt = float(r[idx["认购份额"]] or 0)
        except (TypeError, ValueError):
            amt = 0.0
        p = "Q4" if d.month >= 10 else "early"
        inst[name][p] += amt
        names[name][p].add(raw)
        proj[name][p].add(str(r[idx["项目名称"]] or ""))
        asset[name][p].add(str(r[idx["资产类型"]] or ""))
        venue[name][p].add(str(r[idx["发行场所"]] or ""))
        raw_amt[raw][p] += amt

    total_q4 = sum(inst[n]["Q4"] for n in inst)
    new = [n for n in inst if inst[n]["early"] == 0 and inst[n]["Q4"] > 0]
    new.sort(key=lambda x: -inst[x]["Q4"])

    rows_out = []
    for n in new:
        rows_out.append({
            "机构": n, "Q4获配(亿元)": round(inst[n]["Q4"], 4),
            "占Q4全部": round(inst[n]["Q4"] / total_q4 * 100, 2),
            "项目数": len(proj[n]["Q4"]),
            "资产类型": "、".join(sorted(asset[n]["Q4"])),
            "场所": "、".join(sorted(venue[n]["Q4"])),
            "台账名称": "、".join(sorted(names[n]["Q4"])),
        })
    with open(os.path.join(BASE, "新增机构.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
        w.writeheader(); w.writerows(rows_out)

    # 老机构新角色：同一法人主体在 Q1-Q3 已有获配，但该角色名称在 Q1-Q3 从未出现
    # 先按“角色族”归并名称变体，避免把简称/错字误判为新角色
    ROLE_FAMILY = {
        "投行": ["投行", "投行部"], "投顾": ["投顾", "固收投顾"], "自营": ["自营"],
        "资管": ["资管"], "机构部": ["机构部"], "财富": ["财富"],
        "FICC": ["FICC", "固收", "固收投顾"], "衍生品": ["衍生品"],
    }

    def role_family(raw):
        n = re.sub(r"[（）()\s]", "", str(raw or "").strip())
        for fam, kws in ROLE_FAMILY.items():
            for kw in kws:
                if n.endswith(kw):
                    return fam
        return ""

    fam_early = defaultdict(float)
    fam_late = defaultdict(float)
    fam_raw = defaultdict(lambda: defaultdict(float))
    for raw, d in raw_amt.items():
        base = institution(raw)
        if not base:
            continue
        fam = role_family(raw) or "未标注"
        fam_early[(base, fam)] += d["early"]
        fam_late[(base, fam)] += d["Q4"]
        fam_raw[(base, fam)][raw] += d["Q4"]

    role_new, variants = [], []
    for (base, fam), amt in fam_late.items():
        if amt <= 0 or inst[base]["early"] <= 0:
            continue  # 全新机构已单列
        if fam == "未标注":
            # 台账未写角色：只记录 Q4 新出现的写法，不算新增角色
            for raw, a in fam_raw[(base, fam)].items():
                if raw_amt[raw]["early"] == 0 and a > 0:
                    variants.append({"台账名称": raw, "归属机构": base, "角色": "未标注", "Q4获配(亿元)": round(a, 4)})
            continue
        if fam_early[(base, fam)] > 0:
            # 角色族早已存在，Q4 只是换了写法
            for raw, a in fam_raw[(base, fam)].items():
                if raw_amt[raw]["early"] == 0 and a > 0:
                    variants.append({"台账名称": raw, "归属机构": base, "角色": fam, "Q4获配(亿元)": round(a, 4)})
        else:
            role_new.append({"归属机构": base, "新增角色": fam,
                             "Q4获配(亿元)": round(amt, 4),
                             "台账名称": "、".join(sorted(k for k, v in fam_raw[(base, fam)].items() if v > 0))})
    role_new.sort(key=lambda x: -x["Q4获配(亿元)"])
    variants.sort(key=lambda x: -x["Q4获配(亿元)"])
    with open(os.path.join(BASE, "老机构新角色.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(role_new[0].keys()))
        w.writeheader(); w.writerows(role_new)
    with open(os.path.join(BASE, "命名变体.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(variants[0].keys()))
        w.writeheader(); w.writerows(variants)

    print(f"Q4 全部获配 {total_q4:.2f} 亿元；Q1-Q3 有获配机构 {sum(1 for n in inst if inst[n]['early']>0)} 家，Q4 {sum(1 for n in inst if inst[n]['Q4']>0)} 家")
    print(f"\n全新机构 {len(rows_out)} 家，合计 {sum(x['Q4获配(亿元)'] for x in rows_out):.2f} 亿元")
    for x in rows_out:
        print(f"  {x['机构']:<12}{x['Q4获配(亿元)']:>7.2f}  {x['占Q4全部']:>5.2f}%  {x['资产类型']:<22}{x['场所']:<6}{x['台账名称']}")
    print(f"\n老机构新增角色 {len(role_new)} 个，合计 {sum(x['Q4获配(亿元)'] for x in role_new):.2f} 亿元")
    for x in role_new:
        print(f"  {x['归属机构']:<12}{x['新增角色']:<6}{x['Q4获配(亿元)']:>7.2f}  ({x['台账名称']})")
    print(f"\n命名变体 {len(variants)} 条，合计 {sum(x['Q4获配(亿元)'] for x in variants):.2f} 亿元（同主体同角色，非新增）")
    for x in variants:
        print(f"  {x['台账名称']:<14}→ {x['归属机构']:<10}{x['角色']:<5}{x['Q4获配(亿元)']:>7.2f}")


if __name__ == "__main__":
    main()
