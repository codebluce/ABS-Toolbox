"""机构画像同步的权威负责人归并测试。"""

import unittest

from sync_institution_profile import (build_records_for_owner, is_block_header,
                                      merge_records_by_assignment, normalize_contact)


class InstitutionProfileSyncTest(unittest.TestCase):
    def test_block_header_detected_for_section_rows(self):
        self.assertTrue(is_block_header(['序号', '专项', '', '', '']))
        self.assertTrue(is_block_header(['', '序号', '机构名称', '部门-职位-联系人']))
        self.assertFalse(is_block_header(['', '非标', '专项：非标资方额度盘点']))

    def test_section_block_after_main_table_is_not_parsed_as_institution(self):
        # 主表之后跟“专项”分节：分节里的“非标”不是机构，不能被写进画像。
        cells = [
            {'rowFrom': 1, 'colFrom': 0, 'cellText': '序号'},
            {'rowFrom': 1, 'colFrom': 1, 'cellText': '机构名称'},
            {'rowFrom': 1, 'colFrom': 2, 'cellText': '部门-职位-联系人'},
            {'rowFrom': 2, 'colFrom': 1, 'cellText': '中信证券'},
            {'rowFrom': 2, 'colFrom': 2, 'cellText': '张佳乐'},
            {'rowFrom': 4, 'colFrom': 0, 'cellText': '序号'},
            {'rowFrom': 4, 'colFrom': 1, 'cellText': '专项'},
            {'rowFrom': 5, 'colFrom': 1, 'cellText': '非标'},
            {'rowFrom': 5, 'colFrom': 2, 'cellText': '专项：非标资方额度盘点'},
        ]
        records = build_records_for_owner('吴沛智', cells)
        self.assertEqual([r['name'] for r in records], ['中信证券'])

    def test_exact_assignment_precedes_department_combo_variant(self):
        assignments = {
            '中信证券': {'person': '吴沛智', 'category': 'ABS管理人(15家)'},
            '中信证券：自营、资管': {'person': '吴沛智', 'category': '券商'},
        }
        records = [{'name': '中信证券', 'owner': '高雅', 'category': '其他',
                    'contact': '', 'approval': '', 'quota': '', 'recent_progress': []}]
        merged, warnings = merge_records_by_assignment(records, assignments)
        self.assertEqual(warnings, [])
        self.assertEqual(merged[0]['name'], '中信证券')
        self.assertEqual(merged[0]['owner'], '吴沛智')

    def test_assignment_owner_overrides_source_owner_and_merges_history(self):
        assignments = {
            "招商银行/招银理财": {"person": "姜守园", "category": "国股行"},
        }
        records = [
            {
                "name": "招银理财/招商银行", "owner": "刘啸飞", "category": "待分类",
                "contact": "张杰", "approval": "批复A", "quota": "额度A",
                "recent_progress": [{"date": "0803-0807", "text": "进展1"}], "progress_count": 1,
            },
            {
                "name": "招商银行/招银理财", "owner": "姜守园", "category": "待分类",
                "contact": "李四", "approval": "", "quota": "",
                "recent_progress": [{"date": "0803-0807", "text": "进展1"}, {"date": "0726-0731", "text": "进展2"}], "progress_count": 2,
            },
        ]
        merged, warnings = merge_records_by_assignment(records, assignments)
        self.assertEqual(warnings, [])
        self.assertEqual(len(merged), 1)
        result = merged[0]
        self.assertEqual(result["name"], "招商银行/招银理财")
        self.assertEqual(result["owner"], "姜守园")
        self.assertEqual(result["category"], "国股行")
        self.assertIn("张杰", result["contact"])
        self.assertIn("李四", result["contact"])
        self.assertEqual(result["approval"], "批复A")
        self.assertEqual(result["quota"], "额度A")
        self.assertEqual(result["progress_count"], 2)

    def test_contact_cleanup_removes_placeholders_and_business_tail(self):
        cleaned, actions, review = normalize_contact(
            "赵伊异-高级投资经理; 安奕霖-产品经理白条、金条、保理总额度140亿，上限60亿; 赵伊异-高级投资经理",
            "白条、金条、保理", "总额度140亿，上限60亿",
        )
        self.assertIn("赵伊异-高级投资经理", cleaned)
        self.assertIn("安奕霖-产品经理", cleaned)
        self.assertNotIn("总额度", cleaned)
        self.assertIn("business_tail_removed", actions)
        self.assertEqual(review, [])
        self.assertEqual(normalize_contact("暂无联系人")[0], "")

    def test_contact_role_conflict_is_preserved_for_review(self):
        cleaned, _, review = normalize_contact("张杰-总助; 张杰-项目投资一部负责人")
        self.assertIn("张杰-总助", cleaned)
        self.assertIn("张杰-项目投资一部负责人", cleaned)
        self.assertIn("possible_role_conflict:张杰", review)

    def test_unmapped_owner_is_preserved(self):
        records = [{
            "name": "未分配机构", "owner": "高雅", "category": "其他",
            "contact": "", "approval": "", "quota": "", "recent_progress": [], "progress_count": 0,
        }]
        merged, _ = merge_records_by_assignment(records, {})
        self.assertEqual(merged[0]["owner"], "高雅")
        self.assertEqual(merged[0]["name"], "未分配机构")


if __name__ == "__main__":
    unittest.main()
