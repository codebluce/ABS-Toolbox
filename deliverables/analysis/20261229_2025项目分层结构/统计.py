# -*- coding: utf-8 -*-
"""2025 年度发行项目的分层结构规模情况。

口径与 2026 年统计保持一致：
- 台账：2025年ABS发行台账（2025-01-02 ~ 2025-12-30，全年）。
- 项目按“项目名称+簿记日期”去重，发行规模取项目“规模”列，每个项目只计一次。
- 分层结构取“分层情况+分层占比”；同项目同分层多行获配记录去重。
- 空白分层记录不计结构（2025 年仅中保登“京至1-1”含 2 条空白分层记录，项目其余四档完整）。
- “次级（员工理财待出）”统一归并为“次级”。
- 分层占比合计异常时优先按“对应金额÷规模”还原；无法按金额还原但为续发摊薄（90%+4.5%）的，
  按现有分层占比归一为 100%（24东裕3号夏裕ABCP（续发）还原为 95.2:4.8）。
- 主表仅统计上交所、深交所、银行间；中保登、平层非标等单列附表。
"""
import csv
import json
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import openpyxl

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
LEDGER = ROOT / 'deliverables/ledger/01_source/2025年ABS发行台账.xlsx'
VENUES = {'上交所', '深交所', '银行间'}
LAYER_ORDER = {
    '优先A1': 0, '优先A2': 1, '优先A': 2, '优先级': 3, '优先B': 4,
    '中间级': 5, '次级': 6, '受益权': 7, '平层': 8, '结构化平层': 9, '-': 10,
}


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


def dec(x):
    try:
        return Decimal(str(x))
    except Exception:
        return None


def fmt_ratio(x):
    return f'{float(x):.1f}'.rstrip('0').rstrip('.')


def normalize_tiers(entries, scale):
    seen = set()
    uniq = []
    for ln, ratio, amt in sorted(entries):
        key = (ln, ratio)
        if key in seen:
            continue
        seen.add(key)
        uniq.append((ln, dec(ratio), dec(amt)))

    ratios = [r for _, r, _ in uniq]
    total = sum((r for r in ratios if r is not None), Decimal(0))
    source = '分层占比'
    note = ''
    if any(r is None for r in ratios) or abs(total - Decimal('1')) > Decimal('0.005'):
        amts = [a for _, _, a in uniq]
        alt = None
        if all(a is not None for a in amts) and scale > 0:
            alt = [a / scale for a in amts]
        if alt is not None and abs(sum(alt) - Decimal('1')) <= Decimal('0.005'):
            ratios = alt
            source = '对应金额/规模'
        elif total > Decimal('0.90') and total < Decimal('1.00') and all(r is not None for r in ratios):
            ratios = [r / total for r in ratios]
            source = '按分层占比归一'
            note = f'原分层占比合计{total * 100:.1f}%，按续发比例归一到100%'
        else:
            note = f'分层占比合计{total * 100 if total else 0:.1f}%，未调整'

    tiers = [(ln, (r if r is not None else Decimal(0)) * Decimal(100), source)
             for (ln, _, _), r in zip(uniq, ratios)]
    tiers.sort(key=lambda x: (LAYER_ORDER.get(x[0], 99), -x[1], x[0]))
    return tiers, note


def main():
    wb = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    it = iter(ws.values)
    h = [str(x).strip() if x is not None else '' for x in next(it)]
    pos = {x: i for i, x in enumerate(h)}

    proj = {}
    for r in it:
        d = to_date(r[pos['簿记时间']])
        if not d or d.year != 2025:
            continue
        name = str(r[pos['项目名称']] or '').strip()
        key = (name, d.strftime('%Y-%m-%d'))
        p = proj.setdefault(key, {
            'name': name, 'date': d, 'venue': str(r[pos['发行场所']] or '').strip(),
            'scale': dec(r[pos['规模']]), 'asset': str(r[pos['资产类型']] or '').strip(),
            'entries': set(),
        })
        layer = str(r[pos['分层情况']] or '').strip()
        if layer == '次级（员工理财待出）':
            layer = '次级'
        if not layer:
            continue
        p['entries'].add((
            layer,
            str(r[pos['分层占比']] or '').strip(),
            str(r[pos['对应金额（亿）']] or '').strip(),
        ))

    detail_rows = []
    std_exact = defaultdict(lambda: {'n': 0, 'scale': Decimal(0), 'assets': defaultdict(lambda: {'n': 0, 'scale': Decimal(0)}), 'venues': Counter()})
    std_group = defaultdict(lambda: {'n': 0, 'scale': Decimal(0), 'assets': defaultdict(lambda: {'n': 0, 'scale': Decimal(0)}), 'venues': Counter(), 'variants': Counter()})
    nonstd_rows = defaultdict(lambda: {'n': 0, 'scale': Decimal(0), 'assets': defaultdict(lambda: {'n': 0, 'scale': Decimal(0)}), 'venues': Counter()})
    adjusted = []
    issues = []
    total_std = Decimal(0)
    total_all = Decimal(0)
    n_std = n_all = 0

    for key, p in sorted(proj.items(), key=lambda kv: (kv[1]['date'], kv[1]['name'])):
        scale = p['scale'] if p['scale'] is not None else Decimal(0)
        tiers, note = normalize_tiers(p['entries'], scale)
        layers = [x[0] for x in tiers]
        ratios = [x[1] for x in tiers]
        ratio_str = ':'.join(fmt_ratio(x) for x in ratios)
        layer_str = '/'.join(layers)
        source = tiers[0][2] if tiers else '无'
        if note:
            issues.append({'项目': p['name'], '日期': p['date'].strftime('%Y-%m-%d'),
                           '原分层占比': sorted({x[1] for x in p['entries']}),
                           '还原比例': ratio_str, '说明': note})
        if source in ('对应金额/规模', '按分层占比归一'):
            adjusted.append({'项目': p['name'], '日期': p['date'].strftime('%Y-%m-%d'),
                             '原分层占比': sorted({x[1] for x in p['entries']}),
                             '还原比例': ratio_str, '层级': layer_str, '依据': source})

        detail_rows.append({
            '项目名称': p['name'], '簿记日期': p['date'].strftime('%Y-%m-%d'), '发行场所': p['venue'],
            '资产类型': p['asset'], '项目规模(亿元)': num(scale), '分层比例': ratio_str,
            '层级顺序': layer_str, '比例依据': source,
        })

        total_all += scale; n_all += 1
        if p['venue'] in VENUES:
            n_std += 1; total_std += scale
            st = std_exact[(ratio_str, layer_str)]
            st['n'] += 1; st['scale'] += scale; st['venues'][p['venue']] += 1
            st['assets'][p['asset']]['n'] += 1; st['assets'][p['asset']]['scale'] += scale
            layer_key = tuple('次级/受益权' if x in ('次级', '受益权') else x for x in layers)
            sg = std_group[(ratio_str, '/'.join(layer_key))]
            sg['n'] += 1; sg['scale'] += scale; sg['venues'][p['venue']] += 1
            sg['assets'][p['asset']]['n'] += 1; sg['assets'][p['asset']]['scale'] += scale
            sg['variants'][layer_str] += 1
        else:
            ns = nonstd_rows[(p['venue'], ratio_str, layer_str)]
            ns['n'] += 1; ns['scale'] += scale; ns['venues'][p['venue']] += 1
            ns['assets'][p['asset']]['n'] += 1; ns['assets'][p['asset']]['scale'] += scale

    std_rows = []
    for (ratio_str, layer_key), d in sorted(std_group.items(), key=lambda kv: -kv[1]['scale']):
        layer_display = layer_key.replace('次级/受益权', '次级或受益权')
        assets = [{'资产类型': a, '期数': v['n'], '发行规模(亿元)': num(v['scale'])}
                  for a, v in sorted(d['assets'].items(), key=lambda kv: -kv[1]['scale'])]
        std_rows.append({
            '分层结构': ratio_str, '层级顺序': layer_display, '期数': d['n'],
            '发行规模(亿元)': num(d['scale']), '占比(%)': pct(d['scale'], total_std),
            '主要资产': '；'.join(f"{x['资产类型']} {x['发行规模(亿元)']:.2f}亿（{x['期数']}期）" for x in assets),
            '资产明细': assets, '底层变体': dict(d['variants']),
        })

    nonstd_summary = []
    for (venue, ratio_str, layer_str), d in sorted(nonstd_rows.items(), key=lambda kv: -kv[1]['scale']):
        assets = '；'.join(f"{a} {v['scale']:.2f}亿（{v['n']}期）" for a, v in sorted(d['assets'].items(), key=lambda kv: -kv[1]['scale']))
        nonstd_summary.append({'发行场所': venue, '分层结构': ratio_str, '层级顺序': layer_str,
                               '期数': d['n'], '发行规模(亿元)': num(d['scale']), '对应资产': assets})

    nonstd_grouped = []
    flat_n = 0; flat_scale = Decimal(0); ccdc_n = 0; ccdc_scale = Decimal(0)
    ccdc_structs = []
    for x in nonstd_summary:
        if x['层级顺序'] == '平层':
            flat_n += x['期数']; flat_scale += Decimal(str(x['发行规模(亿元)']))
        else:
            ccdc_n += x['期数']; ccdc_scale += Decimal(str(x['发行规模(亿元)']))
            ccdc_structs.append(f"{x['分层结构']}（{x['期数']}期{x['发行规模(亿元)']:.2f}亿）")
    if flat_n:
        nonstd_grouped.append({'类别': '平层（100%）', '期数': flat_n, '发行规模(亿元)': num(flat_scale)})
    if ccdc_n:
        nonstd_grouped.append({'类别': '中保登多档结构', '期数': ccdc_n, '发行规模(亿元)': num(ccdc_scale),
                               '结构明细': '；'.join(sorted(ccdc_structs))})

    top = [x for x in std_rows if x['分层结构'] == '90:3:2:5']
    top = top[0] if top else None
    top_split = []
    if top:
        for variant, n in sorted(top['底层变体'].items(), key=lambda kv: -kv[1]):
            ex = std_exact[('90:3:2:5', variant)]
            top_split.append({
                '层级顺序': variant, '期数': n, '发行规模(亿元)': num(ex['scale']),
                '资产明细': '；'.join(f"{a} {v['scale']:.2f}亿（{v['n']}期）" for a, v in sorted(ex['assets'].items(), key=lambda kv: -kv[1]['scale'])),
            })

    exact_structures = []
    for (ratio_str, layer_str), d in sorted(std_exact.items(), key=lambda kv: -kv[1]['scale']):
        exact_structures.append({
            '分层结构': ratio_str, '层级顺序': layer_str, '期数': d['n'], '发行规模(亿元)': num(d['scale']),
            '发行场所': dict(d['venues']),
            '资产明细': [{'资产类型': a, '期数': v['n'], '发行规模(亿元)': num(v['scale'])}
                         for a, v in sorted(d['assets'].items(), key=lambda kv: -kv[1]['scale'])],
        })

    result = {
        'source': str(LEDGER.relative_to(ROOT)),
        'period': '2025-01-02~2025-12-30',
        'total_projects': n_all,
        'total_issuance_scale(亿元)': num(total_all),
        'std_projects': n_std,
        'std_issuance_scale(亿元)': num(total_std),
        'nonstd_projects': n_all - n_std,
        'nonstd_issuance_scale(亿元)': num(total_all - total_std),
        'std_structures': [{k: v for k, v in x.items() if k not in ('资产明细', '底层变体')} for x in std_rows],
        'std_structure_details': std_rows,
        'std_exact_structures': exact_structures,
        'top_90_3_2_5': {
            'total': {k: v for k, v in top.items() if k not in ('资产明细', '底层变体')} if top else None,
            'split': top_split,
            'assets': top['资产明细'] if top else [],
        },
        'nonstd_structures': nonstd_summary,
        'nonstd_grouped': nonstd_grouped,
        'adjusted_projects': adjusted,
        'issues': issues,
        'notes': [
            '2025年全年，台账为2025年ABS发行台账（2025-01-02至2025-12-30）。',
            '主表仅统计上交所、深交所、银行间，共229期、2141.000亿元；中保登及平层非标79期、599.692亿元单列。',
            '次级（员工理财待出）按次级归并；空白分层记录不参与结构计算（仅中保登京至1-1）。',
            '续发东裕项目按实际分层占比归一为95.2:4.8；其余按分层占比或对应金额还原。',
        ],
    }

    with open(OUT / '分层结构_交易所银行间.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(result['std_structures'][0].keys()))
        w.writeheader(); w.writerows(result['std_structures'])
    with open(OUT / '分层结构_明细_交易所银行间.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['分层结构', '层级顺序', '期数', '发行规模(亿元)', '发行场所'])
        w.writeheader()
        for x in exact_structures:
            w.writerow({'分层结构': x['分层结构'], '层级顺序': x['层级顺序'], '期数': x['期数'],
                        '发行规模(亿元)': x['发行规模(亿元)'], '发行场所': '；'.join(f'{k}{v}期' for k, v in x['发行场所'].items())})
    with open(OUT / '结构资产交叉_交易所银行间.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['分层结构', '层级顺序', '资产类型', '期数', '发行规模(亿元)'])
        w.writeheader()
        for x in std_rows:
            for a in x['资产明细']:
                w.writerow({'分层结构': x['分层结构'], '层级顺序': x['层级顺序'],
                            '资产类型': a['资产类型'], '期数': a['期数'], '发行规模(亿元)': a['发行规模(亿元)']})
    with open(OUT / '非标及中保登结构.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(nonstd_summary[0].keys()))
        w.writeheader(); w.writerows(nonstd_summary)
    with open(OUT / '逐项目结构明细.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(detail_rows[0].keys()))
        w.writeheader(); w.writerows(detail_rows)
    (OUT / '结果.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f"2025 全量 {n_all} 期、{total_all:.3f} 亿元；交易所+银行间 {n_std} 期、{total_std:.3f} 亿元")
    print('\n交易所+银行间结构：')
    for x in std_rows:
        print(f"  {x['分层结构']:<22} {x['层级顺序']:<34} {x['期数']:>2}期 {x['发行规模(亿元)']:>8.2f}亿 ({x['占比(%)']:>5.2f}%)  {x['主要资产']}")
    print('\n90:3:2:5 分底层：')
    for x in top_split: print(' ', x)
    print('\n非标及中保登汇总：')
    for x in nonstd_grouped: print(' ', x)
    print('\n比例异常：')
    for x in issues: print(' ', x)


if __name__ == '__main__':
    main()
