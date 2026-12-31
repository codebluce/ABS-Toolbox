import csv
import json
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

import openpyxl

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from abs_common import normalize_investor_name

FILES = {2025: ROOT / 'deliverables/ledger/01_source/2025年ABS发行台账.xlsx',
         2026: ROOT / 'deliverables/ledger/03_final/2026年ABS发行台账-1225-定稿.xlsx'}
TARGETS = ['交银理财', '易方达基金', '民生理财', '平安理财', '建信信托',
           '中信证券', '平安资产', '中信建投', '建信理财', '建设银行']

# 机构下各业务条线统一到机构主体；华泰保兴基金不在这十家内。
MERGE = {
    '广发资管': '广发证券', '国联民生（投行）': '国联民生', '国联民生（资管）': '国联民生',
    '国联证券（自营）': '国联民生', '国联证券资管': '国联民生', '东莞农商行': '东莞农商行',
    '华兴银行': '广东华兴银行', '平安资管': '平安资产',
}
PREFIX = ['中信证券', '中信建投', '平安资产', '交银理财', '易方达基金', '民生理财',
          '平安理财', '建信信托', '建信理财', '建设银行']

# 资产类型归并（仅用于展示；明细CSV保留原始资产名）
def display_asset(a):
    a = str(a).replace(' ', '').strip()
    mapping = {
        '信托白取': '白条取现',
        '外部保理': '保理',
        '外部保理非标': '保理',
        '小贷京小贷': '京企贷',
        '采购融资': '京企贷',
        '黄金非标': '黄金',
    }
    return mapping.get(a, a)


def entity_of(name):
    name = normalize_investor_name(name)
    if name == '建投固收（投顾）':
        return '中信建投'
    if name in MERGE:
        return MERGE[name]
    for p in PREFIX:
        if name.startswith(p):
            return p
    return name


def read_year(path):
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    ws = wb[wb.sheetnames[0]]
    it = ws.iter_rows(values_only=True)
    h = list(next(it))
    ix = {v: i for i, v in enumerate(h) if v is not None}
    data = defaultdict(lambda: {'by_asset': defaultdict(Decimal), 'raw': set(), 'venues': set(), 'projects': set()})
    for row in it:
        val = row[ix['认购份额']]
        if not isinstance(val, (int, float)) or isinstance(val, bool):
            continue
        ent = entity_of(str(row[ix['认购机构']] or '').strip())
        if ent not in TARGETS:
            continue
        raw_asset = str(row[ix['资产类型']] or '').replace(' ', '').strip()
        asset = display_asset(raw_asset)
        d = data[ent]
        d['by_asset'][asset] += Decimal(str(val))
        d['raw'].add(str(row[ix['认购机构']] or '').strip())
        d['venues'].add(str(row[ix['发行场所']] or '').strip())
        d['projects'].add((str(row[ix['项目名称']] or '').strip(), str(row[ix['簿记时间']] or '')[:10]))
    wb.close()
    return data


def main():
    all_data = {y: read_year(p) for y, p in FILES.items()}
    rows = []
    matrix = []
    # 校验十家合计与上一步 A/B 列一致
    totals = {}
    for y, d in all_data.items():
        totals[y] = {t: sum(v['by_asset'].values(), Decimal(0)) for t, v in d.items()}
    expected_2026 = {'交银理财': '130.01', '易方达基金': '122.77', '民生理财': '75.80', '平安理财': '66.77',
                     '建信信托': '43.05', '中信证券': '41.6285', '平安资产': '40.70', '中信建投': '40.6645',
                     '建信理财': '40.13', '建设银行': '23.28'}
    for t in TARGETS:
        assert totals[2026].get(t, Decimal(0)) == Decimal(expected_2026[t]), (t, totals[2026].get(t), expected_2026[t])
        assets25 = sorted(all_data[2025].get(t, {'by_asset': {}})['by_asset'].items(), key=lambda x: (-x[1], x[0]))
        assets26 = sorted(all_data[2026].get(t, {'by_asset': {}})['by_asset'].items(), key=lambda x: (-x[1], x[0]))
        set25, set26 = {a for a, _ in assets25}, {a for a, _ in assets26}
        rows.append({
            '机构': t,
            '2025投资规模(亿元)': float(totals[2025].get(t, Decimal(0))),
            '2025资产类型数': len(set25),
            '2025资产类型': '、'.join(a for a, _ in assets25) or '—',
            '2026投资规模(亿元)': float(totals[2026].get(t, Decimal(0))),
            '2026资产类型数': len(set26),
            '2026资产类型': '、'.join(a for a, _ in assets26) or '—',
            '2026新增': '、'.join(sorted(set26 - set25)) or '—',
            '2026退出': '、'.join(sorted(set25 - set26)) or '—',
        })
        matrix.append((t, assets25, assets26))

    # CSV
    with (OUT / '十家资方资产类型对比.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    detail = []
    for t, a25, a26 in matrix:
        for y, arr in [(2025, a25), (2026, a26)]:
            for asset, amt in arr:
                detail.append({'机构': t, '年度': y, '资产类型': asset, '获配规模(亿元)': float(amt)})
    with (OUT / '十家资方分年度分资产明细.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(detail[0]))
        w.writeheader(); w.writerows(detail)
    (OUT / '结果.json').write_text(json.dumps({'汇总': rows, '明细': detail}, ensure_ascii=False, indent=2), encoding='utf-8')
    for t, a25, a26 in matrix:
        print(t, '| 2025:', ', '.join(f'{a}{float(v):g}' for a, v in a25), '| 2026:', ', '.join(f'{a}{float(v):g}' for a, v in a26))


if __name__ == '__main__':
    main()
