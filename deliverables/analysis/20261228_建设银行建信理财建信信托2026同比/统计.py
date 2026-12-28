# -*- coding: utf-8 -*-
"""建设银行、建信理财、建信信托 2026 年较 2025 年同期投资获配增量。

口径：
- 2025 年：2025年ABS发行台账；2026 年：2026年ABS发行台账-1225-定稿。
- 同期口径：1 月 1 日至 12 月 25 日；三家机构在 2025-12-25 之后均无新增记录，
  因此 2025 年同期与 2025 全年结果一致。
- 仅统计上交所、深交所、银行间，剔除中保登及各类非标；资产类型不限、全部分层。
- 按“认购份额”（最终获配，亿元）汇总；同一机构多项目、多分层累加。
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
TARGETS = ('建设银行', '建信理财', '建信信托')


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
    amounts = defaultdict(lambda: defaultdict(Decimal))  # year -> target -> amount
    quarter = defaultdict(lambda: defaultdict(lambda: defaultdict(Decimal)))
    records = defaultdict(lambda: defaultdict(int))
    projects = defaultdict(lambda: defaultdict(set))
    after_cutoff = defaultdict(lambda: defaultdict(Decimal))

    for year, path in FILES.items():
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        it = iter(ws.values)
        h = [str(x).strip() if x is not None else '' for x in next(it)]
        pos = {x: i for i, x in enumerate(h)}

        for r in it:
            d = to_date(r[pos['簿记时间']])
            if not d or d.year != year:
                continue
            venue = str(r[pos['发行场所']] or '').strip()
            if venue not in VENUES:
                continue
            a = r[pos['认购份额']]
            if not isinstance(a, (int, float)) or isinstance(a, bool):
                continue
            name = normalize_investor_name(str(r[pos['认购机构']] or '').strip())
            if name not in TARGETS:
                continue
            amt = Decimal(str(a))
            if year == 2025 and d > datetime(2025, 12, 25):
                after_cutoff[year][name] += amt
                continue
            amounts[year][name] += amt
            quarter[year][name][(d.month - 1) // 3 + 1] += amt
            records[year][name] += 1
            projects[year][name].add((str(r[pos['项目名称']] or '').strip(), d.strftime('%Y-%m-%d')))

    summary = []
    for name in TARGETS:
        a25, a26 = amounts[2025][name], amounts[2026][name]
        delta = a26 - a25
        summary.append({
            '机构': name,
            '2025同期获配(亿元)': num(a25),
            '2026年获配(亿元)': num(a26),
            '同比增量(亿元)': num(delta),
            '同比增幅(%)': pct(delta, a25),
            '2025同期笔数': records[2025][name],
            '2026年笔数': records[2026][name],
        })
    t25 = sum(amounts[2025][n] for n in TARGETS)
    t26 = sum(amounts[2026][n] for n in TARGETS)
    summary.append({
        '机构': '合计',
        '2025同期获配(亿元)': num(t25),
        '2026年获配(亿元)': num(t26),
        '同比增量(亿元)': num(t26 - t25),
        '同比增幅(%)': pct(t26 - t25, t25),
        '2025同期笔数': sum(records[2025][n] for n in TARGETS),
        '2026年笔数': sum(records[2026][n] for n in TARGETS),
    })

    qrows = []
    for q in (1, 2, 3, 4):
        row = {'季度': f'Q{q}'}
        for name in TARGETS:
            row[f'{name}2025'] = num(quarter[2025][name][q])
            row[f'{name}2026'] = num(quarter[2026][name][q])
        qrows.append(row)

    result = {
        'source_2025': str(FILES[2025].relative_to(ROOT)),
        'source_2026': str(FILES[2026].relative_to(ROOT)),
        'period': '1月1日至12月25日',
        'summary': summary,
        'quarterly': qrows,
        'after_2025_12_25': {n: num(after_cutoff[2025][n]) for n in TARGETS},
        'notes': [
            '2025年同期与2026年均为1月1日至12月25日；三家在2025-12-25之后无新增记录，因此与2025全年一致。',
            '仅统计上交所、深交所、银行间，剔除中保登及各类非标；资产类型不限、全部分层。',
            '按最终获配（认购份额，亿元）汇总。',
        ],
    }

    with open(OUT / '汇总对比.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader(); w.writerows(summary)
    with open(OUT / '分季度对比.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(qrows[0].keys()))
        w.writeheader(); w.writerows(qrows)
    (OUT / '结果.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')

    print('2026 vs 2025 同期（截至12/25）：')
    for r in summary:
        print(f"{r['机构']:<6} 2025={r['2025同期获配(亿元)']:>7.2f}  2026={r['2026年获配(亿元)']:>7.2f}  "
              f"增量={r['同比增量(亿元)']:>+6.2f}  增幅={r['同比增幅(%)']:>+8.2f}%")
    print('\n分季度：')
    for r in qrows:
        print(r)


if __name__ == '__main__':
    main()
