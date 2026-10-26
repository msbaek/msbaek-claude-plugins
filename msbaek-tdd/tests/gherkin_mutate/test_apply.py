import tempfile
import unittest
from pathlib import Path

from _load import load

gm = load()

FEATURE = """Feature: 가격 계산

  Scenario: 가격 계산 - 01 합계
    Given 단가 1,000엔인 상품 3건이 담겨 있다
    Then 합계는 3건이고 단가는 1,000엔이다

  Scenario: 가격 계산 - 02 회원 등급
    Given 회원 등급이 "골드"이다
"""


def m_for(line=4, original="3", feature="f.feature", mutated="9", id="m001", col=None):
    """Build a Mutant for a step site; col defaults to the first occurrence of original on the line."""
    if col is None:
        col = FEATURE.splitlines()[line - 1].index(original)
    site = gm.Site(feature, line, col, "step", original, "가격 계산 - 01 합계", line)
    return gm.Mutant(id=id, site=site, mutated=mutated)


class TestApply(unittest.TestCase):
    def test_apply_changes_only_target_span(self):
        out = gm.apply_mutant(FEATURE, m_for(line=4, original="3"))
        diff = [i for i, (a, b) in enumerate(zip(FEATURE.splitlines(), out.splitlines())) if a != b]
        self.assertEqual(diff, [3])
        self.assertIn("1,000엔", out.splitlines()[3])   # sibling value untouched

    def test_write_copy_never_touches_original(self):
        with tempfile.TemporaryDirectory() as d:
            orig = Path(d, "src/f.feature")
            orig.parent.mkdir(parents=True)
            orig.write_text(FEATURE)
            before = orig.read_bytes()
            p = gm.write_copy(Path(d), m_for(feature="src/f.feature"), "changed")
            self.assertEqual(orig.read_bytes(), before)
            self.assertEqual(p, Path(d, "build/gherkin-mutation", "m001", "src/f.feature"))

    def test_mutant_ids_follow_site_order(self):
        ids = [m.id for m in gm.make_mutants(gm.extract_sites("f.feature", FEATURE))]
        self.assertEqual(ids[:3], ["m001", "m002", "m003"])

    def test_write_copy_rejects_absolute_feature_path(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                gm.write_copy(Path(d), m_for(feature="/etc/passwd"), "x")

    def test_write_copy_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                gm.write_copy(Path(d), m_for(feature="../../../etc/passwd"), "x")


if __name__ == "__main__":
    unittest.main()
