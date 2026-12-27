# -*- coding: utf-8 -*-
"""吴沛智 2026Q4 在管机构投资获配亮点（Q3 对照）。

口径：
- 台账：2026年ABS发行台账-1225-定稿；Q3 = 2026-07-01 ~ 2026-09-30，
  Q4 = 2026-10-01 ~ 2026-12-25。
- 负责人映射沿用最新机构名单口径（含 2026-12-26 用户确认的人工归属；韩易阳不计入）。
- 全资产、全场所、全分层；按“认购份额”（最终获配，亿元）汇总。
- 银行系 = 银行 + 理财子；非银系 = 剔除银行和理财子后的公募基金、券商系、
  保险资管、信托及其他非银。
- 同一机构多条线按主体合并（沿用 base_entity，华泰保兴基金单列为公募基金）。
"""
import csv
import importlib.util
import json
import sys
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import openpyxl

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from abs_common import normalize_investor_name  # noqa: E402

LEDGER = ROOT / 'deliverables/ledger/03_final/2026年ABS发行台账-1225-定稿.xlsx'
OWNER_SCRIPT = ROOT / 'deliverables/analysis/20261224_吴沛智Q4投资规模_最新名单/统计.py'
TOP_SCRIPT = ROOT / 'deliverables/analysis/20261226_各负责人前十大获配机构/统计.py'

_s1 = importlib.util.spec_from_file_location('owner_stats', OWNER_SCRIPT)
_m1 = importlib.util.module_from_spec(_s1)
_s1.loader.exec_module(_m1)
owner_of = _m1.owner_of

_s2 = importlib.util.spec_from_file_location('top_stats', TOP_SCRIPT)
_m2 = importlib.util.module_from_spec(_s2)
_s2.loader.exec_module(_m2)
base_entity = _m2.base_entity

WM_EXCLUDE = {'员工理财', '理财定制'}
Q3_START, Q3_END = datetime(2026, 7, 1), datetime(2026, 10, 1)
Q4_START, Q4_END = datetime(2026, 10, 1), datetime(2027, 1, 1)


def pct(a, b):
    if not b:
        return None
    return float((Decimal(a) / Decimal(b) * Decimal(100)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def num(v):
    return float(Decimal(v).quantize(Decimal('0.001'), rounding=ROUND_HALF_UP))


def entity(name):
    # 华泰保兴基金是公募基金，不能被“华泰”前缀误并入华泰证券
    if name == '华泰保兴基金':
        return name
    return base_entity(name)


def classify(name):
    """返回 (大类, 细类)。"""
    if name in WM_EXCLUDE:
        return '非银系', '其他非银'
    if '理财' in name:
        return '银行系', '理财子'
    if '银行' in name or '农商' in name:
        return '银行系', '银行'
    if '基金' in name:
        return '非银系', '公募基金'
    if '信托' in name:
        return '非银系', '信托'
    if '资产' in name or '养老' in name:
        return '非银系', '保险资管'
    if any(k in name for k in (
        '证券', '中信', '建投', '广发', '兴业', '光大', '国开', '国联',
        '中金', '招商', '申万', '国信', '海通', '国泰', '财通', '西部',
        '东吴', '天风', '信达', '首创', '华宝', '银河', '中泰', '东方', '国投',
    )):
        return '非银系', '券商系'
    return '非银系', '其他非银'


def main():
    ws = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)['总表']
    it = iter(ws.values)
    h = next(it)

    # 全市场总量、吴沛智总量、结构、明细
    market = {'Q3': Decimal(0), 'Q4': Decimal(0)}
    market_projects = {'Q3': set(), 'Q4': set()}
    owner_totals = {'Q3': defaultdict(Decimal), 'Q4': defaultdict(Decimal)}
    wu_projects = {'Q3': set(), 'Q4': set()}
    wu_total = {'Q3': Decimal(0), 'Q4': Decimal(0)}
    major = {'Q3': defaultdict(Decimal), 'Q4': defaultdict(Decimal)}  # 银行/理财子/非银系
    nonbank_sub = {'Q3': defaultdict(Decimal), 'Q4': defaultdict(Decimal)}
    entity_amt = {'Q3': defaultdict(Decimal), 'Q4': defaultdict(Decimal)}
    asset_amt = {'Q3': defaultdict(Decimal), 'Q4': defaultdict(Decimal)}
    venue_amt = {'Q3': defaultdict(Decimal), 'Q4': defaultdict(Decimal)}
    raw_amt = {'Q3': defaultdict(Decimal), 'Q4': defaultdict(Decimal)}

    for v in it:
        r = dict(zip(h, v))
        d = r.get('簿记时间')
        a = r.get('认购份额')
        if not isinstance(d, datetime) or not isinstance(a, (int, float)) or isinstance(a, bool):
            continue
        if Q3_START <= d < Q3_END:
            q = 'Q3'
        elif Q4_START <= d < Q4_END:
            q = 'Q4'
        else:
            continue

        amt = Decimal(str(a))
        name = normalize_investor_name(str(r.get('认购机构') or '').strip())
        project = str(r.get('项目名称') or '').strip()
        pkey = (project, d.strftime('%Y-%m-%d'))
        market[q] += amt
        market_projects[q].add(pkey)

        owner, _ = owner_of(name)
        owner_totals[q][owner] += amt
        if owner != '吴沛智':
            continue

        wu_total[q] += amt
        wu_projects[q].add(pkey)
        raw_amt[q][name] += amt
        entity_amt[q][entity(name)] += amt

        big, sub = classify(name)
        major_group = '非银系' if big == '非银系' else sub
        major[q][major_group] += amt
        if big == '非银系':
            nonbank_sub[q][sub] += amt

        asset_amt[q][str(r.get('资产类型') or '').strip()] += amt
        venue_amt[q][str(r.get('发行场所') or '').strip()] += amt

    # 校验拆分恒等
    for q in ('Q3', 'Q4'):
        assert major[q]['银行'] + major[q]['理财子'] + major[q]['非银系'] == wu_total[q]
        assert sum(nonbank_sub[q].values(), Decimal(0)) == major[q]['非银系']
        assert sum(owner_totals[q].values(), Decimal(0)) == market[q]

    q3, q4 = wu_total['Q3'], wu_total['Q4']
    delta = q4 - q3

    def row(label, a3, a4):
        d = a4 - a3
        return {
            '类别': label,
            'Q3获配(亿元)': num(a3), 'Q3占比(%)': pct(a3, q3),
            'Q4获配(亿元)': num(a4), 'Q4占比(%)': pct(a4, q4),
            '增量(亿元)': num(d), '增幅(%)': pct(d, a3),
            '对总增量贡献(%)': pct(d, delta) if delta > 0 else None,
        }

    bank3, bank4 = major['Q3']['银行'], major['Q4']['银行']
    wm3, wm4 = major['Q3']['理财子'], major['Q4']['理财子']
    nb3, nb4 = major['Q3']['非银系'], major['Q4']['非银系']
    summary = [
        row('银行', bank3, bank4),
        row('理财子', wm3, wm4),
        row('银行系合计', bank3 + wm3, bank4 + wm4),
        row('非银系', nb3, nb4),
        row('合计', q3, q4),
    ]

    # 非银细分
    nonbank_rows = []
    for label in ['公募基金', '券商系', '保险资管', '信托', '其他非银']:
        a3, a4 = nonbank_sub['Q3'].get(label, Decimal(0)), nonbank_sub['Q4'].get(label, Decimal(0))
        d = a4 - a3
        s3, s4 = pct(a3, nb3), pct(a4, nb4)
        nonbank_rows.append({
            '非银细分': label,
            'Q3获配(亿元)': num(a3), 'Q4获配(亿元)': num(a4),
            '增量(亿元)': num(d), '增幅(%)': pct(d, a3),
            '占非银Q3(%)': s3, '占非银Q4(%)': s4,
            '占非银变化(pct)': round(s4 - s3, 2) if s3 is not None and s4 is not None else None,
            '占总额Q4(%)': pct(a4, q4),
            '贡献非银增量(%)': pct(d, nb4 - nb3) if nb4 > nb3 else None,
        })
    nonbank_rows.sort(key=lambda x: -x['Q4获配(亿元)'])

    # 机构主体排名
    all_entities = set(entity_amt['Q3']) | set(entity_amt['Q4'])
    entity_rows = []
    for e in all_entities:
        a3, a4 = entity_amt['Q3'].get(e, Decimal(0)), entity_amt['Q4'].get(e, Decimal(0))
        d = a4 - a3
        entity_rows.append({
            '机构': e,
            'Q3获配(亿元)': num(a3), 'Q4获配(亿元)': num(a4),
            '增量(亿元)': num(d), '增幅(%)': pct(d, a3),
            '占吴沛智Q4(%)': pct(a4, q4),
        })
    entity_rows.sort(key=lambda x: (-x['Q4获配(亿元)'], x['机构']))

    # 资产、场所
    asset_rows = []
    for a in set(asset_amt['Q3']) | set(asset_amt['Q4']):
        a3, a4 = asset_amt['Q3'].get(a, Decimal(0)), asset_amt['Q4'].get(a, Decimal(0))
        asset_rows.append({
            '资产类型': a, 'Q3获配(亿元)': num(a3), 'Q4获配(亿元)': num(a4),
            '增量(亿元)': num(a4 - a3), '增幅(%)': pct(a4 - a3, a3),
            'Q3占比(%)': pct(a3, q3), 'Q4占比(%)': pct(a4, q4),
        })
    asset_rows.sort(key=lambda x: -x['Q4获配(亿元)'])

    venue_rows = []
    for v in set(venue_amt['Q3']) | set(venue_amt['Q4']):
        a3, a4 = venue_amt['Q3'].get(v, Decimal(0)), venue_amt['Q4'].get(v, Decimal(0))
        venue_rows.append({
            '发行场所': v, 'Q3获配(亿元)': num(a3), 'Q4获配(亿元)': num(a4),
            '增量(亿元)': num(a4 - a3), '增幅(%)': pct(a4 - a3, a3),
            'Q3占比(%)': pct(a3, q3), 'Q4占比(%)': pct(a4, q4),
        })
    venue_rows.sort(key=lambda x: -x['Q4获配(亿元)'])

    # 集中度、增量贡献、覆盖
    def top_sum(r, k, field):
        return sum(Decimal(str(x['Q4获配(亿元)'] if field == 'Q4' else x['Q3获配(亿元)'])) for x in r[:k])

    by_q3 = sorted(entity_rows, key=lambda x: -x['Q3获配(亿元)'])
    top_k = {}
    for k in (2, 5, 10):
        q3_top = sum(Decimal(str(x['Q3获配(亿元)'])) for x in by_q3[:k])
        q4_top = sum(Decimal(str(x['Q4获配(亿元)'])) for x in entity_rows[:k])
        top_k[f'top{k}'] = {
            'Q3获配(亿元)': num(q3_top), 'Q3占比(%)': pct(q3_top, q3),
            'Q4获配(亿元)': num(q4_top), 'Q4占比(%)': pct(q4_top, q4),
            '占比变化(pct)': round(pct(q4_top, q4) - pct(q3_top, q3), 2),
        }

    delta_top5 = sorted(entity_rows, key=lambda x: -x['增量(亿元)'])[:5]
    delta_top5_sum = sum(Decimal(str(x['增量(亿元)'])) for x in delta_top5)

    q4_rank = sorted(owner_totals['Q4'].items(), key=lambda kv: -kv[1])
    q3_rank = sorted(owner_totals['Q3'].items(), key=lambda kv: -kv[1])

    result = {
        'source': str(LEDGER.relative_to(ROOT)),
        'period': {'Q3': '2026-07-01~2026-09-30', 'Q4': '2026-10-01~2026-12-25'},
        'market': {
            'Q3获配(亿元)': num(market['Q3']), 'Q4获配(亿元)': num(market['Q4']),
            '增量(亿元)': num(market['Q4'] - market['Q3']),
            '增幅(%)': pct(market['Q4'] - market['Q3'], market['Q3']),
        },
        'wu': {
            'Q3获配(亿元)': num(q3), 'Q4获配(亿元)': num(q4),
            '增量(亿元)': num(delta), '增幅(%)': pct(delta, q3),
            'Q3占全市场(%)': pct(q3, market['Q3']), 'Q4占全市场(%)': pct(q4, market['Q4']),
            '全市场份额变化(pct)': round(pct(q4, market['Q4']) - pct(q3, market['Q3']), 2),
            '对全市场增量贡献(%)': pct(delta, market['Q4'] - market['Q3']),
            'Q3负责人排名': [x[0] for x in q3_rank].index('吴沛智') + 1,
            'Q4负责人排名': [x[0] for x in q4_rank].index('吴沛智') + 1,
            'Q4领先第二名(亿元)': num(q4_rank[0][1] - q4_rank[1][1]),
            'Q4机构主体数': len(entity_amt['Q4']),
            'Q4机构条线数': len(raw_amt['Q4']),
        },
        'summary': summary,
        'nonbank_detail': nonbank_rows,
        'entities': entity_rows,
        'assets': asset_rows,
        'venues': venue_rows,
        'concentration': top_k,
        'delta_drivers': {
            'top5': delta_top5,
            'top5_delta_sum(亿元)': num(delta_top5_sum),
            'top5_delta_share_of_total_delta(%)': pct(delta_top5_sum, delta),
        },
        'project_coverage': {
            'Q3吴沛智参与期数': len(wu_projects['Q3']), 'Q3全市场期数': len(market_projects['Q3']),
            'Q3覆盖率(%)': pct(len(wu_projects['Q3']), len(market_projects['Q3'])),
            'Q4吴沛智参与期数': len(wu_projects['Q4']), 'Q4全市场期数': len(market_projects['Q4']),
            'Q4覆盖率(%)': pct(len(wu_projects['Q4']), len(market_projects['Q4'])),
        },
        'asset_top2': {
            'Q3获配(亿元)': num(sum(Decimal(str(x['Q3获配(亿元)'])) for x in asset_rows[:2])),
            'Q3占比(%)': pct(sum(Decimal(str(x['Q3获配(亿元)'])) for x in asset_rows[:2]), q3),
            'Q4获配(亿元)': num(sum(Decimal(str(x['Q4获配(亿元)'])) for x in asset_rows[:2])),
            'Q4占比(%)': pct(sum(Decimal(str(x['Q4获配(亿元)'])) for x in asset_rows[:2]), q4),
            'Q4资产': [x['资产类型'] for x in asset_rows[:2]],
        },
        'notes': [
            '全部资产、全部场所、全部分层；按认购份额（最终获配，亿元）汇总。',
            '银行系=银行+理财子；非银系=公募基金、券商系、保险资管、信托及其他非银。',
            '同一机构多条线按主体合并；华泰保兴基金按公募基金单列。',
            'Q3 与 Q4 均按最新机构负责人名单口径重算。',
        ],
    }

    with open(OUT / '吴沛智Q3Q4结构汇总.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader(); w.writerows(summary)
    with open(OUT / '吴沛智非银细分.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(nonbank_rows[0].keys()))
        w.writeheader(); w.writerows(nonbank_rows)
    with open(OUT / '吴沛智Q4机构排名.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(entity_rows[0].keys()))
        w.writeheader(); w.writerows(entity_rows)
    with open(OUT / '吴沛智Q4资产结构.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(asset_rows[0].keys()))
        w.writeheader(); w.writerows(asset_rows)
    (OUT / '结果.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f"台账：{LEDGER.name}；Q3={q3:.3f}，Q4={q4:.3f}，增量={delta:+.3f}（{pct(delta, q3):+.2f}%）")
    for x in summary:
        print(f"{x['类别']:<6} Q3={x['Q3获配(亿元)']:>8.3f} ({x['Q3占比(%)']:>5.2f}%)  "
              f"Q4={x['Q4获配(亿元)']:>8.3f} ({x['Q4占比(%)']:>5.2f}%)  增量={x['增量(亿元)']:>+8.3f}  "
              f"增幅={x['增幅(%)'] if x['增幅(%)'] is not None else 0:>+7.2f}%  "
              f"贡献={x['对总增量贡献(%)'] if x['对总增量贡献(%)'] is not None else 0:>5.2f}%")
    print('\n非银细分：')
    for x in nonbank_rows:
        print(f"  {x['非银细分']:<6} Q3={x['Q3获配(亿元)']:>7.3f}  Q4={x['Q4获配(亿元)']:>7.3f}  "
              f"增量={x['增量(亿元)']:>+7.3f}  增幅={x['增幅(%)'] if x['增幅(%)'] is not None else 0:>+7.2f}%  "
              f"占非银Q4={x['占非银Q4(%)']:>5.2f}% 变化={x['占非银变化(pct)']:>+5.2f}pct")


if __name__ == '__main__':
    main()
