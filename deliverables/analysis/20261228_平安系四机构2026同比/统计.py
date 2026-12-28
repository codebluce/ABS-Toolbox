# -*- coding: utf-8 -*-
"""平安银行、平安资产、平安理财、平安养老 2026 年较 2025 年同期获配增量。

主口径（延续前序年度同比口径）：
- 2025 年同期、2026 年均为 1 月 1 日至 12 月 25 日。
- 仅统计上交所、深交所、银行间，剔除中保登及各类非标；资产类型不限、全部分层。
- 按“认购份额”（最终获配，亿元）汇总。

参考口径：
- 同时输出全场所、2025 全年（含 12/25 后及平层非标）的对照结果，便于核对差异。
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
TARGETS = ('平安银行', '平安资产', '平安理财', '平安养老')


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
    amounts = defaultdict(lambda: defaultdict(Decimal))          # 主口径：三场所、截至12/25
    all_venues = defaultdict(lambda: defaultdict(Decimal))       # 全场所
    quarter = defaultdict(lambda: defaultdict(lambda: defaultdict(Decimal)))
    records = defaultdict(lambda: defaultdict(int))
    after_cutoff = defaultdict(lambda: defaultdict(Decimal))
    nonstandard = defaultdict(lambda: defaultdict(Decimal))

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
            a = r[pos['认购份额']]
            if not isinstance(a, (int, float)) or isinstance(a, bool):
                continue
            name = normalize_investor_name(str(r[pos['认购机构']] or '').strip())
            if name not in TARGETS:
                continue
            amt = Decimal(str(a))
            venue = str(r[pos['发行场所']] or '').strip()
            if venue in VENUES:
                if year == 2025 and d > datetime(2025, 12, 25):
                    after_cutoff[year][name] += amt
                else:
                    amounts[year][name] += amt
                    quarter[year][name][(d.month - 1) // 3 + 1] += amt
                    records[year][name] += 1
            else:
                if year == 2025 and d > datetime(2025, 12, 25):
                    after_cutoff[year][name] += amt
                else:
                    nonstandard[year][name] += amt
            # 全场所：2025 按全年，2026 按截至 12/25
            all_venues[year][name] += amt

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
            '增幅说明': '新增' if a25 == 0 and a26 > 0 else '',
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
        '增幅说明': '',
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

    ref_rows = []
    for name in TARGETS:
        a25, a26 = all_venues[2025][name], all_venues[2026][name]
        ref_rows.append({
            '机构': name,
            '2025全年全场所(亿元)': num(a25),
            '2026截至12/25全场所(亿元)': num(a26),
            '增量(亿元)': num(a26 - a25),
            '增幅(%)': pct(a26 - a25, a25),
            '2025平层非标/其他非标(亿元)': num(nonstandard[2025][name]),
            '2025年12/25后新增(亿元)': num(after_cutoff[2025][name]),
        })

    result = {
        'source_2025': str(FILES[2025].relative_to(ROOT)),
        'source_2026': str(FILES[2026].relative_to(ROOT)),
        'primary_scope': '三场所（上交所/深交所/银行间）+ 1/1~12/25 + 全资产 + 全分层 + 最终获配',
        'summary': summary,
        'quarterly': qrows,
        'all_venue_reference': ref_rows,
        'notes': [
            '主口径为 2025同期（1/1-12/25）vs 2026年（截至12/25），仅上交所、深交所、银行间，剔除中保登及非标。',
            '平安理财 2025 年有 12.500 亿元平层非标、12/25 后有 2.320 亿元深交所新增；全场所/2025全年口径另列供对照。',
            '平安资管已按标准化名称归入平安资产；平安养老 2025 年同期无获配记录，2026 年为新增。',
        ],
    }

    with open(OUT / '汇总对比.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader(); w.writerows(summary)
    with open(OUT / '分季度对比.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(qrows[0].keys()))
        w.writeheader(); w.writerows(qrows)
    with open(OUT / '全场所对照.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(ref_rows[0].keys()))
        w.writeheader(); w.writerows(ref_rows)
    (OUT / '结果.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')

    print('主口径 2026 vs 2025 同期（截至12/25，三场所）：')
    for r in summary:
        g = r['增幅说明'] if r['增幅说明'] else f"{r['同比增幅(%)']:+.2f}%"
        print(f"{r['机构']:<5} 2025={r['2025同期获配(亿元)']:>7.2f}  2026={r['2026年获配(亿元)']:>7.2f}  "
              f"增量={r['同比增量(亿元)']:>+7.2f}  增幅={g}")
    print('\n全场所/2025全年对照：')
    for r in ref_rows:
        print(r)


if __name__ == '__main__':
    main()
