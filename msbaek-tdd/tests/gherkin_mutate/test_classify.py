import tempfile
import unittest
from pathlib import Path

from _load import load

gm = load()

XML_FAILED = """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="io.cucumber.junit.platform.engine.CucumberTestEngine" tests="1" errors="0" skipped="0" failures="1" time="0.5">
  <testcase name="가격 계산 - 01 합계" classname="가격 계산" time="0.1">
    <failure message="expected: &lt;3001&gt; but was: &lt;3000&gt;" type="org.opentest4j.AssertionFailedError">
      <![CDATA[org.opentest4j.AssertionFailedError: expected: <3001> but was: <3000>]]>
    </failure>
  </testcase>
</testsuite>
"""

XML_PASSED = """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="io.cucumber.junit.platform.engine.CucumberTestEngine" tests="1" errors="0" skipped="0" failures="0" time="0.1">
  <testcase name="가격 계산 - 01 합계" classname="가격 계산" time="0.1"/>
</testsuite>
"""

XML_UNDEFINED = """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="io.cucumber.junit.platform.engine.CucumberTestEngine" tests="1" errors="1" skipped="0" failures="0" time="0.1">
  <testcase name="가격 계산 - 02 회원 등급" classname="가격 계산" time="0.1">
    <error message="The step '회원 등급은 &quot;골드&quot;이다' is undefined."
           type="io.cucumber.junit.platform.engine.UndefinedStepException">
      <![CDATA[io.cucumber.junit.platform.engine.UndefinedStepException: ...]]>
    </error>
  </testcase>
</testsuite>
"""

XML_THREE_CASES = """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="io.cucumber.junit.platform.engine.CucumberTestEngine" tests="3" errors="0" skipped="0" failures="0" time="0.3">
  <testcase name="가격 계산 - 02 회원 등급" classname="가격 계산" time="0.1"/>
  <testcase name="가격 계산 - 03 결정표" classname="가격 계산" time="0.1"/>
  <testcase name="가격 계산 - 04 미구현" classname="가격 계산" time="0.1"/>
</testsuite>
"""

XML_DUPLICATE_PASSED = """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="io.cucumber.junit.platform.engine.CucumberTestEngine" tests="2" errors="0" skipped="0" failures="0" time="0.2">
  <testcase name="가격 계산 - 01 합계" classname="가격 계산" time="0.1"/>
  <testcase name="가격 계산 - 01 합계" classname="가격 계산" time="0.1"/>
</testsuite>
"""

XML_DUPLICATE_ONE_FAILED = """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="io.cucumber.junit.platform.engine.CucumberTestEngine" tests="2" errors="0" skipped="0" failures="1" time="0.2">
  <testcase name="가격 계산 - 01 합계" classname="가격 계산" time="0.1"/>
  <testcase name="가격 계산 - 01 합계" classname="가격 계산" time="0.1">
    <failure message="expected: &lt;3001&gt; but was: &lt;3000&gt;" type="org.opentest4j.AssertionFailedError">
      <![CDATA[org.opentest4j.AssertionFailedError: expected: <3001> but was: <3000>]]>
    </failure>
  </testcase>
</testsuite>
"""


class ClassifyTest(unittest.TestCase):
    def test_assertion_failure_is_killed(self):
        self.assertEqual(gm.classify(XML_FAILED, "가격 계산 - 01 합계", False), "killed")

    def test_passed_is_survived(self):
        self.assertEqual(gm.classify(XML_PASSED, "가격 계산 - 01 합계", False), "survived")

    def test_undefined_step_is_error(self):
        self.assertEqual(gm.classify(XML_UNDEFINED, "가격 계산 - 02 회원 등급", False), "error")

    def test_missing_report_is_error(self):
        self.assertEqual(gm.classify(None, "x", False), "error")

    def test_timeout_is_error(self):
        self.assertEqual(gm.classify(XML_PASSED, "가격 계산 - 01 합계", True), "error")

    def test_guard_rejects_wrong_scenario(self):
        with self.assertRaises(gm.OverrideNotApplied):
            gm.check_target(XML_THREE_CASES, "가격 계산 - 01 합계")

    def test_guard_allows_duplicate_testcase_with_matching_name(self):
        gm.check_target(XML_DUPLICATE_PASSED, "가격 계산 - 01 합계")  # does not raise

    def test_classify_killed_when_any_duplicate_fails(self):
        self.assertEqual(gm.classify(XML_DUPLICATE_ONE_FAILED, "가격 계산 - 01 합계", False), "killed")

    def test_detect_runner_finds_include_engines(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d, "src/test/java/sample")
            src.mkdir(parents=True)
            (src / "RunCucumberTest.java").write_text(
                'package sample;\n\n'
                'import org.junit.platform.suite.api.IncludeEngines;\n\n'
                '@IncludeEngines("cucumber")\n'
                'public class RunCucumberTest {\n'
                '}\n',
                encoding="utf-8",
            )
            self.assertEqual(gm.detect_runner(Path(d)), "sample.RunCucumberTest")

    def test_maven_command_uses_line_filter(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            cmd = gm.build_command("maven", tmp, "sample.RunCucumberTest", "build/x.feature:3")
            self.assertIn("-Dcucumber.features=build/x.feature:3", cmd)
            self.assertIn("-Dtest=RunCucumberTest", cmd)


class ClassifyRunsTest(unittest.TestCase):
    XML = (
        '<testsuite><testcase name="ok"/><testcase name="bad"><failure/></testcase>'
        '<testcase name="broken"><error/></testcase></testsuite>'
    )

    def test_killed_when_any_scenario_fails(self):
        self.assertEqual(gm.classify_runs(self.XML, ["ok", "broken", "bad"], False), "killed")

    def test_error_when_no_failure_but_any_error(self):
        self.assertEqual(gm.classify_runs(self.XML, ["ok", "broken"], False), "error")

    def test_survived_when_every_scenario_passes(self):
        self.assertEqual(gm.classify_runs(self.XML, ["ok"], False), "survived")


if __name__ == "__main__":
    unittest.main()
