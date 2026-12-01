# -*- coding: utf-8 -*-
"""平安理财投资京东ABS深度分析（2024-2026）。

口径：
- 数据源：2024/2025/2026 三本发行台账总表。
- 平安理财含 2024 年旧称"平银理财"。
- 标准口径：仅上交所/深交所/银行间，剔除中保登及非标；全口径含非标。
- 金额单位亿元，指标为认购份额（最终获配）。
"""
import csv
import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from abs_common import normalize_investor_name  # noqa: E402

FILES = {
    2024: os.path.join(ROOT, "deliverables/ledger/01_source/2024年ABS发行台账.xlsx"),
    2025: os.path.join(ROOT, "deliverables/ledger/01_source/2025年ABS发行台账.xlsx"),
    2026: os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1127-定稿.xlsx"),
}
VENUES = ("上交所", "深交所", "银行间")
PA = {"平安理财", "平银理财"}
WM_EXCLUDE = {"员工理财", "理财定制"}
CUT_2025 = datetime(2025, 11, 27)


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=v)
    return v if isinstance(v, datetime) else None


def series_of(name):
    s = re.sub(r"^\d{2,4}", "", str(name).strip())
    if s.startswith("平银理财-"):
        s = s.split("-", 1)[1]
    m = re.match(r"([\u4e00-\u9fa5]{2})", s)
    return m.group(1) if m else s[:2]


def load():
    rows_out = []
    market = defaultdict(lambda: defaultdict(float))   # year -> venue -> amt
    market_asset = defaultdict(lambda: defaultdict(float))  # year -> asset -> amt
    market_sp = defaultdict(float)                      # 2025 same-period total
    wm_total = defaultdict(float)                       # year -> 理财子 amt
    wm_by_inst = defaultdict(lambda: defaultdict(float))
    for year, path in FILES.items():
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        rows = list(ws.iter_rows(values_only=True))
        hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
        idx = {h: i for i, h in enumerate(hdr)}
        for r in rows[1:]:
            d = to_date(r[idx["簿记时间"]])
            if not d:
                continue
            venue = str(r[idx["发行场所"]] or "").strip() if "发行场所" in idx else ""
            inst = normalize_investor_name(str(r[idx["认购机构"]] or "").strip())
            try:
                amt = float(r[idx["认购份额"]] or 0)
            except (TypeError, ValueError):
                amt = 0.0
            standard = venue in VENUES
            if standard:
                market[year][venue] += amt
                market_asset[year][str(r[idx["资产类型"]] or "").strip()] += amt
                if year == 2025 and d <= CUT_2025:
                    market_sp["total"] += amt
                if "理财" in inst and inst not in WM_EXCLUDE:
                    wm_total[year] += amt
                    wm_by_inst[year][inst] += amt
            if inst in PA:
                rows_out.append({
                    "年份": year, "簿记日": d.strftime("%Y-%m-%d"), "月份": d.month,
                    "项目": str(r[idx["项目名称"]] or "").strip(),
                    "系列": series_of(r[idx["项目名称"]]),
                    "资产类型": str(r[idx["资产类型"]] or "").strip(),
                    "场所": venue or "未标注",
                    "分层": str(r[idx["分层情况"]] or "").strip(),
                    "期限": str(r[idx["期限"]] or "").strip(),
                    "规模": float(r[idx["规模"]] or 0),
                    "获配": amt,
                    "标准口径": standard,
                })
    return rows_out, market, market_asset, market_sp, wm_total, wm_by_inst


def agg(rows, key):
    d = defaultdict(float)
    for r in rows:
        d[r[key]] += r["获配"]
    return dict(sorted(d.items(), key=lambda x: -x[1]))


def main():
    rows, market, market_asset, market_sp, wm_total, wm_by_inst = load()

    with open(os.path.join(BASE, "明细.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    def year_rows(y, standard=None, cut=None):
        out = [r for r in rows if r["年份"] == y]
        if standard is not None:
            out = [r for r in out if r["标准口径"] == standard]
        if cut:
            out = [r for r in out if r["簿记日"] <= cut]
        return out

    def total(rs):
        return round(sum(r["获配"] for r in rs), 4)

    def proj_count(rs):
        return len({r["项目"] for r in rs})

    summary = {}
    for y in (2024, 2025, 2026):
        rs = year_rows(y)
        summary[str(y)] = {
            "全口径获配": total(rs),
            "项目数": proj_count(rs),
            "笔数": len(rs),
            "标准口径获配": total([r for r in rs if r["标准口径"]]),
            "标准口径项目数": proj_count([r for r in rs if r["标准口径"]]),
            "市场总获配": round(sum(market[y].values()), 4),
            "理财子总获配": round(wm_total[y], 4),
        }
        s = summary[str(y)]
        s["全市场占比"] = round(s["标准口径获配"] / s["市场总获配"] * 100, 2) if s["市场总获配"] else None
        s["理财子内占比"] = round(s["标准口径获配"] / s["理财子总获配"] * 100, 2) if s["理财子总获配"] else None
        ranked = sorted(wm_by_inst[y].items(), key=lambda x: -x[1])
        s["理财子排名"] = next((i for i, (k, _) in enumerate(ranked, 1) if k == "平安理财"), None)

    # 同期（2025-01-01 至 2025-11-27 vs 2026 YTD）
    rs25sp = year_rows(2025, cut="2025-11-27")
    rs26 = year_rows(2026)
    summary["同期对比"] = {
        "2025同期全口径": total(rs25sp),
        "2025同期标准": total([r for r in rs25sp if r["标准口径"]]),
        "2026全口径": total(rs26),
        "2026标准": total([r for r in rs26 if r["标准口径"]]),
        "2025同期市场": round(market_sp["total"], 4),
        "2026市场": round(sum(market[2026].values()), 4),
    }

    # 分场所
    summary["分场所"] = {}
    for y in (2025, 2026):
        rs = [r for r in year_rows(y) if r["标准口径"]]
        summary["分场所"][str(y)] = {v: round(sum(r["获配"] for r in rs if r["场所"] == v), 4) for v in VENUES}

    # 资产类型
    summary["资产类型"] = {str(y): {k: round(v, 4) for k, v in agg(year_rows(y), "资产类型").items()} for y in (2024, 2025, 2026)}
    summary["资产类型_标准"] = {str(y): {k: round(v, 4) for k, v in agg([r for r in year_rows(y) if r["标准口径"]], "资产类型").items()} for y in (2025, 2026)}

    # 分层
    summary["分层"] = {str(y): {k: round(v, 4) for k, v in agg(year_rows(y), "分层").items()} for y in (2024, 2025, 2026)}

    # 系列
    summary["系列"] = {str(y): {k: round(v, 4) for k, v in agg(year_rows(y), "系列").items()} for y in (2024, 2025, 2026)}

    # 月度
    summary["月度"] = {}
    for y in (2025, 2026):
        m = defaultdict(float)
        for r in year_rows(y):
            m[r["月份"]] += r["获配"]
        summary["月度"][str(y)] = {str(k): round(v, 4) for k, v in sorted(m.items())}

    # 单项目金额分布
    proj = defaultdict(float)
    for r in rs26:
        proj[r["项目"]] += r["获配"]
    sizes = sorted(proj.values(), reverse=True)
    summary["2026项目金额"] = {
        "项目数": len(sizes),
        "平均单项目": round(sum(sizes) / len(sizes), 4),
        "中位数": round(sizes[len(sizes) // 2], 4),
        "最大": round(sizes[0], 4),
        "最小": round(sizes[-1], 4),
        "前5大项目占比": round(sum(sizes[:5]) / sum(sizes) * 100, 2),
    }
    proj25 = defaultdict(float)
    for r in [x for x in year_rows(2025) if x["标准口径"]]:
        proj25[r["项目"]] += r["获配"]
    s25 = sorted(proj25.values(), reverse=True)
    summary["2025项目金额"] = {
        "项目数": len(s25),
        "平均单项目": round(sum(s25) / len(s25), 4),
        "中位数": round(s25[len(s25) // 2], 4),
        "最大": round(s25[0], 4),
    }

    # 市场品种份额（标准口径）
    summary["品种市场份额"] = {}
    for y in (2025, 2026):
        pa_asset = defaultdict(float)
        for r in [x for x in year_rows(y) if x["标准口径"]]:
            pa_asset[r["资产类型"]] += r["获配"]
        summary["品种市场份额"][str(y)] = {
            a: {"平安理财": round(v, 4), "市场": round(market_asset[y].get(a, 0), 4),
                "份额": round(v / market_asset[y][a] * 100, 2) if market_asset[y].get(a) else None}
            for a, v in sorted(pa_asset.items(), key=lambda x: -x[1])
        }

    # 理财子同期对比
    peer25 = defaultdict(float)
    peer26 = defaultdict(float)
    wb25 = openpyxl.load_workbook(FILES[2025], read_only=True, data_only=True)
    ws = wb25[wb25.sheetnames[0]]
    rows25 = list(ws.iter_rows(values_only=True))
    hdr = [str(x).strip() if x is not None else "" for x in rows25[0]]
    idx = {h: i for i, h in enumerate(hdr)}
    for r in rows25[1:]:
        v = str(r[idx["发行场所"]] or "").strip()
        if v not in VENUES:
            continue
        d = to_date(r[idx["簿记时间"]])
        if not d or d > CUT_2025:
            continue
        inst = normalize_investor_name(str(r[idx["认购机构"]] or "").strip())
        if "理财" in inst and inst not in WM_EXCLUDE:
            peer25[inst] += float(r[idx["认购份额"]] or 0)
    for inst, a in wm_by_inst[2026].items():
        peer26[inst] = a
    peers = []
    for inst in set(peer25) | set(peer26):
        a, b = peer25.get(inst, 0), peer26.get(inst, 0)
        peers.append({"理财子": inst, "2025同期": round(a, 4), "2026": round(b, 4),
                      "增速": round((b / a - 1) * 100, 1) if a else None})
    peers.sort(key=lambda x: -x["2026"])
    summary["理财子同期对比"] = peers

    with open(os.path.join(BASE, "汇总.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(json.dumps({k: summary[k] for k in ("2024", "2025", "2026", "同期对比", "分场所", "2026项目金额", "2025项目金额")},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
