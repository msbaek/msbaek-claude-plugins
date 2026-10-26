import unittest

from _load import load

gm = load()

FEATURE = """Feature: 가격 계산

  Scenario: 가격 계산 - 01 합계
    Given 단가 1,000엔인 상품 3건이 담겨 있다
    Then 합계는 3,000엔이다

  Scenario: 가격 계산 - 02 회원 등급
    Given 회원 등급이 "골드"이다
    And 단가 500엔인 상품 2건이 담겨 있다
    Then 합계는 1,000엔이다

  Scenario: 가격 계산 - 03 결정표
    Then 다음 주문의 합계가 표와 같다
      | 단가 | 수량 | 합계 |
      | 100  | 2    | 200  |
      | 250  | 4    | 1,000 |

  @pending
  Scenario: 가격 계산 - 04 미구현
    Given 단가 9엔인 상품 9건이 담겨 있다
    Then 합계는 81엔이다
"""

sites = gm.extract_sites("price.feature", FEATURE)


class ExtractSitesTest(unittest.TestCase):
    def test_step_numbers_extracted_with_thousands(self):
        vals = [(s.line, s.original) for s in sites if s.kind == "step" and s.scenario.endswith("01 합계")]
        self.assertEqual(vals, [(4, "1,000"), (4, "3"), (5, "3,000")])

    def test_quoted_string_extracted_without_quotes(self):
        self.assertIn((8, "골드"), [(s.line, s.original) for s in sites])

    def test_table_cells_exclude_header(self):
        table = [s.original for s in sites if s.kind == "table"]
        self.assertEqual(table, ["100", "2", "200", "250", "4", "1,000"])

    def test_pending_scenario_has_no_sites(self):
        self.assertFalse([s for s in sites if "04" in s.scenario])

    def test_run_line_is_scenario_line_for_steps(self):
        self.assertTrue(all(s.run_line == 3 for s in sites if s.scenario.endswith("01 합계")))

    def test_examples_cell_targets_row_line(self):
        outline = "Feature: f\n  Scenario Outline: o\n    Given 값 <v>\n    Examples:\n      | v |\n      | 7 |\n"
        s = gm.extract_sites("f.feature", outline)
        self.assertEqual([(x.kind, x.original, x.run_line) for x in s], [("examples", "7", 6)])

    def test_comments_and_tags_ignored(self):
        self.assertEqual(gm.extract_sites("f.feature", "# 1,000\n@tag 5\nFeature: f\n"), [])

    def test_placeholder_not_a_site(self):
        outline = "Feature: f\n  Scenario Outline: o\n    Given 값 <v1>\n    Examples:\n      | v1 |\n      | 7 |\n"
        self.assertEqual([x.kind for x in gm.extract_sites("f.feature", outline)], ["examples"])

    def test_boolean_literal_is_a_site(self):
        text = "Feature: f\n  Scenario: s\n    Given 값이 true이다\n"
        sites = gm.extract_sites("f.feature", text)
        self.assertEqual([(s.kind, s.original) for s in sites], [("step", "true")])

    def test_date_literal_is_a_site(self):
        text = "Feature: f\n  Scenario: s\n    Given 날짜는 2026-10-26이다\n"
        sites = gm.extract_sites("f.feature", text)
        self.assertEqual([(s.kind, s.original) for s in sites], [("step", "2026-10-26")])

    def test_date_not_split_into_separate_numbers(self):
        text = "Feature: f\n  Scenario: s\n    Given 날짜는 2026-10-26이다\n"
        sites = gm.extract_sites("f.feature", text)
        # exactly one site for the date — not three separate numeric sites
        self.assertEqual(len(sites), 1)

    def test_boolean_inside_quotes_is_quoted_string_site_not_duplicated(self):
        text = 'Feature: f\n  Scenario: s\n    Given 상태가 "true"이다\n'
        sites = gm.extract_sites("f.feature", text)
        # exactly one site (the quoted string), not two (quoted + bare boolean)
        self.assertEqual(len(sites), 1)
        self.assertEqual(sites[0].original, "true")


if __name__ == "__main__":
    unittest.main()
