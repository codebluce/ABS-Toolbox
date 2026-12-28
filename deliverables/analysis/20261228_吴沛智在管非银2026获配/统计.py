# -*- coding: utf-8 -*-
"""吴沛智在管非银机构 2026 年获配规模及占银行间、交易所发行规模比例。

口径：
- 台账：2026年ABS发行台账-1225-定稿（2026-01-08 ~ 2026-12-25）。
- 场所：上交所、深交所、银行间（剔除中保登及各类非标）；资产类型不限。
- 机构负责人：沿用最新机构管理名单口径（owner_of；含用户确认的人工归属）。
- 银行系 = 银行 + 理财子；非银系 = 其余机构（公募基金、券商系、保险资管、信托、其他非银）。
- 获配规模取“认购份额”（最终获配）全部分层累加；发行规模取项目“规模”，
  按“项目名称+簿记日期”去重，同一项目多行获配记录只计一次。
"""
import csv
import importlib.util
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

LEDGER = ROOT / 'deliverables/ledger/03_final/2026年ABS发行台账-1225-定稿.xlsx'
OWNER_SCRIPT = ROOT / 'deliverables/analysis/20261224_吴沛智Q4投资规模_最新名单/统计.py'
TOP_SCRIPT = ROOT / 'deliverables/analysis/20261226_各负责人前十大获配机构/统计.py'

_s1 = importlib.util.spec_from_file_location('owner_stats', OWNER_SCRIPT)
_m1 = importlib.util.module_from_spec(_s1); _s1.loader.exec_module(_m1)
owner_of = _m1.owner_of
_s2 = importlib.util.spec_from_file_location('top_stats', TOP_SCRIPT)
_m2 = importlib.util.module_from_spec(_s2); _s2.loader.exec_module(_m2)
base_entity = _m2.base_entity

VENUES = ('上交所', '深交所', '银行间')
WM_EXCLUDE = {'员工理财', '理财定制'}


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


def classify(name):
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


def entity(name):
    if name == '华泰保兴基金':
        return name
    return base_entity(name)


def main():
    ws = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)['总表']
    it = iter(ws.values)
    h = [str(x).strip() if x is not None else '' for x in next(it)]
    pos = {x: i for i, x in enumerate(h)}

    alloc_venue = defaultdict(Decimal)
    issue_projects = {}  # (venue, project, date) -> scale
    wu_total_venue = defaultdict(Decimal)
    wu_bank_venue = defaultdict(Decimal)
    wu_wm_venue = defaultdict(Decimal)
    wu_nonbank_venue = defaultdict(Decimal)
    wu_nonbank_sub = defaultdict(Decimal)
    wu_nonbank_inst = defaultdict(Decimal)
    wu_nonbank_q = defaultdict(Decimal)
    wu_nonbank_all_venue = Decimal(0)
    all_nonbank_venue = defaultdict(Decimal)
    all_nonbank_ex_selfheld = defaultdict(Decimal)
    selfheld_rows = []

    for v in it:
        r = dict(zip(h, v))
        d = to_date(r['簿记时间'])
        if not d or d.year != 2026:
            continue
        venue = str(r['发行场所'] or '').strip()
        a = r['认购份额']
        sc = r['规模']
        if venue in VENUES:
            pkey = (venue, str(r['项目名称'] or '').strip(), d.strftime('%Y-%m-%d'))
            if isinstance(sc, (int, float)) and not isinstance(sc, bool):
                if pkey in issue_projects:
                    assert Decimal(str(issue_projects[pkey])) == Decimal(str(sc)), pkey
                else:
                    issue_projects[pkey] = sc
        if not isinstance(a, (int, float)) or isinstance(a, bool):
            continue
        amt = Decimal(str(a))
        if venue in VENUES:
            alloc_venue[venue] += amt
        name = normalize_investor_name(str(r['认购机构'] or '').strip())
        big, sub = classify(name)
        cost = str(r.get('成本') or '')
        is_selfheld = any(t in name or t in cost for t in ('自持', '不出表'))
        if venue in VENUES and big == '非银系':
            all_nonbank_venue[venue] += amt
            if not is_selfheld:
                all_nonbank_ex_selfheld[venue] += amt
            else:
                selfheld_rows.append({
                    '项目名称': str(r.get('项目名称') or '').strip(),
                    '簿记日期': d.strftime('%Y-%m-%d'),
                    '场所': venue, '认购机构': name, '金额(亿元)': num(amt),
                })
        owner, _ = owner_of(name)
        if owner != '吴沛智':
            continue
        if big == '非银系':
            wu_nonbank_all_venue += amt
        if venue not in VENUES:
            continue
        wu_total_venue[venue] += amt
        if big == '银行系':
            if sub == '理财子':
                wu_wm_venue[venue] += amt
            else:
                wu_bank_venue[venue] += amt
        else:
            wu_nonbank_venue[venue] += amt
            wu_nonbank_sub[sub] += amt
            wu_nonbank_inst[entity(name)] += amt
            wu_nonbank_q[(d.month - 1) // 3 + 1] += amt

    issue_venue = defaultdict(Decimal)
    for (venue, _, _), sc in issue_projects.items():
        issue_venue[venue] += Decimal(str(sc))

    scopes = [
        ('银行间', ('银行间',)),
        ('交易所（上交所+深交所）', ('上交所', '深交所')),
        ('合计（银行间+交易所）', VENUES),
    ]
    summary = []
    nonbank_share = []
    for label, vs in scopes:
        issue = sum(issue_venue[v] for v in vs)
        alloc = sum(alloc_venue[v] for v in vs)
        nb = sum(wu_nonbank_venue[v] for v in vs)
        all_nb = sum(all_nonbank_ex_selfheld[v] for v in vs)
        summary.append({
            '场所': label,
            '在管非银获配(亿元)': num(nb),
            '发行规模(亿元)': num(issue),
            '占发行规模(%)': pct(nb, issue),
            '全部获配规模(亿元)': num(alloc),
            '占全部获配(%)': pct(nb, alloc),
            '项目期数': sum(1 for (venue, _, _) in issue_projects if venue in vs),
        })
        nonbank_share.append({
            '场所': label,
            '在管非银获配(亿元)': num(nb),
            '全部非银获配(亿元)': num(all_nb),
            '占全部非银(%)': pct(nb, all_nb),
        })

    venue_detail = []
    for v in ('上交所', '深交所', '银行间'):
        nb = wu_nonbank_venue[v]
        venue_detail.append({
            '场所': v,
            '在管非银获配(亿元)': num(nb),
            '发行规模(亿元)': num(issue_venue[v]),
            '占发行规模(%)': pct(nb, issue_venue[v]),
            '全部获配规模(亿元)': num(alloc_venue[v]),
            '占全部获配(%)': pct(nb, alloc_venue[v]),
        })

    nb_total = sum(wu_nonbank_venue.values(), Decimal(0))
    all_nb_total = sum(all_nonbank_ex_selfheld.values(), Decimal(0))
    all_nb_total_raw = sum(all_nonbank_venue.values(), Decimal(0))
    sub_rows = []
    for label in ('公募基金', '券商系', '保险资管', '信托', '其他非银'):
        amt = wu_nonbank_sub[label]
        sub_rows.append({'非银细分': label, '2026获配(亿元)': num(amt), '占在管非银(%)': pct(amt, nb_total)})
    sub_rows.sort(key=lambda x: -x['2026获配(亿元)'])

    inst_rows = [
        {'机构': name, '2026获配(亿元)': num(amt), '占在管非银(%)': pct(amt, nb_total)}
        for name, amt in sorted(wu_nonbank_inst.items(), key=lambda kv: -kv[1])
    ]

    q_rows = [
        {'季度': f'2026Q{q}', '在管非银获配(亿元)': num(wu_nonbank_q[q])}
        for q in (1, 2, 3, 4)
    ]

    result = {
        'source': str(LEDGER.relative_to(ROOT)),
        'period': '2026-01-08~2026-12-25',
        'wu_nonbank_total_three_venues(亿元)': num(nb_total),
        'wu_nonbank_all_venues(亿元)': num(wu_nonbank_all_venue),
        'wu_total_three_venues(亿元)': num(sum(wu_total_venue.values(), Decimal(0))),
        'wu_bank_three_venues(亿元)': num(sum(wu_bank_venue.values(), Decimal(0))),
        'wu_wm_three_venues(亿元)': num(sum(wu_wm_venue.values(), Decimal(0))),
        'all_nonbank_three_venues_ex_selfheld(亿元)': num(all_nb_total),
        'all_nonbank_three_venues_including_selfheld(亿元)': num(all_nb_total_raw),
        'wu_nonbank_share_of_all_nonbank(%)': pct(nb_total, all_nb_total),
        'wu_nonbank_share_of_all_nonbank_including_selfheld(%)': pct(nb_total, all_nb_total_raw),
        'summary': summary,
        'nonbank_share': nonbank_share,
        'venue_detail': venue_detail,
        'nonbank_sub': sub_rows,
        'top_institutions': inst_rows[:10],
        'quarterly': q_rows,
        'selfheld_excluded': selfheld_rows,
        'notes': [
            '仅统计上交所、深交所、银行间，剔除中保登及各类非标；资产类型不限。',
            '负责人口径沿用最新机构管理名单（含已确认人工归属）；非银=剔除银行和理财子。',
            '获配规模为最终获配（认购份额）；发行规模按项目“规模”去重汇总。',
            '占发行规模比例 = 在管非银获配 / 同场所项目发行规模；另列占全部机构获配规模比例供对照。',
        ],
    }

    with open(OUT / '场所汇总.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader(); w.writerows(summary)
    with open(OUT / '非银细分.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(sub_rows[0].keys()))
        w.writeheader(); w.writerows(sub_rows)
    with open(OUT / '非银占比.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(nonbank_share[0].keys()))
        w.writeheader(); w.writerows(nonbank_share)
    (OUT / '结果.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f"吴沛智在管非银（三场所）2026获配 {nb_total:.4f} 亿元")
    for r in summary:
        print(f"{r['场所']:<20} 非银={r['在管非银获配(亿元)']:>9.3f}  发行={r['发行规模(亿元)']:>9.2f}  "
              f"占发行={r['占发行规模(%)']:>6.2f}%  占获配={r['占全部获配(%)']:>6.2f}%")
    print('\n占全部非银机构：')
    for r in nonbank_share:
        print(f"{r['场所']:<20} 吴沛智在管非银={r['在管非银获配(亿元)']:>9.3f}  全部非银={r['全部非银获配(亿元)']:>9.3f}  "
              f"占比={r['占全部非银(%)']:>6.2f}%")
    print('\n非银细分：')
    for r in sub_rows:
        print(f"  {r['非银细分']:<6} {r['2026获配(亿元)']:>8.3f}  {r['占在管非银(%)']:>5.2f}%")
    print('\n前五机构：')
    for r in inst_rows[:5]:
        print(f"  {r['机构']:<8} {r['2026获配(亿元)']:>8.3f}  {r['占在管非银(%)']:>5.2f}%")


if __name__ == '__main__':
    main()
