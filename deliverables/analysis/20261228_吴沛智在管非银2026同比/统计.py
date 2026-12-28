# -*- coding: utf-8 -*-
"""吴沛智在管非银机构 2026 年获配规模较 2025 年同期的增量与增幅。

主口径（延续前序年度同比口径）：
- 2025 年同期、2026 年均为 1 月 1 日至 12 月 25 日。
- 仅统计上交所、深交所、银行间，剔除中保登及各类非标；资产类型不限、全部分层。
- 2025、2026 均按最新机构负责人名单口径重算（owner_of，含已确认人工归属）。
- 非银 = 剔除银行和理财子；剔除明确自持/不出表记录。
- 金额为“认购份额”（最终获配，亿元）。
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

FILES = {
    2025: ROOT / 'deliverables/ledger/01_source/2025年ABS发行台账.xlsx',
    2026: ROOT / 'deliverables/ledger/03_final/2026年ABS发行台账-1225-定稿.xlsx',
}
OWNER_SCRIPT = ROOT / 'deliverables/analysis/20261224_吴沛智Q4投资规模_最新名单/统计.py'
TOP_SCRIPT = ROOT / 'deliverables/analysis/20261226_各负责人前十大获配机构/统计.py'

_s1 = importlib.util.spec_from_file_location('owner_stats', OWNER_SCRIPT)
_m1 = importlib.util.module_from_spec(_s1); _s1.loader.exec_module(_m1)
owner_of = _m1.owner_of
_s2 = importlib.util.spec_from_file_location('top_stats', TOP_SCRIPT)
_m2 = importlib.util.module_from_spec(_s2); _s2.loader.exec_module(_m2)
base_entity = _m2.base_entity

VENUES = {'上交所', '深交所', '银行间'}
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


def is_nonbank(name):
    if name in WM_EXCLUDE:
        return True
    if '理财' in name or '银行' in name or '农商' in name:
        return False
    return True


def subcategory(name):
    if '基金' in name:
        return '公募基金'
    if '信托' in name:
        return '信托'
    if '资产' in name or '养老' in name:
        return '保险资管'
    if any(k in name for k in (
        '证券', '中信', '建投', '广发', '兴业', '光大', '国开', '国联',
        '中金', '招商', '申万', '国信', '海通', '国泰', '财通', '西部',
        '东吴', '天风', '信达', '首创', '华宝', '银河', '中泰', '东方', '国投',
    )):
        return '券商系'
    return '其他非银'


def entity(name):
    if name == '华泰保兴基金':
        return name
    return base_entity(name)


def main():
    same = defaultdict(lambda: defaultdict(Decimal))       # 三场所、截至12/25
    full_std = defaultdict(lambda: defaultdict(Decimal))  # 三场所、2025全年
    all_same = defaultdict(lambda: defaultdict(Decimal))  # 全场所、截至12/25
    all_full = defaultdict(lambda: defaultdict(Decimal))  # 全场所、2025全年
    quarter = defaultdict(lambda: defaultdict(lambda: defaultdict(Decimal)))
    sub = defaultdict(lambda: defaultdict(Decimal))
    inst = defaultdict(lambda: defaultdict(Decimal))
    records = defaultdict(lambda: defaultdict(int))
    after_cutoff = defaultdict(Decimal)
    nonstandard = defaultdict(Decimal)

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
            if owner_of(name)[0] != '吴沛智' or not is_nonbank(name):
                continue
            cost = str(r[pos['成本']] or '')
            if any(t in name or t in cost for t in ('自持', '不出表')):
                continue
            amt = Decimal(str(a))
            venue = str(r[pos['发行场所']] or '').strip()
            key = '2025' if year == 2025 else '2026'

            all_full[key][name] += amt
            if venue not in VENUES:
                nonstandard[key] += amt
                if not (year == 2025 and d > datetime(2025, 12, 25)):
                    all_same[key][name] += amt
            else:
                full_std[key][name] += amt
                if year == 2025 and d > datetime(2025, 12, 25):
                    after_cutoff[name] += amt
                else:
                    all_same[key][name] += amt
                    same[key][name] += amt
                    quarter[key][name][(d.month - 1) // 3 + 1] += amt
                    records[key][name] += 1
                    sub[key][subcategory(name)] += amt
                    inst[key][entity(name)] += amt

    a25 = sum(same['2025'].values(), Decimal(0))
    a26 = sum(same['2026'].values(), Decimal(0))
    delta = a26 - a25

    summary = [
        {'指标': '2025同期获配(亿元)', '数值': num(a25)},
        {'指标': '2026年获配(亿元)', '数值': num(a26)},
        {'指标': '同比增量(亿元)', '数值': num(delta)},
        {'指标': '同比增幅(%)', '数值': pct(delta, a25)},
        {'指标': '2025同期机构条线数', '数值': len(same['2025'])},
        {'指标': '2026机构条线数', '数值': len(same['2026'])},
    ]

    qrows = []
    for q in (1, 2, 3, 4):
        q25 = sum(quarter['2025'][n][q] for n in same['2025'])
        q26 = sum(quarter['2026'][n][q] for n in same['2026'])
        qrows.append({'季度': f'Q{q}', '2025同期(亿元)': num(q25), '2026年(亿元)': num(q26),
                      '增量(亿元)': num(q26 - q25)})

    sub_rows = []
    for label in ('公募基金', '券商系', '保险资管', '信托', '其他非银'):
        v25, v26 = sub['2025'][label], sub['2026'][label]
        sub_rows.append({'非银细分': label, '2025同期(亿元)': num(v25), '2026年(亿元)': num(v26),
                         '增量(亿元)': num(v26 - v25), '增幅(%)': pct(v26 - v25, v25)})
    sub_rows.sort(key=lambda x: -x['2026年(亿元)'])

    all_ent = set(inst['2025']) | set(inst['2026'])
    inst_rows = []
    for e in all_ent:
        v25, v26 = inst['2025'][e], inst['2026'][e]
        inst_rows.append({'机构': e, '2025同期(亿元)': num(v25), '2026年(亿元)': num(v26),
                          '增量(亿元)': num(v26 - v25), '增幅(%)': pct(v26 - v25, v25)})
    inst_rows.sort(key=lambda x: -x['增量(亿元)'])

    all_same_25 = sum(all_same['2025'].values(), Decimal(0))
    all_same_26 = sum(all_same['2026'].values(), Decimal(0))
    full_std_25 = sum(full_std['2025'].values(), Decimal(0))
    all_full_25 = sum(all_full['2025'].values(), Decimal(0))
    all_full_26 = sum(all_full['2026'].values(), Decimal(0))

    references = {
        '三场所_2025全年': {'2025': num(full_std_25), '2026': num(a26), '增量': num(a26 - full_std_25), '增幅': pct(a26 - full_std_25, full_std_25)},
        '全场所_同期截至12/25': {'2025': num(all_same_25), '2026': num(all_same_26), '增量': num(all_same_26 - all_same_25), '增幅': pct(all_same_26 - all_same_25, all_same_25)},
        '全场所_2025全年': {'2025': num(all_full_25), '2026': num(all_full_26), '增量': num(all_full_26 - all_full_25), '增幅': pct(all_full_26 - all_full_25, all_full_25)},
    }

    result = {
        'source_2025': str(FILES[2025].relative_to(ROOT)),
        'source_2026': str(FILES[2026].relative_to(ROOT)),
        'primary_scope': '三场所（上交所/深交所/银行间）+ 1/1~12/25 + 全资产 + 全分层 + 最终获配 + 剔除明确自持/不出表',
        'summary': summary,
        'quarterly': qrows,
        'subcategory': sub_rows,
        'top_institutions': inst_rows[:15],
        'references': references,
        'notes': [
            '2025同期与2026年均为1月1日至12月25日；仅上交所、深交所、银行间，剔除中保登及各类非标。',
            '2025、2026均按最新机构负责人名单口径重算；非银=剔除银行和理财子。',
            '2025年12/25后有0.060亿元三场所记录未计入主口径；2025年另有11.890亿元中保登非标。',
        ],
    }

    with open(OUT / '汇总对比.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys())); w.writeheader(); w.writerows(summary)
    with open(OUT / '分季度对比.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(qrows[0].keys())); w.writeheader(); w.writerows(qrows)
    with open(OUT / '非银细分对比.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(sub_rows[0].keys())); w.writeheader(); w.writerows(sub_rows)
    with open(OUT / '机构增量明细.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(inst_rows[0].keys())); w.writeheader(); w.writerows(inst_rows)
    (OUT / '结果.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f"2025同期 {a25:.4f} -> 2026 {a26:.4f} 亿元；增量 {delta:+.4f}，增幅 {pct(delta, a25):+.2f}%")
    print('分季度：')
    for r in qrows: print(' ', r)
    print('非银细分：')
    for r in sub_rows: print(' ', r)
    print('Top 增量机构：')
    for r in inst_rows[:8]: print(' ', r)
    print('参考口径：', references)


if __name__ == '__main__':
    main()
