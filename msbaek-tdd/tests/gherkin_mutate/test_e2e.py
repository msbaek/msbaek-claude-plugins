"""End-to-end tests that run the real mvn build against the fixture project.

Skipped unless GM_E2E=1 — these are slow (real Maven + JVM startup per mutant)
and must never be mocked.
"""

import contextlib
import hashlib
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from _load import load

gm = load()

FIXTURE = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "gherkin-mutation-sample"


def run_cli(args):
    return gm.main(args)


def run_list(project):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        gm.main(["--project", str(project), "--list"])
    return buf.getvalue()


def sha256_of_features(project):
    digest = hashlib.sha256()
    for path in sorted(project.rglob("*.feature")):
        rel_parts = path.relative_to(project).parts
        if "build" in rel_parts or "target" in rel_parts:
            continue
        digest.update(path.read_bytes())
    return digest.hexdigest()


def copy_fixture_to_tmp():
    tmp = Path(tempfile.mkdtemp())
    dest = tmp / "gherkin-mutation-sample"
    shutil.copytree(FIXTURE, dest, ignore=shutil.ignore_patterns("target", "build"))
    return dest


def break_then_value(project):
    """Directly corrupt the 01 scenario's expected total (not via the mutant mechanism)."""
    feature = project / "src" / "test" / "resources" / "sample" / "price.feature"
    text = feature.read_text(encoding="utf-8")
    feature.write_text(text.replace("3,000", "3,001"), encoding="utf-8")


@unittest.skipUnless(os.environ.get("GM_E2E") == "1", "requires real mvn execution (set GM_E2E=1)")
class GherkinMutateE2ETest(unittest.TestCase):
    def test_fixture_result_matches_design(self):  # acceptance 1, 2
        before = sha256_of_features(FIXTURE)
        code = run_cli(["--project", str(FIXTURE)])
        report = json.loads((FIXTURE / "build/gherkin-mutation/report.json").read_text(encoding="utf-8"))
        survived = [(r["line"], r["original"]) for r in report if r["status"] == "survived"]
        self.assertEqual(code, 1)
        self.assertEqual(survived, [(8, "골드")])
        self.assertTrue(all(r["status"] == "killed" for r in report if r["original"] != "골드"))
        self.assertEqual(sha256_of_features(FIXTURE), before)

    def test_list_is_deterministic(self):  # acceptance 3
        self.assertEqual(run_list(FIXTURE), run_list(FIXTURE))

    def test_baseline_failure_exits_2_without_mutants(self):  # acceptance 4
        proj = copy_fixture_to_tmp()
        break_then_value(proj)
        self.assertEqual(run_cli(["--project", str(proj)]), 2)
        self.assertFalse((proj / "build/gherkin-mutation/report.json").exists())

    def test_background_value_is_killed_by_any_scenario_that_uses_it(self):
        proj = copy_fixture_to_tmp()
        feature = proj / "src" / "test" / "resources" / "sample" / "price.feature"
        # The first scenario overrides the Background values; only the second one uses them.
        feature.write_text(
            "Feature: 가격 계산\n\n  Background:\n    Given 단가 1,000엔인 상품 3건이 담겨 있다\n\n"
            "  Scenario: 배경 값을 덮어쓴다\n    Given 단가 500엔인 상품 2건이 담겨 있다\n    Then 합계는 1,000엔이다\n\n"
            "  Scenario: 배경 값을 사용한다\n    Then 합계는 3,000엔이다\n",
            encoding="utf-8",
        )
        self.assertEqual(run_cli(["--project", str(proj)]), 0)
        report = json.loads((proj / "build/gherkin-mutation/report.json").read_text(encoding="utf-8"))
        self.assertEqual([(r["line"], r["original"]) for r in report[:2]], [(4, "1,000"), (4, "3")])
        self.assertEqual({r["status"] for r in report}, {"killed"})

    def test_outline_values_are_verified_per_row(self):
        proj = copy_fixture_to_tmp()
        feature = proj / "src" / "test" / "resources" / "sample" / "price.feature"
        feature.write_text(
            "Feature: 가격 계산\n\n  Scenario Outline: <케이스>. 합계 계산\n"
            "    Given 단가 <단가>엔인 상품 2건이 담겨 있다\n    Then 합계는 <합계>엔이다\n\n"
            "    Examples:\n      | 케이스 | 단가 | 합계 | 걸리는 규칙 |\n"
            "      | E-1 | 100 | 200 | 규칙 1 |\n      | E-2 | 300 | 600 | 규칙 1 |\n",
            encoding="utf-8",
        )
        self.assertEqual(run_cli(["--project", str(proj)]), 0)
        report = json.loads((proj / "build/gherkin-mutation/report.json").read_text(encoding="utf-8"))
        self.assertEqual([r["original"] for r in report], ["2", "100", "200", "300", "600"])
        self.assertEqual({r["status"] for r in report}, {"killed"})


if __name__ == "__main__":
    unittest.main()
