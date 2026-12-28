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

    def test_feature_description_has_no_sites(self):
        text = (
            "Feature: f\n  As a 고객\n  I want 20,000원 이상이면 10% 할인받기를\n  So that \"총액\"을 안다\n\n"
            "  구간: 10000원 단위\n\n  Scenario: s\n    Given 단가 7엔이다\n"
        )
        found = gm.extract_sites("f.feature", text)
        self.assertEqual([(s.line, s.original, s.run_line) for s in found], [(9, "7", 8)])

    def test_rule_title_and_description_have_no_sites(self):
        text = (
            "Feature: f\n  Rule: 1만원 이하\n    설명 100\n    Scenario: a\n      Given 값 7\n"
            "  Rule: 2만원 이상\n    설명 200\n    Scenario: b\n      Given 값 8\n"
        )
        found = gm.extract_sites("f.feature", text)
        self.assertEqual([(s.scenario, s.original) for s in found], [("a", "7"), ("b", "8")])

    def test_scenario_description_has_no_sites(self):
        text = "Feature: f\n  Scenario: s\n    설명 100\n    Given 값 7\n    And 값 8\n"
        found = gm.extract_sites("f.feature", text)
        self.assertEqual([s.original for s in found], ["7", "8"])

    def test_doc_string_content_is_still_a_site(self):
        text = 'Feature: f\n  Scenario: s\n    Given 본문\n      """\n      금액 500\n      """\n'
        self.assertIn("500", [s.original for s in gm.extract_sites("f.feature", text)])


    def test_background_site_targets_every_runnable_scenario(self):
        text = (
            "Feature: f\n  Background:\n    Given 값 5\n  Scenario: a\n    Then 값 7\n"
            "  @pending\n  Scenario: p\n    Then 값 8\n  Scenario: b\n    Then 결과\n"
        )
        found = gm.extract_sites("f.feature", text)
        self.assertEqual([(s.original, s.runs) for s in found],
                         [("5", (("a", 4), ("b", 9))), ("7", (("a", 4),))])

    def test_rule_background_targets_only_scenarios_of_its_rule(self):
        text = (
            "Feature: f\n  Background:\n    Given 값 1\n"
            "  Rule: r1\n    Background:\n      Given 값 2\n    Scenario: a\n      Then 결과\n"
            "  Rule: r2\n    Scenario: b\n      Then 결과\n"
        )
        found = gm.extract_sites("f.feature", text)
        self.assertEqual([(s.original, s.runs) for s in found],
                         [("1", (("a", 7), ("b", 10))), ("2", (("a", 7),))])

    def test_background_without_runnable_scenario_has_no_sites(self):
        text = "Feature: f\n  Background:\n    Given 값 5\n  @pending\n  Scenario: p\n    Then 값 8\n"
        self.assertEqual(gm.extract_sites("f.feature", text), [])

    def test_baseline_scenarios_include_background_targets_once(self):
        text = "Feature: f\n  Background:\n    Given 값 5\n  Scenario: a\n    Then 값 7\n  Scenario: b\n    Then 결과\n"
        found = gm._unique_scenarios(gm.extract_sites("f.feature", text))
        self.assertEqual([(s.scenario, s.run_line) for s in found], [("a", 4), ("b", 6)])

    OUTLINE = (
        "Feature: f\n  Scenario Outline: <케이스>. o\n    Given 단가 <단가>엔 상품 2건\n"
        "    Examples:\n      | 케이스 | 단가 | 규칙 |\n      | E-1 | 100 | r1 |\n      | E-2 |  | r1 |\n"
        "    Examples:\n      | 케이스 | 단가 | 규칙 |\n      | E-3 | 300 | r1 |\n"
    )

    def test_outline_cells_target_the_reported_example_name(self):
        found = [s for s in gm.extract_sites("f.feature", self.OUTLINE) if s.kind == "examples"]
        self.assertEqual([(s.original, s.runs) for s in found],
                         [("100", (("Example #1.1", 6),)), ("300", (("Example #2.1", 10),))])

    def test_outline_step_literal_targets_every_row(self):
        found = [s for s in gm.extract_sites("f.feature", self.OUTLINE) if s.kind == "step"]
        self.assertEqual([(s.original, s.runs) for s in found],
                         [("2", (("Example #1.1", 6), ("Example #1.2", 7), ("Example #2.1", 10)))])

    def test_columns_unused_by_steps_are_reported(self):
        ignored = []
        gm.extract_sites("f.feature", self.OUTLINE, ignored)
        self.assertEqual(ignored, [(5, ["케이스", "규칙"]), (9, ["케이스", "규칙"])])

    def test_background_targets_outline_rows(self):
        text = (
            "Feature: f\n  Background:\n    Given 값 5\n  Scenario Outline: o\n    Then 값 <v>\n"
            "    Examples:\n      | v |\n      | 7 |\n  Scenario: s\n    Then 결과\n"
        )
        found = gm.extract_sites("f.feature", text)
        self.assertEqual(found[0].runs, (("Example #1.1", 8), ("s", 9)))

    def test_pending_examples_block_is_skipped_without_affecting_next_scenario(self):
        text = (
            "Feature: f\n  Scenario Outline: o\n    Then 값 <v>\n    @pending\n    Examples:\n      | v |\n      | 7 |\n"
            "    Examples:\n      | v |\n      | 8 |\n  Scenario: s\n    Then 값 9\n"
        )
        found = gm.extract_sites("f.feature", text)
        self.assertEqual([(s.original, s.runs) for s in found],
                         [("8", (("Example #2.1", 10),)), ("9", (("s", 11),))])

    def test_placeholders_in_steps_and_data_tables_are_not_sites(self):
        text = (
            "Feature: f\n  Scenario Outline: o\n    Given 값 <금액 1>\n      | 이름 |\n      | <금액 1> |\n"
            "    Examples:\n      | 금액 1 |\n      | 7 |\n"
        )
        self.assertEqual([s.original for s in gm.extract_sites("f.feature", text)], ["7"])


if __name__ == "__main__":
    unittest.main()
