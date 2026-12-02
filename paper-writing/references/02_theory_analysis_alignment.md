# 02. 이론적 논의와 통계분석의 정렬

> 목적: 실제로는 자료를 먼저 보았더라도, 논문을 **이론 → 기대 → 분석 → 결과**의 논증으로 쓰는 법.
> 경계: 서술 순서를 재구성하는 것은 표준 관행이다. 시간 순서를 속이는 것(사후 가설을 사전 가설로 포장, HARKing)은 하지 않는다. 그것은 연구윤리 문제이기 전에 **심사에서 드러나는 약점**이다.

---

## 1. 왜 재구성이 정당한가: 발견의 맥락과 정당화의 맥락

- **발견의 맥락**(실제로 무엇을 먼저 했나)은 연구 기록(분석 로그, 이력, 재검증 기록)에 남긴다.
- **정당화의 맥락**(왜 이 결론을 믿어야 하나)이 논문이다. 독자는 메커니즘 → 관측 가능한 함의 → 검정 → 결과의 순서로 읽어야 판단할 수 있다.
- 그래서 「이론 절을 앞에 둔다」, 「기대를 문헌의 메커니즘에서 도출한다」는 재구성은 정당하다. 단, 아래 **네 가지 정직성 조건**을 지킨다.

### 정직성 조건 (모두 충족)

1. **시간 주장 금지**: 사실이 아니면 `pre-specified`, `a priori`, `confirmatory`, `pre-registered`, `we hypothesised before`, `as predicted`를 쓰지 않는다.
2. **지위 표시**: 탐색 후 세운 기대는 `propositions` / `expectations` / `exploratory contrasts`로 부르고, 도입하는 곳에 한 문장, 한계 절에 한 문장 공개한다.
3. **선택적 보고 금지**: 기대를 약하게 만든 분석(부분 지지, 사양 의존)도 보고한다.
4. **이론이 일을 하게 한다**: 이론 절이 관측된 결과를 다시 말하는 데 그치지 않고, ① 메커니즘, ② 경쟁 설명과 그 관측 함의, ③ 탐색에서 보지 못한 추가 함의를 최소 하나 내놓는다.

---

## 2. 절차 — 자료를 먼저 본 경우

### 2.1 탐색은 탐색으로 기록한다
- 처음 돌린 분석은 `ANALYSIS (exploratory)`로 이력에 남긴다. 무엇을 보았는지(예: 「문항 상관이 2요인」, 「기술지원 수혜자가 한 계층에 몰림」)를 적는다.
- 가능하면 **탐색 전에** 무작위 홀드아웃(예: 30%)을 떼어 둔다. 떼지 못했다면 그 사실을 기록한다(사례: 떼지 않았고, 신뢰성 문항이 한 해만 있어 재현 불가 → 한계로 공개).

### 2.2 이론 메모를 쓰고, 메모가 주 분석을 지정하게 한다 ([템플릿](../templates/theory_memo.md))
사례의 핵심 장치였다. `이론적_논의_개정_v1.md`는 두 부분으로 되어 있었다.
- **원고 본문**: 메커니즘 문헌에서 기대를 도출한 이론 절 초안.
- **분석 연결 메모(투고 본문에 넣지 않음)**: 모형식, 분석 단위, 보고 척도(AME), 대비의 정의, 어떤 문항을 어느 묶음에 넣고 어떤 문항은 넣지 않는지, 그리고 **「이미 LCA 결과를 본 상태이므로 이 대비를 사전 등록 가설이나 확인적 검정으로 부르지 않는다」**는 지위 표시.

그다음 분석 코드를 **메모의 사양대로 새로 짰다**(`item_ame_contrasts.py`). 그래서 논문이 보고하는 주 분석에 대해서는 「이론 메모 → 사양 → 분석」 순서가 실제로 성립한다. 탐색 단계의 모형(MIMIC 2요인 등)은 강건성·부록으로 내려갔다.

### 2.3 이론 절 쓰는 법 — 문장 단위
기대 하나는 다음 4단으로 쓴다.

1. **메커니즘 문헌**: 「X 연구는 Y 조건에서 Z가 일어남을 보였다(저자, 연도).」
2. **이 맥락에의 적용**: 「기술지원은 검증 인프라 접근을 낮추므로…」
3. **관측 함의(방향·비교)**: 「…그렇다면 기술지원의 연관은 내부 기술 점검에서 다른 실천보다 커야 한다.」
4. **대안·한정**: 「그러나 사업이 이미 그런 기업을 선발하거나 참여 조건으로 요구한다면 같은 패턴이 나타난다(선발 문헌). 횡단면 자료로는 둘을 가를 수 없다.」

→ 3번이 결과와 일치하더라도 1·2·4가 있으면 「결과를 다시 말한 이론」이 아니라 「결과를 해석할 틀」이 된다.

### 2.4 경쟁 설명을 반증 가능한 명제로 세운다
사례의 P3: 「기술지원 단독 수혜 코호트가 패턴을 만든 것이라면, 그 기업을 빼면 내부 점검 연관이 0으로 줄어야 한다.」 → 줄지 않았다(내부 점검 연관 유지), 다만 제3자 검증의 음(−) 연관은 대부분 그 집단에 의존했다. **부분 지지도 그대로 보고**했다. 이런 명제는 사후에 세웠어도 실패할 수 있으므로 정보가 있다.

### 2.5 공개 문장 (사례 원문, 그대로 변형해 쓰기)
- 도입부: *"We call them propositions rather than hypotheses. The two pathways above motivate their direction, but we formulated P1 and P2 in their present form, and defined the contrasts that quantify them, after an initial inspection of the item-level estimates and the LCA in the same data. They make the logic of the analysis explicit; they are not independent confirmatory tests."*
- 방법 절: *"Because the groupings were formalised after we had seen the item-level patterns and the LCA in the same data, the contrasts are exploratory: they summarise an observed pattern and require confirmation in an independent sample."*
- 한계 절: *"The contrasts were defined after exploring the data and are exploratory; they require confirmation in an independent sample, which existing waves of the survey cannot provide."*
- 결과 절: *"P1 and P2 are supported in direction and size, subject to the exploratory status of the contrasts."*

공개는 **세 곳, 한 문장씩**이면 충분하다. 매 문단 반복하면 방어적으로 읽힌다(선행 원고: 「associat-」 55회, 「exploratory」 7회로 과잉 지적).

### 2.6 확증으로 가는 길을 함께 적는다
- 독립 표본(다음 조사 차수, 홀드아웃)이나 연계 자료(사업 참여 기록)가 있으면 **연계 자료를 받기 전에 검정 계획을 고정**해 둔다(사례 확인 목록 14: 「예시 데이터 지원사업(가상) 참여 → 기술QA 계층·내부 점검 3문항 연관」을 먼저 고정).
- 논의 절에 「이 패턴은 X 자료로 검정할 수 있다」를 한 문장으로.

---

## 3. 단어 선택표

| 상황 | 쓰는 말 | 피하는 말 |
|---|---|---|
| 탐색 후 세운 기대 | propositions, expectations, we expect, the pathway implies | hypotheses (사전이 아니면), as hypothesised |
| 탐색 후 정의한 대비·묶음 | exploratory contrast, post hoc grouping, summarise an observed pattern | pre-specified, planned contrast |
| 확증 아님 | consistent with, supported in direction, does not rule out | confirms, proves, demonstrates |
| 횡단면 연관 | is associated with, adjusted association, more likely to report | effect, impact, drives, shapes, leads to |
| 경쟁 설명 점검 | one-sided check, cannot account for, cannot be ruled out | rules out (한쪽 점검일 때) |

---

## 4. 심사위원이 「위장」을 알아채는 신호 (스스로 점검)

1. 이론에서 도출했다는 묶음이 **데이터 군집과 정확히 일치**한다(예: 상관행렬의 2요인 = 이론의 2유형).
2. 기대가 지나치게 구체적이다(문항 단위의 부호까지 맞힘).
3. 이론 절의 문헌이 메커니즘이 아니라 **결과와 같은 말**을 하는 문헌뿐이다.
4. 예상 밖 부호가 「as expected」로 서술된다.
5. 방법 절의 결정(표본 제외, 기준범주, 다중검정 가족)에 이유가 없거나 「after inspection」 흔적이 다른 곳에 있다.
6. 「pre-specified」라고 했는데 그 분석이 결과를 본 뒤에야 의미가 있는 것이다(사례 v0.10 → v0.11 정정).

하나라도 해당하면, 숨기지 말고 **2.5의 공개 문장**으로 바꾼다. 공개된 탐색은 심사에서 「한계」로 처리되지만, 위장이 드러나면 「신뢰」 문제로 처리된다.

---

## 5. 사례의 실제 순서 vs 논문의 서술 순서

| 실제 순서 (이력) | 논문 서술 순서 |
|---|---|
| ① 원자료 탐색 스캔, 연구모형 선정(정책수단별 차별효과, 2요인 MIMIC) | §1 서론: 정책 문제와 공백 |
| ② 1차 분석 → 오류 발견·무효화 → 재분석, LCA에서 기술지원 집중 발견 | §2 이론: 정책 혼합 이질성·행동 부가성 → 역량 경로·신호 경로 → 측정상 단서 → P1·P2·P3(사후 설정 공개) |
| ③ 이론 문헌 조사(직접 선행연구 없음 → 인접 문헌에서 간접 도출) | §3 자료·방법: 문항별 로짓 AME, 탐색적 대비, 공변량 없는 LCA+BCH, 강건성 6종 |
| ④ 이론 메모 작성 → 메모가 주 분석 지정 → 새 코드로 재분석 | §4 결과: 기대별 회수(P1·P2 지지, P3 부분) |
| ⑤ 심사 대응으로 강건성·사업 점검 추가 | §5 논의: 이론·정책 함의, 한계(사후 설정·재현 불가 포함) |

서술 순서는 ②보다 ③④가 앞선 것처럼 읽히지만, **어느 문장도 ③④가 ②보다 먼저였다고 주장하지 않는다.** 이것이 재구성과 위장의 경계다.

---

## 6. 처음부터 이론이 먼저일 때 (가장 좋은 경우)

선행 원고 실패기록 규칙 1·4: 자료를 열기 전에 가설 문장·기대 부호·반증 조건·분석 계획서를 파일로 남긴다(가능하면 OSF 등에 사전 등록). 그러면 `confirmatory`를 쓸 수 있고, 위의 공개 문장은 필요 없다. 자료를 이미 본 경우에도 **다음 검정(연계 자료·다음 차수)에 대해서는** 지금 사전 등록할 수 있다.
