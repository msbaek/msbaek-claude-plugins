# Gherkin Mutation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `python3 msbaek-tdd/bin/gherkin-mutate.py`가 Cucumber-JVM 프로젝트의 `.feature` 값을 하나씩 변형해 해당 시나리오만 재실행하고, killed·survived·error를 보고한다. fixture에서 survived 1건, exit 1이 나온다.

**Architecture:** Python 단일 파일 CLI. 순수 함수(값 변형·site 추출·사본 생성·결과 분류)와 subprocess 실행부를 분리한다. 결과 분류는 빌드 도구의 JUnit XML 보고서를 읽는다. Cucumber JSON plugin은 사용하지 않는다(아래 "결정" 참조).

**Tech Stack:** Python 3 표준 라이브러리(`unittest`, `xml.etree`, `subprocess`, `hashlib`, `random`). fixture는 Maven + Java 21 + Cucumber-JVM 7.20.1 + JUnit Platform Suite.

**Spec:** `docs/superpowers/specs/2026-10-26-gherkin-mutation-design.md`

## Global Constraints

- Python 3 표준 라이브러리만 사용한다. 외부 패키지를 설치하지 않는다.
- 원본 `.feature`에 쓰지 않는다. mutant는 `<project>/build/gherkin-mutation/<mutant-id>/<원본 상대 경로>`에만 쓴다.
- exit code: 0 = survived 없음, 1 = survived 있음, 2 = baseline 실패·사용법 오류·override 미적용.
- 기본 timeout: mutant 1개당 300초.
- 같은 입력이면 같은 mutant 값을 생성한다. seed = `sha256("{path}:{line}:{col}:{original}")`.
- 따옴표 없는 한국어 단어는 site가 아니다.
- 코드 주석은 영어로 쓴다. 문서는 한국어로 쓴다.
- 커밋 메시지는 `msbaek-tdd/references/commit-style.md` 형식을 따르고, 한글은 임시 파일 + `git commit -F`로 커밋한다.

## 결정 (spec 대비 변경·구체화)

- **결과 분류는 JUnit XML 보고서로 한다.** spec §4는 `-Dcucumber.plugin=json:...`을 적었다. 하지만 JUnit Platform에서 Suite class의 `@ConfigurationParameter`는 system property보다 우선한다. cucumber-acceptance 스킬의 Runner 템플릿은 `PLUGIN_PROPERTY_NAME = "pretty"`를 선언하므로 `-D`로 지정한 JSON plugin은 적용되지 않는다. JUnit XML은 Maven(`target/surefire-reports/TEST-<Runner>.xml`)과 Gradle(`build/test-results/test/TEST-<Runner>.xml`) 모두 기본 생성된다. Task 1 spike에서 확인한다.
- **override 검증 guard를 둔다.** `cucumber.features`가 적용되지 않으면 원본 시나리오가 실행되고 통과해 거짓 survived가 생긴다. 실행할 때마다 XML의 testcase가 정확히 1개이고 이름이 대상 시나리오 이름과 같은지 확인한다. 다르면 exit 2로 중단한다.
- **`--list` 옵션을 추가한다.** mutant 목록을 JSON으로 출력하고 실행하지 않는다. 결정성(acceptance 3) 검증에 사용한다.
- **Gradle은 build 파일 설정이 필요하다.** Gradle test JVM은 `-D`를 전달받지 않는다. `hardening-tools.md`에 설정 예를 둔다. 설정이 없으면 guard가 exit 2로 알린다.

## Review Focus

1. **override 미적용** — `cucumber.features`가 무시되면 원본이 실행된다. 기대: survived가 아니라 exit 2. → Task 5 `test_guard_rejects_wrong_scenario`, Task 6 E2E.
2. **천 단위 구분자와 list 구분** — step의 `1,000`을 list로 처리하면 `1, 000`이 된다. 기대: 정수로 변형하고 형식을 유지한다(`1,037`). → Task 2 `test_thousands_separator_kept`.
3. **Scenario Outline Examples 행의 실행 범위** — 셀 site는 그 행의 시나리오만 실행해야 한다. 기대: line filter가 Examples 행 번호를 가리킨다. → Task 3 `test_examples_cell_targets_row_line`.
4. **`@pending` 시나리오** — 실행되지 않으므로 survived로 집계되면 거짓 결과다. 기대: site 없음. → Task 3 `test_pending_scenario_has_no_sites`.
5. **이전 실행의 보고서 잔존** — mutant 실행 전 XML이 남아 있으면 이전 결과를 읽는다. 기대: 실행 전에 해당 XML을 삭제하고, 실행 후 없으면 error. → Task 5 `test_missing_report_is_error`(분류 로직), Task 6 Step 2·3(실행 전 삭제).

---

## File Structure

| 파일 | 책임 |
|---|---|
| `msbaek-tdd/bin/gherkin-mutate.py` | CLI 전체. 순수 함수 영역과 실행 영역을 주석으로 구분 |
| `msbaek-tdd/tests/gherkin_mutate/_load.py` | 하이픈 파일명을 `importlib`로 로드하는 helper (`gm = load()`) |
| `msbaek-tdd/tests/gherkin_mutate/test_mutate_value.py` | Task 2 |
| `msbaek-tdd/tests/gherkin_mutate/test_sites.py` | Task 3 |
| `msbaek-tdd/tests/gherkin_mutate/test_apply.py` | Task 4 |
| `msbaek-tdd/tests/gherkin_mutate/test_classify.py` | Task 5 (XML fixture는 문자열 상수) |
| `msbaek-tdd/tests/gherkin_mutate/test_e2e.py` | Task 6. Maven 실행. `GM_E2E=1`일 때만 실행 |
| `msbaek-tdd/tests/fixtures/gherkin-mutation-sample/` | Task 1. Maven + Cucumber 최소 프로젝트 |

단위 test 실행: `python3 -m unittest discover -s msbaek-tdd/tests/gherkin_mutate -v`

---

### Task 1: fixture 프로젝트 + 실행 방식 spike

**Files:**
- Create: `msbaek-tdd/tests/fixtures/gherkin-mutation-sample/pom.xml`
- Create: `.../src/main/java/sample/PriceCalculator.java` — `static long total(long unitPrice, int quantity)`
- Create: `.../src/test/java/sample/RunCucumberTest.java` — cucumber-acceptance 스킬 Runner 템플릿과 같게(`@Suite`, `@IncludeEngines("cucumber")`, `@SelectClasspathResource("sample")`, GLUE `sample`, FILTER_TAGS `not @pending`, PLUGIN `pretty`)
- Create: `.../src/test/java/sample/PriceSteps.java`
- Create: `.../src/test/resources/sample/price.feature`
- Create: `docs/superpowers/plans/2026-10-26-gherkin-mutation-spike.md` — spike 결과 기록

**Interfaces:**
- Produces: fixture 경로, Runner 이름 `sample.RunCucumberTest`, 아래 feature의 시나리오 이름·행 번호(Task 6 기대값)

`price.feature` (영어 키워드 + 한국어 본문):

```gherkin
Feature: 가격 계산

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
```

`PriceSteps`: `회원 등급이 "(.+)"이다`는 값을 capture하고 사용하지 않는다(의도된 survived). 나머지 step은 값을 `PriceCalculator`에 전달하고 `assertEquals`로 검증한다. 숫자 capture는 `([\d,]+)`, 변환은 `,` 제거 후 `Long.parseLong`. DataTable은 `List<Map<String,String>>`로 받는다.

- [x] **Step 1: fixture 작성 후 baseline 실행**

Run: `cd msbaek-tdd/tests/fixtures/gherkin-mutation-sample && mvn -q test`
Expected: BUILD SUCCESS, `target/surefire-reports/TEST-sample.RunCucumberTest.xml`에 testcase 3개(04는 제외)

- [x] **Step 2: spike — 사본 경로 + line filter override**

`price.feature`를 `build/gherkin-mutation/spike/src/test/resources/sample/price.feature`로 복사하고 01의 `3,000`을 `3,001`로 바꾼다.
Run: `mvn -q test -Dtest=RunCucumberTest -Dcucumber.features=build/gherkin-mutation/spike/src/test/resources/sample/price.feature:3`
Expected: XML testcase 1개, 이름에 "가격 계산 - 01 합계" 포함, `<failure>` 존재. 원본 파일은 변경 없음.

- [x] **Step 3: spike — undefined step의 XML 표현 확인**

사본의 02 step 문장을 `회원 등급은 "골드"이다`로 바꿔 행 7을 실행한다.
Expected: 기록할 것 — testcase의 `<failure>`/`<error>`/`<skipped>` 중 어떤 요소인지, `type` 속성의 exception class 이름(예: `io.cucumber.junit.platform.engine.UndefinedStepException`).

- [x] **Step 4: spike — 실행 시간 측정, 결과 기록**

Step 2를 3회 실행해 평균 시간을 잰다. spike 문서에 Step 2~4 결과와 XML 요소·exception class 이름을 기록한다.

**실패 조건 (spike):** Step 2에서 testcase가 1개가 아니거나 원본 시나리오가 실행되면, 진행을 멈추고 사용자에게 보고한다. 대안(사본을 `target/test-classes` 경로에 쓰는 방식)은 사용자 결정 후 진행한다. 평균 시간이 20초를 넘으면 기록하고 계속 진행한다(spec: 30 site × 20초 = 10분 기준).

- [x] **Step 5: Commit**

```bash
git add msbaek-tdd/tests/fixtures/gherkin-mutation-sample docs/superpowers/plans/2026-10-26-gherkin-mutation-spike.md
git commit -F <msg-file>   # test(msbaek-tdd): Gherkin mutation fixture와 실행 방식 spike
```

`.gitignore`에 `msbaek-tdd/tests/fixtures/gherkin-mutation-sample/target/`와 `.../build/`를 추가한다.

---

### Task 2: 값 변형 규칙

**Files:**
- Create: `msbaek-tdd/bin/gherkin-mutate.py` (이 Task에서는 순수 함수만)
- Create: `msbaek-tdd/tests/gherkin_mutate/_load.py`
- Test: `msbaek-tdd/tests/gherkin_mutate/test_mutate_value.py`

**Interfaces:**
- Produces: `mutate_value(value: str, seed_key: str, allow_list: bool) -> str`, `rng_for(seed_key: str) -> random.Random`

- [x] **Step 1: 실패하는 test 작성**

```python
def test_integer_changes_by_nonzero_delta(self):
    out = gm.mutate_value("3", "k", allow_list=False)
    self.assertNotEqual(out, "3"); int(out)

def test_thousands_separator_kept(self):
    out = gm.mutate_value("1,000", "k", allow_list=True)
    self.assertRegex(out, r"^\d{1,3}(,\d{3})+$|^\d{1,3}$"); self.assertNotEqual(out, "1,000")

def test_decimal_keeps_scale(self):
    self.assertRegex(gm.mutate_value("1.50", "k", False), r"^-?\d+\.\d{2}$")

def test_boolean_flips(self):
    self.assertEqual(gm.mutate_value("true", "k", False), "false")

def test_iso_date_shifts_and_stays_valid(self):
    out = gm.mutate_value("2026-10-26", "k", False)
    date.fromisoformat(out); self.assertNotEqual(out, "2026-10-26")

def test_list_mutates_one_item_only_when_allowed(self):
    out = gm.mutate_value("a, b, c", "k", allow_list=True)
    self.assertEqual(len(out.split(", ")), 3); self.assertNotEqual(out, "a, b, c")

def test_string_dither_is_one_edit(self):
    out = gm.mutate_value("골드", "k", False)
    self.assertNotEqual(out, "골드"); self.assertLessEqual(abs(len(out) - 2), 1)

def test_empty_string_gets_a_char(self):
    self.assertEqual(len(gm.mutate_value("", "k", False)), 1)

def test_deterministic(self):
    self.assertEqual(gm.mutate_value("1,000", "x:1:2:1,000", True),
                     gm.mutate_value("1,000", "x:1:2:1,000", True))
```

- [x] **Step 2: 실행해 실패 확인**

Run: `python3 -m unittest discover -s msbaek-tdd/tests/gherkin_mutate -v`
Expected: FAIL (`gherkin-mutate.py` 없음 또는 `mutate_value` 없음)

- [x] **Step 3: `mutate_value` 구현**

판정 순서는 spec §3을 따른다: 천 단위 숫자 → (allow_list면) 쉼표 list → boolean → null/nil/none → 정수 → 소수 → ISO date/date-time → 문자열 dither. 정수 delta는 `rng.randint(1, max(9, abs(n)//10))`에 무작위 부호. 날짜는 ±1~30일. 숫자 결과가 원래 값과 같으면 delta를 다시 뽑는다.

- [x] **Step 4: test 통과 확인**

Run: 위와 같음. Expected: 9 tests OK

- [x] **Step 5: Commit** — `feat(msbaek-tdd): gherkin-mutate 값 변형 규칙`

---

### Task 3: site 추출

**Files:**
- Modify: `msbaek-tdd/bin/gherkin-mutate.py`
- Test: `msbaek-tdd/tests/gherkin_mutate/test_sites.py`

**Interfaces:**
- Consumes: 없음
- Produces:

```python
@dataclass(frozen=True)
class Site:
    feature: str        # path relative to project root
    line: int           # 1-based line of the value
    col: int            # 0-based char offset of the value in that line
    kind: str           # "step" | "table" | "examples"
    original: str
    scenario: str       # scenario name (for Outline: the outline name)
    run_line: int       # line passed to cucumber.features (scenario line, or Examples row line)

def extract_sites(rel_path: str, text: str) -> list[Site]
```

- [x] **Step 1: 실패하는 test 작성** (Task 1의 `price.feature` 본문을 문자열 상수로 사용)

```python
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
```

- [x] **Step 2: 실행해 실패 확인** — Expected: FAIL (`extract_sites` 없음)
- [x] **Step 3: `extract_sites` 구현** — 줄 단위 상태 기계. 상태: feature / scenario(tags 포함) / step / table / examples. `@pending` tag가 붙은 scenario는 건너뛴다. step 텍스트에서 `<...>` placeholder 안의 숫자는 site가 아니다. 숫자 regex는 spec §2 표를 사용한다. 따옴표 문자열 site의 `col`은 따옴표 다음 위치다.
- [x] **Step 4: test 통과 확인** — Expected: 8 tests OK
- [x] **Step 5: Commit** — `feat(msbaek-tdd): gherkin-mutate site 추출`

---

### Task 4: mutant 생성과 사본 작성

**Files:**
- Modify: `msbaek-tdd/bin/gherkin-mutate.py`
- Test: `msbaek-tdd/tests/gherkin_mutate/test_apply.py`

**Interfaces:**
- Consumes: `Site`, `mutate_value`
- Produces:

```python
@dataclass(frozen=True)
class Mutant:
    id: str          # "m001", "m002", ... in site order
    site: Site
    mutated: str

def make_mutants(sites: list[Site]) -> list[Mutant]      # allow_list=True for table/examples/quoted
def apply_mutant(text: str, m: Mutant) -> str             # replace exactly site.original at (line, col)
def write_copy(project: Path, m: Mutant, text: str) -> Path  # returns build/gherkin-mutation/<id>/<rel path>
```

- [x] **Step 1: 실패하는 test 작성**

```python
def test_apply_changes_only_target_span(self):
    out = gm.apply_mutant(FEATURE, m_for(line=4, original="3"))
    diff = [i for i, (a, b) in enumerate(zip(FEATURE.splitlines(), out.splitlines())) if a != b]
    self.assertEqual(diff, [3])
    self.assertIn("1,000엔", out.splitlines()[3])   # sibling value untouched

def test_write_copy_never_touches_original(self):
    with tempfile.TemporaryDirectory() as d:
        orig = Path(d, "src/f.feature"); orig.parent.mkdir(parents=True); orig.write_text(FEATURE)
        before = orig.read_bytes()
        p = gm.write_copy(Path(d), m_for(feature="src/f.feature"), "changed")
        self.assertEqual(orig.read_bytes(), before)
        self.assertEqual(p, Path(d, "build/gherkin-mutation", "m001", "src/f.feature"))

def test_mutant_ids_follow_site_order(self):
    ids = [m.id for m in gm.make_mutants(gm.extract_sites("f.feature", FEATURE))]
    self.assertEqual(ids[:3], ["m001", "m002", "m003"])
```

`m_for(...)`는 test 파일 안의 helper로, 기본값을 가진 `Mutant`를 만든다.

- [x] **Step 2: 실행해 실패 확인**
- [x] **Step 3: 구현** — `apply_mutant`는 `(line, col)` 위치의 문자열이 `site.original`과 다르면 `ValueError`를 발생시킨다.
- [x] **Step 4: test 통과 확인** — Expected: 3 tests OK
- [x] **Step 5: Commit** — `feat(msbaek-tdd): gherkin-mutate mutant 사본 작성`

---

### Task 5: 빌드 실행 명령과 결과 분류

**Files:**
- Modify: `msbaek-tdd/bin/gherkin-mutate.py`
- Test: `msbaek-tdd/tests/gherkin_mutate/test_classify.py`

**Interfaces:**
- Consumes: Task 1 spike 문서의 XML 요소·exception class 이름
- Produces:

```python
def detect_build(project: Path) -> str                       # "maven" | "gradle"; raises UsageError
def detect_runner(project: Path) -> str                      # FQCN; raises UsageError if 0 or 2+
def build_command(build: str, project: Path, runner: str, features_arg: str) -> list[str]
def report_path(build: str, project: Path, runner: str) -> Path
def classify(xml_text: str | None, scenario: str, timed_out: bool) -> str   # "killed"|"survived"|"error"
class OverrideNotApplied(Exception)                          # raised by classify via check_target
def check_target(xml_text: str, scenario: str) -> None
```

- `build_command`: Maven은 `./mvnw`가 있으면 그것을, 없으면 `mvn`을 사용한다. `[mvn, "-q", "test", f"-Dtest={simple name}", "-Dsurefire.failIfNoSpecifiedTests=false", f"-Dcucumber.features={features_arg}"]`. Gradle은 `[./gradlew, "test", "--tests", runner, f"-Dcucumber.features={features_arg}"]`.
- `report_path` (Task 1 spike 결과로 확정, Maven): `-Dcucumber.features`로 override된 실행은 `TEST-{runner}.xml`이 아니라 `target/surefire-reports/TEST-io.cucumber.junit.platform.engine.CucumberTestEngine.xml`에 기록된다(`{runner}.xml`은 `tests="0"`인 빈 파일로 남는다). `report_path`는 `target/surefire-reports/TEST-io.cucumber.junit.platform.engine.CucumberTestEngine.xml`을 반환한다(`runner` 인자는 Gradle 분기에서만 쓴다). 그 파일이 없으면 fallback으로 `target/surefire-reports/TEST-{runner}.xml`을 본다(둘 다 없으면 `classify`가 "missing report" → error).
- `report_path` (Gradle): `build/test-results/test/TEST-{runner}.xml`. Gradle에서 override 시 리포트 파일명이 Maven과 같은 패턴(TestEngine 이름)으로 바뀌는지는 미검증이다 — Task 6 구현 중 Gradle 경로를 실제로 쓰게 되면 그때 같은 방식으로 재확인한다(이 plan은 Maven fixture만 E2E로 검증한다).
- **duplicate testcase (Task 1 spike 관찰)**: override 실행의 XML에는 같은 이름의 `<testcase>`가 2번 기록된다(원인 미확정, Cucumber-JVM 콘솔/XML 리포터 중복 추정). `check_target`과 `classify`는 이를 전제로 설계한다 — "정확히 1개"가 아니라 "이름이 일치하는 testcase가 1개 이상 존재"로 확인하고, 그 전부를 집계해 하나라도 `<failure>`나 `<error>`(단 `<error type="...UndefinedStepException">` 포함)가 있으면 killed, 전부 `<skipped>`면 "override 미적용 가능성"으로 `OverrideNotApplied`를 던진다(스캐너가 line filter를 못 찾아 아무것도 실행하지 않은 경우의 신호), 전부 통과면 survived.
- **`@pending` 집계 제외 (Task 1 spike 관찰)**: 이 도구가 만드는 mutant는 `@pending` 시나리오에 site를 만들지 않으므로(Task 3) `classify`의 대상 시나리오가 `<skipped>`로 나타나는 경우는 override 실패 신호로만 쓰고, 정상 판정 경로에는 영향이 없다.

- [x] **Step 1: 실패하는 test 작성** (XML은 spike에서 기록한 실제 형식으로 상수 작성)

```python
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
    gm.check_target(XML_DUPLICATE_PASSED, "가격 계산 - 01 합계")   # does not raise

def test_classify_killed_when_any_duplicate_fails(self):
    self.assertEqual(gm.classify(XML_DUPLICATE_ONE_FAILED, "가격 계산 - 01 합계", False), "killed")

def test_detect_runner_finds_include_engines(self):
    # temp dir with src/test/java/sample/RunCucumberTest.java containing @IncludeEngines("cucumber")
    self.assertEqual(gm.detect_runner(tmp), "sample.RunCucumberTest")

def test_maven_command_uses_line_filter(self):
    cmd = gm.build_command("maven", tmp, "sample.RunCucumberTest", "build/x.feature:3")
    self.assertIn("-Dcucumber.features=build/x.feature:3", cmd); self.assertIn("-Dtest=RunCucumberTest", cmd)
```

- [x] **Step 2: 실행해 실패 확인**
- [x] **Step 3: 구현** — `classify`는 먼저 `check_target`을 호출한다. undefined·ambiguous·pending·skipped는 spike에서 기록한 exception class 이름과 `<skipped>` 요소로 판정한다. duplicate testcase 처리는 위 "duplicate testcase" 설명을 따른다.
- [x] **Step 4: test 통과 확인** — Expected: 10 tests OK
- [x] **Step 5: Commit** — `feat(msbaek-tdd): gherkin-mutate 실행 명령과 결과 분류`

---

### Task 6: CLI 조립과 E2E

**Files:**
- Modify: `msbaek-tdd/bin/gherkin-mutate.py`
- Test: `msbaek-tdd/tests/gherkin_mutate/test_e2e.py`

**Interfaces:**
- Consumes: Task 2~5의 모든 함수
- Produces: `main(argv: list[str]) -> int`, CLI 옵션 `--project <dir>`(기본 cwd), `--feature <path>`(반복 가능), `--since <commit>`, `--runner <FQCN>`, `--timeout <sec>`(기본 300), `--list`

실행 순서는 spec §1과 같다:

1. `.feature` 선택
2. scenario별 baseline — baseline 실행 전에도 `report_path()` 위치의 기존 XML을 삭제한다(Review Focus 5: 이전 실행 잔존 보고서를 읽지 않도록)
3. mutant 실행 — 매 mutant 실행 전에 같은 삭제를 반복한다
4. `build/gherkin-mutation/report.json`·`report.md` 작성
5. exit code 반환

- `--since`: `git diff --name-only <commit> -- '*.feature'` 결과를 대상으로 쓴다.
- `report.json`: 형식은 `[{id, status, feature, line, original, mutated, scenario}]`.
- `report.md`: 표 형식은 spec §5의 표를 따른다. survived와 error 행을 표시하고, killed는 개수만 표시한다.
- 진행 상태: 각 mutant마다 `m003/12 killed price.feature:5` 한 줄을 stderr에 출력한다.

- [x] **Step 1: 실패하는 E2E test 작성** (`GM_E2E=1`이 아니면 `skipTest`)

```python
def test_fixture_result_matches_design(self):          # acceptance 1, 2
    before = sha256_of_features(FIXTURE)
    code = run_cli(["--project", FIXTURE])
    report = json.loads((FIXTURE / "build/gherkin-mutation/report.json").read_text())
    survived = [(r["line"], r["original"]) for r in report if r["status"] == "survived"]
    self.assertEqual(code, 1)
    self.assertEqual(survived, [(8, "골드")])
    self.assertTrue(all(r["status"] == "killed" for r in report if r["original"] != "골드"))
    self.assertEqual(sha256_of_features(FIXTURE), before)

def test_list_is_deterministic(self):                   # acceptance 3
    self.assertEqual(run_list(FIXTURE), run_list(FIXTURE))

def test_baseline_failure_exits_2_without_mutants(self): # acceptance 4
    proj = copy_fixture_to_tmp(); break_then_value(proj)  # 01's "3,000" -> "3,001" in the tmp copy
    self.assertEqual(run_cli(["--project", proj]), 2)
    self.assertFalse((proj / "build/gherkin-mutation/report.json").exists())
```

- [x] **Step 2: 실행해 실패 확인**

Run: `GM_E2E=1 python3 -m unittest msbaek-tdd/tests/gherkin_mutate/test_e2e.py -v`
Expected: FAIL (`main` 없음)

- [x] **Step 3: `main` 구현**
- [x] **Step 4: 단위 test와 E2E 통과 확인**

Run: `python3 -m unittest discover -s msbaek-tdd/tests/gherkin_mutate -v && GM_E2E=1 python3 -m unittest msbaek-tdd/tests/gherkin_mutate/test_e2e.py -v`
Expected: 전부 OK. `report.md`에 survived 1행(`골드`).

- [x] **Step 5: Commit** — `feat(msbaek-tdd): gherkin-mutate CLI와 fixture E2E`

---

### Task 7: 하드닝 제안 연결과 문서

**Files:**
- Modify: `msbaek-tdd/skills/tdd-rgb/references/hardening-gate.md`
  - §1: 적용 조건에 "`.feature`가 있으면 ④ 제안" 추가. Maven·Gradle 무관
  - §2: 블록의 ③ 다음에 ④ 추가
  - §3: 도구 표에 1행 추가. "전역 대응 자산이 없는 도구는 사용자 검토 후 동봉할 수 있다" 1줄 추가
- Modify: `msbaek-tdd/references/hardening-tools.md` — §1 표에 1행 추가(저장소: 플러그인 동봉 `bin/gherkin-mutate.py`), §2 설치 없음, §3 판정: `.feature` 존재, §4 문구: `python3 ${CLAUDE_PLUGIN_ROOT}/bin/gherkin-mutate.py --since {start-commit}`, Gradle 설정 예:

```groovy
test { systemProperties System.getProperties().findAll { it.key.toString().startsWith('cucumber.') } }
```

- Modify: `README.md` — 하드닝 제안 설명 2곳(200행 부근, 227행 부근)에 ④ 추가
- Modify: `msbaek-tdd/.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` — 버전 1.51.0 → 1.52.0 (두 곳)

④ 블록 문구:

```markdown
**④ 인수 테스트 연결 확인** (③ 다음. 값 1개당 빌드 1회 — fixture 기준 Task 1 spike 실측값을 적는다)
- Gherkin mutation: `python3 ${CLAUDE_PLUGIN_ROOT}/bin/gherkin-mutate.py --since {start-commit}`
  survived = 그 값이 결과에 영향을 주지 않음 → step definition 수정 또는 Gherkin에서 값 제거
```

- [x] **Step 1: 완료 경로 연결 확인 (적용 전 실패 확인)**

Run: `grep -rn "gherkin-mutate" msbaek-tdd/skills msbaek-tdd/references README.md`
Expected: 0건

- [x] **Step 2: 위 문서 수정**
- [x] **Step 3: 연결 확인**

Run: 같은 grep. Expected: `hardening-gate.md`, `hardening-tools.md`, `README.md` 각각 1건 이상.
Run: `grep -rln "hardening-gate.md" msbaek-tdd/skills` — `tdd-feature`·`tdd-rgb` 완료 경로가 모두 이 정본을 참조하는지 확인한다(memory: gate-wiring-check-all-completion-paths).

- [x] **Step 4: Commit** — `feat(msbaek-tdd): 하드닝 제안에 Gherkin mutation 연결 (1.52.0)`

---

## 이 plan 범위 밖

- `tdd-swarm` hardener 통합. `tdd-swarm` 구현 후 진행한다(spec §6 [Claude 결정]).
- hot runner. Task 1 spike 실측값을 본 뒤 별도로 결정한다.
