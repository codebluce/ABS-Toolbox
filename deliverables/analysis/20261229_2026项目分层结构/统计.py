# -*- coding: utf-8 -*-
"""2026 年度发行项目的分层结构规模情况。

口径：
- 台账：2026年ABS发行台账-1225-定稿（2026-01-08 ~ 2026-12-25）。
- 项目按“项目名称+簿记日期”去重；项目发行规模取“规模”列（亿元），每个项目只计一次。
- 分层结构取“分层情况 + 分层占比”；同一项目同一分层多行获配记录去重。
- 若分层占比缺失或合计明显不为 100%，用“对应金额（亿）÷ 项目规模”还原实际发行占比。
  - 尚赢3-3：台账分层占比 8.3% 为小数位误差，对应金额 8.3 亿元，还原为 83:5:7:5。
  - （续发）25东裕5号仲裕/伯裕ABCP：原占比合计 94.5%，按对应金额还原为 95.2:4.8。
- 主表仅统计上交所、深交所、银行间；中保登、平层非标、结构化非标、非标项目单列附表。
- 同比例结构下，底层标签为“次级”或“受益权”的合并列示；另保留明细。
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
LEDGER = ROOT / 'deliverables/ledger/03_final/2026年ABS发行台账-1225-定稿.xlsx'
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
    s = f'{float(x):.1f}'.rstrip('0').rstrip('.')
    return s


def normalize_tiers(entries, scale):
    """返回 [(layer, ratio_pct, source)], 并给出调整说明。"""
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
    if any(r is None for r in ratios) or abs(total - Decimal('1')) > Decimal('0.005'):
        amts = [a for _, _, a in uniq]
        if all(a is not None for a in amts) and scale > 0:
            alt = [a / scale for a in amts]
            if abs(sum(alt) - Decimal('1')) <= Decimal('0.005'):
                ratios = alt
                source = '对应金额/规模'
    tiers = []
    for (ln, orig_ratio, orig_amt), r in zip(uniq, ratios):
        tiers.append((ln, (r if r is not None else Decimal(0)) * Decimal(100), source))
    tiers.sort(key=lambda x: (LAYER_ORDER.get(x[0], 99), -x[1], x[0]))
    return tiers


def main():
    ws = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)['总表']
    it = iter(ws.values)
    h = [str(x).strip() if x is not None else '' for x in next(it)]
    pos = {x: i for i, x in enumerate(h)}

    proj = {}
    for r in it:
        d = to_date(r[pos['簿记时间']])
        if not d or d.year != 2026:
            continue
        name = str(r[pos['项目名称']] or '').strip()
        key = (name, d.strftime('%Y-%m-%d'))
        p = proj.setdefault(key, {
            'name': name, 'date': d, 'venue': str(r[pos['发行场所']] or '').strip(),
            'scale': dec(r[pos['规模']]), 'asset': str(r[pos['资产类型']] or '').strip(),
            'entries': set(),
        })
        p['entries'].add((
            str(r[pos['分层情况']] or '').strip(),
            str(r[pos['分层占比']] or '').strip(),
            str(r[pos['对应金额（亿）']] or '').strip(),
        ))

    detail_rows = []
    std_exact = defaultdict(lambda: {'n': 0, 'scale': Decimal(0), 'assets': defaultdict(lambda: {'n': 0, 'scale': Decimal(0)}), 'venues': Counter()})
    std_group = defaultdict(lambda: {'n': 0, 'scale': Decimal(0), 'assets': defaultdict(lambda: {'n': 0, 'scale': Decimal(0)}), 'venues': Counter(), 'variants': Counter()})
    nonstd_rows = defaultdict(lambda: {'n': 0, 'scale': Decimal(0), 'assets': defaultdict(lambda: {'n': 0, 'scale': Decimal(0)}), 'venues': Counter()})
    adjusted = []
    total_std = Decimal(0)
    total_all = Decimal(0)
    n_std = n_all = 0

    for key, p in sorted(proj.items(), key=lambda kv: (kv[1]['date'], kv[1]['name'])):
        scale = p['scale'] if p['scale'] is not None else Decimal(0)
        tiers = normalize_tiers(p['entries'], scale)
        layers = [x[0] for x in tiers]
        ratios = [x[1] for x in tiers]
        ratio_str = ':'.join(fmt_ratio(x) for x in ratios)
        layer_str = '/'.join(layers)
        source = tiers[0][2] if tiers else '无'
        if source != '分层占比':
            adjusted.append({'项目': p['name'], '日期': p['date'].strftime('%Y-%m-%d'),
                             '原分层占比': sorted({x[1] for x in p['entries']}),
                             '还原比例': ratio_str, '层级': layer_str, '依据': source})

        detail_rows.append({
            '项目名称': p['name'], '簿记日期': p['date'].strftime('%Y-%m-%d'), '发行场所': p['venue'],
            '资产类型': p['asset'], '项目规模(亿元)': num(scale), '分层比例': ratio_str,
            '层级顺序': layer_str, '比例依据': source,
        })

        total_all += scale
        n_all += 1
        if p['venue'] in VENUES:
            n_std += 1
            total_std += scale
            st = std_exact[(ratio_str, layer_str)]
            st['n'] += 1; st['scale'] += scale; st['venues'][p['venue']] += 1
            st['assets'][p['asset']]['n'] += 1; st['assets'][p['asset']]['scale'] += scale
            # 合并底层 次级/受益权 的同类比例结构
            layer_key = tuple('次级/受益权' if x in ('次级', '受益权') else x for x in layers)
            sg = std_group[(ratio_str, '/'.join(layer_key))]
            sg['n'] += 1; sg['scale'] += scale; sg['venues'][p['venue']] += 1
            sg['assets'][p['asset']]['n'] += 1; sg['assets'][p['asset']]['scale'] += scale
            sg['variants'][layer_str] += 1
        else:
            ns = nonstd_rows[(p['venue'], ratio_str, layer_str)]
            ns['n'] += 1; ns['scale'] += scale; ns['venues'][p['venue']] += 1
            ns['assets'][p['asset']]['n'] += 1; ns['assets'][p['asset']]['scale'] += scale

    # 交易所+银行间结构汇总（按比例+层序）
    std_rows = []
    for (ratio_str, layer_key), d in sorted(std_group.items(), key=lambda kv: -kv[1]['scale']):
        layer_display = layer_key.replace('次级/受益权', '次级或受益权')
        assets = [{'资产类型': a, '期数': v['n'], '发行规模(亿元)': num(v['scale'])}
                  for a, v in sorted(d['assets'].items(), key=lambda kv: -kv[1]['scale'])]
        std_rows.append({
            '分层结构': ratio_str, '层级顺序': layer_display, '期数': d['n'],
            '发行规模(亿元)': num(d['scale']), '占比(%)': pct(d['scale'], total_std),
            '主要资产': '；'.join(f"{x['资产类型']} {x['发行规模(亿元)']:.2f}亿（{x['期数']}期）" for x in assets),
            '资产明细': assets,
            '底层变体': dict(d['variants']),
        })

    # 非标/中保登结构
    nonstd_summary = []
    for (venue, ratio_str, layer_str), d in sorted(nonstd_rows.items(), key=lambda kv: -kv[1]['scale']):
        assets = '；'.join(f"{a} {v['scale']:.2f}亿（{v['n']}期）" for a, v in sorted(d['assets'].items(), key=lambda kv: -kv[1]['scale']))
        nonstd_summary.append({'发行场所': venue, '分层结构': ratio_str, '层级顺序': layer_str,
                               '期数': d['n'], '发行规模(亿元)': num(d['scale']), '对应资产': assets})

    # 90:3:2:5 单拆
    top = [x for x in std_rows if x['分层结构'] == '90:3:2:5']
    top = top[0] if top else None
    top_split = []
    if top:
        for variant, n in sorted(top['底层变体'].items(), key=lambda kv: -kv[1]):
            # 根据 exact 行重新取资产明细
            ex = std_exact[('90:3:2:5', variant)]
            top_split.append({
                '层级顺序': variant, '期数': n, '发行规模(亿元)': num(ex['scale']),
                '资产明细': '；'.join(f"{a} {v['scale']:.2f}亿（{v['n']}期）" for a, v in sorted(ex['assets'].items(), key=lambda kv: -kv[1]['scale'])),
            })

    # 非标按大类合并（平层非标+非标中的平层合并）
    flat_n = structured_n = ccdc_n = unlayered_n = 0
    flat_scale = structured_scale = ccdc_scale = unlayered_scale = Decimal(0)
    ccdc_structs = []
    for x in nonstd_summary:
        if x['发行场所'] in ('平层非标', '非标') and x['层级顺序'] == '平层':
            flat_n += x['期数']; flat_scale += Decimal(str(x['发行规模(亿元)']))
        elif x['发行场所'] == '结构化非标':
            structured_n += x['期数']; structured_scale += Decimal(str(x['发行规模(亿元)']))
        elif x['发行场所'] == '中保登':
            ccdc_n += x['期数']; ccdc_scale += Decimal(str(x['发行规模(亿元)']))
            ccdc_structs.append(f"{x['分层结构']}（{x['期数']}期{x['发行规模(亿元)']:.2f}亿）")
        else:
            unlayered_n += x['期数']; unlayered_scale += Decimal(str(x['发行规模(亿元)']))
    nonstd_grouped = [
        {'类别': '平层（100%）', '期数': flat_n, '发行规模(亿元)': num(flat_scale)},
        {'类别': '结构化平层（75:25）', '期数': structured_n, '发行规模(亿元)': num(structured_scale)},
        {'类别': '中保登多档结构', '期数': ccdc_n, '发行规模(亿元)': num(ccdc_scale), '结构明细': '；'.join(ccdc_structs)},
        {'类别': '未分层（100%）', '期数': unlayered_n, '发行规模(亿元)': num(unlayered_scale)},
    ]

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
        'period': '2026-01-08~2026-12-25',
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
        'notes': [
            '按项目发行规模（规模列）去重统计，每个项目只计一次；同一项目多行获配记录不重复计算。',
            '主表仅统计上交所、深交所、银行间，共165期、1613.110亿元；中保登及非标36期、345.003亿元单列。',
            '90:3:2:5 的底层为受益权时33期338亿元，底层为次级时23期228亿元。',
            '尚赢3-3 分层占比8.3%按对应金额还原为83%；两家续发东裕5号按对应金额/规模还原为95.2:4.8。',
        ],
    }

    # 写 CSV
    with open(OUT / '分层结构_交易所银行间.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(std_rows[0].keys()))
        w.writeheader()
        for x in std_rows:
            w.writerow({k: v for k, v in x.items() if k not in ('资产明细', '底层变体')})
    with open(OUT / '分层结构_明细_交易所银行间.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['分层结构', '层级顺序', '期数', '发行规模(亿元)', '发行场所'])
        w.writeheader()
        for (ratio_str, layer_str), d in sorted(std_exact.items(), key=lambda kv: -kv[1]['scale']):
            w.writerow({'分层结构': ratio_str, '层级顺序': layer_str, '期数': d['n'],
                        '发行规模(亿元)': num(d['scale']), '发行场所': '；'.join(f'{k}{v}期' for k, v in d['venues'].items())})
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

    print(f"项目 {n_all} 期、发行规模 {total_all:.3f} 亿元；交易所+银行间 {n_std} 期、{total_std:.3f} 亿元")
    print('\n交易所+银行间结构：')
    for x in std_rows:
        print(f"  {x['分层结构']:<22} {x['层级顺序']:<32} {x['期数']:>2}期 {x['发行规模(亿元)']:>8.2f}亿 ({x['占比(%)']:>5.2f}%)  {x['主要资产']}")
    print('\n90:3:2:5 分底层：')
    for x in top_split: print(' ', x)
    print('\n非标及中保登：')
    for x in nonstd_summary: print(' ', x)
    print('\n比例还原：')
    for x in adjusted: print(' ', x)


if __name__ == '__main__':
    main()
