# -*- coding: utf-8 -*-
"""2025、2026 各季度：券商投行与券商系资方的投资中标规模。

口径：
- 数据源：2025年ABS发行台账、2026年ABS发行台账-1211-定稿。
- 资产类型不限、场所不限（含中保登及各类非标），按认购份额（亿元）累加。
- 券商投行 = 机构名含“投行/投行部”的条线；按用户 2026-12-11 确认，
  财通资管（含“财通资管”“财通资管（投行）”）亦计入投行资金。
- 券商系 = 券商投行 + 自营 + 投顾 + 资管 + 机构部 + 财富 + FICC/固收/衍生品/代销。
  不含中金财富证券之外的非券商主体（银行、信托、公募、保险、私募、农商行理财子等）。
- 季度按簿记时间归属；2026Q4 截至 2026-12-11。
"""
import csv
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from abs_common import normalize_investor_name  # noqa: E402

FILES = {
    2025: os.path.join(ROOT, "deliverables/ledger/01_source/2025年ABS发行台账.xlsx"),
    2026: os.path.join(ROOT, "deliverables/ledger/03_final/2026年ABS发行台账-1211-定稿.xlsx"),
}

# 非券商主体里名字含券商关键词的，单独排除
NON_BROKER = {
    "中信银行", "中信信托", "光大理财", "光大银行", "兴业银行", "浙商银行", "招商信诺",
    "南海农商资管", "英大资本", "浙商银河", "前海开源基金", "国投瑞银基金", "华泰保兴基金",
    "华润深国投信托", "华鑫信托",
}

# 名称含“投行”以外的投行资金（用户确认）
IB_EXTRA = {"财通资管"}


def role_of(name):
    """返回 (是否券商, 角色)。角色取值：投行/自营/投顾/资管/机构部/财富/其他。"""
    if name in NON_BROKER:
        return False, ""
    n = name.replace("（", "").replace("）", "")
    if "投行" in n:
        return True, "投行"
    if name in IB_EXTRA:
        return True, "投行"
    if "自营" in n or "FICC" in n:
        return True, "自营"
    if "衍生品" in n or "固收" in n:
        return True, "其他"
    if "投顾" in n:
        return True, "投顾"
    if "资管" in n:
        return True, "资管"
    if "机构部" in n:
        return True, "机构部"
    if "财富" in n or "代销" in n:
        return True, "财富"
    if n.endswith("证券") or "证券" in n:
        return True, "其他"
    if name in {"中万宏源", "东证融汇", "中信建投资管", "华泰资管", "申万宏源资管",
                "国联证券资管", "国金证券资管", "财达资管", "广发资管", "国新证券资管",
                "华宝证券资管"}:
        return True, "资管"
    return False, ""


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return datetime(1899, 12, 30) + timedelta(days=v)
    return v if isinstance(v, datetime) else None


def main():
    ib = defaultdict(float); ibn = defaultdict(int)
    sysm = defaultdict(float)
    role_q = defaultdict(lambda: defaultdict(float))
    unclassified = defaultdict(float)

    for year, path in FILES.items():
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        rows = list(ws.iter_rows(values_only=True))
        hdr = [str(x).strip() if x is not None else "" for x in rows[0]]
        idx = {h: i for i, h in enumerate(hdr)}
        for r in rows[1:]:
            raw = str(r[idx["认购机构"]] or "").strip()
            if not raw:
                continue
            d = to_date(r[idx["簿记时间"]])
            if not d or d.year != year:
                continue
            q = f"{year}Q{(d.month - 1) // 3 + 1}"
            try:
                a = float(r[idx["认购份额"]] or 0)
            except (TypeError, ValueError):
                a = 0.0
            name = normalize_investor_name(raw)
            is_b, role = role_of(name)
            if not is_b:
                # 兜底：记录疑似券商但未命中规则的
                if any(k in name for k in ("证券", "券商")):
                    unclassified[name] += a
                continue
            sysm[q] += a
            role_q[q][role] += a
            if role == "投行":
                ib[q] += a
                ibn[q] += 1

    qs = [f"{y}Q{i}" for y in (2025, 2026) for i in range(1, 5)]
    rows_out = []
    for q in qs:
        rows_out.append({
            "季度": q,
            "券商投行(亿元)": round(ib[q], 4),
            "券商系合计(亿元)": round(sysm[q], 4),
            "投行占券商系": round(ib[q] / sysm[q] * 100, 2) if sysm[q] else None,
            "投行笔数": ibn[q],
        })
    _write("分季度.csv", rows_out)

    yrows = []
    for y in (2025, 2026):
        qq = [q for q in qs if q.startswith(str(y))]
        yrows.append({"年份": y,
                      "券商投行(亿元)": round(sum(ib[q] for q in qq), 4),
                      "券商系合计(亿元)": round(sum(sysm[q] for q in qq), 4)})
    _write("年度.csv", yrows)

    rrows = []
    for q in qs:
        for role, a in sorted(role_q[q].items(), key=lambda x: -x[1]):
            rrows.append({"季度": q, "角色": role, "获配(亿元)": round(a, 4)})
    _write("分角色.csv", rrows)

    print(f"{'季度':<8}{'券商投行':>10}{'券商系合计':>12}{'投行占比':>9}{'投行笔数':>8}")
    for r in rows_out:
        p = f"{r['投行占券商系']:.1f}%" if r["投行占券商系"] is not None else "-"
        print(f"{r['季度']:<8}{r['券商投行(亿元)']:>10.2f}{r['券商系合计(亿元)']:>12.2f}{p:>9}{r['投行笔数']:>8}")
    print()
    for r in yrows:
        print(f"{r['年份']} 全年：投行 {r['券商投行(亿元)']:.2f} 亿，券商系 {r['券商系合计(亿元)']:.2f} 亿")
    if unclassified:
        print("\n未命中规则的疑似券商（需确认）：")
        for k, v in sorted(unclassified.items(), key=lambda x: -x[1]):
            print(f"  {k} {v:.2f}")


def _write(name, rows):
    with open(os.path.join(BASE, name), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
