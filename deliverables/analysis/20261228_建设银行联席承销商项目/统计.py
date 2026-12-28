# -*- coding: utf-8 -*-
"""2026 年建设银行作为联席承销商参与的项目期数与发行规模。

口径：
- 台账：2026年ABS发行台账-1225-定稿（2026-01-08 ~ 2026-12-25）。
- 筛选：联席承销商字段包含“建设银行”或“建行”。
- 项目期数按“项目名称+簿记日期”去重；募集规模取项目“规模”列（亿元），
  同一项目多行获配记录只计一次，不按承销份额拆分。
- 全部资产、全部场所，不设其他过滤。
"""
import csv
import json
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import openpyxl

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
LEDGER = ROOT / 'deliverables/ledger/03_final/2026年ABS发行台账-1225-定稿.xlsx'


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=float(v))
    return v if isinstance(v, datetime) else None


def num(v):
    return float(Decimal(v).quantize(Decimal('0.001'), rounding=ROUND_HALF_UP))


def main():
    ws = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)['总表']
    it = iter(ws.values)
    h = [str(x).strip() if x is not None else '' for x in next(it)]
    pos = {x: i for i, x in enumerate(h)}

    projects = {}
    raw_scales = defaultdict(set)
    for r in it:
        d = to_date(r[pos['簿记时间']])
        if not d or d.year != 2026:
            continue
        uw = str(r[pos['联席承销商']] or '').strip()
        if '建设银行' not in uw and '建行' not in uw:
            continue
        name = str(r[pos['项目名称']] or '').strip()
        key = (name, d.strftime('%Y-%m-%d'))
        scale = r[pos['规模']]
        raw_scales[key].add(scale)
        if key not in projects:
            projects[key] = {
                '项目名称': name,
                '簿记日期': d.strftime('%Y-%m-%d'),
                '季度': f'2026Q{(d.month - 1) // 3 + 1}',
                '联席承销商': uw,
                '发行场所': str(r[pos['发行场所']] or '').strip(),
                '资产类型': str(r[pos['资产类型']] or '').strip(),
                '规模(亿元)': scale,
            }

    for key, vals in raw_scales.items():
        assert len(vals) == 1, (key, vals)

    rows = sorted(projects.values(), key=lambda x: (x['簿记日期'], x['项目名称']))
    total_scale = sum(Decimal(str(x['规模(亿元)'])) for x in rows)

    by_q = defaultdict(lambda: {'期数': 0, '规模': Decimal(0)})
    by_venue = defaultdict(lambda: {'期数': 0, '规模': Decimal(0)})
    by_asset = defaultdict(lambda: {'期数': 0, '规模': Decimal(0)})
    for x in rows:
        sc = Decimal(str(x['规模(亿元)']))
        by_q[x['季度']]['期数'] += 1; by_q[x['季度']]['规模'] += sc
        by_venue[x['发行场所']]['期数'] += 1; by_venue[x['发行场所']]['规模'] += sc
        by_asset[x['资产类型']]['期数'] += 1; by_asset[x['资产类型']]['规模'] += sc

    qrows = [{'季度': q, '期数': by_q[q]['期数'], '规模(亿元)': num(by_q[q]['规模'])}
             for q in sorted(by_q)]
    vrows = [{'发行场所': v, '期数': by_venue[v]['期数'], '规模(亿元)': num(by_venue[v]['规模'])}
             for v in sorted(by_venue, key=lambda x: -by_venue[x]['规模'])]
    arows = [{'资产类型': a, '期数': by_asset[a]['期数'], '规模(亿元)': num(by_asset[a]['规模'])}
             for a in sorted(by_asset, key=lambda x: -by_asset[x]['规模'])]

    result = {
        'source': str(LEDGER.relative_to(ROOT)),
        'period': '2026-01-08~2026-12-25',
        'total_projects': len(rows),
        'total_scale(亿元)': num(total_scale),
        'by_quarter': qrows,
        'by_venue': vrows,
        'by_asset': arows,
        'projects': rows,
        'notes': [
            '联席承销商字段包含“建设银行”或“建行”即纳入。',
            '项目按“项目名称+簿记日期”去重；规模取项目发行规模，同一项目多行获配记录只计一次。',
            '金额为项目发行规模（亿元），不是建设银行承销份额或投资获配金额。',
        ],
    }

    with open(OUT / '项目明细.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    with open(OUT / '分季度.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(qrows[0].keys()))
        w.writeheader(); w.writerows(qrows)
    (OUT / '结果.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f"2026 年建设银行作为联席承销商参与 {len(rows)} 期，发行规模 {total_scale:.3f} 亿元")
    for qr in qrows:
        print(f"  {qr['季度']}：{qr['期数']}期，{qr['规模(亿元)']:.3f}亿元")
    for vr in vrows:
        print(f"  {vr['发行场所']}：{vr['期数']}期，{vr['规模(亿元)']:.3f}亿元")
    for ar in arows:
        print(f"  {ar['资产类型']}：{ar['期数']}期，{ar['规模(亿元)']:.3f}亿元")


if __name__ == '__main__':
    main()
