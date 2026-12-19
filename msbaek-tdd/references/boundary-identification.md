# 경계 식별 기준 (Bounded Context · Aggregate · Repository)

> `tdd-boundaries` skill이 경계 식별에 적용하는 기준의 정본.
> 각 기준은 ID를 갖는다. 경계 기록 문서는 결정마다 적용한 기준의 ID를 적는다.
> 출처 열의 "저자 기준"은 이 플러그인 저자가 정한 기준이다. 공개 원전과 대조하지 않았다.

## 1. Bounded Context

| ID | 기준 | 판정 질문 | 출처 |
|---|---|---|---|
| BC-1 | 하나의 모델과 그 용어(Ubiquitous Language)가 같은 뜻으로 통용되는 범위가 Bounded Context(BC)다. 같은 용어의 뜻이 달라지는 지점에서 나눈다 | 이 용어는 어느 범위까지 같은 뜻으로 사용되는가 | Martin Fowler, "Bounded Context"(2014). 원전은 Eric Evans, *Domain-Driven Design*(2003) Part IV |
| BC-2 | 핵심 데이터 개념(Product·Order·Customer)을 그대로 BC로 만들지 않는다. 업무 능력(capability) 단위로 나눈다 | 경계 후보의 이름이 데이터 개념인가, 업무 능력인가 | 저자 기준 |
| BC-3 | 같은 이름의 개념은 BC마다 뜻과 역할이 다르다. 각 BC는 자신에게 필요한 표현과 행위만 갖는다. 모든 해석을 담는 단일 모델을 BC 사이에 공유하지 않는다 | 이 개념이 각 BC에서 갖는 속성과 행위는 무엇인가. 겹치는가 | Rico Fritzsche, "Bounded Contexts: Behavior Over Data Structures — Part I"(2024) |
| BC-4 | 같은 BC 안의 변경은 단일 트랜잭션으로 처리한다. BC를 넘는 변경은 기본이 이벤트 처리(eventual consistency)다 | 이 변경은 BC 경계를 넘는가 | 저자 기준 |

BC-4와 AG-4·AG-5의 관계: AG-4·AG-5는 aggregate 단위의 규칙이고 BC-4는 BC 단위의 규칙이다. 같은 BC의 aggregate 둘에 걸친 규칙에서 두 쪽의 결론이 다르다. BC-4는 단일 트랜잭션이고 AG-4·AG-5는 aggregate마다 별도 트랜잭션과 eventual consistency다. 어느 쪽을 적용할지는 사용자가 정하고, 적용하지 않은 쪽과의 차이를 §4에 따라 기록한다.

## 2. Aggregate

| ID | 기준 | 판정 질문 | 출처 |
|---|---|---|---|
| AG-1 | aggregate는 business invariant를 보호하는 일관성 경계다. 트랜잭션 일관성 경계(transactional consistency boundary)와 같다 | 한 트랜잭션에서 항상 함께 참이어야 하는 규칙은 무엇인가 | Vaughn Vernon, "Effective Aggregate Design Part I"(2011) — "Rule: Model True Invariants In Consistency Boundaries" |
| AG-2 | 작게 만든다. root entity와 불변식이 요구하는 최소한의 속성·값 객체만 포함한다 | 이 구성 요소가 없으면 보호하지 못하는 불변식이 있는가 | 같은 글 — "Rule: Design Small Aggregates" |
| AG-3 | 다른 aggregate는 식별자(ID)로 참조한다. 객체 참조를 갖지 않는다 | 이 참조 대상은 같은 aggregate의 내부인가 | Vaughn Vernon, "Effective Aggregate Design Part II"(2011) — "Rule: Reference Other Aggregates By Identity" |
| AG-4 | 한 트랜잭션은 aggregate 인스턴스 하나를 변경한다. 한 use case가 한 트랜잭션에서 둘 이상을 변경하면 경계를 다시 확인한다 | 이 use case는 한 트랜잭션에서 aggregate 몇 개를 변경하는가 | Part I — "a properly designed bounded context modifies only one aggregate instance per transaction", "Don't Trust Every Use Case" |
| AG-5 | aggregate 경계를 넘는 규칙은 eventual consistency로 처리한다. 지연 허용 여부는 도메인 전문가에게 묻는다 | "[A]를 변경한 뒤 [B]에 반영되기까지 지연이 허용됩니까? 허용된다면 어느 정도입니까?" "데이터를 일관되게 하는 일이 이 use case를 실행하는 사용자의 일입니까?" | Part II — "Rule: Use Eventual Consistency Outside the Boundary", "Ask Whose Job It Is" |

AG-4는 원전에서 경험칙(rule of thumb)이다. 원전은 규칙을 벗어나는 이유 네 가지를 "Reasons To Break the Rules"(Part II)에 적는다.

## 3. Repository

| ID | 기준 | 판정 질문 | 출처 |
|---|---|---|---|
| RP-1 | repository는 aggregate마다 하나다. aggregate 내부 entity의 repository를 만들지 않는다 | 이 repository의 대상은 aggregate root인가 | Wim Deblauwe, "How I write production-ready Spring Boot applications"(2025) |
| RP-2 | repository 인터페이스는 도메인 계층에, 구현은 영속성 계층에 둔다 | 인터페이스가 영속성 기술의 타입을 노출하는가 | 저자 기준 |
| RP-3 | 타입 셋으로 구성한다: public 인터페이스 → JPA 구현체 → Spring Data 인터페이스 | — | Wim Deblauwe, 같은 글. 이름 규약은 `../skills/tdd-plan/references/web-app-skeleton.md` "Repository와 Profile 규칙"이 정본이다 |

## 4. 기준과의 차이 기록

- 결정이 기준과 다르면 경계 기록 문서의 "기준과의 차이"에 다른 기준의 ID, 차이, 이유를 적는다.
- 기준과 다르다는 사실은 결정을 금지하지 않는다. 기록되지 않은 차이만 결함이다.
- 이유는 사용자 답변 또는 원천 자료에서 가져온다.

## 5. 다루지 않는 것

- BC 크기의 정량 기준.
- repository 메서드의 명명 기준.
- aggregate 설계의 단계별 절차.
- Context Mapping 패턴의 선택.
