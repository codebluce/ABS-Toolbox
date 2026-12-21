# -*- coding: utf-8 -*-
"""2026 年交易所及银行间：银行系（含理财子）与非银系机构投资中标规模及占比。

口径（沿用用户 2026-10-16 确认口径）：
- 数据源：2026年ABS发行台账-1218-定稿（最大簿记日期 2026-12-17）。
- 时间：2026-01-01 至 2026-12-17，按簿记时间归属。
- 场所：上交所、深交所、银行间；排除中保登、平层非标、结构化非标、非标。
- 资产类型：不限（全部资产类型）。
- 金额：取“认购机构”“认购份额”（最终获配，亿元），不使用申购数据。
- 机构分类：银行系 = 银行 + 理财子（含理财公司）；其余为 非银系。
  理财子优先判断（防渝农商理财等误归银行）；员工理财、理财定制归非银；
  南海农商资管按农商行部门归银行；各类基金、券商、信托、保险、财务公司及其他关联方归非银。
- 剔除：明确自持/不出表记录（2026 年仅“京东自持”1 笔 0.25 亿元，成本列“不出表”）。
- 全部分层；保留员工理财、京东租赁等关联方。
"""
import csv
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from abs_common import normalize_investor_name  # noqa: E402

LEDGER = os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1218-定稿.xlsx")
VENUES = ("上交所", "深交所", "银行间")
WM_EXCLUDE = {"员工理财", "理财定制"}


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=v)
    return v if isinstance(v, datetime) else None


def classify(name):
    """返回 (大类, 细类)：大类为 银行系 / 非银系。"""
    if name in WM_EXCLUDE:
        return "非银系", "其他"
    if "理财" in name:
        return "银行系", "理财子"
    if "银行" in name or "农商" in name:
        return "银行系", "银行"
    return "非银系", "非银"


def d4(v):
    return Decimal(str(round(float(v), 4)))


def pct(a, b):
    if not b:
        return None
    return float((a / b * Decimal(100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def main():
    wb = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)
    ws = wb["总表"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
    idx = {h: i for i, h in enumerate(hdr)}

    amounts = defaultdict(Decimal)                     # (venue, group, sub) -> amt
    inst_amt = defaultdict(Decimal)                    # (group, sub, name) -> amt
    excluded = []
    projects = set()
    blank_rows = 0
    valid_rows = 0
    dates = []

    for excel_row, r in enumerate(rows[1:], 2):
        d = to_date(r[idx["簿记时间"]])
        if not d or d.year != 2026:
            continue
        dates.append(d)
        venue = str(r[idx["发行场所"]] or "").strip()
        if venue not in VENUES:
            continue
        raw = str(r[idx["认购机构"]] or "").strip()
        cost = str(r[idx["成本"]] or "")
        try:
            amt = d4(r[idx["认购份额"]] or 0)
        except (TypeError, ValueError):
            amt = Decimal(0)
        if any(t in raw + cost for t in ("自持", "不出表")):
            excluded.append({"Excel行号": excel_row, "簿记日期": d.strftime("%Y-%m-%d"),
                             "场所": venue, "项目名称": str(r[idx["项目名称"]] or "").strip(),
                             "原认购机构": raw, "成本": cost, "金额(亿元)": float(amt),
                             "剔除原因": "明确自持/不出表"})
            continue
        if not raw or amt <= 0:
            blank_rows += 1
            continue
        name = normalize_investor_name(raw)
        big, sub = classify(name)
        amounts[(venue, big, sub)] += amt
        inst_amt[(big, sub, name)] += amt
        valid_rows += 1
        projects.add((str(r[idx["项目名称"]] or "").strip(), d.strftime("%Y-%m-%d")))

    def sum_amt(venues, big=None, sub=None):
        s = Decimal(0)
        for (v, b, sb), a in amounts.items():
            if v in venues and (big is None or b == big) and (sub is None or sb == sub):
                s += a
        return s

    scopes = [
        ("交易所合计", ("上交所", "深交所")),
        ("其中：上交所", ("上交所",)),
        ("其中：深交所", ("深交所",)),
        ("银行间", ("银行间",)),
        ("合计（交易所+银行间）", VENUES),
    ]

    out = []
    for label, vs in scopes:
        total = sum_amt(vs)
        bank = sum_amt(vs, sub="银行")
        wm = sum_amt(vs, sub="理财子")
        bank_group = bank + wm
        nonbank = sum_amt(vs, big="非银系")
        assert total == bank_group + nonbank, (label, total, bank_group, nonbank)
        out.append({
            "范围": label,
            "全部获配(亿元)": float(total),
            "银行(亿元)": float(bank), "理财子(亿元)": float(wm),
            "银行系合计(亿元)": float(bank_group), "银行系占比(%)": pct(bank_group, total),
            "非银系(亿元)": float(nonbank), "非银系占比(%)": pct(nonbank, total),
            "银行占比(%)": pct(bank, total), "理财子占比(%)": pct(wm, total),
        })
    with open(os.path.join(BASE, "按场所汇总.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)

    total_all = sum(float(x["全部获配(亿元)"]) for x in out if x["范围"].startswith("合计"))
    inst_rows = []
    for (big, sub, name), a in sorted(inst_amt.items(), key=lambda kv: -kv[1]):
        inst_rows.append({
            "机构": name, "大类": big, "细类": sub,
            "获配(亿元)": float(a), "占全部(%)": pct(a, d4(total_all)),
        })
    with open(os.path.join(BASE, "机构明细.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(inst_rows[0].keys()))
        w.writeheader(); w.writerows(inst_rows)

    # XLSX 整理
    wb_out = openpyxl.Workbook()
    wb_out.remove(wb_out.active)
    ws1 = wb_out.create_sheet("汇总")
    ws1.append(list(out[-1].keys()))
    ws1.append(list(out[-1].values()))
    ws2 = wb_out.create_sheet("分场所")
    ws2.append(list(out[0].keys()))
    for row in out:
        ws2.append(list(row.values()))
    ws3 = wb_out.create_sheet("机构明细")
    ws3.append(list(inst_rows[0].keys()))
    for row in inst_rows:
        ws3.append(list(row.values()))
    ws4 = wb_out.create_sheet("剔除记录")
    if excluded:
        ws4.append(list(excluded[0].keys()))
        for row in excluded:
            ws4.append(list(row.values()))
    wb_out.save(os.path.join(BASE, "2026年银行系与非银系获配.xlsx"))

    result = {
        "source": os.path.relpath(LEDGER, ROOT),
        "max_book_date": max(dates).strftime("%Y-%m-%d"),
        "min_book_date": min(dates).strftime("%Y-%m-%d"),
        "projects": len(projects),
        "valid_rows": valid_rows,
        "blank_or_zero_rows": blank_rows,
        "excluded": excluded,
        "summary": out,
        "notes": [
            "场所仅取上交所、深交所、银行间，排除中保登及各类非标；资产类型不限。",
            "银行系=银行+理财子（含理财公司）；其余归非银系。",
            "理财子优先判断；员工理财、理财定制归非银；南海农商资管按农商行部门归银行。",
            "剔除明确自持/不出表记录；保留员工理财、京东租赁等关联方；全部分层。",
            "金额取认购机构对应认购份额（最终获配），不使用申购数据。",
        ],
    }
    with open(os.path.join(BASE, "统计结果.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"源：{os.path.basename(LEDGER)}，簿记日 {result['min_book_date']} ~ {result['max_book_date']}，项目 {len(projects)} 期")
    print(f"有效获配记录 {valid_rows} 行、{len(inst_amt)} 家机构；空值/零金额行 {blank_rows}；剔除自持 {len(excluded)} 笔")
    print()
    for row in out:
        print(f"{row['范围']:<20}{row['全部获配(亿元)']:>9.2f}  银行系 {row['银行系合计(亿元)']:>8.2f} ({row['银行系占比(%)']:>5.2f}%)  非银系 {row['非银系(亿元)']:>8.2f} ({row['非银系占比(%)']:>5.2f}%)")


if __name__ == "__main__":
    main()
