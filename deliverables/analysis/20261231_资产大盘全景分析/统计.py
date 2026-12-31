"""京东资产大盘全景分析：底层资产余额、渠道、ABS发行/存量、场所与风险统一底稿。"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, time, timedelta
from pathlib import Path

import openpyxl

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))

import abs_balance_panel  # noqa: E402
import asset_distribution_panel  # noqa: E402

LEDGERS = {
    2024: ROOT / 'deliverables/ledger/01_source/2024年ABS发行台账.xlsx',
    2025: ROOT / 'deliverables/ledger/01_source/2025年ABS发行台账.xlsx',
    2026: ROOT / 'deliverables/ledger/03_final/2026年ABS发行台账-1225-定稿.xlsx',
}
RISK_SNAPSHOT = ROOT / 'data/risk_performance_snapshot.json'
CONSUMER_DIR = ROOT / 'deliverables/dashboards/03_source/consumer_assets'
WHITE_DAILY = CONSUMER_DIR / '白条大盘余额_20260829092239490.xlsx'
GOLD_DAILY = CONSUMER_DIR / '金条大盘余额_20260827134213874.xlsx'
CLIENT_EXCEL = Path(os.environ.get('JD_ASSET_EXCEL', OUT / '原始素材' / '京东各类资产基本情况-20260630-交银理财.xlsx'))

STD_VENUES = {'上交所', '深交所', '银行间'}
CHANNEL_ORDER = ['赊销', '信托', '助贷/联合贷', '小贷', '京东消金']


def r2(x):
    return None if x is None else round(float(x), 2)


def share(part, total):
    return round(float(part) / float(total) * 100, 2) if total else 0.0


def parse_date(value):
    if isinstance(value, datetime):
        return value.strftime('%Y-%m-%d')
    if isinstance(value, (int, float)):
        return (datetime(1899, 12, 30) + timedelta(days=float(value))).strftime('%Y-%m-%d')
    return str(value)[:10]


def parse_cost(value):
    """ALL-IN成本：数值直接取；文本取百分号前数值；Excel误存为time的按天分数还原。"""
    if value is None:
        return None
    if isinstance(value, datetime):
        return None
    if isinstance(value, time):
        return value.hour / 24 + value.minute / 1440 + value.second / 86400 + value.microsecond / 86400e6
    if isinstance(value, (int, float)):
        return float(value)
    match = re.match(r'^(\d+(?:\.\d+)?)%', str(value).strip())
    return float(match.group(1)) / 100 if match else None


def asset_group(asset):
    a = str(asset).replace(' ', '').strip()
    if '混发' in a:
        return '混发'
    if a in {'赊销白条', '小贷白条', '信托白条', '白条非标'}:
        return '白条'
    if a in {'信托金条', '小贷金条', '金条非标', '信托金条非标'}:
        return '金条'
    if a in {'白条取现', '信托白取', '白取非标', '白条取现非标', '白条取现非标（中保登）'}:
        return '白条取现'
    if a in {'信托企业主贷', '小贷企业主贷', '企业主贷', '企业主贷非标'}:
        return '企业主贷'
    if a in {'京企贷', '小贷京小贷', '信托京小贷', '采购融资', '采购融资+小金采', '小贷采购融资', '采购融资非标', '小金采'}:
        return '京企贷'
    if a in {'金采', '金采非标'}:
        return '金采'
    if a == '保理':
        return '京保贝保理'
    if a in {'外部保理', '外部保理非标'}:
        return '外部保理'
    if a in {'动产质押', '动产非标'}:
        return '动产质押'
    if a in {'融资租赁', '汽车融资租赁'}:
        return '融资租赁'
    return '其他'


def read_ledger(path):
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    ws = wb[wb.sheetnames[0]]
    rows = ws.iter_rows(values_only=True)
    header = next(rows)
    ix = {v: i for i, v in enumerate(header) if v is not None}
    projects = {}
    for row in rows:
        name = str(row[ix['项目名称']] or '').strip()
        if not name:
            continue
        key = (row[ix['序号']], name)
        if key in projects:
            projects[key]['rows'] += 1
            projects[key]['costs'].append(row[ix.get('ALL-IN成本')] if 'ALL-IN成本' in ix else None)
            continue
        projects[key] = {
            'name': name,
            'serial': row[ix['序号']],
            'asset_raw': str(row[ix['资产类型']]).replace(' ', '').strip(),
            'asset': asset_group(row[ix['资产类型']]),
            'venue': str(row[ix['发行场所']]).strip() if '发行场所' in ix else '',
            'scale': float(row[ix['规模']] or 0),
            'date': parse_date(row[ix['簿记时间']]),
            'cost_raw': row[ix.get('ALL-IN成本')] if 'ALL-IN成本' in ix else None,
            'costs': [row[ix.get('ALL-IN成本')] if 'ALL-IN成本' in ix else None],
            'sub': row[ix.get('认购倍数')] if '认购倍数' in ix else None,
            'rows': 1,
        }
    wb.close()
    output = []
    for p in projects.values():
        costs = [parse_cost(c) for c in p.pop('costs') if parse_cost(c) is not None]
        if costs and max(costs) - min(costs) > 1e-7:
            raise ValueError(f'同一项目ALL-IN成本不一致：{p["name"]} {costs}')
        p['cost'] = costs[0] if costs else None
        p['standard'] = p['venue'] in STD_VENUES if p['venue'] else None
        output.append(p)
    return output


def ledger_summary(projects):
    total = sum(p['scale'] for p in projects)
    by_group = defaultdict(lambda: {'count': 0, 'scale': 0.0})
    by_venue = defaultdict(lambda: {'count': 0, 'scale': 0.0})
    by_quarter = defaultdict(lambda: {'count': 0, 'scale': 0.0})
    for p in projects:
        by_group[p['asset']]['count'] += 1
        by_group[p['asset']]['scale'] += p['scale']
        by_venue[p['venue'] or '未标明']['count'] += 1
        by_venue[p['venue'] or '未标明']['scale'] += p['scale']
        month = int(p['date'][5:7])
        q = f'Q{(month - 1) // 3 + 1}'
        by_quarter[q]['count'] += 1
        by_quarter[q]['scale'] += p['scale']
    return {
        'count': len(projects),
        'scale': total,
        'by_group': {k: {'count': v['count'], 'scale': v['scale'], 'share': share(v['scale'], total)} for k, v in sorted(by_group.items(), key=lambda x: -x[1]['scale'])},
        'by_venue': {k: {'count': v['count'], 'scale': v['scale'], 'share': share(v['scale'], total)} for k, v in sorted(by_venue.items(), key=lambda x: -x[1]['scale'])},
        'by_quarter': {k: {'count': v['count'], 'scale': v['scale']} for k, v in sorted(by_quarter.items())},
    }


def weighted_cost(projects):
    valid = [p for p in projects if p['cost'] is not None]
    scale = sum(p['scale'] for p in valid)
    wavg = sum(p['scale'] * p['cost'] for p in valid) / scale if scale else None
    return {
        'project_count': len(projects),
        'cost_project_count': len(valid),
        'total_scale': sum(p['scale'] for p in projects),
        'cost_scale': scale,
        'coverage': share(scale, sum(p['scale'] for p in projects)),
        'weighted_avg': wavg,
    }


def weighted_sub(projects):
    valid = [p for p in projects if isinstance(p['sub'], (int, float))]
    scale = sum(p['scale'] for p in valid)
    wavg = sum(p['scale'] * float(p['sub']) for p in valid) / scale if scale else None
    return {'project_count': len(valid), 'scale': scale, 'weighted_avg': wavg}


def build_issuance():
    all_projects = {year: read_ledger(path) for year, path in LEDGERS.items()}
    for year, projects in all_projects.items():
        n = len(projects)
        total = sum(p['scale'] for p in projects)
        print(f'{year}: {n}期 / {total:.3f}亿元')
    assert len(all_projects[2024]) == 262 and abs(sum(p['scale'] for p in all_projects[2024]) - 2283.91) < 1e-6
    assert len(all_projects[2025]) == 308 and abs(sum(p['scale'] for p in all_projects[2025]) - 2740.692) < 1e-6
    assert len(all_projects[2026]) == 201 and abs(sum(p['scale'] for p in all_projects[2026]) - 1958.113) < 1e-6

    cutoff_2025 = [p for p in all_projects[2025] if p['date'] <= '2025-12-25']
    assert len(cutoff_2025) == 307

    def scope_rows(projects, standard):
        if standard is True:
            return [p for p in projects if p['standard'] is True]
        if standard is False:
            return [p for p in projects if p['standard'] is False]
        return projects

    summary = {
        'meta': {
            '2026_cutoff': '2026-12-25',
            '2025_full_year_end': '2025-12-30',
            '2025_full_year_scale': sum(p['scale'] for p in all_projects[2025]),
            '2025_same_period_scale': sum(p['scale'] for p in cutoff_2025),
            'project_dedupe': '序号 + 项目名称',
        },
        '2024': ledger_summary(all_projects[2024]),
        '2025_full': ledger_summary(all_projects[2025]),
        '2025_same': ledger_summary(cutoff_2025),
        '2026': ledger_summary(all_projects[2026]),
    }

    # 同比：2025年截至12/25 vs 2026年截至12/25
    yoy = {'total_scale': summary['2026']['scale'] - summary['2025_same']['scale'],
           'total_pct': (summary['2026']['scale'] / summary['2025_same']['scale'] - 1) * 100}
    groups = sorted(set(summary['2025_same']['by_group']) | set(summary['2026']['by_group']))
    yoy['by_group'] = {}
    for g in groups:
        v25 = summary['2025_same']['by_group'].get(g, {'scale': 0.0, 'count': 0})
        v26 = summary['2026']['by_group'].get(g, {'scale': 0.0, 'count': 0})
        yoy['by_group'][g] = {
            'scale_2025': v25['scale'], 'scale_2026': v26['scale'],
            'count_2025': v25['count'], 'count_2026': v26['count'],
            'delta': v26['scale'] - v25['scale'],
            'pct': ((v26['scale'] / v25['scale'] - 1) * 100) if v25['scale'] else None,
            'share_2025': share(v25['scale'], summary['2025_same']['scale']),
            'share_2026': share(v26['scale'], summary['2026']['scale']),
            'share_pp': share(v26['scale'], summary['2026']['scale']) - share(v25['scale'], summary['2025_same']['scale']),
        }
    summary['yoy_same_period'] = yoy

    # 标准 vs 中保登/非标（2025/2026）
    for key, projects in [('2025_same', cutoff_2025), ('2026', all_projects[2026])]:
        std = scope_rows(projects, True)
        nonstd = scope_rows(projects, False)
        entry = {
            'standard': {'count': len(std), 'scale': sum(p['scale'] for p in std)},
            'nonstandard': {'count': len(nonstd), 'scale': sum(p['scale'] for p in nonstd)},
            'by_group_standard': defaultdict(lambda: {'count': 0, 'scale': 0.0}),
            'by_group_nonstandard': defaultdict(lambda: {'count': 0, 'scale': 0.0}),
            'by_asset_venue': defaultdict(lambda: defaultdict(lambda: {'count': 0, 'scale': 0.0})),
        }
        for p in std:
            entry['by_group_standard'][p['asset']]['count'] += 1
            entry['by_group_standard'][p['asset']]['scale'] += p['scale']
        for p in nonstd:
            entry['by_group_nonstandard'][p['asset']]['count'] += 1
            entry['by_group_nonstandard'][p['asset']]['scale'] += p['scale']
        for p in projects:
            entry['by_asset_venue'][p['asset']][p['venue']]['count'] += 1
            entry['by_asset_venue'][p['asset']][p['venue']]['scale'] += p['scale']
        entry['standard']['share'] = share(entry['standard']['scale'], sum(p['scale'] for p in projects))
        entry['nonstandard']['share'] = share(entry['nonstandard']['scale'], sum(p['scale'] for p in projects))
        entry['by_group_standard'] = dict(sorted(entry['by_group_standard'].items(), key=lambda x: -x[1]['scale']))
        entry['by_group_nonstandard'] = dict(sorted(entry['by_group_nonstandard'].items(), key=lambda x: -x[1]['scale']))
        entry['by_asset_venue'] = {g: dict(sorted(v.items(), key=lambda x: -x[1]['scale'])) for g, v in entry['by_asset_venue'].items()}
        summary[f'scope_{key}'] = entry

    # 定价与认购热度（标准三场所、2025与2026同口径）
    pricing = {}
    for key, projects in [('2025_same', cutoff_2025), ('2026', all_projects[2026])]:
        std = scope_rows(projects, True)
        nonstd = scope_rows(projects, False)
        item = {'standard': weighted_cost(std), 'nonstandard': weighted_cost(nonstd),
                'all': weighted_cost(projects), 'standard_sub': weighted_sub(std),
                'by_group_standard': {}, 'by_group_standard_sub': {}}
        item['standard']['weighted_avg'] = round(item['standard']['weighted_avg'] * 100, 3) if item['standard']['weighted_avg'] is not None else None
        item['nonstandard']['weighted_avg'] = round(item['nonstandard']['weighted_avg'] * 100, 3) if item['nonstandard']['weighted_avg'] is not None else None
        item['all']['weighted_avg'] = round(item['all']['weighted_avg'] * 100, 3) if item['all']['weighted_avg'] is not None else None
        item['standard_sub']['weighted_avg'] = r2(item['standard_sub']['weighted_avg']) if item['standard_sub']['weighted_avg'] is not None else None
        for g in sorted(set(p['asset'] for p in std)):
            gs = [p for p in std if p['asset'] == g]
            c = weighted_cost(gs)
            c['weighted_avg'] = round(c['weighted_avg'] * 100, 3) if c['weighted_avg'] is not None else None
            item['by_group_standard'][g] = c
            s = weighted_sub(gs)
            s['weighted_avg'] = r2(s['weighted_avg']) if s['weighted_avg'] is not None else None
            item['by_group_standard_sub'][g] = s
        item['by_group_standard'] = dict(sorted(item['by_group_standard'].items(), key=lambda x: -x[1]['total_scale']))
        pricing[key] = item
    summary['pricing'] = pricing

    # 2026年1-9月ALL-IN复算校验
    sep = [p for p in all_projects[2026] if p['date'] <= '2026-09-30']
    sep_cost = sum(p['scale'] * p['cost'] for p in sep if p['cost'] is not None) / sum(p['scale'] for p in sep if p['cost'] is not None)
    assert abs(sep_cost - 0.021546439528798097) < 1e-6, sep_cost
    summary['validation_2026_1_9_allin'] = r2(sep_cost * 100)
    return summary


def build_underlying():
    data = asset_distribution_panel.compute_data()
    periods = [p['date'] for p in data['periods']]
    assert periods[-1] == '2026-06-01'
    records = []
    for i, date in enumerate(periods):
        for asset in data['assets']:
            part_map = {p['name']: p['values'][i] or 0.0 for p in asset['parts']}
            total = asset['totals'][i]
            for ch, val in part_map.items():
                records.append({'date': date, 'asset': asset['name'], 'channel': ch,
                                'amount': val, 'asset_total': total, 'share': share(val, total)})
    latest_i = periods.index('2026-06-01')
    latest = {'date': '2026-06-01', 'assets': {}, 'channels': {c: 0.0 for c in CHANNEL_ORDER}, 'total': 0.0}
    for asset in data['assets']:
        total = asset['totals'][latest_i]
        parts = {p['name']: p['values'][latest_i] or 0.0 for p in asset['parts']}
        latest['assets'][asset['name']] = {'total': total, 'parts': parts,
                                           'shares': {k: share(v, total) for k, v in parts.items()}}
        latest['total'] += total
        for ch, val in parts.items():
            latest['channels'][ch] += val
    latest['channel_shares'] = {k: share(v, latest['total']) for k, v in latest['channels'].items()}
    assert abs(latest['total'] - 5685.0) < 1e-6

    def snapshot(date):
        idx = periods.index(date)
        out = {'date': date, 'assets': {}, 'channels': {c: 0.0 for c in CHANNEL_ORDER}, 'total': 0.0}
        for asset in data['assets']:
            total = asset['totals'][idx]
            parts = {p['name']: p['values'][idx] or 0.0 for p in asset['parts']}
            out['assets'][asset['name']] = {'total': total, 'parts': parts,
                                            'shares': {k: share(v, total) for k, v in parts.items()}}
            out['total'] += total
            for ch, val in parts.items():
                out['channels'][ch] += val
        out['channel_shares'] = {k: share(v, out['total']) for k, v in out['channels'].items()}
        return out

    selected = {d[:7]: snapshot(d) for d in ['2023-12-01', '2024-12-01', '2025-06-01', '2025-12-01', '2026-06-01']}
    return {'source': data['source'], 'sheet': data['sheet'], 'retrievedAt': data['retrievedAt'],
            'unit': '亿元（与原动态池余额一致）', 'periods': periods, 'latest': latest,
            'selected': selected, 'records': records}


def build_abs_balance():
    data = abs_balance_panel.compute_data()
    assert abs(data['periods'][-1]['total'] - 2240.6) < 1e-6

    def group_name(name):
        if '混发' in name:
            return '混发'
        if '白条' in name and '取' not in name:
            return '白条'
        if '金条' in name:
            return '金条'
        if '取现' in name or '白取' in name:
            return '白条取现'
        return name

    periods = []
    for p in data['periods']:
        groups = defaultdict(float)
        for r in p['records']:
            groups[group_name(r['name'])] += r['total']
        std = sum(p['channels'][v] for v in STD_VENUES)
        periods.append({
            'date': p['date'], 'total': p['total'], 'channels': p['channels'],
            'standard': std, 'nonstandard': p['total'] - std,
            'standard_share': share(std, p['total']),
            'groups': dict(groups),
            'records': p['records'],
        })
    latest = periods[-1]
    by_asset_venue = []
    for r in latest['records']:
        by_asset_venue.append({'asset': r['name'], 'group': group_name(r['name']),
                               'channels': r['channels'], 'total': r['total']})
    return {'periods': periods, 'latest': latest, 'by_asset_venue': by_asset_venue}


def build_securitization(underlying, abs_balance):
    # 底层余额与ABS存量按资产组匹配：白条类/金条类/白条取现类；混发单列不摊分
    pairs = [('2025-12', '2025-12-31'), ('2026-06', '2026-06-30')]
    out = {}
    for ukey, akey in pairs:
        u = underlying['selected'][ukey]
        ab = next(p for p in abs_balance['periods'] if p['date'].startswith(akey[:7]))
        row = {'underlying_total': u['total'], 'abs_total': ab['total'], 'rate': share(ab['total'], u['total']),
               'standard_abs': ab['standard'], 'nonstandard_abs': ab['nonstandard'],
               'standard_abs_share': ab['standard_share'], 'by_asset': {}}
        for asset, ab_group in [('白条', '白条'), ('金条', '金条'), ('白条取现', '白条取现')]:
            ubal = u['assets'][asset]['total']
            abal = ab['groups'].get(ab_group, 0.0)
            row['by_asset'][asset] = {'underlying': ubal, 'abs_balance': abal, 'rate': share(abal, ubal)}
        row['by_asset']['混发'] = {'underlying': None, 'abs_balance': ab['groups'].get('混发', 0.0), 'rate': None}
        out[ukey] = row
    return out


def parse_page_json(html, marker):
    raw = html.split(marker, 1)[1].split('</script>', 1)[0]
    return json.loads(raw)


def num_pct(text):
    return float(str(text).replace('%', '').strip()) / 100


def build_risk():
    raw = json.loads(RISK_SNAPSHOT.read_text(encoding='utf-8'))
    dynamic = parse_page_json(raw['pages']['dynamic'], '<script id="pool-data" type="application/json">')
    static = parse_page_json(raw['pages']['static'], '<script id="static-data" type="application/json">')
    dyn_periods = [p['date'] for p in dynamic['periods']]
    dyn = {}
    for asset in dynamic['assets']:
        dyn[asset['name']] = {
            'balance': [v['value'] for v in asset['metrics']['balance']],
            'overdue': [num_pct(v['display']) for v in asset['metrics']['overdue']],
            'bad': [num_pct(v['display']) for v in asset['metrics']['bad']],
        }
    dyn_latest = {'date': '2026-06-01', 'assets': {}}
    for name, vals in dyn.items():
        dyn_latest['assets'][name] = {'balance': vals['balance'][-1], 'overdue': vals['overdue'][-1], 'bad': vals['bad'][-1]}
    assert abs(dyn['现金贷']['balance'][-1] - (dyn['金条']['balance'][-1] + dyn['白取']['balance'][-1])) < 1e-6

    def dyn_at(ym):
        idx = dyn_periods.index(ym)
        return {name: {'balance': vals['balance'][idx], 'overdue': vals['overdue'][idx], 'bad': vals['bad'][idx]} for name, vals in dyn.items()}

    static_periods = static['periods']
    static_map = {p['date']: {r['name']: r for r in p['records']} for p in static_periods}
    return {
        'source': raw['sources'],
        'dynamic': {'periods': dyn_periods, 'latest': dyn_latest,
                    '2025-12': {'assets': dyn_at('2025-12-01')},
                    '2023-06': {'assets': dyn_at('2023-06-01')}, 'notes': dynamic['notes']},
        'static': {'periods': [p['date'] for p in static_periods], 'by_date': {d: list(m.values()) for d, m in static_map.items()}},
        'static_latest': static_map.get('2025-12-31'),
        'static_2024_12': static_map.get('2024-12-31'),
        'static_2025_06': static_map.get('2025-06-30'),
        'vintage': [
            {'asset': '京东金条', 'metric': '历史累计违约率 / 累计不良率', 'sample': '2021—2025年样本，观察至M54',
             'takeaway': '累计违约率多数约1%—2%，累计不良率约0.5%—1.8%；跨批次曲线整体平稳。',
             'files': '原始vintage图/金条_历史累计违约率.png；原始vintage图/金条_历史累计不良率.png'},
            {'asset': '白条取现', 'metric': '累计逾期率 / 累计不良率', 'sample': '2022—2025年样本，观察至M40',
             'takeaway': '累计逾期率多数约1.5%—2.5%，累计不良率约1%—2%；较早期批次略有抬升。',
             'files': '原始vintage图/白条取现_累计逾期率.png；原始vintage图/白条取现_累计不良率.png'},
            {'asset': '京东白条', 'metric': '静态池累计表现（图内未标指标名，纵轴0—5%）', 'sample': '2021—2025年样本，观察至M54',
             'takeaway': '曲线成熟后多数约1%—2%，个别2021年批次最高约2.4%。',
             'files': '原始vintage图/白条_静态池曲线.png'},
            {'asset': '企业主贷', 'metric': '逾期90天以上历史累计表现', 'sample': '2023—2025年样本，观察至M30',
             'takeaway': '成熟期约1.5%—3.6%；2025年新增批次偏高，约3%—3.6%，需重点跟踪。',
             'files': '原始vintage图/企业主贷_90天以上逾期率.png'},
            {'asset': '金采', 'metric': '逾期61—90天累计逾期率', 'sample': '2021—2025年样本，观察至M24',
             'takeaway': '成熟期约0.3%—1.1%，多数批次约0.4%—0.9%。',
             'files': '原始vintage图/金采_61至90天逾期率.png'},
            {'asset': '京企贷', 'metric': '静态池90天以上逾期率', 'sample': '2021—2026年样本，观察至M15',
             'takeaway': 'M15约0.18%—0.62%，多数批次约0.25%—0.5%。',
             'files': '原始vintage图/京企贷_90天以上逾期率.png'},
            {'asset': '动产质押', 'metric': '动态池逾期率 / 违约率', 'sample': '2022、2023、2024、2025年1—4月',
             'takeaway': '依次为0.03%、0.14%、0.00%、0.00%；2025年4月末违约率0.00%，资产质量优。',
             'files': 'Excel「静态vintage图」A111—A112'},
        ],
        'excel_notes': {
            '企业主贷_2025末存量': 371.49,
            '企业主贷_2025末动态不良率': 1.51,
            '动产质押_2025年4月末违约率': 0.0,
        },
    }


def read_white_daily():
    wb = openpyxl.load_workbook(WHITE_DAILY, data_only=True)
    ws = wb['白条大盘余额']
    rows = list(ws.iter_rows(values_only=True))
    dates = [str(x) for x in rows[1][2:]]
    # rows 4-9: 白条消费/分分卡/消费贷汇总/取现/取现汇总/汇总
    labels = {'白条消费': 3, '分分卡': 4, '消费贷汇总': 5, '取现': 6, '取现汇总': 7, '汇总': 8}
    latest_idx = 0
    snapshot = {}
    for k, ridx in labels.items():
        snapshot[k] = rows[ridx][2]
    first = {k: rows[ridx][-1] for k, ridx in labels.items()}
    assert dates[0] == '2026-08-28' and dates[-1] == '2026-08-18'

    ws2 = wb['白条消费余额by资金类型']
    r2rows = list(ws2.iter_rows(values_only=True))
    channels = {'赊销': 2, '信托': 3, '小贷': 4, '助贷100%': 5, '助贷联合贷': 6, '汇总': 7}
    by_biz = {}
    for biz, start in [('白条消费', 3), ('取现', 9), ('分分卡', 15)]:
        row = r2rows[start]
        assert row[1] == '2026-08-28'
        by_biz[biz] = {k: (row[col] or 0.0) / 1e8 for k, col in channels.items()}
        assert abs(sum(v for k, v in by_biz[biz].items() if k != '汇总') - by_biz[biz]['汇总']) < 1e-6
    aggregate = {k: sum(by_biz[b][k] for b in by_biz) for k in channels}

    # 二级业务线（万元转亿元）
    ws_sub = wb['白条消费余额by资金类型2']
    subrows = list(ws_sub.iter_rows(values_only=True))
    cur_biz = None
    sublines = defaultdict(list)
    for row in subrows[3:]:
        if row[0] and str(row[0]) != '2026-08-28':
            break
        if row[1]:
            cur_biz = row[1]
        if row[2] and not str(row[2]).endswith('汇总') and isinstance(row[8], (int, float)):
            sublines[cur_biz].append({'name': row[2], 'amount': row[8] / 10000})
    for biz, target in [('白条消费', by_biz['白条消费']['汇总']), ('取现', by_biz['取现']['汇总']), ('分分卡', by_biz['分分卡']['汇总'])]:
        assert abs(sum(x['amount'] for x in sublines[biz]) - target) < 0.05, (biz, sublines[biz], target)

    # by资方：前向填充业务线/资金类型
    ws3 = wb['白条大盘余额by资方']
    r3rows = list(ws3.iter_rows(values_only=True))
    cur_biz = cur_ft = None
    funders = []
    for row in r3rows[3:]:
        if row[0]:
            cur_biz = row[0]
        if row[1]:
            cur_ft = row[1]
        if cur_biz == '汇总' or not row[2] or not isinstance(row[3], (int, float)):
            continue
        funders.append({'biz': cur_biz, 'funding_type': cur_ft, 'name': row[2], 'amount': row[3] / 1e8})
    top_by_type = {}
    for ft in ['信托', '助贷', '小贷']:
        merged = defaultdict(float)
        for f in funders:
            if f['funding_type'] == ft:
                merged[f['name']] += f['amount']
        items = [{'name': name, 'amount': amount} for name, amount in merged.items()]
        items.sort(key=lambda x: -x['amount'])
        top_by_type[ft] = items[:5]
        target = aggregate['助贷100%'] + aggregate['助贷联合贷'] if ft == '助贷' else aggregate[ft]
        assert abs(sum(f['amount'] for f in items) - target) < 0.1, (ft, sum(f['amount'] for f in items), target)
    wb.close()
    return {
        'date': dates[0], 'compare_date': dates[-1],
        'unit': '亿元',
        'overview': {k: v / 1e8 for k, v in snapshot.items()},
        'overview_first': {k: v / 1e8 for k, v in first.items()},
        'by_biz_channels': by_biz,
        'aggregate_channels': {k: v for k, v in aggregate.items() if k != '汇总'},
        'sublines': dict(sublines),
        'top_funders': top_by_type,
    }


def read_gold_daily():
    wb = openpyxl.load_workbook(GOLD_DAILY, data_only=True)
    ws = wb['金条大盘余额']
    rows = list(ws.iter_rows(values_only=True))
    # rows[2]=header dt
    dates = [r[0] for r in rows[3:] if r[0]]
    latest_row = rows[3]
    first_row = rows[-1]
    overview = {'date': str(latest_row[0]), '信托': latest_row[1] / 1e8, '小贷': latest_row[2] / 1e8,
                '助贷': latest_row[3] / 1e8, '汇总': latest_row[4] / 1e8}
    overview_first = {'date': str(first_row[0]), '信托': first_row[1] / 1e8, '小贷': first_row[2] / 1e8,
                      '助贷': first_row[3] / 1e8, '汇总': first_row[4] / 1e8}
    assert overview['date'] == '2026-08-26' and overview_first['date'] == '2026-08-13'

    # 8/25统一拆分日
    ws2 = wb['金条大盘余额by合作类型']
    r2rows = list(ws2.iter_rows(values_only=True))
    cooper = {}
    idx = None
    for i, row in enumerate(r2rows):
        if row[0] == '2026-08-25':
            idx = i
            break
    assert idx is not None
    for row in r2rows[idx:idx + 6]:
        if str(row[1] or '').endswith('汇总') or row[0] == '汇总':
            break
        if row[1] in {'分润', '融担', '保险'}:
            cooper[row[1]] = row[5] / 1e8

    ws3 = wb['金条大盘余额by当前资金类型']
    r3rows = list(ws3.iter_rows(values_only=True))
    current = {}
    for i, row in enumerate(r3rows):
        if row[0] == '2026-08-25':
            for sub in r3rows[i:i + 6]:
                if str(sub[1] or '').endswith('汇总') or sub[0] == '汇总':
                    break
                if sub[1] in {'助贷', '代偿', '信托', '小贷'}:
                    current[sub[1]] = sub[5] / 1e8
            break
    assert abs(sum(cooper.values()) - 3729.86489231) < 0.01, cooper
    assert abs(sum(current.values()) - 3729.86489231) < 0.01, current

    ws4 = wb['金条大盘余额by资金用途']
    r4rows = list(ws4.iter_rows(values_only=True))
    purposes = {}
    for i, row in enumerate(r4rows):
        if row[0] == '汇总':
            break
        if row[1] and str(row[1]).endswith('汇总'):
            purposes[str(row[1]).replace('汇总', '')] = row[2] / 1e8

    ws5 = wb['金条大盘余额by资产类型单位万']
    r5rows = list(ws5.iter_rows(values_only=True))
    table_inout = {'表内': 0.0, '表外': 0.0}
    platform = {}
    cur_platform = None
    cur_funder = None
    for row in r5rows[3:]:
        if row[0]:
            cur_platform = row[0]
        if row[1] and not str(row[1]).endswith('汇总'):
            cur_funder = row[1]
        if row[2] in {'表内', '表外'} and isinstance(row[3], (int, float)):
            table_inout[row[2]] += row[3] / 10000
            platform.setdefault(cur_platform, 0.0)
            platform[cur_platform] += row[3] / 10000

    ws6 = wb['金条大盘余额by资方']
    r6rows = list(ws6.iter_rows(values_only=True))
    cur_cat = None
    funders = []
    for row in r6rows[3:]:
        if row[0]:
            cur_cat = row[0]
        if cur_cat == '汇总' or not row[1] or str(row[1]).endswith('汇总') or not isinstance(row[2], (int, float)):
            continue
        funders.append({'category': cur_cat, 'name': row[1], 'amount': row[2] / 1e8})
    trust_funders = sorted([f for f in funders if '信托' in f['name']], key=lambda x: -x['amount'])[:5]
    top_funders = sorted(funders, key=lambda x: -x['amount'])[:10]
    wb.close()
    return {
        'date': overview['date'], 'compare_date': overview_first['date'], 'unit': '亿元',
        'overview': overview, 'overview_first': overview_first,
        'breakdown_date': '2026-08-25', 'cooperation': cooper, 'current_class': current,
        'purposes': purposes, 'table_inout': table_inout, 'platform': platform,
        'trust_top5': trust_funders, 'top10': top_funders,
    }


def build_excel_assets():
    if not CLIENT_EXCEL.exists():
        raise SystemExit('缺少资产基本情况表：请将《京东各类资产基本情况-20260630-交银理财.xlsx》放到 原始素材/，或通过环境变量 JD_ASSET_EXCEL 指定路径。')
    wb = openpyxl.load_workbook(CLIENT_EXCEL, data_only=False)
    # 保留原始产品信息，余额取2026-06-30口径（消金与资产余额快照一致）
    assets = [
        {
            'product': '赊销白条', 'category': '消费金融',
            'intro': '京东商城场景消费信贷，先消费后付款，最长24期、最高8万元；客群偏30—40岁一二线城市，年损3%—4%。',
            'balance_2026_06': 746.0, 'rate': '8%—10%', 'loss': '3%—4%', 'ticket': '300—400元',
            'duration': '3—4个月', 'turnover': '3—4次/年', 'originator': '世纪贸易',
            'series': '银行间—东裕；上交所—禾昱；深交所—东道',
        },
        {
            'product': '信托白条（含小贷白条）', 'category': '消费金融',
            'intro': '信托白条由信托资金发放，利率13%—14%、年损5%—6%；小贷白条同资产、由盛际小贷发放，利率8%—10%、年损3%—4%。',
            'balance_2026_06': 320.0, 'rate': '信托13%—14%；小贷8%—10%', 'loss': '信托5%—6%；小贷3%—4%', 'ticket': '300—400元',
            'duration': '3—4个月', 'turnover': '3—4次/年', 'originator': '外贸/华鑫/国民/中粮/云南/中诚信托等；盛际小贷',
            'series': '银行间—东樾；保交所—京惠/享家/京诺；小贷—东澜/博远/荟臻',
        },
        {
            'product': '信托金条（含小贷金条）', 'category': '消费金融',
            'intro': '京东金条为现金借贷，最高20万元、最长24期，笔均约5000元、户均约2万元，利率约16%，年损约6%。',
            'balance_2026_06': 3700.0, 'rate': '约16%', 'loss': '约6%', 'ticket': '4000—7000元',
            'duration': '3—4个月', 'turnover': '3—4次/年', 'originator': '外贸/中信/华鑫/厦门/上海/交银/中诚信托等；盛际小贷',
            'series': '银行间—东樾；上交所—耘睿；深交所—荟享；保交所—京惠/享家/京诺/京烁',
        },
        {
            'product': '信托白条取现', 'category': '消费金融',
            'intro': '面向优质白条用户的取现产品，最高20万元、最长24期，笔均约1500元、户均5000元，利率约18%，年损约7%，与金条共用储架。',
            'balance_2026_06': 515.0, 'rate': '约18%', 'loss': '约7%', 'ticket': '1000—2000元',
            'duration': '3—4个月', 'turnover': '3—4次/年', 'originator': '与信托金条共用信托名单',
            'series': '同信托金条',
        },
        {
            'product': '京保贝', 'category': '企业金融',
            'intro': '上海邦汇保理为京东自营供应商提供池保理与订单保理，年放款约1754亿元，笔均80万元，利率6%—7%，年损低于1%。',
            'balance_2026_06': 85.0, 'rate': '6%—7%（最高14.5%）', 'loss': '<1%', 'ticket': '80万元',
            'duration': '单笔4个月', 'turnover': '3—4次/年', 'originator': '上海邦汇保理',
            'series': '上交所—京诚；银行间—沣盈',
        },
        {
            'product': '金采', 'category': '企业金融',
            'intro': '邦汇保理为京东体系企业客户提供赊销融资，年放款约500亿元，笔均500—1000元、户均约200万元，年损低于1%。',
            'balance_2026_06': 129.0, 'rate': '本金折价入池约2%', 'loss': '<1%', 'ticket': '500—1000元',
            'duration': '0—6个月（久期约60天）', 'turnover': '6次/年', 'originator': '邦汇保理',
            'series': '上交所—金采/京赢',
        },
        {
            'product': '京企贷', 'category': '企业金融',
            'intro': '面向京东POP商户及核心企业下游经销商的线上经营贷，年放款约480亿元，最高1000万元、笔均7—8万元，利率7%—9%，年损2%—3%。',
            'balance_2026_06': 23.0, 'rate': '7%—9%', 'loss': '2%—3%', 'ticket': '7—8万元',
            'duration': '最长24个月（久期约2个月）', 'turnover': '7次/年', 'originator': '盛际小贷',
            'series': '深交所—盛澜；上交所—盛采/盛宏',
        },
        {
            'product': '企业主贷', 'category': '企业金融',
            'intro': '面向小微企业主和个体工商户的线上经营贷，最高100万元、笔均2万元，利率15%—16%，年损6%—7%，约九成客户来自金条转化。',
            'balance_2026_06': 335.0, 'rate': '15%—16%', 'loss': '6%—7%', 'ticket': '2万元',
            'duration': '3—4个月', 'turnover': '3次/年', 'originator': '外贸信托（195亿元）、盛际小贷（140亿元）',
            'series': '上交所—尚赢/盛煜；深交所—荟煜/盛赢；银行间—启银',
        },
        {
            'product': '动产质押', 'category': '企业金融',
            'intro': '以京东仓库存货作质押的供应链融资，年放款约143亿元，笔均150万元，利率6%—12%，年损低于1%。',
            'balance_2026_06': 21.0, 'rate': '6%—12%', 'loss': '<1%', 'ticket': '150万元',
            'duration': '3—4个月', 'turnover': '3—4次/年', 'originator': '外贸信托',
            'series': '上交所—尚亦',
        },
    ]
    for a in assets:
        assert len(a['intro']) <= 100, (a['product'], len(a['intro']))
    enterprise = {'京保贝': 85.0, '金采': 129.0, '京企贷': 23.0, '企业主贷_信托': 195.0,
                  '企业主贷_小贷': 140.0, '动产质押': 21.0}
    assert abs(sum(enterprise.values()) - 593.0) < 1e-6
    return {'assets': assets, 'enterprise_2026_06': enterprise, 'enterprise_total': 593.0}


def write_csv(path, headers, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(headers)
        for row in rows:
            w.writerow(row)


def export_csvs(result):
    u = result['underlying']
    # 1 资产大盘结构
    rows = []
    for a in result['excel_assets']['assets']:
        pass
    # consumer + enterprise total
    consumer = u['latest']
    total = consumer['total'] + result['excel_assets']['enterprise_total']
    for name in ['金条', '白条', '白条取现']:
        amt = consumer['assets'][name]['total']
        rows.append([name, '消费金融', round(amt, 2), round(amt / total * 100, 2)])
    for name, amt in result['excel_assets']['enterprise_2026_06'].items():
        label = '企业主贷（信托）' if name.endswith('信托') else ('企业主贷（小贷）' if name.endswith('小贷') else name)
        rows.append([label, '企业金融', round(amt, 2), round(amt / total * 100, 2)])
    rows.append(['合计', '—', round(total, 2), 100.0])
    write_csv(OUT / '01_资产大盘结构_2026年6月.csv', ['资产', '类别', '余额（亿元）', '占全盘%'], rows)

    # 2 消金资产余额与渠道
    rows = []
    for rec in u['records']:
        rows.append([rec['date'][:7], rec['asset'], rec['channel'], round(rec['amount'], 2), rec['share']])
    write_csv(OUT / '02_消金资产余额与渠道.csv', ['时点', '资产', '渠道', '余额（亿元）', '占资产%'], rows)

    # 3 全盘渠道演变
    rows = []
    for ym, snap in u['selected'].items():
        for ch in CHANNEL_ORDER:
            rows.append([ym, ch, round(snap['channels'][ch], 2), snap['channel_shares'][ch]])
    write_csv(OUT / '03_全盘渠道结构演变.csv', ['时点', '渠道', '余额（亿元）', '占比%'], rows)

    # 4 年度与季度
    iss = result['issuance']
    rows = []
    for label, key in [('2024全年', '2024'), ('2025全年', '2025_full'), ('2025同期(至12/25)', '2025_same'), ('2026(至12/25)', '2026')]:
        s = iss[key]
        rows.append([label, s['count'], round(s['scale'], 3)])
    write_csv(OUT / '04_发行年度汇总.csv', ['期间', '项目数', '发行规模（亿元）'], rows)
    rows = []
    for q in ['Q1', 'Q2', 'Q3', 'Q4']:
        v25 = iss['2025_same']['by_quarter'].get(q, {'count': 0, 'scale': 0})
        v26 = iss['2026']['by_quarter'].get(q, {'count': 0, 'scale': 0})
        rows.append([q, v25['count'], round(v25['scale'], 2), v26['count'], round(v26['scale'], 2)])
    write_csv(OUT / '05_发行分季度.csv', ['季度', '2025项目数', '2025发行规模', '2026项目数', '2026发行规模'], rows)

    # 5 2026资产x场所
    rows = []
    for g, venues in iss['scope_2026']['by_asset_venue'].items():
        std = sum(v['scale'] for k, v in venues.items() if k in STD_VENUES)
        nonstd = sum(v['scale'] for k, v in venues.items() if k not in STD_VENUES)
        rows.append([g, round(venues.get('上交所', {}).get('scale', 0), 2), round(venues.get('深交所', {}).get('scale', 0), 2),
                     round(venues.get('银行间', {}).get('scale', 0), 2), round(nonstd, 2), round(std, 2), round(std + nonstd, 2)])
    write_csv(OUT / '06_2026发行_资产x场所.csv', ['资产', '上交所', '深交所', '银行间', '中保登及非标', '标准三场所合计', '全场合计'], rows)

    # 6 定价与认购
    rows = []
    for g in ['白条', '金条', '白条取现', '混发', '企业主贷', '京保贝保理', '金采', '动产质押', '京企贷', '融资租赁']:
        p25 = iss['pricing']['2025_same']['by_group_standard'].get(g)
        p26 = iss['pricing']['2026']['by_group_standard'].get(g)
        if not p26:
            continue
        s26 = iss['pricing']['2026']['by_group_standard_sub'].get(g, {})
        rows.append([g, round(p25['weighted_avg'], 2) if p25 and p25['weighted_avg'] is not None else '',
                     round(p26['weighted_avg'], 2) if p26['weighted_avg'] is not None else '',
                     round(p26['coverage'], 2), s26.get('weighted_avg') if s26.get('weighted_avg') is not None else '',
                     round(p26['total_scale'], 2)])
    write_csv(OUT / '07_发行定价与认购_标准三场所.csv', ['资产', '2025加权ALL-IN%', '2026加权ALL-IN%', '2026成本覆盖%', '2026加权认购倍数', '2026发行规模'], rows)

    # 7 ABS余额
    rows = []
    for p in result['abs_balance']['periods']:
        rows.append([p['date'], round(p['total'], 2), round(p['channels']['上交所'], 2), round(p['channels']['深交所'], 2),
                     round(p['channels']['银行间'], 2), round(p['channels']['中保登'], 2), round(p['channels']['非标'], 2),
                     round(p['standard'], 2), p['standard_share']])
    write_csv(OUT / '08_ABS存量余额_场所演变.csv', ['时点', '总计', '上交所', '深交所', '银行间', '中保登', '非标', '标准三场所', '标准占比%'], rows)
    rows = []
    for rec in result['abs_balance']['by_asset_venue']:
        c = rec['channels']
        rows.append([rec['date'] if 'date' in rec else '2026-06-30', rec['asset'], rec['group'], round(rec['total'], 2),
                     round(c['上交所'] or 0, 2), round(c['深交所'] or 0, 2), round(c['银行间'] or 0, 2),
                     round((c['中保登'] or 0) + (c['非标'] or 0), 2)])
    write_csv(OUT / '09_ABS存量余额_2026年6月资产x场所.csv', ['时点', '原始资产', '资产组', '合计', '上交所', '深交所', '银行间', '中保登及非标'], rows)

    # 8 证券化率
    rows = []
    for ym, s in result['securitization'].items():
        rows.append([ym, round(s['underlying_total'], 2), round(s['abs_total'], 2), s['rate'],
                     round(s['by_asset']['白条']['underlying'], 2), round(s['by_asset']['白条']['abs_balance'], 2), s['by_asset']['白条']['rate'],
                     round(s['by_asset']['金条']['underlying'], 2), round(s['by_asset']['金条']['abs_balance'], 2), s['by_asset']['金条']['rate'],
                     round(s['by_asset']['白条取现']['underlying'], 2), round(s['by_asset']['白条取现']['abs_balance'], 2), s['by_asset']['白条取现']['rate']])
    write_csv(OUT / '10_证券化率_2025年末与2026年6月.csv', ['时点', '底层余额', 'ABS余额', '整体证券化率%', '白条底层', '白条ABS', '白条率%', '金条底层', '金条ABS', '金条率%', '白取底层', '白取ABS', '白取率%'], rows)

    # 9 风险
    risk = result['risk']
    rows = []
    dyn_periods = risk['dynamic']['periods']
    # export from stored arrays
    for asset, series in result['risk_dynamic_series'].items():
        for i, date in enumerate(dyn_periods):
            rows.append([date[:7], asset, series['balance'][i], round(series['overdue'][i] * 100, 2), round(series['bad'][i] * 100, 2)])
    write_csv(OUT / '11_动态池风险表现.csv', ['时点', '资产', '余额（亿元）', '逾期率%', '不良率%'], rows)
    rows = []
    for date, records in risk['static']['by_date'].items():
        for r in records:
            rows.append([date, r['name'], round(r['overdue'] * 100, 2), round(r['bad'] * 100, 2), round(r['annualBad'] * 100, 2), r['disclosureRange']])
    write_csv(OUT / '12_静态池风险表现.csv', ['时点', '资产', '逾期率%', '不良率%', '年化不良率%', '披露区间'], rows)

    # 10 最新日度大盘
    rows = []
    w = result['latest_daily']['white']
    for ch in ['赊销', '信托', '助贷100%', '助贷联合贷', '小贷']:
        amt = w['aggregate_channels'][ch]
        rows.append(['白条大盘', w['date'], ch, round(amt, 2), round(amt / w['overview']['汇总'] * 100, 2)])
    g = result['latest_daily']['gold']
    for ch in ['信托', '小贷', '助贷']:
        amt = g['overview'][ch]
        rows.append(['金条大盘', g['date'], ch, round(amt, 2), round(amt / g['overview']['汇总'] * 100, 2)])
    write_csv(OUT / '13_最新日度大盘_渠道.csv', ['资产大盘', '日期', '渠道', '余额（亿元）', '占比%'], rows)

    # 白条二级业务线
    rows = []
    for biz, items in w['sublines'].items():
        for item in items:
            rows.append(['白条大盘', w['date'], biz, item['name'], round(item['amount'], 2)])
    for plat, amt in g['platform'].items():
        rows.append(['金条大盘', g['breakdown_date'], '平台', plat, round(amt, 2)])
    write_csv(OUT / '16_最新日度大盘_二级结构.csv', ['资产大盘', '日期', '一级分类', '二级分类', '余额（亿元）'], rows)

    # 11 资产简介
    rows = [[a['product'], a['category'], a['intro'], len(a['intro']), a['balance_2026_06'], a['rate'], a['loss'], a['originator'], a['series']] for a in result['excel_assets']['assets']]
    write_csv(OUT / '14_资产简介与要素.csv', ['产品', '类别', '资产简介（≤100字）', '字数', '2026年6月余额', '对客利率', '年损', '原始权益人', '主要系列/场所'], rows)

    # 12 vintage要点
    rows = [[v['asset'], v['metric'], v['sample'], v['takeaway'], v['files']] for v in risk['vintage']]
    write_csv(OUT / '15_vintage风险曲线要点.csv', ['资产', '指标', '样本区间', '要点', '原始图文件'], rows)


def main():
    issuance = build_issuance()
    underlying = build_underlying()
    abs_balance = build_abs_balance()
    securitization = build_securitization(underlying, abs_balance)
    risk = build_risk()
    white = read_white_daily()
    gold = read_gold_daily()
    excel_assets = build_excel_assets()
    # dynamic series for csv
    raw = json.loads(RISK_SNAPSHOT.read_text(encoding='utf-8'))
    dynamic = parse_page_json(raw['pages']['dynamic'], '<script id="pool-data" type="application/json">')
    dynamic_series = {a['name']: {'balance': [v['value'] for v in a['metrics']['balance']],
                                  'overdue': [num_pct(v['display']) for v in a['metrics']['overdue']],
                                  'bad': [num_pct(v['display']) for v in a['metrics']['bad']]} for a in dynamic['assets']}

    total_2026_06 = underlying['latest']['total'] + excel_assets['enterprise_total']
    assert abs(total_2026_06 - 6278.0) < 1e-6
    result = {
        'meta': {
            'as_of': {'issuance': '2026-12-25', 'underlying_balance': '2026-06-30', 'abs_balance': '2026-06-30',
                      'daily_balance': '2026-08-28/2026-08-26', 'risk_dynamic': '2026-06-01', 'risk_static': '2025-12-31',
                      'client_excel': '2026-06-30'},
            'sources': {
                'ledger_2026': str(LEDGERS[2026].relative_to(ROOT)),
                'ledger_2025': str(LEDGERS[2025].relative_to(ROOT)),
                'ledger_2024': str(LEDGERS[2024].relative_to(ROOT)),
                'asset_distribution': 'data/asset_distribution_snapshot.json (JoySpace 资产余额，读取2026-11-14)',
                'abs_balance': 'data/abs_balance_snapshot.json (JoySpace ABS发行-消金，读取2026-11-06)',
                'risk': 'data/risk_performance_snapshot.json (JoySpace 动态池/静态池，读取2026-11-05)',
                'consumer_daily': str(WHITE_DAILY.relative_to(ROOT)) + '; ' + str(GOLD_DAILY.relative_to(ROOT)),
                'client_excel': CLIENT_EXCEL.name,
            },
        },
        'issuance': issuance,
        'underlying': underlying,
        'abs_balance': abs_balance,
        'securitization': securitization,
        'risk': risk,
        'risk_dynamic_series': dynamic_series,
        'latest_daily': {'white': white, 'gold': gold},
        'excel_assets': excel_assets,
        'total_asset_pool_2026_06': {
            'total': total_2026_06,
            'consumer': underlying['latest']['total'],
            'enterprise': excel_assets['enterprise_total'],
            'consumer_share': share(underlying['latest']['total'], total_2026_06),
            'enterprise_share': share(excel_assets['enterprise_total'], total_2026_06),
        },
    }
    (OUT / '结果.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    export_csvs(result)
    print('核心校验通过：')
    print('  2026全盘资产余额', total_2026_06, '亿元（消金', underlying['latest']['total'], '+ 企金', excel_assets['enterprise_total'], '）')
    print('  2026发行', issuance['2026']['count'], '期 /', round(issuance['2026']['scale'], 3), '亿元；标准', round(issuance['scope_2026']['standard']['scale'], 3), '非标', round(issuance['scope_2026']['nonstandard']['scale'], 3))
    print('  ABS存量最新', abs_balance['latest']['total'], '亿元；标准占比', abs_balance['latest']['standard_share'], '%')
    print('  证券化率 2025-12 -> 2026-06:', securitization['2025-12']['rate'], '% ->', securitization['2026-06']['rate'], '%')
    print('  动态池2026-06:', {k: (v['overdue'], v['bad']) for k, v in risk['dynamic']['latest']['assets'].items()})
    print('  白条8/28渠道:', {k: round(v, 2) for k, v in white['aggregate_channels'].items()})
    print('  金条8/26:', {k: (round(v, 2) if isinstance(v, (int, float)) else v) for k, v in gold['overview'].items()})
    print('  2026年1-9月ALL-IN复核:', issuance['validation_2026_1_9_allin'], '%')


if __name__ == '__main__':
    main()
