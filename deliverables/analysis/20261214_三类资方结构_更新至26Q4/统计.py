# -*- coding: utf-8 -*-
"""银行 / 理财子 / 非银 获配结构占比（25Q3、26Q2、26Q3、26Q4），口径沿用 2026-10-16 用户确认版本。

口径：
- 资产：白条（含赊销及信托白条）、金条（含信托及小贷金条）、白取、包含上述资产的混池；
  不纳入金采、保理、企业主贷等。
- 场所：上交所、深交所、银行间（2025 年"上交送"归为上交所）；排除中保登及非标。
- 分层：全部分层；保留关联方，剔除明确自持/不出表。
- 获配：取"认购机构""认购份额"两列，空白行、非正金额剔除。
- 分类：理财子及理财公司归理财类；农商行归银行；其余为非银。
- 2026 年台账截至 2026-12-11，26Q4 为部分季度。
"""
import csv
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from abs_common import normalize_investor_name  # noqa: E402

FILES = {
    2025: os.path.join(ROOT, "deliverables/ledger/01_source/2025年ABS发行台账.xlsx"),
    2026: os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1211-定稿.xlsx"),
}
PERIODS = ["25Q3", "26Q2", "26Q3", "26Q4"]
KEYMAP = {("2025", 3): "25Q3", ("2026", 2): "26Q2", ("2026", 3): "26Q3", ("2026", 4): "26Q4"}

BANKS = set("""中信银行 光大银行 南京银行 天津银行 宁夏银行 广州银行 建设银行 开泰银行 杭州联合银行
江苏银行 浙商银行 浦发银行 渤海银行 石嘴山银行 秦农商行 邮储银行 青岛农商行 青岛银行 顺德农商行
齐鲁银行 厦门国际银行 杭州银行 重庆农商银行 平安银行 恒丰银行 东莞农村商业银行 华兴银行 富民银行
重庆富民银行 徵商银行 南海农商资管 诸暨农商行 黄河农商 黄河农商行 微众银行 徽商银行 东莞农商行
长沙银行 北京银行 上海银行 宁波通商银行 中山农商行 中关村银行 昆仑银行 浦发银行重分 浦发银行北分
兴业银行 江苏银行 重庆农商银行""".split())

WM = set("""上银理财 中银理财 交银理财 信银理财 光大理财 兴银理财 北银理财 南银理财 工银理财 平安理财
建信理财 招银理财 民生理财 苏银理财 青银理财 中邮理财 华夏理财 广银理财 杭银理财 汇华理财 渝农商理财
宁银理财 渤银理财 浦银理财 恒丰理财 重庆农商理财""".split())

assert not BANKS & WM


def classify(name):
    if name in WM:
        return "理财子"
    if name in BANKS:
        return "银行"
    return "非银"


def asset_group(asset):
    if "&" in asset or "混" in asset:
        return "混池"
    if "金条" in asset:
        return "金条"
    if "白取" in asset or "取现" in asset:
        return "白取"
    if "白条" in asset:
        return "白条"
    return None


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=v)
    return v if isinstance(v, datetime) else None


def main():
    amounts = defaultdict(lambda: defaultdict(Decimal))
    periods = defaultdict(set)
    unknown = set()

    for year, path in FILES.items():
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        rows = list(ws.iter_rows(values_only=True))
        hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
        idx = {h: i for i, h in enumerate(hdr)}
        for r in rows[1:]:
            d = to_date(r[idx["簿记时间"]])
            if not d or d.year != year:
                continue
            key = KEYMAP.get((str(d.year), (d.month - 1) // 3 + 1))
            if key is None:
                continue
            asset = str(r[idx["资产类型"]] or "").strip()
            if not asset_group(asset):
                continue
            venue = str(r[idx["发行场所"]] or "").strip()
            if venue == "上交送":
                venue = "上交所"
            if venue not in ("上交所", "深交所", "银行间"):
                continue
            raw = str(r[idx["认购机构"]] or "").strip()
            cost = str(r[idx["成本"]] or "")
            if any(t in raw + cost for t in ("自持", "不出表")):
                continue
            amt = r[idx["认购份额"]]
            if not raw or not isinstance(amt, (int, float)) or isinstance(amt, bool) or amt <= 0:
                continue
            name = normalize_investor_name(raw)
            if name not in BANKS and name not in WM and ("银行" in name or "农商" in name or "理财" in name) and name != "员工理财":
                unknown.add(name)
            amounts[key][classify(name)] += Decimal(str(amt))
            periods[key].add((str(r[idx["项目名称"]]), str(r[idx["簿记时间"]])[:10]))

    if unknown:
        raise SystemExit(f"存在未归类机构：{sorted(unknown)}")

    out = []
    for p in PERIODS:
        b = amounts[p]["银行"]; w = amounts[p]["理财子"]; n = amounts[p]["非银"]; t = b + w + n
        out.append({"季度": p, "银行获配（亿元）": float(b), "理财公司获配（亿元）": float(w),
                    "非银获配（亿元）": float(n), "全部获配（亿元）": float(t),
                    "期次": len(periods[p]),
                    "银行占比": round(float(b / t * 100), 2), "理财子占比": round(float(w / t * 100), 2),
                    "非银占比": round(float(n / t * 100), 2)})

    with open(os.path.join(BASE, "统计结果.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)
    json.dump({"汇总": out}, open(os.path.join(BASE, "统计结果.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    print(f"{'季度':<6}{'合计':>9}{'期次':>6}{'银行':>8}{'占比':>8}{'理财子':>8}{'占比':>8}{'非银':>8}{'占比':>8}")
    for x in out:
        print(f"{x['季度']:<6}{x['全部获配（亿元）']:>9.2f}{x['期次']:>6}{x['银行获配（亿元）']:>8.2f}{x['银行占比']:>7.2f}%"
              f"{x['理财公司获配（亿元）']:>8.2f}{x['理财子占比']:>7.2f}%{x['非银获配（亿元）']:>8.2f}{x['非银占比']:>7.2f}%")


if __name__ == "__main__":
    main()
