# Gherkin Acceptance Mutation — 설계

## 출처

- `github.com/unclebob/Acceptance-Pipeline-Specification` — `mutator-spec.md`(값 변형 규칙, killed/survived/error 분류, differential manifest), `parser-spec.md`(지원 Gherkin 부분집합). 2026-10-26 조회
- `github.com/unclebob/swarm-forge` — `lieutenant` 브랜치 `hardener.prompt`, `four-pack` 브랜치 `architect.prompt`(실행 시점). 2026-10-26 조회
- `docs/superpowers/specs/2026-10-25-tdd-swarm-design.md` — hardener role, `.feature` 쓰기 차단

## 의도

인수 테스트(acceptance test)가 통과해도 Gherkin 값이 SUT(System Under Test)와 연결돼 있다는 보장은 없다.

- step definition이 값을 capture하고 사용하지 않는다.
- step definition이 Gherkin 값 대신 하드코딩한 값으로 검증한다.
- `Then`이 값을 검증하지 않고 호출 성공만 확인한다.

Gherkin mutation은 `.feature`의 예시 값을 하나씩 변경하고 해당 시나리오를 재실행한다. 시나리오가 통과하면(survived) 그 값은 테스트 결과에 영향을 주지 않는다. 즉 명세와 실행이 분리된 지점이다.

APS `gherkin-mutator`는 그대로 사용하지 않는다.

| APS 전제 | msbaek-tdd 현실 |
|---|---|
| 변형 대상은 `Examples:` 셀 | step 리터럴(`할인가 1,000엔`), `DataTable` 셀이 대부분 |
| JSON IR을 stdin으로 받는 runner-worker | Cucumber-JVM은 `.feature` 파일을 실행 |
| Data Table·tag 미지원 | decision table, `@pending` 사용 |
| `,` 포함 값은 list로 처리 | `1,000`은 천 단위 구분자 |

## Goals

1. `.feature`의 값 위치(mutation site)를 추출하고, 위치마다 mutant 1개를 만들어 해당 시나리오만 재실행한다.
2. 결과를 `killed`·`survived`·`error`로 분류해 보고한다.
3. 원본 `.feature`를 수정하지 않는다.
4. `tdd-feature`·`tdd-rgb`에서는 하드닝 제안 블록에 실행 명령을 제안한다. `tdd-swarm`에서는 hardener가 실행한다.

## Non-goals

- 계속 띄워 두는 JVM runner(hot runner). v1은 mutant마다 빌드 도구를 실행한다. 비용을 측정한 뒤 별도로 결정한다.
- 프로덕션 코드 mutation(mutate4java의 역할)
- survived 자동 수정
- Cucumber-JVM 외 runner, Java 외 언어
- APS JSON IR·`gherkin-parser` 호환

## Anti-goals (기술적으로 동작해도 실패로 판정)

- 원본 `.feature`가 변경된 상태로 종료된다(중단·예외 포함).
- step 문장 자체가 바뀌어 step definition 매칭이 실패(undefined)했는데 `killed`로 집계된다.
- 원본 상태에서 실패하는 시나리오가 있는데 mutation을 진행한다.
- 같은 입력에서 실행할 때마다 mutant 값이 달라진다.

## 제약

- **구현 언어**: Python 3 표준 라이브러리만 사용한다. 위치는 `msbaek-tdd/bin/gherkin-mutate.py`. 근거: 기존 `bin/tdd-profile.py`, `tdd-swarm` helper 권장 언어와 같다. [Claude 결정]
- **빌드 도구**: Maven·Gradle 모두 지원한다. 실행은 test 명령 template으로 추상화한다. crap4java·mutate4java와 달리 빌드 도구 산출물(JaCoCo 등)에 의존하지 않기 때문이다.
- **플러그인 동봉**: `hardening-gate.md` §3의 "플러그인 로컬 신설 금지"는 전역 에이전트(`crap4java-analyzer` 등)와 같은 트리거를 두고 경쟁하는 중복 에이전트를 금지한다(커밋 `064b24a`). 이 도구는 대응하는 전역 자산이 없으므로 동봉한다. §3에 "전역 대응 자산이 없는 도구는 사용자 검토 후 동봉할 수 있다" 1줄을 추가한다. (2026-10-26 사용자 승인)
- **원본 보호**: mutant는 `build/gherkin-mutation/` 아래 사본으로만 쓴다. `tdd-swarm`의 `.feature` 쓰기 차단 hook과 충돌하지 않는다.

## 설계

### 1. 실행 흐름

```text
gherkin-mutate.py [--since <commit>] [--feature <path>]... [--test-cmd "<template>"]
  1. 대상 .feature 선택 (--since: 그 commit 이후 변경된 .feature, 기본: 전체)
  2. baseline: 원본으로 대상 시나리오 실행 → 하나라도 실패하면 exit 2 (mutation 미실행)
  3. site 추출 → mutant 생성 (결정적)
  4. mutant마다: 사본 작성 → 해당 시나리오만 실행 → JSON 결과 파싱 → 분류
  5. report.json + report.md 작성, 요약 출력
```

### 2. Mutation site

| site | 예 | 추출 규칙 |
|---|---|---|
| step 리터럴 숫자 | `할인가 1,000엔인 상품 1건` → `1,000`, `1` | `-?\d{1,3}(,\d{3})+(\.\d+)?` 또는 `-?\d+(\.\d+)?` |
| step 리터럴 따옴표 문자열 | `상태가 "결제완료"이다` → `결제완료` | `"[^"]*"` 내부 |
| step 리터럴 boolean·날짜 | `true`, `2026-10-26` | 단어 경계 + APS 규칙 6과 같은 ISO-8601 판정 |
| `DataTable` 셀 | header 행을 제외한 모든 셀 | step 바로 아래의 `|` 행 |
| `Examples:` 셀 | header 행을 제외한 모든 셀 | APS `parser-spec.md` 규칙과 같음 |

- 따옴표 없는 한국어 단어는 site가 아니다. 변경하면 step 매칭이 실패하고 `error`만 늘어난다.
- `Examples:` 셀의 site는 그 행으로 확장된 시나리오 1개에만 적용한다.
- 주석(`#`)과 tag 행은 site가 아니다.

### 3. 값 변형 규칙

APS `mutator-spec.md` "Value Mutation Rules"를 따른다. 차이는 아래 2개다.

1. 천 단위 구분자 숫자(`1,000`)는 list가 아니라 정수로 판정한다. 변형 결과도 같은 형식으로 쓴다(`1,000` → `1,037`).
2. 쉼표 list 규칙은 따옴표 문자열과 표 셀에만 적용한다.

- 난수 seed는 `hash(feature 상대 경로, 행 번호, 열 번호, 원래 값)`이다. 같은 입력이면 같은 mutant가 생성된다.
- delta는 0이 아니다. 정수 변형 결과가 원래 값과 같아지는 경우는 없다.

### 4. 실행과 분류

- 사본 경로: `build/gherkin-mutation/<mutant-id>/<원본 상대 경로>`.
- 시나리오 한정 실행: `cucumber.features=<사본 경로>:<시나리오 행 번호>`, `cucumber.plugin=json:<결과 경로>`, `cucumber.filter.tags=not @pending`.
- test 명령 template 기본값:
  - Maven: `./mvnw -q test -Dtest=<Runner> -Dcucumber.features={features} -Dcucumber.plugin={plugin}`
  - Gradle: `./gradlew test --tests <Runner> -Dcucumber.features={features} -Dcucumber.plugin={plugin}`
  - `<Runner>`는 `@IncludeEngines("cucumber")`가 있는 test class를 검색해 결정한다. 2개 이상이면 `--runner`를 요구한다.

| 분류 | 판정 (Cucumber JSON의 step status 기준) |
|---|---|
| killed | 시나리오에 `failed` step이 있다 |
| survived | 모든 step이 `passed`다 |
| error | `undefined`·`ambiguous`·`pending`·`skipped`만으로 끝났거나, 결과 JSON이 없거나, timeout(기본 300초) |

- exit code: 0 = survived 없음, 1 = survived 있음, 2 = baseline 실패 또는 사용법 오류.

### 5. 보고

`build/gherkin-mutation/report.md`:

```markdown
| 결과 | 위치 | 원래 값 → mutant | 시나리오 |
|---|---|---|---|
| survived | features/ddp.feature:12 | 1,000 → 1,037 | 일본 DDP 세액 - 01 |
```

- survived를 먼저, error를 그다음, killed는 개수만 표시한다.
- survived 행마다 대응 후보 2개를 표시한다: (a) step definition이 값을 사용하도록 수정, (b) 결과에 영향을 주지 않는 값이면 Gherkin에서 제거.

### 6. 통합

| 위치 | 변경 |
|---|---|
| `skills/tdd-rgb/references/hardening-gate.md` | ③ mutate4java 다음에 ④ Gherkin mutation 제안 줄을 추가한다. 조건: `.feature` 존재. Maven·Gradle 무관. Swarm Forge hardener 순서(language mutation → Gherkin mutation)와 같다. §3에 "전역 대응 자산이 없는 도구는 사용자 검토 후 동봉" 1줄을 추가한다 |
| `references/hardening-tools.md` | 도구 표에 1행, 실행 명령 형식을 추가한다 |
| `tdd-swarm` hardener role | mutate4java 다음에 실행한다. survived 대응: (a)는 hardener가 step definition을 수정한다. (b)는 `.feature` 변경이므로 specifier에게 clarify로 올린다. `tdd-swarm` 설계의 Non-goals에서 이 항목을 제거한다 |
| `README.md` | 하드닝 제안 설명에 ④를 추가한다 |

- `tdd-swarm` 통합은 `tdd-swarm` 구현이 끝난 뒤 진행한다. 그전에는 hardening-gate 제안까지만 연결한다. [Claude 결정]

### 7. 검증용 fixture

`msbaek-tdd/tests/fixtures/gherkin-mutation-sample/`에 Maven + Cucumber-JVM 최소 프로젝트를 둔다.

| 시나리오 | 의도된 결과 |
|---|---|
| 값을 사용해 계산하고 검증하는 step | killed |
| 값을 capture하고 사용하지 않는 step | survived |
| `DataTable` 셀 값을 검증하는 decision table | killed |
| `@pending` 시나리오 | site 추출 대상 아님 |

## Acceptance criteria

1. fixture에서 `gherkin-mutate.py`를 실행하면 위 표의 결과가 그대로 나오고, exit code는 1이다.
2. 실행 전후로 `git status`에서 `.feature` 변경이 0건이다. 실행 도중 강제 종료해도 0건이다.
3. 같은 명령을 2회 실행하면 `report.json`의 mutant 값이 같다.
4. baseline 실패 시나리오를 넣으면 exit 2로 종료하고 mutant를 실행하지 않는다.
5. step 리터럴 변형으로 undefined가 발생하면 `error`로 분류된다(killed 아님). 단위 test로 검증한다.
6. 값 변형 규칙과 site 추출은 Python 단위 test(`unittest`)로 검증한다. 천 단위 구분자, 따옴표 문자열, ISO 날짜, boolean, DataTable 셀을 포함한다.

## Builder에게 맡기는 것

- Maven surefire·Gradle test task에 `-D` system property가 forked JVM으로 전달되는지 확인하는 방법. Gradle은 `build.gradle`에 `systemProperty` 전달 설정이 필요할 수 있다. 필요하면 fixture와 `hardening-tools.md`에 설정 예를 둔다.
- `cucumber.features`가 JUnit Platform Suite의 `@SelectClasspathResource`를 대체하는지 확인. 대체되지 않으면 사본을 test resource 경로에 쓰는 방식 등 대안을 정한다.
- `--since` 범위를 파일 단위로 할지 시나리오 단위로 할지. v1은 파일 단위로 시작해도 된다.
- 파일 내부 모듈 구성.

## 미검증 사항 (Task 0 spike)

| 미검증 | 영향 |
|---|---|
| `-Dcucumber.features=<path>:<line>`로 Suite runner에서 시나리오 1개만 실행되는가 | 실행되지 않으면 feature 단위 실행으로 바꾸고 비용이 증가한다 |
| mutant 1개당 실행 시간 | 30 site 기준 10분을 넘으면 hot runner 검토를 앞당긴다 |
