# Gherkin Mutation — Task 1 spike 결과

- 관련 설계: `docs/superpowers/specs/2026-10-26-gherkin-mutation-design.md` "미검증 사항 (Task 0 spike)"
- fixture: `msbaek-tdd/tests/fixtures/gherkin-mutation-sample/`
- 실행 환경: Maven 3.10.0, OpenJDK 27.0.1(Homebrew), cucumber 7.20.1, junit-platform-suite 1.11.3, junit-jupiter 5.11.3, maven-surefire-plugin 3.5.2

## Step 1: baseline

`cd msbaek-tdd/tests/fixtures/gherkin-mutation-sample && mvn -q test` → **BUILD SUCCESS**.

`target/surefire-reports/TEST-sample.RunCucumberTest.xml`:

```xml
<testsuite ... tests="4" errors="0" skipped="1" failures="0">
  <testcase name="가격 계산 - 01 합계" .../>
  <testcase name="가격 계산 - 02 회원 등급" .../>
  <testcase name="가격 계산 - 03 결정표" .../>
  <testcase name="가격 계산 - 04 미구현" ...><skipped message="'cucumber.filter.tags=not ( @pending )' did not match this scenario"/></testcase>
</testsuite>
```

brief 기대값은 "testcase 3개(04는 제외)"였으나, 실제로는 **testcase 4개(`tests="4"`), `@pending` 시나리오는 제외되지 않고 `<skipped>`로 기록**된다. `FILTER_TAGS_PROPERTY_NAME=not @pending`은 시나리오를 실행에서 "건너뛴다(skip)"는 의미이지, surefire XML에서 테스트케이스 자체를 빼지는 않는다. gherkin-mutate.py가 fixture로 "killed/survived 개수"를 검증할 때는 `tests - skipped`로 세어야 한다. [관찰 — 기대값과의 차이, blocker 아님]

## Step 2: 사본 경로 + line filter override

절차: `price.feature`를 `build/gherkin-mutation/spike/src/test/resources/sample/price.feature`로 복사 → 사본의 01 시나리오 `3,000`을 `3,001`로 변경 → 실행:

```
mvn -q test -Dtest=RunCucumberTest \
  -Dcucumber.features=build/gherkin-mutation/spike/src/test/resources/sample/price.feature:3
```

**결과: 기대대로 동작한다.**

- `Tests run: 1` — 01 시나리오 1개만 실행됐다(02·03·04는 실행되지 않음).
- `<testcase name="가격 계산 - 01 합계" ...><failure .../></testcase>` — `<failure>` 존재, `AssertionFailedError: expected: <3001> but was: <3000>`.
- 원본 `src/test/resources/sample/price.feature`는 변경 없음(`diff` 확인, `git status`에도 잡히지 않음 — untracked 신규 파일 외 변경 없음).
- 콘솔에 아래 경고가 출력된다: `WARNING: Discovering tests using the cucumber.features property. Other discovery selectors are ignored!` — `@SelectClasspathResource("sample")`이 `cucumber.features` system property로 **대체(override)**됨을 Cucumber-JVM이 스스로 확인해 준다. spec의 "미검증 사항" 중 "`cucumber.features`가 `@SelectClasspathResource`를 대체하는지" 질문에 대한 답 = **대체된다(그리고 Cucumber가 이를 경고로 알려준다)**.

**관찰된 부가 사항 (기대 동작과 별개, 기록용):**

- 실행 결과 XML은 `TEST-sample.RunCucumberTest.xml`이 아니라 `TEST-io.cucumber.junit.platform.engine.CucumberTestEngine.xml`에 기록된다(`-Dtest=RunCucumberTest`와 무관하게 TestEngine 이름으로 리포트 파일이 분리됨). `TEST-sample.RunCucumberTest.xml`은 `tests="0"`인 빈 리포트로 남는다. gherkin-mutate.py가 리포트를 찾을 때는 Runner 클래스 이름이 아니라 `TEST-io.cucumber.junit.platform.engine.CucumberTestEngine.xml`(또는 glob `TEST-*CucumberTestEngine.xml`)을 봐야 한다.
- 같은 테스트케이스가 리포트 XML 안에 **2번** 기록된다(`<testcase>` 2개, 콘솔에도 `Run 1`/`Run 2`로 2회 출력). 원인은 추가로 조사하지 않았다 — surefire가 JUnit Platform 엔진의 실행 결과를 콘솔 리포터 경로와 XML 리포터 경로 양쪽에 기록하면서 생기는 중복으로 보이나, 확정하지 않았다. gherkin-mutate.py 구현 시 XML 파싱은 "실패/에러가 하나라도 있으면 killed"로 판정하므로 중복 자체가 분류 로직에 영향은 없지만, "assert tests == 1" 같은 엄격한 검증을 둘 경우 이 중복을 감안해야 한다.

## Step 3: undefined step의 XML 표현

절차: 사본의 02 시나리오 step을 `회원 등급이 "골드"이다` → `회원 등급은 "골드"이다`로 바꿔 undefined를 유발하고, 행 7(`Scenario: 가격 계산 - 02 회원 등급`)로 실행.

**결과:**

- 요소: `<error>` (`<failure>`·`<skipped>` 아님)
- `type` 속성(= exception class FQCN): **`io.cucumber.junit.platform.engine.UndefinedStepException`**
- 콘솔 메시지: `The step '회원 등급은 "골드"이다' is undefined.` + step 스니펫 제안
- surefire 요약: `Tests run: 1, Failures: 0, Errors: 1`

```xml
<testcase name="가격 계산 - 02 회원 등급" classname="가격 계산" ...>
  <error message="The step '회원 등급은 &quot;골드&quot;이다' is undefined...."
         type="io.cucumber.junit.platform.engine.UndefinedStepException">
    <![CDATA[io.cucumber.junit.platform.engine.UndefinedStepException: ...]]>
  </error>
</testcase>
```

이 결과는 설계 문서 anti-goal("step 문장 자체가 바뀌어 undefined가 발생했는데 killed로 집계된다")을 피하는 데 충분한 신호다 — `<error type="...UndefinedStepException">`를 `<failure>`와 구분해서 분류하면 된다.

## Step 4: 실행 시간 (3회 평균)

Step 2 명령(01 시나리오 1개, mutant 포함)을 `rm -rf target` 후 3회 반복 측정(`/usr/bin/time -p`, `real` 시간):

| 회차 | 시간(초) |
|---|---|
| 1 | 2.28 |
| 2 | 2.13 |
| 3 | 2.17 |
| **평균** | **2.19** |

spec 기준(30 site × 20초 = 10분)과 비교하면 mutant 1개당 20초 상한의 약 1/9 수준이다. 30 site 기준 예상 총 시간 ≈ 30 × 2.19초 ≈ 66초(hot runner 없이도 spec의 10분 기준을 크게 하회). JVM warm-up(클래스 로딩)이 매 mutant마다 재발생하므로 site 수가 수백 개로 늘면 재검토 대상이다.

## 결론 — spec "미검증 사항" 해소

| 미검증 (spec) | 결론 |
|---|---|
| `-Dcucumber.features=<path>:<line>`로 시나리오 1개만 실행되는가 | **예**. `@SelectClasspathResource`를 override하며 Cucumber가 경고로 알려준다 |
| undefined step의 XML 표현 | `<error type="io.cucumber.junit.platform.engine.UndefinedStepException">` |
| mutant 1개당 실행 시간 | 평균 2.19초 (20초 상한의 1/9) |

## 실패 조건 평가

brief의 "실패 조건"(Step 2에서 testcase가 1개가 아니거나 원본 시나리오가 실행되면 BLOCKED)에 해당하지 않는다 — testcase 1개, 대상 시나리오만 실행됨을 확인했다. **BLOCKED 아님.**

단, 아래 2가지는 gherkin-mutate.py 구현(Builder) 단계에서 반영해야 한다(실패 조건은 아니지만 구현 영향):

1. 리포트 파일 이름은 Runner 클래스명이 아니라 `TEST-*CucumberTestEngine.xml` 패턴으로 찾는다.
2. `@pending` 태그 시나리오는 surefire XML에서 제외되지 않고 `<skipped>`로 남으므로, killed/survived 집계 시 `<skipped>`를 모수에서 뺀다.
