# -*- coding: utf-8 -*-
"""2026Q4 全部项目：单期获配占比超过 10% 的机构（资产 → 机构 两维度）。

口径：
- 台账：2026年ABS发行台账-1225-定稿；簿记时间 2026-10-01 ~ 2026-12-25（Q4，截至 12/25）。
- 单期获配占比 = 该期项目内某机构认购份额合计 / 该期项目全部认购份额合计。
- 机构按主体合并条线（同 20261226_各负责人前十大获配机构 的 base_entity）。
- “超过10%”按严格大于 10% 计（恰好 10.0% 不计）。
- 全部分层、全部场所；仅统计有效正金额的获配记录。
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
TOP_SCRIPT = ROOT / 'deliverables/analysis/20261226_各负责人前十大获配机构/统计.py'
_s = importlib.util.spec_from_file_location('top_stats', TOP_SCRIPT)
_mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(_mod)
base_entity = _mod.base_entity


def p2(d):
    return float(Decimal(str(d)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def main():
    ws = openpyxl.load_workbook(LEDGER, read_only=True, data_only=True)['总表']
    it = iter(ws.values)
    h = next(it)
    cols = [str(c).strip() if c is not None else '' for c in h]
    pos = {c: i for i, c in enumerate(cols)}

    proj = defaultdict(lambda: {'asset': '', 'date': '', 'alloc': defaultdict(Decimal), 'tot': Decimal(0)})
    for v in it:
        d = v[pos['簿记时间']]
        if not isinstance(d, datetime) or d.year != 2026 or not (datetime(2026, 10, 1) <= d < datetime(2027, 1, 1)):
            continue
        a = v[pos['认购份额']]
        if not isinstance(a, (int, float)) or isinstance(a, bool) or a <= 0:
            continue
        key = (str(v[pos['项目名称']] or '').strip(), d.strftime('%Y-%m-%d'))
        p = proj[key]
        p['asset'] = str(v[pos['资产类型']] or '').strip()
        p['date'] = d.strftime('%Y-%m-%d')
        n = base_entity(normalize_investor_name(str(v[pos['认购机构']] or '').strip()))
        amt = Decimal(str(round(float(a), 4)))
        p['alloc'][n] += amt
        p['tot'] += amt

    by_asset = defaultdict(lambda: {'n_proj': 0, 'over': defaultdict(list), 'all': defaultdict(list)})
    for key, p in proj.items():
        A = p['asset']
        by_asset[A]['n_proj'] += 1
        for n, v in p['alloc'].items():
            s = (v / p['tot'] * 100)
            by_asset[A]['all'][n].append(s)
            if s > 10:
                by_asset[A]['over'][n].append((key[0], s))

    order = sorted(by_asset, key=lambda a: -by_asset[a]['n_proj'])
    rows = []
    for A in order:
        d = by_asset[A]
        items = []
        for n, lst in d['over'].items():
            avg = sum((x[1] for x in lst), Decimal(0)) / len(lst)
            allavg = sum(d['all'][n], Decimal(0)) / len(d['all'][n])
            items.append((n, len(lst), avg, allavg, len(d['all'][n]), lst))
        items.sort(key=lambda x: (-x[1], -x[2]))
        for n, c, avg, allavg, part, lst in items:
            rows.append({'资产类型': A, '该资产Q4期数': d['n_proj'], '机构': n,
                         '超10%债券数量': c, '平均获配比例(%)': p2(avg),
                         '该机构参与期数': part, '全部参与期平均(%)': p2(allavg),
                         '超10%期次': '; '.join(f'{nm} {p2(s):.2f}%' for nm, s in lst)})

    with open(OUT / 'Q4单期获配超10%_资产x机构.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    (OUT / '结果.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')

    for A in order:
        rs = [r for r in rows if r['资产类型'] == A]
        print(f"== {A}：Q4 {by_asset[A]['n_proj']} 期，{len(rs)} 家机构超10%")
        for r in rs:
            print(f"  {r['机构']:<10} 超10%期数 {r['超10%债券数量']:<2} 平均 {r['平均获配比例(%)']:>6.2f}%  "
                  f"（参与{r['该机构参与期数']}期，全部均值 {r['全部参与期平均(%)']:.2f}%）")


if __name__ == '__main__':
    main()
