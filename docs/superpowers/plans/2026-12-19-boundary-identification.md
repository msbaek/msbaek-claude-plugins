# 경계 식별 절차 추가와 tmpl 실측 반영 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** msbaek-tdd 1.53.0에 BC·aggregate·repository 식별 기준 reference와 `tdd-boundaries` skill, 장바구니 경계 기록 예가 존재하고, tmpl 실측 차이 8건이 문서에 반영된다(§Task 9의 검증 명령으로 판정).

**Architecture:** 산출물은 전부 markdown과 JSON 버전 필드다. 요청 B(기존 문서 정정)를 먼저 수행하고 요청 A(신규 reference → skill → 예 → 기존 skill 연결)를 수행한다. 실행 코드 변경은 없다.

**Tech Stack:** Markdown, Claude Code plugin 구조(skills/agents/references), `python3 -m unittest`(기존 테스트 회귀 확인용).

**Spec:** `docs/superpowers/specs/2026-12-19-boundary-identification-design.md` — `[제안]` 항목은 사용자가 2026-12-19에 "제안한 대로 진행"으로 확정했다.

## 실행 결과 (2026-12-19)

Task 1~9를 이 세션에서 직접 실행했다. 체크박스는 갱신하지 않았다. 계획과 다르게 진행한 점:

- 제안 위치를 E-2 직전에서 tdd-plan 시작 시로 변경했다(spec §4.1 결정 10).
- `superpowers:writing-skills`를 읽지 않았다. `tdd-plan-input`의 구조를 따르고 `plugin-dev:skill-reviewer`로 검토했다.
- 계획에 없는 커밋 3건: B5 후속 정정(`084f72b`), 검토 지적 반영(`a91001b`), 최종 점검 정정.
- `/tdd-boundaries`는 실행 검증을 하지 않았다. 첫 실행은 tmpl Phase 2다.

## Global Constraints

- 작업 브랜치: `feat/boundary-identification`. push·릴리스·로컬 플러그인 업데이트는 사용자 확인 후 수행한다.
- tmpl 저장소(`/Users/mikael.1/git/tmpl`)는 읽기만 한다.
- `docs/superpowers/`의 과거 plan·spec은 변경하지 않는다.
- 생성 markdown 문체: 전문 용어, `한글(english)` 병기(괄호 앞 공백 없음), 구어·비유 동사 금지, 정의→절차→출력→제약 순서, 한 문장에 사실 하나. '사용하다'를 사용하고 '쓴다'를 사용하지 않는다.
- 용어: invent는 '억지로 만들어내다(invent)'.
- 원천 자료와 사용자 답변에 없는 경계·대안·이유·수치를 채우지 않는다.
- 출처는 원전을 대조한 것만 저자·제목으로 표기한다. vault 경로는 표기하지 않는다.
- 커밋: 한글 메시지는 임시 파일 + `git commit -F`. `git add -A` 금지. 끝에 다음 두 줄을 넣는다.
  `Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>`
  `Claude-Session: https://claude.ai/code/session_01G6EZvyZo1vPE7DPyqEhRYi`
- 새 skill 작성 시 `superpowers:writing-skills`를 먼저 읽는다.

## Review Focus

1. 규칙명 변경(B6) 후 그 규칙명을 인용하는 위치가 한 곳이라도 옛 이름으로 남으면 참조가 끊어진다 → Task 1의 grep.
2. `tdd-boundaries`가 사용자가 답하지 않은 "버린 이유"를 채운다 → Task 6 SKILL의 Hard Rule과 FAILURE CONDITIONS, Task 7의 사용자 질문.
3. `tdd-plan`의 제안 단계가 실행을 강제하는 문구로 작성된다 → Task 8의 문구 확인.
4. `example-cart.md`의 예제 번호 변경(6 → 6a·6b)으로 §4의 "예제 6" 참조가 어긋난다 → Task 7의 grep.
5. B1 반영 후 `hardening-gate.md`의 제안 생략 문구와 `README.md`의 설명이 서로 다르다 → Task 2의 grep.

---

### Task 1: B6 — '지어내다'를 '억지로 만들어내다'로 변경

**Files:**
- Modify: `git grep -l "지어내\|지어냄\|지어낸" -- msbaek-tdd README.md`가 출력하는 모든 파일(12개 내외)

- [ ] **Step 1: 대상 확인** — `git grep -n "지어내\|지어냄\|지어낸\|지어낼" -- msbaek-tdd README.md`. 건수를 기록한다.
- [ ] **Step 2: 치환** — 활용형별 대응: 지어내다→억지로 만들어내다, 지어내지→억지로 만들어내지, 지어냄→억지로 만들어냄, 지어낸→억지로 만들어낸, 지어내기→억지로 만들어내기, 지어내는→억지로 만들어내는, 지어낼→억지로 만들어낼. `(invent)` 병기는 유지한다.
- [ ] **Step 3: 용어 규칙 문장 정정** — `skills/tdd-plan-input/SKILL.md`의 용어 규칙(53~75행 부근)과 체크리스트(345행 부근)는 치환 후 문장이 자기 모순이 될 수 있다("'지어내기(invent)'을 쓰지 않는다" 류). 해당 문단을 읽고 "invent → 억지로 만들어내다(invent). '지어내다'·'발명'을 사용하지 않는다"의 뜻이 되도록 다시 작성한다. 용어집 제목은 `### 억지로 만들어내다(invent)`.
- [ ] **Step 4: 규칙명 일치 확인** — 절 제목 `## 인수 조건에 없는 API를 억지로 만들어내지(invent) 않는다`(`web-app-skeleton.md`)와 이를 인용하는 모든 위치의 문자열이 같은지 확인.
  Run: `git grep -n "인수 조건에 없는" -- msbaek-tdd README.md`
  Expected: 모든 행이 "억지로 만들어내지(invent) 않는다" 또는 그 활용형을 포함.
- [ ] **Step 5: 검증** — Run: `git grep -c "지어내\|지어냄\|지어낸\|지어낼" -- msbaek-tdd README.md` Expected: 출력 없음(0건). 단 Step 3에서 금지어로 명시한 `'지어내다'` 1~2건은 허용하고 그 위치를 보고에 적는다.
- [ ] **Step 6: Commit** — `docs(msbaek-tdd): invent 표기를 '억지로 만들어내다'로 변경`

### Task 2: B1·B2·B8 — 하드닝 도구 문서

**Files:**
- Modify: `msbaek-tdd/references/hardening-tools.md` (§1 표, §2 설치, §3 판정, §4 제안 문구, §5 제약)
- Modify: `msbaek-tdd/skills/tdd-rgb/references/hardening-gate.md` (§1-2)
- Modify: `README.md` (383행 부근)

- [ ] **Step 1: `hardening-tools.md`**
  - §1 표: crap4java·mutate4java의 저장소를 `https://github.com/msbaek/<tool>`로, 빌드 요구를 "Maven·Gradle 프로젝트"로 변경. dry4java 저장소도 `msbaek/dry4java`로 통일.
  - §2: `mkdir -p ~/git/unclebob && cd ~/git/unclebob`, clone URL `https://github.com/msbaek/$r.git`. 산출물 경로 `~/git/unclebob/...`.
  - §3·§4: `~/git/uncle-bob` → `~/git/unclebob`.
  - §4 끝에 mutate4java 주의 2건 추가: (a) 실행 후 대상 소스 파일 끝에 `mutate4java-manifest` 주석이 추가된다. 커밋 여부는 사용자가 정한다. (b) worker는 프로젝트 사본에서 전체 테스트를 실행한다. Spring Boot Docker Compose를 사용하는 프로젝트에서는 별도 compose project(`worker-N`)의 container가 생성된다. 실행 전후 `docker ps`를 비교해 이번 실행이 생성한 container만 삭제한다.
  - §5: "작성자 fork(msbaek/*)는 기능 차이가 없다"를 "원본은 Uncle Bob(unclebob)의 저장소다. 작성자 fork(msbaek/*)는 crap4java·mutate4java에 Gradle 지원을 추가했다. 원본은 Maven 전용이다"로 변경.
- [ ] **Step 2: `hardening-gate.md` §1-2** — "Maven인가" 항목을 "빌드 도구가 Maven 또는 Gradle인가 — CRAP·mutation은 프로젝트 루트에 `pom.xml` 또는 `build.gradle(.kts)`가 필요하다. 둘 다 없으면 이 둘을 생략하고 한 줄을 남긴다: `CRAP·mutation 제안 생략 — Maven·Gradle 프로젝트 아님. DRY 제안은 계속 진행`"으로 변경. 같은 파일에서 Gradle 생략을 전제로 한 다른 문장이 있으면 함께 정정.
- [ ] **Step 3: `README.md`** — "CRAP·mutate4java는 Maven 전용이므로 Gradle 프로젝트에서는 …" 문장을 "CRAP·mutate4java는 Maven·Gradle 프로젝트에서 동작합니다(작성자 fork 기준)"로 변경.
- [ ] **Step 4: 검증** — Run: `git grep -n "uncle-bob\|Maven 전용" -- msbaek-tdd README.md` Expected: `hardening-tools.md` §5의 "원본은 Maven 전용이다" 1건만 남는다.
- [ ] **Step 5: Commit** — `docs(msbaek-tdd): 하드닝 도구의 Gradle 지원·경로·mutate4java 잔여물 반영`

### Task 3: B3·B4·B5 — web-app 설정 문서

**Files:**
- Modify: `msbaek-tdd/skills/tdd-plan/references/web-app-skeleton.md` ("Repository와 Profile 규칙", "테스트 클래스 설정"의 `application.yml` 블록 244~251행 부근)
- Modify: `msbaek-tdd/skills/tdd-plan/references/web-app-persistence.md:177`
- Modify: `msbaek-tdd/skills/tdd-rgb/references/web-app-finish.md:30`
- Modify: `msbaek-tdd/agents/tdd-skeleton-builder.md` (81행 부근, 출력 항목)
- Read only: tmpl `src/main/resources/application.yaml`, `application-local.yaml`, `application-inMemory.yaml`, `src/test/java/pe/msbaek/tmpl/member/MemberRepositoryImplTest.java` 상단 주석

- [ ] **Step 1: tmpl 설정 3개 파일을 읽는다.** 문서의 설정 예는 이 파일과 같은 키·값으로 작성한다.
- [ ] **Step 2: B3** — "Repository와 Profile 규칙"의 코드 블록 뒤에 `application-inMemory.yaml` 예를 추가한다(auto-configuration 제외 4건: `DataSourceAutoConfiguration`, `HibernateJpaAutoConfiguration`, `JpaRepositoriesAutoConfiguration`, p6spy `DataSourceDecoratorAutoConfiguration`; 마지막은 p6spy 도입 시에만). 다음 사실을 한 줄씩 적는다: `@Profile`만으로는 DataSource auto-configuration이 동작한다. 제외하지 않으면 `inMemory` 테스트가 DB 연결을 시도한다. `inMemory`에는 TransactionManager가 없어 `@Transactional`이 적용되지 않고, `inMemory` 테스트는 트랜잭션 경계를 검증하지 않는다. 클래스명은 Boot 3.x 기준이다.
- [ ] **Step 3: B5** — `# application.yml` 블록을 두 블록으로 나눈다. `application.yaml`: `spring.docker.compose.enabled: false`. `application-local.yaml`: compose `enabled: true`, `lifecycle-management: start_only`, `skip.in-tests: false`, `ddl-auto`와 SQL 로깅. 이유 한 줄: 개발용 설정을 profile 없이 두면 복사한 프로젝트가 그대로 배포한다. p6spy 절에 "starter의 `enable-logging` 기본값은 true다. 기본 설정에서 끄고 `local`에서 켠다" 한 줄 추가. 같은 파일에서 "application.yml에 compose 설정"을 전제로 한 다른 문장(279행 표 등)을 정정.
- [ ] **Step 4: B4 (3곳)** — "없으면 임베디드 DB로 조용히 대체" 문장을 다음 뜻으로 정정: Boot 3.5의 기본값은 `Replace.NON_TEST`이고 Docker Compose로 얻은 연결은 대체하지 않는다. `replace = NONE`은 DataSource 생성 방식과 무관하게 실제 DB 사용을 고정하므로 유지한다. `tdd-skeleton-builder.md:81`의 에러 핸들링 항목도 같은 사실로 정정.
- [ ] **Step 5: `tdd-skeleton-builder.md` 출력 항목** — Profile 설정 산출물에 `application-local.yaml`, `application-inMemory.yaml`을 명시.
- [ ] **Step 6: 검증** — Run: `git grep -n "조용히 대체\|# application.yml" -- msbaek-tdd` Expected: B4·B5 대상 위치가 남지 않는다(p6spy 절의 `# application.yml` 주석은 `application-local.yaml`로 변경).
- [ ] **Step 7: Commit** — `docs(msbaek-tdd): web-app 설정을 tmpl 실측(profile 분리, inMemory 제외, replace 근거)에 맞춘다`

### Task 4: B7 — 빈 승인 파일 주의

**Files:**
- Modify: `msbaek-tdd/agents/tdd-red.md` (136행 부근 승인 파일 문단)

- [ ] **Step 1:** 승인 파일 문단에 추가: diff 도구 reporter(`GenericDiffReporter`)는 첫 실패 실행에서 빈 `.approved.txt`를 생성한다. received가 비어 있으면 재실행이 통과한다. Red 확인 후 `.approved.txt`가 비어 있지 않은지 확인하고, 비어 있으면 삭제한 뒤 다시 실행한다.
- [ ] **Step 2: Commit** — `docs(tdd-red): 빈 승인 파일로 재실행이 통과하는 경우의 확인 절차 추가`

### Task 5: 식별 기준 reference

**Files:**
- Create: `msbaek-tdd/references/boundary-identification.md`

**Interfaces:**
- Produces: 절 제목 `## 1. Bounded Context`, `## 2. Aggregate`, `## 3. Repository`, `## 4. 기준과의 차이 기록`. 각 기준은 ID를 갖는다(`BC-1`~`BC-4`, `AG-1`~`AG-5`, `RP-1`~`RP-3`). Task 6·7이 이 ID로 인용한다.

- [ ] **Step 1: 원전 대조** — spec §5.2 표의 출처 후보를 web-fetch agent로 확인한다.
  - Vernon "Effective Aggregate Design" Part I·II: `http://dddcommunity.org/library/vernon_2011/` — AG-1~AG-5의 문장 대조.
  - `https://medium.com/navalia/the-most-common-domain-driven-design-mistake-6c3f90e0ec2b` — 저자명, BC-2.
  - `https://ricofritzsche.me/bounded-contexts-behavior-over-data-structures/` — BC-3.
  - `http://aeternum.egloos.com/1160846` — 저자명, RP-1·RP-2. 접근되지 않으면 Evans 원서만 출처 후보로 남긴다.
  - `https://www.wimdeblauwe.com/blog/2025/06/24/how-i-write-production-ready-spring-boot-applications/` — RP-3.
  - Evans *Domain-Driven Design*, Khorikov 발표(영상)는 본문을 대조할 수 없다. "미대조"로 분류한다.
- [ ] **Step 2: 작성** — spec §5.2 표의 12개 기준을 ID와 함께 대상별 표(`ID / 기준 / 판정 질문 / 출처`)로 작성. 대조된 항목은 `저자, "제목"(연도)`. 미대조 항목은 "저자 기준"으로 표기하고 원전 후보를 괄호로 적지 않는다. BC-4의 출처는 "저자 기준". §4에 규칙: 결정이 기준과 다르면 기록 문서의 "기준과의 차이"에 차이와 이유를 적는다. 차이는 결정을 금지하지 않는다. 문서 끝에 "다루지 않는 것": BC 크기, repository 메서드 명명, aggregate 설계의 단계별 절차.
- [ ] **Step 3: 검증** — 표의 출처 열에 빈칸이 없다. `git grep -n "msbaek_vault\|SLIPBOX\|003-RESOURCES" -- msbaek-tdd` 0건.
- [ ] **Step 4: 출처 대조 결과 표(기준 ID / 표기한 출처 / 대조 여부)를 최종 보고용으로 기록해 둔다.**
- [ ] **Step 5: Commit** — `feat(msbaek-tdd): BC·aggregate·repository 식별 기준 reference 추가`

### Task 6: skill `tdd-boundaries`

**Files:**
- Create: `msbaek-tdd/skills/tdd-boundaries/SKILL.md`
- Create: `msbaek-tdd/skills/tdd-boundaries/references/template.md`

**Interfaces:**
- Consumes: Task 5의 기준 ID와 절 제목.
- Produces: skill 이름 `tdd-boundaries`, 호출 `/tdd-boundaries [plan-input 경로 | 앵커 문서 경로]`, 기록 문서 기본 경로 `docs/<topic>-boundaries.md`, 기록 문서의 절 제목 `## 결과`, `## 결정`, `## 원천 문서에 반영한 변경`, `## 미확정`.

- [ ] **Step 1:** `superpowers:writing-skills`와 `skills/tdd-plan-input/SKILL.md`(구조·질문 규칙의 본보기)를 읽는다.
- [ ] **Step 2: `template.md`** — spec §5.4 형식 그대로. 각 절 첫머리에 작성 지침 인용 블록(>) 1~2줄.
- [ ] **Step 3: `SKILL.md`** — frontmatter: `name: tdd-boundaries`, description(트리거 문구 "경계 식별", "BC 나누기", "aggregate 경계", "repository 몇 개", `/tdd-boundaries`; tdd-plan의 제안으로 실행됨을 명시), `argument-hint`, `allowed-tools: Read, Write, Edit, Glob, Grep`. 본문 구성은 플러그인 기존 skill과 같은 `GOAL / CONSTRAINTS(Hard Rules) / OUTPUT FORMAT(단계) / FAILURE CONDITIONS`.
  - GOAL: 성공 = 기록 문서가 생성되고, 모든 결정에 적용한 기준 ID·근거가 된 사실·버린 대안·기준과의 차이가 있으며, 버린 이유가 전부 사용자 답변 또는 원천 자료에서 온 것.
  - Hard Rules: ① 메인 컨텍스트에서 실행하고 위임하지 않는다. ② 버린 대안과 이유를 억지로 만들어내지(invent) 않는다. 사용자가 대안을 검토하지 않았으면 "검토한 대안 없음"으로 기록한다. ③ 기준은 `../../references/boundary-identification.md`를 `Read`로 읽어 적용하고 본문에 재기술하지 않는다. ④ 질문은 `tdd-plan-input`의 Hard Rule 6·7(한 번에 다 묻지 않는다, 질문 자기완결)을 따른다. ⑤ 결정이 기준과 다르면 금지하지 않고 차이와 이유를 기록한다. ⑥ 원천 문서(plan-input·앵커) 변경은 변경 목록을 제시하고 사용자 승인 후 수행한다.
  - 단계: spec §5.3의 1~8. 단계 4의 질문 문구: "[A]를 변경할 때 [B]도 같은 순간에 일관되어야 합니까? 지연이 허용된다면 어느 정도입니까?" 단계 5는 질문 없이 도출 후 확인.
  - 마무리: 기록 문서 경로와 `/tdd-plan` 복귀(E-2) 안내.
  - FAILURE CONDITIONS: spec §9 중 skill에 해당하는 3건 + "기록 문서를 앵커 문서 안에 작성".
- [ ] **Step 4: 검증** — `plugin-dev:skill-reviewer` agent로 `tdd-boundaries`를 검토. 지적 사항을 반영.
- [ ] **Step 5: Commit** — `feat(msbaek-tdd): 경계 식별 skill tdd-boundaries 추가`

### Task 7: 장바구니 경계 기록 예와 `example-cart.md` 변경

**Files:**
- Create: `msbaek-tdd/skills/tdd-boundaries/references/example-cart-boundaries.md`
- Modify: `msbaek-tdd/skills/tdd-plan-input/references/example-cart.md` (§1, §2b, 예제 6, §3, §4, §6, 상단 안내)

**Interfaces:**
- Consumes: Task 5의 기준 ID, Task 6의 기록 형식.

- [ ] **Step 1: 사용자 질문(AskUserQuestion, 한 번에)** — 답이 없으면 채우지 않는다.
  1. 단일 BC를 버린 이유.
  2. `Order`를 `Cart` 내부에 포함하는 안을 버린 이유.
  3. 체크아웃을 트랜잭션 둘로 분리하는 안을 버린 이유(spec의 이유 "같은 BC, 한 번만 전환 불변식"이 맞는지 확인).
  4. `example-cart.md` §3의 가치 문장 "담은 상품을 재고가 확보된 상태로 구매 완료"를 유지하는지. 변경하면 문구.
  각 질문의 선택지에 "검토한 대안 없음으로 기록"을 포함한다.
- [ ] **Step 2: `example-cart-boundaries.md`** — Task 6 template 형식. 결과 표: ordering(`Cart`, `Order`), stock(`Product`), repository 3개. 결정 D1~D7은 spec §5.5 표의 7행. 각 결정에 기준 ID. D4(한 트랜잭션에서 `Cart`·`Order` 변경)의 "기준과의 차이"는 AG-4와의 차이와 이유. D5의 버린 대안 "주문 생성 전 동기 차감"의 이유는 "BC가 다르면 기본은 이벤트(BC-4)". "원천 문서에 반영한 변경"에 `example-cart.md` 변경 목록. "미확정"에 이벤트 전달 수단, 주문 취소 상태 이름.
- [ ] **Step 3: `example-cart.md`** — spec §5.6 표의 9행을 적용. 예제 6은 다음으로 교체:
  - **예제 6a — 전환 직후**: 상품 A 수량 2(재고 10), 상태 ACTIVE → 주문 생성, 상태 ORDER_CREATED, 재고 10 유지.
  - **예제 6b — 차감 처리 후**: 재고 10 → 8.
  §4의 "예제 6" 참조를 "예제 6a"로 변경. 차감 실패 예제는 추가하지 않고 §4에 "예제 없음" 2건을 추가.
- [ ] **Step 4: 검증** — Run: `grep -n "예제 6" msbaek-tdd/skills/tdd-plan-input/references/example-cart.md` Expected: 모든 행이 6a 또는 6b. `grep -n "함께" …/example-cart.md`에서 "재고 차감이 함께" 류 문장이 남지 않는다.
- [ ] **Step 5: 사용자 리뷰** — 두 파일의 변경을 사용자에게 제시하고 결정 5~8과의 일치를 확인받는다.
- [ ] **Step 6: Commit** — `docs(msbaek-tdd): 장바구니 경계 기록 예 추가, example-cart의 체크아웃 규칙을 BC 분리에 맞춘다`

### Task 8: 기존 skill·agent 연결

**Files:**
- Modify: `msbaek-tdd/skills/tdd-plan/SKILL.md` (기본 플로우 4와 5 사이, Web App 추가 단계 E-1과 E-2 사이)
- Modify: `msbaek-tdd/skills/tdd-plan/references/full-plan.md` (web-app 흐름의 E-2 직전)
- Modify: `msbaek-tdd/agents/tdd-skeleton-builder.md` (입력 프로토콜)
- Modify: `msbaek-tdd/skills/tdd/SKILL.md`, `README.md` (skill 목록·워크플로우 안내)

**Interfaces:**
- Consumes: Task 6의 skill 이름, 호출 형식, 기록 문서 경로.

- [ ] **Step 1: `tdd-plan/SKILL.md`** — E-2 직전에 단계 추가: "(web-app, 선택) 경계 식별 제안 — 앵커 규칙이 기존 코드에 repository가 없는 새 aggregate를 요구하면 `/tdd-boundaries` 실행을 제안한다. 실행 여부는 사용자가 정한다. 실행하지 않으면 그대로 E-2로 진행한다. 기록 문서가 생성되면 그 경로를 E-2 위임 prompt에 포함한다." "실행한다"·"필수" 표현을 사용하지 않는다.
- [ ] **Step 2: `full-plan.md`** — 같은 위치에 같은 뜻의 한 문단. critic 검증 범위는 변경하지 않는다.
- [ ] **Step 3: `tdd-skeleton-builder.md`** — 입력에 "경계 기록 문서 경로(있으면)". 원칙 한 줄: 기록이 있으면 패키지(BC)와 repository(aggregate root마다 하나) 구성은 기록을 따른다. 기록에 없는 경계를 추가하지 않는다.
- [ ] **Step 4: `tdd/SKILL.md`, `README.md`** — 워크플로우 안내와 skill 목록에 `tdd-boundaries` 한 줄. README의 skill 개수 표기가 있으면 갱신.
- [ ] **Step 5: 검증** — Run: `git grep -n "tdd-boundaries" -- msbaek-tdd README.md` Expected: 위 5개 파일 + Task 6·7 파일에 존재.
- [ ] **Step 6: Commit** — `feat(msbaek-tdd): tdd-plan이 E-2 전에 경계 식별을 제안한다`

### Task 9: 버전과 전체 검증

**Files:**
- Modify: `msbaek-tdd/.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` (1.52.0 → 1.53.0)
- Modify: `docs/superpowers/specs/2026-12-19-boundary-identification-design.md` (상태 줄을 "승인(2026-12-19)"로)

- [ ] **Step 1:** 버전 두 곳 변경. README에 버전·변경 이력 절이 있으면 1.53.0 항목 추가.
- [ ] **Step 2: 검증 명령**
  - `python3 -m unittest discover -s msbaek-tdd/tests/gherkin_mutate` → `Ran 42 tests`, `OK (skipped=3)`
  - `git grep -n "uncle-bob\|지어내" -- msbaek-tdd README.md` → Task 1·2에서 허용한 행만
  - `grep -n '"version"' msbaek-tdd/.claude-plugin/plugin.json .claude-plugin/marketplace.json` → plugin 항목이 1.53.0
  - `plugin-dev:plugin-validator` agent → 오류 0건
- [ ] **Step 3: Commit** — `chore(msbaek-tdd): 1.53.0`
- [ ] **Step 4: 최종 보고** — 검증 결과, 출처 대조 표(Task 5 Step 4), tmpl 전달 사항(spec §11). push·릴리스 여부를 사용자에게 묻는다.
