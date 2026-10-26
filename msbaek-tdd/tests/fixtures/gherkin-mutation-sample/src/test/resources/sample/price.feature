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
