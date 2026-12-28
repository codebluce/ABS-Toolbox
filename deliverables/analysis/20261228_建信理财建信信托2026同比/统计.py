# -*- coding: utf-8 -*-
"""建信理财、建信信托 2026 全年投资规模及较 2025 全年增幅。

口径：
- 2025 年：2025年ABS发行台账（2025-01-02 ~ 2025-12-30）。
- 2026 年：2026年ABS发行台账-1225-定稿（2026-01-08 ~ 2026-12-25）。
- 沿用此前年度资方对比口径：仅统计上交所、深交所、银行间，剔除中保登及各类非标；
  资产类型不限。两家目标机构两年记录均落在三场所内，三场所口径与全场所口径一致。
- 指标为“认购份额”（最终获配，亿元），同一机构多项目、多分层累加。
"""
import csv
import json
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import openpyxl

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from abs_common import normalize_investor_name  # noqa: E402

FILES = {
    2025: ROOT / 'deliverables/ledger/01_source/2025年ABS发行台账.xlsx',
    2026: ROOT / 'deliverables/ledger/03_final/2026年ABS发行台账-1225-定稿.xlsx',
}
VENUES = {'上交所', '深交所', '银行间'}
TARGETS = ('建信理财', '建信信托')


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=float(v))
    if isinstance(v, date) and not isinstance(v, datetime):
        return datetime(v.year, v.month, v.day)
    return v if isinstance(v, datetime) else None


def num(v):
    return float(Decimal(v).quantize(Decimal('0.001'), rounding=ROUND_HALF_UP))


def pct(a, b):
    if not b:
        return None
    return float((Decimal(a) / Decimal(b) * Decimal(100)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def main():
    yearly = defaultdict(lambda: defaultdict(Decimal))  # year -> target -> amount
    all_venue = defaultdict(lambda: defaultdict(Decimal))
    q_amt = defaultdict(lambda: defaultdict(lambda: defaultdict(Decimal)))  # year -> target -> q
    rows_cnt = defaultdict(lambda: defaultdict(int))
    proj = defaultdict(lambda: defaultdict(set))
    market = defaultdict(Decimal)
    dates = defaultdict(list)

    for year, path in FILES.items():
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        it = iter(ws.values)
        hdr = [str(x).strip() if x is not None else '' for x in next(it)]
        pos = {h: i for i, h in enumerate(hdr)}

        for r in it:
            d = to_date(r[pos['簿记时间']])
            if not d or d.year != year:
                continue
            dates[year].append(d)
            amt_raw = r[pos['认购份额']]
            if not isinstance(amt_raw, (int, float)) or isinstance(amt_raw, bool):
                continue
            amt = Decimal(str(amt_raw))
            venue = str(r[pos['发行场所']] or '').strip()
            if venue not in VENUES:
                continue
            market[year] += amt
            name = normalize_investor_name(str(r[pos['认购机构']] or '').strip())
            if name not in TARGETS:
                continue
            q = (d.month - 1) // 3 + 1
            all_venue[year][name] += amt
            yearly[year][name] += amt
            q_amt[year][name][q] += amt
            rows_cnt[year][name] += 1
            proj[year][name].add((str(r[pos['项目名称']] or '').strip(), d.strftime('%Y-%m-%d')))

    summary = []
    for name in TARGETS:
        a25, a26 = yearly[2025][name], yearly[2026][name]
        delta = a26 - a25
        summary.append({
            '机构': name,
            '2025获配(亿元)': num(a25),
            '2026获配(亿元)': num(a26),
            '增量(亿元)': num(delta),
            '增幅(%)': pct(delta, a25),
            '2025项目数（去重）': len(proj[2025][name]),
            '2026项目数（去重）': len(proj[2026][name]),
            '2025占三场所(%)': pct(a25, market[2025]),
            '2026占三场所(%)': pct(a26, market[2026]),
        })
    t25 = sum(yearly[2025][n] for n in TARGETS)
    t26 = sum(yearly[2026][n] for n in TARGETS)
    summary.append({
        '机构': '合计',
        '2025获配(亿元)': num(t25),
        '2026获配(亿元)': num(t26),
        '增量(亿元)': num(t26 - t25),
        '增幅(%)': pct(t26 - t25, t25),
        '2025项目数（去重）': len(proj[2025]['建信理财'] | proj[2025]['建信信托']),
        '2026项目数（去重）': len(proj[2026]['建信理财'] | proj[2026]['建信信托']),
        '2025占三场所(%)': pct(t25, market[2025]),
        '2026占三场所(%)': pct(t26, market[2026]),
    })

    qrows = []
    for q in (1, 2, 3, 4):
        qrows.append({
            '季度': f'Q{q}',
            '建信理财2025': num(q_amt[2025]['建信理财'][q]),
            '建信理财2026': num(q_amt[2026]['建信理财'][q]),
            '建信信托2025': num(q_amt[2025]['建信信托'][q]),
            '建信信托2026': num(q_amt[2026]['建信信托'][q]),
        })

    result = {
        'period': {
            '2025': f"{min(dates[2025]).strftime('%Y-%m-%d')}~{max(dates[2025]).strftime('%Y-%m-%d')}",
            '2026': f"{min(dates[2026]).strftime('%Y-%m-%d')}~{max(dates[2026]).strftime('%Y-%m-%d')}",
        },
        'market_three_venues(亿元)': {
            '2025': num(market[2025]), '2026': num(market[2026]),
            '增幅(%)': pct(market[2026] - market[2025], market[2025]),
        },
        'summary': summary,
        'quarterly': qrows,
        'notes': [
            '2025年取2025年ABS发行台账；2026年取2026年ABS发行台账-1225-定稿（截至12月25日）。',
            '仅统计上交所、深交所、银行间，剔除中保登及各类非标；资产类型不限。',
            '建信理财、建信信托两年记录均在三场所内，三场所口径与全场所口径结果一致。',
            '金额为最终获配（认购份额），全部分层累加。',
        ],
    }

    with open(OUT / '汇总对比.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader(); w.writerows(summary)
    with open(OUT / '分季度对比.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(qrows[0].keys()))
        w.writeheader(); w.writerows(qrows)
    (OUT / '结果.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f"2025三场所市场 {market[2025]:.4f} 亿元；2026三场所市场 {market[2026]:.4f} 亿元（{pct(market[2026]-market[2025], market[2025]):+.2f}%）")
    for r in summary:
        print(f"{r['机构']:<6} 2025={r['2025获配(亿元)']:>7.2f}  2026={r['2026获配(亿元)']:>7.2f}  "
              f"增量={r['增量(亿元)']:>+6.2f}  增幅={r['增幅(%)']:>+7.2f}%  "
              f"项目 {r['2025项目数（去重）']}->{r['2026项目数（去重）']}  占三场所 {r['2025占三场所(%)']:.2f}%->{r['2026占三场所(%)']:.2f}%")
    print('\n分季度：')
    for r in qrows:
        print(r)


if __name__ == '__main__':
    main()
