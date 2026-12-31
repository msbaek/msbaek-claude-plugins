# Tidying Process — Composed Method 지향 리팩토링 절차

> `tdd-blue` 에이전트가 참조하는 정본. 판단 기준(80% 규칙, 언제 멈추는가)은 `tdd-blue.md`
> 본문에 있고, 여기는 **각 단계를 어떻게 적용하는가**(절차 + before/after 예시)만 담는다.

Tidying의 목표는 **Composed Method Pattern** — 메서드 내 모든 작업이 동일한 추상화 수준에
있고, 각 메서드가 하나의 식별 가능한 작업만 수행하는 상태.

## 프로세스 흐름

```
시작 (코드 리뷰)
  │
  ▼
0. Guard Clauses (중첩 제거)
  │
  ▼
성급한(premature) 리팩터링으로 Composed Method 위배?
  ├─ Yes → 1. One Pile (inline method) ──┐
  │                                       │
  └─ No ──┐                              │
           ▼                              │
      2. Reorder (Slide Statements)       │
           ▼                              │
      2.5 Normalize Symmetries (Canonical Order 포함)
           ▼                              │
      3. Chunk Statements                 │
           ▼                              │
      4. Explaining Comment ← 필수1       │
           ▼                              │
      5. Extract Variable ← 필수2         │
         (Explaining Constants, Split Variable 포함)
           ▼                              │
      5.5 Split Loop                      │
           ▼                              │
      6. Trimming                         │
           ▼                              │
      6.5 Segregate Functional Core (조건부, 별도 커밋)
           ▼                              │
      Extract Helper (5절 항목 — Split Variable·Split Loop·Trimming·6.5 뒤)
           ▼                              │
      7. 이해하기 어려워졌나?              │
           ├─ Yes ────────────────────────┘
           └─ No → 완료
```

## 0. Guard Clauses (중첩 제거 — 가장 먼저)

**목적**: 깊은 중첩을 early return으로 평탄화하여 이후 Tidying이 효과적으로 동작하도록 준비

```java
// Before: 깊은 중첩
public void processOrder(Order order) {
    if (order != null) {
        if (order.isValid()) {
            if (order.hasPayment()) {
                processPayment(order);
                shipOrder(order);
            }
        }
    }
}

// After: Guard clauses로 평탄화
public void processOrder(Order order) {
    if (order == null) return;
    if (!order.isValid()) return;
    if (!order.hasPayment()) return;

    processPayment(order);
    shipOrder(order);
}
```

## 1. One Pile (inline method) — 조건부

**목적**: 커플링된 관심사가 여러 메서드에 분산되어 있을 때, 한 곳에 모아 전체 흐름을 파악한 뒤 직교적으로 재분리

> "커플링을 유발하는 관심사를 직교화할 방법을 찾을 때까지의 임시 방안" — Kent Beck

**진입 조건** (하나 이상 해당 시):
- 성급한(premature) 리팩터링으로 Composed Method가 위배되어 코드 의도가 전달되지 않을 때
- **여러 메서드에 걸친 관심사**: 자원 열기/닫기, 트랜잭션 시작/종료 등이 분산
- **인스턴스 변수를 통한 암묵적 결합**: 한 메서드에서 열고, 다른 메서드에서 닫는 패턴
- **적절한 추상화가 보이지 않을 때**: 분리의 축이 불분명한 상태

**3단계 프로세스**:
```
관심사가 서로 섞여 있는 상태 (intermixed concerns)
    ↓
모든 것을 한 곳에 모음 (One Pile — interim design)
    ↓
직교성이 보이면 관심사를 깔끔하게 분리
```

```java
// 1단계: 자원 관리가 여러 메서드에 분산 (커플링 발생)
class Processor {
    File file; // 인스턴스 변수로 결합 유발
    void step1() {
        file = new File(...); // 여기서 열고
        // ... step1 로직
    }
    void step2() { ... }    // 예외 시 파일 미정리 (암묵적 결합)
    void step3() {
        // ... step3 로직
        file.close();        // 여기서 닫음
    }
}

// 2단계: One Pile — 한 곳에 모아 전체 흐름 파악
void process() {
    File file = new File(...);
    // step 1 로직
    // step 2 로직
    // step 3 로직
    file.close();
    // → 파일 열기/닫기가 한눈에 보임. 하지만 비즈니스 로직과 자원 관리가 뒤섞임
}

// 3단계: 직교성 발견 후 분리 (자원 관리 ↔ 비즈니스 로직)
void process() {
    File.openWhile(file -> {   // 자원 관리는 여기서 보장
        step1(file);           // 비즈니스 로직만 담당
        step2(file);
        step3(file);
    }); // 예외 발생해도 파일 반드시 닫힘
}
```

**직교성 판단 기준** (분리 시점):
- 독립적으로 변경 가능한가?
- 서로 다른 이유로 변경되는가?
- 재사용 가능한 단위인가?
→ 기준이 충족되지 않으면 One Pile 상태를 유지 (성급한 추상화보다 나음)

**핵심 원칙**:
- One Pile은 **중간 설계(interim design)** — 최종 목표가 아님
- **성급한 추상화보다 One Pile 상태가 낫다**: 가장 강력한 추상화는 실행 중인 코드에서 발견됨 (need driven)
- 직교하는 서로 다른 관심사를 발견할 때까지 합치고, 직교성이 보이면 분리

**커밋 전략**: One Pile은 **항상** 별도 커밋으로 분리한다 (`refactor: one-pile [대상]`).
중간 설계 상태를 반드시 기록하여, 이후 재분리에서 문제 발생 시 이 지점으로 복원 가능하게 한다.

## 2. Reorder (Slide Statements)

**목적**: 코드 읽기 순서를 개선하여 의도가 드러나도록 구성

2가지 관점에서 재배치:
- **Reading Order**: 변수 선언을 사용 위치 가까이로 이동 (`Move declaration closer to usages`)
- **Cohesion Order**: 관련된 로직끼리 함께 배치 (Step Down Rule 적용)
- **선언과 초기화 결합(Move Declaration and Initialization Together)**: 선언과 초기화가
  떨어져 있으면 초기화 지점에 도달했을 때 변수의 맥락을 잊는다. 초기화를 선언 위치로
  이동하거나, 선언을 초기화 직전으로 이동한다. 반대 방향(선언과 할당을 분리)은
  Extract Method 등 후속 리팩터링 준비가 목적일 때만 적용한다(`Join Declaration and Assignment`).

```java
// Before: 선언과 초기화가 떨어져 있음
int discountRate;
List<OrderItem> items = order.getItems();
validateInventory(items);
discountRate = calculateDiscountRate(customer);

// After: 초기화를 선언 위치로 이동
List<OrderItem> items = order.getItems();
validateInventory(items);
int discountRate = calculateDiscountRate(customer);
```

문장 수준을 넘어 **클래스 멤버 수준**에도 같은 원칙을 적용한다:
- **클래스 멤버 순서**: private field → constructor → public method → 그 public method들이
  호출하는 private method (호출 순서를 따르는 step-down 배열). 파일 위쪽만 읽으면
  이 클래스가 무엇을 하는지 파악할 수 있게 한다.
  여러 메서드가 호출하는 leaf 헬퍼(예: 절사·포맷 유틸)는 클래스 하단에 둔다.

```java
// Before: 모든 변수를 맨 위에 선언 (사용과 거리가 멀음)
public OrderProcessResult processOrder(Order order, Customer customer) {
    double totalAmount = 0;
    boolean isVipCustomer = false;
    String customerEmail = customer.getEmail();
    double discountRate = 0;
    double shippingCost = 0;
    // ... 100줄 후에 변수 사용
}

// After: 사용 직전에 선언, 관련 로직끼리 배치
public OrderProcessResult processOrder(Order order, Customer customer) {
    // 고객 분석 (사용 직전에 선언)
    boolean isVipCustomer = customer.getOrderHistory().size() > 10;
    double discountRate = calculateDiscountRate(customer, order, isVipCustomer);

    // 재고 확인 (사용 직전에 선언)
    List<OrderItem> validItems = validateInventory(order.getItems());
    double totalAmount = calculateTotalAmount(validItems, isVipCustomer);
}
```

## 2.5 Normalize Symmetries (Canonical Order 포함)

**목적**: 의미 없는 차이를 제거하여 코드 신뢰도 향상. "차이는 차이를 신호해야 한다"
- 동일한 로직이 다른 방식으로 표현된 곳을 하나의 방식으로 통일
- Canonical Order: 필드/변수/파라미터 선언 순서를 일관되게 유지

```java
// Before: 동일 패턴이 다른 방식으로 표현
if (user == null) return Optional.empty();
// ... 다른 코드 ...
if (order != null) {
    processOrder(order);
}

// After: 동일 패턴은 동일 방식으로
if (user == null) return Optional.empty();
// ... 다른 코드 ...
if (order == null) return Optional.empty();
processOrder(order);
```

```java
// Before: 선언 순서 불일치 (Canonical Order 위반)
void process(User user, Product product) { ... }
void validate(Product product, User user) { ... }  // 순서 불일치

// After: 정규 순서 유지
void process(User user, Product product) { ... }
void validate(User user, Product product) { ... }
```

**핵심 원칙**:
- 다를 이유가 없다면 같아야 한다
- 알파벳 순서 같은 기계적 규칙보다 **의미 기반 순서**가 좋다
- 파라미터 순서 변경 시 호출자가 많으면 Parallel Change 패턴 사용 (별도 커밋) —
  절차는 `../../references/parallel-change.md`

## 3. Chunk Statements (빈 라인으로 그룹핑)

**목적**: 빈 줄을 삽입하여 관련된 코드 블록을 논리적으로 그룹화

**문단(code paragraph) 식별 기준** — 코드를 정독하지 않아도 다음 시각적 단서 중 하나 이상이
있으면 하나의 문단이다:
- 다음 줄의 기능을 설명하는 짧은 주석으로 시작한다
- 중괄호 한 쌍 안에 있거나 같은 들여쓰기 수준에 있다
- `for`, `if`, `try`, `switch`, `while`로 시작한다
- 앞뒤에 공백 라인이 있다
- 동일한 변수명 또는 반복되는 단어를 사용하는 문장 군집이다

**식별 순서**: 메서드의 **끝부분부터** 문단을 식별한다. 끝부분은 반환할 결과 값을 준비하므로
단일 값을 반환하는 메서드로 추출될 확률이 높다. 상단은 여러 값을 만들어 내는 경우가 많아
추출이 어렵다. 인자 목록 정리는 모든 문단을 추출한 뒤로 미룬다.

```java
// Before: 모든 코드가 밀집
if (order == null) throw new IllegalArgumentException("Order is null");
if (customer == null) throw new IllegalArgumentException("Customer is null");
boolean isVipCustomer = customer.getOrderHistory().size() > 10;
double discountRate = calculateDiscountRate(customer, order, isVipCustomer);
List<OrderItem> validItems = validateInventory(order.getItems());
double totalAmount = calculateTotalAmount(validItems, isVipCustomer);

// After: 논리적 블록으로 그룹핑
// 입력 검증
if (order == null) throw new IllegalArgumentException("Order is null");
if (customer == null) throw new IllegalArgumentException("Customer is null");

// 고객 분석 및 할인 계산
boolean isVipCustomer = customer.getOrderHistory().size() > 10;
double discountRate = calculateDiscountRate(customer, order, isVipCustomer);

// 재고 확인 및 가격 계산
List<OrderItem> validItems = validateInventory(order.getItems());
double totalAmount = calculateTotalAmount(validItems, isVipCustomer);
```

## 4. Explaining Comment ← 필수1

**목적**: 복잡한 비즈니스 로직에 의도(WHY)를 설명하는 주석 추가

> **Extract Method의 전 단계** — 좋은 이름을 떠올릴 수 없을 때 먼저 주석으로 의도를 표현

```java
// Before: 의도가 불명확한 조건
if (item.getProduct().getCategory().equals("ELECTRONICS") && item.getQuantity() > 2) {
    itemPrice = itemPrice * 0.9;
}
if (item.getProduct().isOnSale() && !isVipCustomer) {
    itemPrice = itemPrice * 0.95;
}

// After: 비즈니스 의도를 설명하는 주석
// 전자제품 대량 구매 할인: 3개 이상 구매 시 10% 할인
if (item.getProduct().getCategory().equals("ELECTRONICS") && item.getQuantity() > 2) {
    itemPrice = itemPrice * 0.9;
}

// 세일 상품 추가 할인: VIP는 이미 15% 기본 할인을 받으므로 중복 적용 안함
if (item.getProduct().isOnSale() && !isVipCustomer) {
    itemPrice = itemPrice * 0.95;
}
```

**중복 설명 금지**: 같은 사실을 두 곳(예: 상수 선언부와 사용처)에 설명하지 않는다 —
의미가 필요한 한 곳에만 둔다. 두 곳에 두면 규칙이 바뀔 때 한 곳을 놓쳐 주석 부패(comment rot)가 발생한다.
이름(상수명·메서드명)이 이미 의미를 전달하면 그 자체로 충분하고, 주석은 이름이 담지 못하는
근거(예: 스펙 조항 참조)에만 쓴다.

## 5. Extract Variable ← 필수2

**목적**: 복잡한 표현식을 의미있는 변수로 추출하여 가독성 향상

> 복잡한 조건식이나 계산식에 의도를 드러내는 이름을 붙인다.
> 같은 클래스 내부로의 Extract Method(사설 메서드 추출)는 이 단계 이후 허용된다.
> 수행 시점은 아래 Extract Helper 항목의 "수행 시점"을 따른다.
> 다른 클래스로 옮기는 이동(Domain Logic 이동)은 system-wide-refactoring 스킬에서 수행한다.

```java
// Before: 복잡한 조건식이 인라인
if (totalAmount > 100 && customer.getAddress().getCountry().equals("KOREA") &&
    !customer.getAddress().getCity().equals("SEOUL")) {
    return 0;
}

// After: 의미있는 변수로 추출
boolean isKorean = "KOREA".equals(customer.getAddress().getCountry());
boolean isOutsideSeoul = !"SEOUL".equals(customer.getAddress().getCity());
boolean qualifiesForFreeShipping = totalAmount > 100 && isKorean && isOutsideSeoul;

if (qualifiesForFreeShipping) {
    return 0;
}
```

**같은 단계에서 함께 적용하는 항목**:

- **Explaining Constants(설명 상수)**: 코드를 읽다가 의미를 알 수 없는 숫자를 발견하거나
  같은 문자열 상수가 여러 곳에 반복되면 심볼릭 상수(symbolic constant)로 추출한다.
  이해한 것을 코드에 기록하는 행위이며, 함께 변경되는 상수를 묶으면 Cohesion Order가 드러난다.

```java
// Before
if (response.code == 404) { ... }

// After
private static final int PAGE_NOT_FOUND = 404;
if (response.code == PAGE_NOT_FOUND) { ... }
```

- **Split Variable(변수 분리)**: 루프 변수·수집 변수가 아닌 임시 변수가 두 번 이상
  할당되면 할당마다 별도 변수로 분리한다. 하나의 변수는 하나의 의미만 가진다.

```java
// Before: temp가 두 가지 의미로 재할당됨
double temp = 2 * (height + width);   // 둘레(perimeter)
System.out.println(temp);
temp = height * width;                // 면적(area)
System.out.println(temp);

// After
final double perimeter = 2 * (height + width);
System.out.println(perimeter);
final double area = height * width;
System.out.println(area);
```

  **조건부 재대입 형태**: 기본값을 대입한 뒤 if로 재대입하는 변수도 분리 대상이다.
  조건식 또는 삼항 연산자를 사용해 한 번의 초기화로 변경한다. 이 변경은 "기본값 + if"
  형태와 "if-else" 형태의 혼재(2.5 Normalize Symmetries 대상)도 함께 제거한다.
  누적 변수(`itemsAmount += ...`)는 분리 대상이 아니다.

```java
// Before: 기본값 대입 뒤 조건부 재대입("기본값 + if"와 "if-else"가 혼재)
boolean isVipCustomer = false;
if (customer.orderHistory().size() > VIP_PAST_ORDERS_THRESHOLD) {
    isVipCustomer = true;
}
int discountRate = 0;
if (isVipCustomer) {
    discountRate = VIP_DISCOUNT_RATE;
}
long shippingCost;
if (qualifiesForFreeShipping) {
    shippingCost = 0;
} else {
    shippingCost = SHIPPING_COST;
}

// After: 한 번의 초기화
final boolean isVipCustomer = customer.orderHistory().size() > VIP_PAST_ORDERS_THRESHOLD;
final int discountRate = isVipCustomer ? VIP_DISCOUNT_RATE : 0;
final long shippingCost = qualifiesForFreeShipping ? 0 : SHIPPING_COST;
```

- **Extract Helper(같은 클래스 내 Extract Method)**: 메서드 내 코드 블록이 명확한 목적을
  갖고 나머지 코드와 상호작용이 제한적이면 private 메서드로 추출한다. 이름은 **어떻게**가
  아니라 **의도**를 드러낸다. 수행 시점, 특수 사례 두 가지, 경계 규정:
  - **수행 시점**: 문단을 헬퍼로 추출하는 작업은 Split Variable, 5.5 Split Loop,
    6. Trimming, 6.5 Segregate Functional Core 뒤에 수행함. 근거는 세 가지임.
    - 변수가 재대입되지 않고 루프가 한 가지 일만 하면 추출한 메서드는 값 하나를 반환한다.
      재대입 변수나 두 가지 일을 하는 루프가 남아 있으면 추출한 메서드가 여러 값을 변경한다.
    - 사용하지 않는 코드를 포함한 채 추출하면 그 코드가 추출된 메서드의 인자를 늘린다.
      예: 항상 참인 `validItems.size() > 0`이 조건식에 남아 있으면 `shippingCostOf`가
      `validItems`를 인자로 받는다.
    - Core를 먼저 추출해야 I/O와 계산이 섞인 헬퍼가 생기지 않음. 섞인 헬퍼가 생기면
      Core를 추출하기 전에 다시 inline해야 함.
    - 아래 "변경 준비 추출"은 이 순서 규정의 대상이 아니다(동작 변경 직전에 수행한다).
  - **변경 준비 추출**: 큰 메서드에서 몇 줄만 변경해야 하면 그 줄들을 헬퍼로 먼저 추출하고,
    헬퍼를 변경한다(추출된 메서드는 TDD 가능). 동작이 확인되면 inline해도 되지만 대개
    헬퍼를 유지하게 된다.
  - **시간적 결합(temporal coupling)**: `foo.a(); foo.b();`처럼 항상 같은 순서로 함께 호출되는
    두 호출은 `ab()`로 묶는다.
  - 다른 클래스로 옮기는 이동(Domain Logic 이동)은 `system-wide-refactoring` 스킬이 수행한다.

## 5.5 Split Loop (루프가 2가지 이상 일을 하면 분리)

**목적**: 하나의 루프가 여러 관심사를 처리하면 각각의 루프로 분리. Extract Variable/Method의 전제 조건.

```java
// Before: 하나의 루프가 2가지 일을 함
double totalSalary = 0;
int youngestAge = Integer.MAX_VALUE;
for (Person p : people) {
    totalSalary += p.getSalary();         // 관심사 1: 급여 합산
    youngestAge = Math.min(youngestAge, p.getAge()); // 관심사 2: 최소 나이
}

// After: 관심사별로 루프 분리
double totalSalary = 0;
for (Person p : people) {
    totalSalary += p.getSalary();
}

int youngestAge = Integer.MAX_VALUE;
for (Person p : people) {
    youngestAge = Math.min(youngestAge, p.getAge());
}
```

**핵심 원칙**:
- 성능 걱정은 하지 않는다 — 현대 컴파일러/JIT이 최적화한다
- 분리 후 각 루프는 Extract Variable이나 Replace Loop with Pipeline(stream)이 가능해진다
- **조건문도 동일 — Duplicate If**: if문이 2가지 이상 일을 하면 if를 **복제**하여 각 if가
  한 가지 일만 하게 만든다. 복제 직후는 조건 평가가 중복되지만 각 블록이 독립적으로
  Extract Method 가능해진다.
- **Add Else Branch(대칭화 준비)**: if-else 두 분기의 공통 부분을 추출하려면 else가 없는
  if에 의도적으로 빈 else 분기를 추가해 구조를 대칭으로 만든 뒤 공통 부분을 추출한다.
- **Consolidate Duplicate Conditional Fragments**: if/else 각 분기에 동일한 코드 조각이
  있으면 조건문 바깥(앞 또는 뒤)으로 이동한다.

```java
// Before: 하나의 if가 두 가지 일(재고 차감 + 알림)을 함
if (order.isPaid()) {
    inventory.deduct(order.getItems());
    notifier.send(order.getCustomer(), "결제 완료");
}

// After: Duplicate If — 각 if가 한 가지 일만
if (order.isPaid()) {
    inventory.deduct(order.getItems());
}
if (order.isPaid()) {
    notifier.send(order.getCustomer(), "결제 완료");
}
```

## 6. Trimming

**목적**: 사용하지 않는 변수, 메서드, 조건문 등 불필요한 코드 제거. **코드와 완전히
중복되는 주석**(Delete Redundant Comments)도 여기서 삭제한다 — 주석이 코드가 말하는 것과
동일하면 혜택 없이 비용(동기화 실패, 독자 시간)만 발생한다. 완전히 중복되는 주석만
삭제하며, 의도(WHY)를 담은 주석(4단계)은 유지한다.

```java
// Before: 코드와 동일한 내용의 주석
// X를 반환한다
return x;

// After: 주석 삭제
return x;
```

```java
// Before: 불필요한 코드
String unusedVariable = "This is never used";
Date orderDate = new Date(); // order.confirm()에서 처리하므로 불필요

private void oldCalculationMethod(Order order) { /* deprecated */ }

// After: 필요한 코드만 유지
// (위 코드 모두 제거)
```

## 6.5 Segregate Functional Core — 조건부

**목적**: I/O와 계산이 섞인 메서드에서 계산을 순수 함수(Functional Core)로 추출하고,
원래 메서드에는 I/O(Imperative Shell)를 남김.

**대상**: 한 메서드에 I/O 호출이 2회 이상 있고 분기·루프를 포함한 계산이 있음
(`segregate-functional-core` 스킬의 T1).

**자동 적용 조건**: 아래를 모두 만족하면 승인 없이 적용함.

1. 메서드가 이미 `read → 계산 → write` 순서이고, 계산 전체가 연속된 한 블록임. 추출한 뒤
   원래 메서드에 분기·루프·계산이 남지 않고, I/O 호출의 순서·횟수·실행 조건이 변경되지
   않음. 계산 결과에 따라 I/O 실행 여부가 결정되면(분기 안의 조회·저장) 미충족임. 이때
   계산 일부만 추출하는 것도 이 단계의 적용으로 취급하지 않음.
2. 같은 클래스의 `private static` 메서드 하나로 추출할 수 있음. 새 클래스·새 타입
   (Instruction, Decision 등)이 필요하지 않고 기존 메서드의 시그니처가 변경되지 않음.
3. 추출한 메서드에 I/O·현재 시간·난수·mutation이 없음. JPA 지연 로딩(lazy loading)을
   유발하는 연관 객체 접근도 I/O로 취급함.
4. 대상 메서드를 실행하고 결과를 검증하는 테스트가 있고 통과함.

**조건 미충족**: 코드를 변경하지 않음. 승인을 요청하거나 대기하지 않고, 완료 보고에
`Functional Core 후보: [클래스].[메서드] — [충족하지 못한 조건] (/segregate-functional-core)`를
한 줄 적은 뒤 다음 단계로 진행함.

```java
// Before: 조회 → 계산 → 저장이 한 메서드에 있음
public void confirm(long orderId) {
    Order order = orderRepository.findById(orderId);
    long itemsAmount = 0;
    for (OrderItem item : order.items()) {
        itemsAmount += item.price() * item.quantity();
    }
    final long shippingCost = itemsAmount > FREE_SHIPPING_THRESHOLD ? 0 : SHIPPING_COST;
    final long paymentAmount = itemsAmount + shippingCost;
    paymentRepository.save(new Payment(orderId, paymentAmount));
}

// After: 조회와 저장의 순서·횟수·실행 조건이 같음
public void confirm(long orderId) {
    Order order = orderRepository.findById(orderId);                // Shell: read
    final long paymentAmount = paymentAmountOf(order.items());      // Core: decide
    paymentRepository.save(new Payment(orderId, paymentAmount));    // Shell: write
}

private static long paymentAmountOf(List<OrderItem> items) {
    long itemsAmount = 0;
    for (OrderItem item : items) {
        itemsAmount += item.price() * item.quantity();
    }
    final long shippingCost = itemsAmount > FREE_SHIPPING_THRESHOLD ? 0 : SHIPPING_COST;
    return itemsAmount + shippingCost;
}
```

```java
// 적용하지 않음(조건 1): 분기 안에 조회가 있음. 조회를 앞으로 이동하면 실행 조건이 변경되고,
// 만료 판정만 추출하면 금액 분기가 Shell에 남음
if (order.amount() > COUPON_THRESHOLD) {
    Coupon coupon = couponRepository.findByCustomer(order.customerId());
    discount = coupon.isExpired() ? 0 : coupon.amount();
}
```

**커밋 전략**: 별도 커밋으로 분리함(`refactor: segregate functional core from [클래스].[메서드]`).
다른 tidying과 섞이지 않도록 아래 순서로 커밋함.

1. 앞 단계(0~6)의 변경이 있으면 먼저 커밋함.
2. Core 추출만 커밋함.
3. Extract Helper 등 이후 변경이 있으면 따로 커밋함.

커밋 보류 지시가 있으면(high 기어) 커밋을 나누지 않고, 변경 요약에 적용 사실과 대상
메서드를 적음.

## 7. 품질 게이트: 이해하기 어려워졌나?

5번까지 진행한 결과 코드가 오히려 이해하기 어려워졌다면:
- **Yes** → **1. One Pile**로 돌아가서 잘못 추출된 메서드를 inline한 후 처음부터 다시 진행
- **No** → **완료** — 다음 Red Phase 준비

> 잘못 추출된 메서드는 이름과 실제 동작이 불일치하거나, 너무 많은 책임을 가진 경우.
> 이때는 억지로 고치지 말고 One Pile로 합친 후 올바르게 재추출한다.


## 참조

- `tidying-chaining.md` — 정리 연쇄 표, New Interface·Old Implementation(참조 전용)
