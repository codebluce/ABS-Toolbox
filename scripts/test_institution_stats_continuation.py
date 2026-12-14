"""机构统计续发口径：9.3/9.45 亿续发项目按 10 亿计（仅本面板）。"""
import unittest
import pandas as pd
from gen_institution_stats import (
    apply_continuation_scale,
    compute_custodian_table,
    compute_manager_table,
)


class ContinuationScaleTest(unittest.TestCase):
    def test_only_renewal_projects_are_promoted(self):
        frame = pd.DataFrame([
            {'项目名称': '25东樾1秋樾（续发）', '规模': 9.3},
            {'项目名称': '东裕4号仲裕（续发）', '规模': 9.45},
            {'项目名称': '东裕11号夏裕（可续发）', '规模': 10},
            {'项目名称': '尚乘1-1', '规模': 6.11},
            {'项目名称': '钰泽5-2', '规模': 8.1},
        ])
        out = apply_continuation_scale(frame).set_index('项目名称')['规模']
        self.assertEqual(out['25东樾1秋樾（续发）'], 10)
        self.assertEqual(out['东裕4号仲裕（续发）'], 10)
        self.assertEqual(out['东裕11号夏裕（可续发）'], 10)
        self.assertEqual(out['尚乘1-1'], 6.11)
        self.assertEqual(out['钰泽5-2'], 8.1)
        self.assertEqual(frame.loc[0, '规模'], 9.3)  # 不改原表

    def test_manager_and_custodian_use_promoted_scale(self):
        projects = apply_continuation_scale(pd.DataFrame([
            {'项目名称': 'A（续发）', '计划管理人': '招商证券', '联席承销商': '招商证券',
             '托管行': '中国银行', '规模': 9.3},
            {'项目名称': 'B', '计划管理人': '招商证券', '联席承销商': '招商证券',
             '托管行': '中国银行', '规模': 10},
        ]))
        total = float(projects['规模'].sum())
        role = pd.DataFrame(columns=['机构名称', '投行认购规模-管理人', '投行认购规模-销售机构'])
        mgr = compute_manager_table(projects, role, total).set_index('计划管理人')
        self.assertEqual(mgr.loc['招商证券', '管理规模'], 20)
        self.assertEqual(mgr.loc['招商证券', '规模占比'], 100)
        custody = compute_custodian_table(projects, total).set_index('托管行')
        self.assertEqual(custody.loc['中国银行', '托管规模'], 20)


if __name__ == '__main__':
    unittest.main()
