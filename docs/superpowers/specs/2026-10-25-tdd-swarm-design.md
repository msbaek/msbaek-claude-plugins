# tdd-swarm 설계 — multi-pane agent 파이프라인

날짜: 2026-10-25
상태: 사용자 리뷰 대기
근거 자료:
- `~/DocumentsLocal/msbaek_vault/997-BOOKS/Clean AI - Agentic Discipline/Clean AI - Agentic Discipline-5.md` (Swarm Forge 영상, tmux pane injection)
- `github.com/unclebob/swarm-forge` — `main`(handoff protocol·`handoffd.bb`), `six-pack`(role prompt), `adversaries`(reviewer loop). 2026-10-25 조회

## 문제

현행 `tdd-feature`는 한 session 안에서 `tdd-red`/`tdd-green`/`tdd-blue`를 sub-agent로 순차 위임한다.

- `.feature` 수정 금지가 강제되지 않는다. `tdd-green`은 `Edit`/`Write`를 제한 없이 가진다.
- 하드닝(CRAP·DRY → 정리 → mutation)은 제안 블록만 출력하고 실행하지 않는다 (`skills/tdd-rgb/references/hardening-gate.md`).
- 적대적 리뷰 결과는 orchestrator를 거쳐서만 전달된다. 리뷰어와 구현 agent 사이에 직접 통신 경로가 없다.
- 사용자는 각 agent의 진행을 관찰할 수 없다.

## Goal (검증 가능)

Java + Maven 샘플 프로젝트에서 다음 4가지를 1회 실행으로 확인한다.

1. 기동: launcher 실행 시 tmux 2x2 pane(specifier·coder·hardener·monitor)이 열리고, reviewer가 background로 기동된다.
2. 파이프라인: feature 1개가 specifier → coder → hardener → reviewer → (반려 시 coder 재작업) → 승인까지 사용자 개입 없이 진행된다. 사용자 개입은 clarify 질문 응답만 허용한다. 종료 상태:
   - `review/approval.md` commit 존재
   - 전체 test(unit + Cucumber acceptance) green
   - 변경된 `src/main/java` 파일의 crap4java 점수 8.0 이하
   - 변경된 `src/main/java` 파일의 mutate4java 생존 뮤턴트 0. 단, 동치 뮤턴트(equivalent mutant)로 판정해 근거를 기록한 항목은 제외한다 (§2)
3. 쓰기 차단: coder·hardener·reviewer session에서 `.feature` 파일에 `Edit`/`Write`/`MultiEdit`을 시도하면 hook이 deny한다.
4. 관찰: monitor pane에 handoff 송신·수락·완료 이벤트가 시간순으로 표시된다.

## Constraints (양보 불가)

- **worktree 미사용.** 모든 role이 같은 checkout·같은 branch에서 작업한다.
- **Java + Maven 전용.** test 실행·crap4java·mutate4java 모두 Maven 기준이다. Gradle은 범위 밖이다.
- **Claude Code 전용.** 다른 agent backend(codex·grok 등)를 지원하지 않는다.
- **durable queue는 파일 inbox다.** wake 신호(깨우기 알림)는 유실되어도 작업이 유실되지 않는다.
- **Swarm Forge 프로토콜을 차용한다.** handoff 헤더(`type`/`to`/`priority`/`task`), message type(`git_handoff`/`note`), 수락·완료 절차(`ready_for_next`/`done_with_current`), 리뷰 산출물(`review/recommendations/NNN-recommendations.md`, `review/approval.md`)을 따른다.
- **WIP = 1.** 한 번에 feature 하나만 파이프라인에 존재한다.
- 기존 `tdd-feature`·`tdd-rgb`(sub-agent 모드)는 변경하지 않는다.

## 설계

### 1. Role과 pane

```
┌─ 0 specifier ──┬─ 1 coder ─────────┐
│ .feature 소유   │ acceptance step  │
│ (사용자 대화)   │ + TDD(R→G)       │
├─ 2 hardener ───┼─ 3 monitor ───────┤
│ Blue→CRAP·DRY   │ handoff 로그      │
│ →mutation       │ queue 상태        │
└────────────────┴──────────────────┘
background: reviewer
```

| role | 실행 위치 | 수정 가능 | 수정 금지 | 기존 자산 | 다음 handoff |
|---|---|---|---|---|---|
| specifier | pane 0, 사용자와 대화 | `.feature`, 앵커 문서 | production code, test code | `tdd-plan`, `cucumber-acceptance` | coder |
| coder | pane 1 | step definition, runner, unit test, production code | `.feature`, `review/` | `tdd-acceptance-builder`, `tdd-red`, `tdd-green` | hardener |
| hardener | pane 2 | 구조 변경(동작 보존), test 추가 | `.feature`, `review/`, 동작 변경 | `tdd-blue`, `/system-wide-refactoring`, crap4java, dry4java, mutate4java | reviewer |
| reviewer | background | `review/` 하위만 | 그 외 전부 | `skills/tdd-rgb/references/adversarial-review.md` | coder(반려) 또는 specifier(승인) |
| monitor | pane 3, script | 없음 | — | 신규 | — |

- role session은 내부에서 기존 agent를 sub-agent로 호출할 수 있다. 예: coder가 `tdd-red`·`tdd-green`을 순차 위임한다. sub-agent는 `TDD_SWARM_ROLE`을 상속하므로 §4 hook이 동일하게 적용된다.
- **[Claude 결정] swarm 모드의 `@pending` 처리.** specifier가 coder에게 handoff하기 직전에 그 feature의 모든 시나리오에서 `@pending`을 제거하고 같은 commit에 담는다. coder는 활성화된 시나리오 전체가 통과할 때까지 구현한다. 근거: "test를 통과시키는 agent는 Gherkin을 수정하지 않는다"는 사용자 규칙을 지키려면 태그 해제도 specifier가 수행해야 한다. Swarm Forge six-pack도 specifier가 Gherkin을 완성해 넘기고 coder가 전체를 통과시킨다. 이 규칙은 `cucumber-acceptance`의 "태그 해제는 Green 단계가 같은 커밋에서 수행" 규약을 swarm 모드에서만 대체한다.
  - coder의 구현 목록: `tdd-red`·`tdd-green`은 `@pending` 시나리오를 구현 목록으로 쓴다 (`agents/tdd-red.md` 입력 프로토콜). swarm 모드에서는 coder가 handoff commit에서 Cucumber를 1회 실행하고, 실패한 시나리오 목록을 구현 목록으로 위임 prompt에 전달한다.
  - 위임한 R·G 실행은 unit test만 실행한다 (Cucumber Runner 제외). acceptance 전체 실행은 coder가 모든 시나리오 구현 후 hardener handoff 직전에 1회 수행한다. 이유: 시나리오가 모두 활성화된 상태라 구현 도중에는 acceptance suite가 red다.
- **[Claude 결정] `tdd-acceptance-builder` 분할 사용.** specifier는 `.feature`만 작성한다. coder는 `tdd-acceptance-builder`에 Runner·Steps·Protocol Driver만 위임하고 `.feature` 작성 단계는 건너뛰도록 지시한다. agent 파일 수정 여부는 builder가 정한다.
- hardener 내부 순서는 `hardening-gate.md`의 파이프라인 순서를 따른다: Blue(Local Tidying) → crap4java·dry4java → 지목된 지점 정리 → mutate4java. mutation은 구조 변경 이후에 실행한다.
- swarm 모드에서 하드닝은 제안이 아니라 실행이다. `hardening-gate.md`의 "자동 실행 금지"는 `tdd-feature`·`tdd-rgb`에만 적용한다.

### 2. 문제 처리 규칙 (Swarm Forge와 동일)

```
specifier ──▶ coder ──▶ hardener ──▶ reviewer ──승인──▶ specifier
                ▲                        │
                └──── recommendations ───┘
```

| 문제 유형 | 처리 | Swarm Forge 출처 |
|---|---|---|
| CRAP·DRY 위반 | hardener가 직접 정리한다 | six-pack cleaner |
| 생존 뮤턴트 | hardener가 직접 뮤턴트를 제거하는 test를 작성한다. coder에게 반려하지 않는다 | six-pack hardender |
| 제거할 수 없는 뮤턴트 | hardener가 동치 뮤턴트로 판정하고 `hardening/equivalent-mutants.md`에 위치·변이 내용·동치 근거를 기록해 commit한다. reviewer가 근거를 검증하고, 근거가 부족하면 recommendations에 포함한다 | 신규 [Claude 결정] |
| 적대적 리뷰 지적 | reviewer가 `review/recommendations/NNN-recommendations.md`를 commit하고 coder에게 handoff한다. coder가 반영 후 hardener → reviewer 순서로 다시 진행한다 | adversaries |
| 리뷰 만족 | reviewer가 `review/approval.md`를 commit하고 specifier에게 `note`로 알린다. 다음 handoff를 보내지 않는다 | adversaries |
| spec 모호·모순 (test와 `.feature` 충돌 등) | agent끼리 해결하지 않는다. specifier session으로 clarify 요청을 보내고 사용자가 답한다 | six-pack clarify |

- recommendations 파일의 각 항목은 문제·위험·기대 변경을 명시하고 독립적으로 처리 가능해야 한다.
- reviewer는 crap4java·dry4java·unit test를 직접 실행한다. mutate4java는 실행하지 않고 hardener의 실행 결과만 확인한다.
- **[Claude 결정] reviewer 반려 상한 3회.** 4번째 반려가 필요하면 coder에게 보내지 않고 specifier에게 clarify로 올린다. Swarm Forge에는 상한이 없다. 사용자가 추가 반려를 허용하면 카운터를 0으로 초기화하고, 현 상태 수용을 선택하면 reviewer가 잔여 위험을 적어 `review/approval.md`를 commit한다.
- mutation 대상은 변경된 `src/main/java` 파일 전체다. `hardening-gate.md`가 대상을 1개로 한정한 이유(사람이 결과를 읽는 비용)는 swarm 모드에 해당하지 않는다. 파일은 한 번에 하나씩 순차 실행한다.

**clarify 왕복 [Claude 결정]**

```
요청 role                     specifier (사용자)
  │ .tdd-swarm/clarify/<id>.md 작성
  │ note(to: specifier, message: "clarify <id>") 송신
  │ 현재 cur 항목을 연 채로 대기 ──────▶ 사용자에게 질문 전달
  │                                      답을 .tdd-swarm/clarify/<id>.answer.md에 기록
  │                                      ├─ .feature 변경 없음 → note(to: 요청 role, "answered <id>")
  │ ◀──────────────────────────────────┘    요청 role이 작업 재개
  │                                      └─ .feature 변경 있음 → 요청 role에 note("superseded <id>")
  │ cur 항목 done 처리                       + 변경 commit 후 coder에게 새 git_handoff (coder부터 재시작)
```

- clarify는 별도 message type을 추가하지 않고 `note`로 전달한다. 질문 본문은 파일에 둔다 (`note`는 한 줄 80자 제한).
- 대기 중인 clarify는 monitor에 `waiting-clarify <role> <id>`로 표시된다.
- Swarm Forge의 `back-one`/`back-all`(merge-only 동기화)은 사용하지 않는다. 단일 checkout이라 동기화가 필요 없다.

### 3. 전달 계층(transport)

두 계층으로 분리한다.

| 계층 | 책임 | 구현 |
|---|---|---|
| durable queue | handoff 내용 보관, 순서 보장, 재시작 복구 | 파일 inbox |
| wake 신호 | idle 상태의 수신 session이 inbox를 확인하게 함 | `SendMessage` 또는 `tmux send-keys` (교체 가능) |

**durable queue**

- 상태 디렉토리: `.tdd-swarm/` (gitignore 대상).
- 송신: role이 `./tmp/`에 헤더만 있는 draft를 쓰고 helper를 실행한다. helper가 `from`·`commit`(HEAD)을 채워 수신 role의 `inbox/new/`에 넣는다.
- 수락: 수신 role은 helper로 가장 오래된 항목을 `inbox/cur/`로 옮기고 내용을 출력받는다.
- 완료: 수신 role은 helper로 `cur` 항목을 `done/`으로 옮긴다. 대기 항목이 있으면 helper가 `MAIL_WAITING`을 출력한다.
- 모든 송신·수락·완료는 `.tdd-swarm/log`에 한 줄씩 append된다. monitor가 이 파일을 읽는다.
- handoff 헤더 형식:

```text
type: git_handoff
to: hardener
priority: 50
task: cancel-order-f1
```

**wake 신호**

- wake 문구는 파일명을 포함하지 않는다: `You have new handoff mail. If idle, run ready_for_next.`
- busy 상태의 수신 role은 wake를 무시한다. 작업 완료 시 helper 출력(`MAIL_WAITING`)으로 다음 항목을 확인한다.
- 기본 구현은 Task 0 spike 결과로 정한다. 아래 3가지가 미검증이다.

| 미검증 사항 | 영향 | 검증 방법 |
|---|---|---|
| idle session이 cross-session message 수신 시 새 turn을 시작하는가 | 시작하지 않으면 wake는 `tmux send-keys`로 구현한다 | 두 session에서 `ListAgents` → idle 대상에 `SendMessage` |
| permission mode가 다른 session 사이에서 message가 사용자 승인 대기로 보류되는가 | specifier(대화형)와 coder·hardener(자율) 사이에 mode 차이가 있으면 전달이 정지된다 | mode를 다르게 한 두 session으로 같은 실험 |
| session의 `ListAgents` 이름을 role 이름(`coder` 등)으로 지정하는 방법 | role 이름으로 주소를 지정할 수 없으면 role↔session 매핑 파일이 필요하다 | `claude --help` 확인, 필요 시 `claude-code-guide` 질의 |

### 4. `.feature` 쓰기 차단 hook

- PreToolUse hook, matcher `Edit|Write|MultiEdit`.
- 대상 경로가 `*.feature`이고 환경 변수 `TDD_SWARM_ROLE`이 `specifier`가 아니면 deny한다.
- `TDD_SWARM_ROLE`이 없는 session(swarm 미사용)은 허용한다. 기존 `tdd-feature` 사용에 영향이 없어야 한다.
- 구조는 `hooks/block-hunk-reviewer.sh`를 따른다: 모든 오류는 silent allow, deny 시 사유를 `permissionDecisionReason`에 넣는다.
- 잔여 위험: `Bash`(`sed -i` 등)를 통한 수정은 hook으로 차단하지 않는다. 대신 모든 commit 메시지 끝에 `By <role>.`을 붙이고, reviewer가 coder·hardener commit의 `.feature` 변경 여부를 검사한다.

### 5. 단일 작성자(single writer) 규칙

worktree가 없으므로 동시 수정을 프로토콜로 방지한다.

- 파이프라인이 순차적이므로 coder와 hardener는 동시에 code를 수정하지 않는다.
- reviewer는 `review/`만 수정하므로 다른 role과 병렬 실행이 가능하다.
- **[Claude 결정] specifier는 승인 전까지 다음 feature의 `.feature`를 작성하지 않는다** (WIP = 1).
- 수신 role은 작업 시작 전에 HEAD가 handoff의 `commit`과 같거나 그 후손인지 확인한다. 아니면 clarify로 올린다.

### 6. 기동(launch)

- launcher는 tmux session을 만들고 2x2 pane을 배치한 뒤, pane마다 `TDD_SWARM_ROLE`을 설정하고 `claude`를 role prompt와 함께 실행한다. pane 3은 monitor script를 실행한다.
- reviewer는 화면에 보이지 않는 별도 tmux window에서 실행한다.
- 다음 항목은 Task 0 결과를 본 뒤 builder가 정한다:
  - role prompt 전달 방식 (`--append-system-prompt` 계열, `--agent`, 초기 prompt 중 선택)
  - role별 permission mode
  - 이미 실행 중인 session을 pane 0으로 쓸지, launcher가 새 specifier session을 띄울지

### 7. 산출물 구성

| 파일 | 역할 |
|---|---|
| `msbaek-tdd/skills/tdd-swarm/SKILL.md` | 진입점: 기동·상태 확인·종료 절차 |
| `msbaek-tdd/skills/tdd-swarm/roles/{specifier,coder,hardener,reviewer}.md` | role prompt (소유·금지·다음 handoff) |
| `msbaek-tdd/skills/tdd-swarm/constitution.md` | 공통 규칙: handoff 절차, commit byline, WIP=1, single writer |
| `msbaek-tdd/bin/tdd-swarm*` | launcher, handoff helper(send·ready·done), monitor |
| `msbaek-tdd/hooks/block-feature-write.sh` + `hooks.json` 등록 | `.feature` 쓰기 차단 |

- helper 구현 언어는 builder가 정한다. 기존 `bin/tdd-profile.py`와 같은 Python 3 표준 라이브러리 사용을 권장한다.

### 8. 기존 기능과의 관계

- **[Claude 결정] 새 skill `/tdd-swarm`을 추가하고 `tdd-feature`는 그대로 둔다.** 근거: worktree 없는 multi-session 실행은 tmux·Claude Code 기능 의존이 커서, sub-agent 모드를 대체하면 환경이 맞지 않을 때 선택지가 사라진다.
- `hooks/observe-agent-start.sh`·`observe-agent-end.sh`·`/tdd-profile`은 `Agent` 도구 호출만 관찰한다. cross-session role의 활동은 기록되지 않는다. 이 설계 범위에서는 수정하지 않는다.

## Non-goals

- role별 worktree, branch merge
- Gradle, Java 외 언어
- Claude Code 외 agent backend
- web dashboard (Swarm Forge의 `pack_web`)
- WIP > 1 (여러 feature 병렬)
- six-pack의 architect·QA role, property test
- Gherkin acceptance mutation (`gherkin-mutator`)

## Failure Conditions (기술적으로 동작해도 실패로 판정)

- specifier가 아닌 role의 commit에 `.feature` 변경이 포함된다.
- hardener commit 이후 test가 실패하거나, 기존 test로 설명되지 않는 동작이 추가된다.
- reviewer가 `review/` 밖의 파일을 수정한다.
- agent가 handoff helper 대신 pane 입력이나 직접 tmux 명령으로 작업을 전달한다.
- wake 신호 유실로 작업이 정지했는데 monitor에 대기 상태가 표시되지 않는다.
- reviewer 반려가 상한(3회)을 넘어 반복된다.
- `TDD_SWARM_ROLE`이 없는 일반 session에서 `.feature` 수정이 차단된다.
- coder가 hardener에게 handoff할 때 `@pending` 태그가 남은 시나리오가 있다 (specifier가 태그 해제를 생략한 것).

## Claude 결정 사항 (리뷰 시 확인 요청)

1. reviewer 반려 상한 3회, 초과 시 clarify
2. 새 skill `/tdd-swarm` 추가, `tdd-feature` 유지
3. monitor는 Claude agent가 아니라 `.tdd-swarm/log`를 읽는 script
4. WIP = 1 유지: specifier는 승인 전까지 다음 feature를 작성하지 않음
5. CRAP 임계값은 Swarm Forge의 10이 아니라 플러그인 기존 값 8.0 (`hardening-gate.md`)
6. reviewer는 화면에 보이지 않는 tmux window에서 실행
7. Gherkin mutation 제외
8. `@pending` 해제는 specifier가 coder handoff 직전에 일괄 수행 (사용자 규칙 "test 통과 agent는 Gherkin 수정 금지"에서 도출)
9. 제거할 수 없는 뮤턴트는 동치 판정 근거를 `hardening/equivalent-mutants.md`에 기록, reviewer가 검증
10. clarify는 `note` + 질문 파일. `.feature`가 바뀌면 coder부터 재시작
11. 검증용 샘플 프로젝트는 plan에서 신규 생성 (사용자가 기존 프로젝트를 지정하면 그것을 사용)
