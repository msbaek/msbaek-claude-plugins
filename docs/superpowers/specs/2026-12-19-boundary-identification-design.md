# 경계 식별 절차 추가와 tmpl 실측 반영 — 설계

상태: 승인(2026-12-19). `[제안]` 항목은 사용자가 "제안한 대로 진행"으로 확정했다. 사용자 결정은 §4에 모았다. reviewer 검토 후 변경된 내용은 §4.1에 있다.

요청 원문: `/Users/mikael.1/git/tmpl/.superpowers/handoff/phase0-plugin-request.md` (tmpl 설계의 Phase 0)

## 1. 의도

- tmpl의 장바구니 샘플은 bounded context(BC)·aggregate·repository를 어떤 근거로 나눴는지 기록해야 한다. 그 판정 기준의 정본은 플러그인 references다. 플러그인 1.52.0에는 식별 기준과 식별 절차가 없다.
- tmpl 실측에서 플러그인 문서와 실제의 차이 8건이 확인됐다.

## 2. Goal / Non-goal / Anti-goal

**Goal**

- G1. BC·aggregate·repository 식별 기준이 플러그인 reference 1개에 존재한다. 각 기준에 출처(공개 원전 또는 "저자 기준")가 표기된다.
- G2. 식별 결과, 버린 대안, 기준과의 차이를 기록 문서로 생성하는 skill이 존재한다.
- G3. `tdd-plan`이 시작 시(앵커 초안 작성 전)에 이 skill의 실행을 제안한다(결정 10).
- G4. 장바구니의 완성된 경계 기록 예가 존재하고, `example-cart.md`가 그 결정과 일치한다.
- G5. 요청 B 8건이 문서에 반영된다.

**Non-goal**

- BC 크기의 정량 기준, repository 메서드 명명 기준, aggregate 설계의 단계별 절차를 다루지 않는다. 확인된 근거가 없다.
- Event Storming, Bounded Context Canvas, Context Mapping 패턴 선택 절차를 skill에 넣지 않는다.
- 기존 skill의 예제(`intent-revealing-names`의 `inventory.reserve(...)` 동기 호출, `segregate-functional-core`의 aggregate 예)를 새 기준에 맞춰 수정하지 않는다. 두 예제는 명명과 Functional Core 분리를 설명하는 예제다.

**Anti-goal**

- 원천 자료와 사용자 답변에 없는 경계·대안·이유를 skill이 억지로 만들어내지(invent) 않는다.
- 출처를 기억에 의존해 표기하지 않는다.
- 앵커 문서에 산문 식별 기록을 넣지 않는다. `tdd-plan-input`의 "§1~§6, 재료까지만" 규칙을 변경하지 않는다.

## 3. 접근안

| 안 | 구성 | 판정 |
|---|---|---|
| 1 | 새 skill(메인 컨텍스트 질의응답) + 공용 reference + 별도 기록 문서 | **채택(사용자 결정)** |
| 2 | 새 agent가 초안을 작성하고 메인이 승인 | 기각. 원천에 없는 대안·이유를 agent가 억지로 만들어낼 수 있다. tdd-plan 밖에서 호출할 수 없다 |
| 3 | `tdd-plan-input`에 §7 추가 | 기각. "재료까지만" Hard Rule·GOAL·소비 매핑 표·template을 함께 변경해야 한다. 실행 시점(tdd-plan이 제안)과 다르다 |

## 4. 사용자 결정 기록 (2026-12-19)

| # | 결정 | 내용 |
|---|---|---|
| 1 | 실행 시점 | tdd-plan이 제안한다. 실행 여부는 사용자가 정한다 |
| 2 | 구성 | 1안. 새 skill |
| 3 | BC 간 변경 | BC가 다르면 기본은 이벤트 처리다. `example-cart.md` §2b와 예제 6을 지금 변경한다 |
| 4 | 예의 완성도 | 완성된 예. 장바구니의 BC·aggregate·repository 전체를 플러그인 예에서 확정한다 |
| 5 | 차감 실패 | 재고 차감 이벤트 처리 시점에 재고가 부족하면 주문을 취소한다(보상). 장바구니는 `ORDER_CREATED`로 유지한다 |
| 6 | 차감 거절 | stock의 `Product`는 요청 수량이 재고보다 많으면 차감을 거절한다. 재고는 음수가 되지 않는다 |
| 7 | 예제 6 | 두 시점으로 분리한다. 6a) 전환 직후: 주문 생성, `ORDER_CREATED`, 재고 10 유지. 6b) 차감 이벤트 처리 후: 재고 8 |
| 8 | 경계 | ordering BC에 `Cart`·`Order`(각각 aggregate root, 서로 ID 참조, 한 트랜잭션에서 함께 변경). stock BC에 `Product`(재고 확인·차감). ordering에서 상품은 상품 ID와 라인에 복사된 단가로만 존재한다. repository는 aggregate root마다 하나(`CartRepository`, `OrderRepository`, `ProductRepository`) |
| 9 | 요청 B | 8건 모두 반영한다 |

### 4.1 reviewer 검토 후 추가 결정 (2026-12-19)

| # | 결정 | 내용 |
|---|---|---|
| 10 | 제안 위치 | tdd-plan 시작 시(앵커 초안 작성 전, `--full`은 단계 1 전)에 제안한다. 결정 1의 "E-2 이전"을 대체한다. 경계 결정은 plan-input에 먼저 반영되고 앵커·`.feature`는 그 결과로 작성된다 |
| 11 | 일부 상품 재고 부족 | stock은 한 주문의 모든 상품을 한 트랜잭션에서 차감한다. 하나라도 부족하면 아무것도 차감하지 않는다. `Product` 여럿을 한 트랜잭션에서 변경하므로 기준(AG-4)과의 차이로 기록한다 |
| 12 | 단일 BC를 버린 이유 | "주문과 재고는 서로 다른 BC에 있어야 한다"(저자 판단, 입력 원문) |
| 13 | `Order`를 `Cart`에 포함하는 안을 버린 이유 | 생명주기가 다르다. 장바구니는 전환으로 종료되고 주문은 전환 이후에 변경된다 |
| 14 | 트랜잭션 둘로 분리하는 안을 버린 이유 | 같은 BC 안의 변경이고, "한 장바구니는 한 번만 전환" 불변식을 상태 전이와 주문 생성이 함께 보호한다 |
| 15 | `Product` 클래스 공유를 버린 이유 | 각 BC는 필요한 표현과 행위만 갖는다(ordering은 재고 행위가 필요 없다). 클래스를 공유하면 한 BC의 변경이 다른 BC에 영향을 준다 |
| 16 | 주문 유지를 버린 이유 | 재고가 확보되지 않은 주문이 남지 않게 한다 |
| 17 | `example-cart.md` §3 가치 문장 | "담은 상품의 주문을 확정하고, 재고가 확보되지 않으면 주문이 취소된다는 것을 안다"로 변경한다 |

작성자 판단(reviewer 지적 반영):

- `tdd-skeleton-builder`는 이번 슬라이스가 관통하는 aggregate에 한해 패키지와 repository의 이름·위치를 기록에 맞춘다. 기록의 repository 전부를 생성하지 않는다.
- 기록 문서 결과 표에 `패키지` 열을 추가한다. 패키지 이름은 skill이 사용자에게 확인한다.
- tdd-plan은 코드를 검색하지 않는다. 제안 조건은 "plan-input 또는 사용자 설명에 새 상태·불변식을 가진 개념이 있고 경계 기록 문서가 없다"이다. `allowed-tools`는 변경하지 않는다.
- 체크아웃 시 stock에 대한 재고 조회(BC를 넘는 동기 읽기)를 경계 기록 예의 결정으로 추가한다. 버린 대안은 "검토한 대안 없음"이다.
- 산출물에 `docs/architecture-map.html`, README의 개수 표기와 디렉토리 트리를 추가한다.
- `example-cart.md` 변경 위치에 §5 표(상태 전이, 예외 흐름), 특별 규칙 제목 "실패 시 아무것도 변하지 않는다", §6-1을 추가한다.
- 커밋된 B5의 누락(실제 DB 테스트 예제의 `@ActiveProfiles("local")`)은 `084f72b`에서 정정했다.

tmpl 설계 §7.1의 기존 결정(같은 BC 안은 단일 트랜잭션, 공통 model은 표현 차이)은 그대로 적용한다.

결정 3과 vault 교훈의 차이: vault `bounded-context-separation-principles.md` 원칙 11 사례는 "경계 밖은 소비 방향만 동기로 둔다"고 적는다. 재고 차감은 소비 방향이다. 사용자는 이 차이를 확인한 뒤 결정 3을 유지했다. 경계 기록 예의 "버린 대안"에 동기 차감을 기록한다.

## 5. 요청 A 설계

### 5.1 산출물 `[제안]`

| 파일 | 종류 | 내용 |
|---|---|---|
| `msbaek-tdd/references/boundary-identification.md` | 신규 | 식별 기준 정본(§5.2) |
| `msbaek-tdd/skills/tdd-boundaries/SKILL.md` | 신규 | 식별 절차(§5.3) |
| `msbaek-tdd/skills/tdd-boundaries/references/template.md` | 신규 | 기록 문서 형식(§5.4) |
| `msbaek-tdd/skills/tdd-boundaries/references/example-cart-boundaries.md` | 신규 | 장바구니의 완성된 경계 기록(§5.5) |
| `msbaek-tdd/skills/tdd-plan/SKILL.md` | 수정 | 기본 플로우 시작(앵커 초안 작성 전)에 제안 단계 추가(결정 10) |
| `msbaek-tdd/skills/tdd-plan/references/full-plan.md` | 수정 | 단계 1 전에 제안 단계 추가(결정 10) |
| `msbaek-tdd/agents/tdd-skeleton-builder.md` | 수정 | 입력에 "경계 기록 문서(있으면)" 추가. 패키지·repository 구성은 기록을 따른다 |
| `msbaek-tdd/skills/tdd-plan-input/references/example-cart.md` | 수정 | §2b·예제 6·§4·§6 변경(§5.6) |
| `README.md`, `msbaek-tdd/skills/tdd/SKILL.md` | 수정 | skill 목록과 워크플로우 안내에 추가 |
| `msbaek-tdd/.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` | 수정 | 1.52.0 → 1.53.0 |

skill 이름 `tdd-boundaries`와 기록 문서 기본 경로 `docs/<topic>-boundaries.md`는 `[제안]`이다. 기록 문서는 `<topic>-plan-input.md`와 같은 폴더에 둔다.

### 5.2 식별 기준 reference

형식: 대상별 표. 열은 `기준 / 판정 질문 / 출처`. 기준 한 줄에 사실 하나.

| 대상 | 기준 | 출처 후보 | 확인 상태 |
|---|---|---|---|
| BC | 같은 용어가 같은 뜻으로 통용되는 범위가 BC다. 뜻이 달라지는 지점에서 나눈다 | Eric Evans, *Domain-Driven Design*(2003) | 원전 미대조. vault 노트에 출처 표기가 없다 |
| BC | 핵심 데이터 개념(Product·Order)을 그대로 BC로 만들지 않는다. 능력 단위로 나눈다 | "The Most Common Domain-Driven Design Mistake"(Medium, Navalia) | URL 확인. 저자명 미확인 |
| BC | 같은 이름이라도 BC마다 필요한 표현과 행위만 갖는다. 모델을 공유하지 않는다 | Rico Fritzsche, "Bounded Contexts: Behavior Over Data Structures"; Vladimir Khorikov, "DDD in a nutshell" | URL 확인 |
| BC | 같은 BC 안의 변경은 단일 트랜잭션이다. BC를 넘는 변경은 기본이 이벤트(eventual consistency)다 | 저자 기준(결정 3, tmpl 설계 §7.1) | 사용자 결정 |
| Aggregate | business invariant를 보호하는 일관성 경계다. transaction 경계와 같다 | Vaughn Vernon, "Effective Aggregate Design"(2011) | vault 노트와 대조 완료. 원전 대조 필요 |
| Aggregate | 작게 만든다. 불변식이 요구하는 범위만 포함한다 | 같은 글 | 같음 |
| Aggregate | 다른 aggregate는 ID로 참조한다 | 같은 글 | 같음 |
| Aggregate | 한 트랜잭션은 aggregate 하나를 변경한다. 한 use case가 둘을 변경하면 경계를 다시 확인한다 | 같은 글 | 같음 |
| Aggregate | 판정 질문: "A를 변경할 때 B도 같은 순간에 일관되어야 하는가" | 같은 글 | 같음 |
| Repository | aggregate마다 하나다. aggregate root 연산만 둔다 | Eric Evans, *Domain-Driven Design*; 블로그 "DAO와 REPOSITORY 논쟁"(aeternum.egloos.com) | 블로그 저자명 미확인 |
| Repository | 인터페이스는 도메인 계층, 구현은 영속성 계층에 둔다 | 같음 | 같음 |
| Repository | public interface → JPA 구현체 → Spring Data 인터페이스의 세 타입으로 구성한다 | Wim Deblauwe, "How I write production-ready Spring Boot applications"(2025) | URL 확인. 플러그인 `web-app-skeleton.md`의 기존 규약과 일치 |

- 구현 단계에서 "확인 상태"가 미대조·미확인인 항목의 원전을 대조한다. 대조하지 못한 항목은 "저자 기준"으로 표기하거나 제외하고, 그 목록을 사용자에게 보고한다. 사용자가 출처를 확인한다(승인 조건).
- vault 경로는 표기하지 않는다.
- **기준과의 차이 기록 규칙**을 reference에 둔다: 결정이 기준과 다르면 기록 문서에 차이와 이유를 적는다. 차이가 있다는 사실만으로 결정을 금지하지 않는다.
- vault 노트의 "경계 식별 질문 9개" 중 위 표에 없는 6개(결정 주체, 변경 주기, 부하 특성, 외부 시스템, 생명주기 전환점, subdomain)는 넣지 않는다 `[제안]`. 출처 표기가 없는 항목이 있고, 장바구니 예에 적용되지 않는다.

### 5.3 skill `tdd-boundaries` 절차

- 실행 위치: 메인 컨텍스트. 질의응답이 본질이므로 subagent에 위임하지 않는다(`tdd-plan-input`과 같다).
- 호출: `/tdd-boundaries [plan-input 경로 | 앵커 문서 경로]`. tdd-plan의 제안으로 실행되거나 사용자가 직접 호출한다.
- allowed-tools: `Read, Write, Edit, Glob, Grep`.

```text
1. 입력 읽기       plan-input §1·§2·§5, 앵커 문서(있으면), 기존 코드의 패키지·repository(있으면)
2. 후보 나열       원천 자료에 등장하는 개념·상태·불변식에서 BC·aggregate 후보를 표로 제시
3. BC 판정         BC 기준별 질문 → 사용자 답변 → 결정 + 버린 대안
4. aggregate 판정  불변식마다 "A를 변경할 때 B도 같은 순간에 일관되어야 하는가" 질문
5. repository 도출 aggregate root마다 하나. 질문 없이 도출하고 확인만 받는다
6. 차이 점검       각 결정을 기준과 대조. 다르면 차이와 이유를 질문해 기록
7. 원천 반영       결정이 plan-input·앵커의 규칙을 변경하면 변경 대상 목록을 제시하고
                   사용자 승인 후 해당 문서의 §6 미확정 또는 규칙에 반영
8. 저장            docs/<topic>-boundaries.md
```

규칙:

- 버린 대안과 그 이유는 사용자 답변 또는 원천 자료에서만 가져온다. 사용자가 대안을 검토하지 않았다고 답하면 "검토한 대안 없음"으로 기록한다.
- 질문은 `tdd-plan-input`의 "한 번에 다 묻지 않는다", "질문 자기완결" 규칙을 따른다.
- 결정에 필요한 규칙이 원천 자료에 없으면 기록 문서의 "미확정"에 올린다.
- 기존 코드에 BC·aggregate가 이미 있으면 새로 식별하는 대상만 다룬다.

### 5.4 기록 문서 형식

```markdown
# <주제> — 경계 식별 기록

원천: <plan-input 경로>
기준: msbaek-tdd references/boundary-identification.md (플러그인 버전)

## 결과
| BC | aggregate root | 내부 구성 | repository |

## 결정
### D1. <결정 한 줄>
- 대상: BC | aggregate | repository
- 적용한 기준:
- 근거가 된 사실: (원천 자료의 규칙·불변식, 사용자 답변)
- 버린 대안: <대안> — <버린 이유>
- 기준과의 차이: 없음 | <차이> — <이유>

## 원천 문서에 반영한 변경
## 미확정
```

### 5.5 장바구니 경계 기록 예 (결정 5~8, tmpl 설계 §5·§7.1)

| 결정 | 버린 대안 | 기준과의 차이 |
|---|---|---|
| ordering BC와 stock BC로 나눈다 | 단일 BC | 없음 |
| "상품"은 두 BC에 각각 존재한다. ordering은 상품 ID와 라인 단가, stock은 재고 확인·차감 | `Product` 클래스 공유 | 없음 |
| `Cart`와 `Order`는 각각 aggregate root이고 서로 ID로 참조한다 | `Order`를 `Cart` 내부에 포함 | 없음 |
| 체크아웃은 ordering 트랜잭션 하나에서 `Cart` 상태 전이와 `Order` 생성을 수행한다 | 트랜잭션 둘로 분리 | 있음. "한 트랜잭션은 aggregate 하나" 기준과 다르다. 이유: 같은 BC이고 "한 장바구니는 한 번만 전환" 불변식을 함께 보호한다 |
| 재고 차감은 주문 생성 커밋 후 이벤트로 처리한다 | 주문 생성 전 동기 차감(전환 거부 가능) | 없음 |
| 차감 실패 시 주문을 취소한다 | 주문 유지 | 없음 |
| repository 3개 | — | 없음 |

- "버린 이유"는 사용자가 밝힌 것만 적는다. 위 표의 대안 중 사용자가 이유를 밝히지 않은 항목(단일 BC, `Order`를 `Cart`에 포함, 트랜잭션 둘로 분리)은 구현 단계에서 사용자에게 질문한다.
- 이벤트 전달 수단은 Spring application event다(사용자 결정 2026-12-19, 예제 리뷰에서 변경. 변경 전: 기록하지 않고 tmpl Phase 3 plan에서 정한다). 허용 지연은 tmpl Phase 3 plan에서 정한다.

### 5.6 `example-cart.md` 변경

| 위치 | 변경 |
|---|---|
| §1 | 체크아웃 설명의 "협력 객체(재고, 주문 생성)"에 재고 차감이 별도 BC에서 이벤트로 처리된다는 사실을 추가 |
| §2b 기본 규칙 | "성공 시 세 가지가 함께"를 "성공 시 주문 생성과 상태 전이가 함께 발생한다. 재고 차감은 주문 생성 후 처리된다"로 변경. 불변식 "재고는 음수가 되지 않는다" 추가 |
| §2b 특별 규칙 | 차감 시점에 재고가 부족하면 차감을 거절하고 주문을 취소한다. 장바구니는 `ORDER_CREATED`를 유지한다 |
| 예제 6 | 6a·6b로 분리(결정 7) |
| 예제 추가 | 차감 실패 예제는 **사용자가 수치를 확인한 뒤** 추가한다. 확인 전에는 §4에 "예제 없음"으로 표시한다 |
| §4 | 상태 경계에 "조회 통과 후 차감 시점 재고 부족 — 예제 없음", "동시 체크아웃 두 건이 모두 조회 통과 — 예제 없음" 추가 |
| §3 | "재고가 확보된 상태로 구매 완료"의 가치 문장이 변경된 규칙과 일치하는지 사용자에게 확인 |
| §6 | 주문의 취소 상태 이름과 상태 전이 규칙을 미확정으로 추가 |
| 문서 상단 | 경계 기록 예(`tdd-boundaries/references/example-cart-boundaries.md`)를 가리키는 포인터 한 줄 |

`template.md`(plan-input)와 `tdd-plan-input/SKILL.md`의 구조는 변경하지 않는다(요청 B6의 용어 변경은 제외).

## 6. 요청 B 설계

| # | 대상 파일 | 변경 |
|---|---|---|
| B1 | `skills/tdd-rgb/references/hardening-gate.md` §1-2, `references/hardening-tools.md` §1·§2·§5, `README.md:383` | "Maven 전용" 삭제. 판정을 "Maven 또는 Gradle인가"로 변경. clone 대상을 `msbaek/*` fork로 변경. "fork는 기능 차이가 없다"를 "fork는 Gradle 지원을 추가했다. upstream은 Maven 전용이다"로 정정 |
| B2 | `references/hardening-tools.md` §2·§3·§4 | `~/git/uncle-bob` → `~/git/unclebob` |
| B3 | `skills/tdd-plan/references/web-app-skeleton.md` "Repository와 Profile 규칙" | `application-inMemory.yaml`의 auto-configuration 제외 설정 추가(DataSource, Hibernate JPA, Spring Data JPA repository; Boot 3.x 클래스명). 제외하지 않았을 때의 실패 증상 한 줄. `inMemory`에는 TransactionManager가 없어 트랜잭션 경계를 검증하지 않는다는 사실 한 줄 |
| B4 | `web-app-finish.md:30`, `web-app-persistence.md:177`, `agents/tdd-skeleton-builder.md:81` | `replace = NONE` 권고 유지. 근거를 "Boot 3.5의 기본값은 `NON_TEST`이고 Docker Compose 연결은 대체하지 않는다. `NONE`은 DataSource 생성 방식과 무관하게 선택을 고정한다"로 정정 |
| B5 | `web-app-skeleton.md` "테스트 클래스 설정", `agents/tdd-skeleton-builder.md` | compose·`ddl-auto`·SQL 로깅을 `application-local.yaml`에 둔다. `application.yaml`은 compose를 끈다. p6spy starter의 `enable-logging` 기본값(true) 주의 한 줄 |
| B6 | '지어내' 포함 14개 파일(`docs/superpowers/` 제외) | '지어내다(invent)' → '억지로 만들어내다(invent)'. `tdd-plan-input/SKILL.md`의 용어 규칙과 체크리스트, 용어집 제목, 규칙명 "인수 조건에 없는 API를 억지로 만들어내지(invent) 않는다"(`web-app-skeleton.md` 절 제목과 이를 인용하는 모든 위치) 포함 |
| B7 | `agents/tdd-red.md` 승인 파일 절 | diff 도구 reporter가 첫 실패에서 빈 `.approved.txt`를 생성한다. 재실행 전에 그 파일을 확인하거나 삭제한다 |
| B8 | `references/hardening-tools.md` §4 | mutate4java는 대상 소스 끝에 `mutate4java-manifest` 주석을 추가한다(커밋 여부는 사용자 결정). worker는 compose를 별도 project로 기동한다. 실행 전후 `docker ps`를 비교해 이번 실행이 만든 container만 삭제한다 |

- B3·B5의 설정 예는 tmpl의 실측 파일(`application.yaml`, `application-local.yaml`, `application-inMemory.yaml`)과 같은 내용으로 작성한다.
- B6에서 `README.md`의 표현도 함께 변경한다. `docs/superpowers/`의 과거 plan·spec은 변경하지 않는다.

## 7. 승인 조건과 검증 수단

| 승인 조건 | 검증 수단 |
|---|---|
| 기존 Python 테스트 통과 | `python3 -m unittest discover -s msbaek-tdd/tests/gherkin_mutate` (기준선: 42건 OK, skip 3) |
| plugin 구조 검증 통과 | `plugin-dev:plugin-validator` agent 실행 |
| 새 skill이 검토를 통과 | `plugin-dev:skill-reviewer` agent 실행 |
| reference의 각 기준에 출처 표기 | 표의 출처 열에 빈칸이 없는지 확인. 사용자가 출처 목록을 확인 |
| 요청 B 반영 | `git grep -n "uncle-bob\|Maven 전용\|지어내" -- msbaek-tdd README.md` 결과가 의도된 3행뿐이다: `hardening-tools.md` §5 "원본은 Maven 전용이다", `tdd-plan-input/SKILL.md`의 금지어 명시 2행 |
| `example-cart.md`와 경계 기록 예가 결정 5~8과 일치 | 사용자 리뷰 |
| 버전 일치 | `plugin.json`과 `marketplace.json`의 버전이 1.53.0. 릴리스 후 로컬 설치본 버전 확인(사용자 확인 후 수행) |

## 8. Constraints

- tmpl 저장소는 읽기만 한다.
- push와 릴리스는 사용자 확인 후 수행한다.
- 생성하는 markdown은 전역 문체 규칙(전문 용어, `한글(english)` 병기, 정의→절차→출력→제약, 한 문장에 사실 하나)을 따른다.
- 커밋은 요청 B 항목별, 요청 A 산출물별로 나눈다.

## 9. Failure Conditions

- 기록 예가 결과만 적고 버린 대안을 적지 않았다.
- 사용자가 밝히지 않은 "버린 이유"를 작성자가 채웠다.
- 예제 수치를 사용자 확인 없이 추가했다.
- 출처를 대조하지 않고 표기했다.
- `tdd-plan`의 제안 단계가 실행을 강제한다.

## 10. Builder에게 남기는 것

- skill 본문의 질문 문구.
- `tdd-plan`이 "새 aggregate가 필요한가"를 판정하는 문구. 판정 근거는 앵커 규칙과 기존 코드의 repository 유무다.
- reference의 기준별 판정 질문 문구.
- README에서 새 skill을 배치할 위치.

## 11. 완료 후 tmpl에 전달할 것

- 릴리스 버전.
- reference 경로, skill 이름과 호출 방법, 기록 문서 형식.
- `example-cart.md`의 변경된 규칙 목록(tmpl 설계 §5.2의 미확정 3건이 결정 5~7로 해소됨).
