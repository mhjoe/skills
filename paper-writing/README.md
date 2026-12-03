# paper-writing — 학술지 논문 작성 워크플로 스킬 (Claude Code)

2차 자료(설문 마이크로데이터 등)로 사회과학 학술지 논문을 쓰는 전 과정을 단계별 관문으로 안내하는 Claude Code 스킬입니다.

- 저널·자료 점검 → **이론 메모와 분석의 정렬** → 통계분석·재검증 → 그림 → 초고 → **모의 심사 루프와 종료** → 투고 패키지
- 실제 사례 하나(정책수단과 기업 AI 신뢰성 실천, 가상의 저널 *Journal of Example Policy Studies*(JEPS) 투고 준비, 원고 16개 버전·심사 10회)와 선행 원고의 실패기록(규칙 42개)에서 주제와 무관한 절차만 추출

> **예시 안내**: 사례에 나오는 저널명(*Journal of Example Policy Studies*·JEPS, *Example Public Management Review*·EPMR)과 자료명(「가상 산업 실태조사 2024」), 사업명(「예시 데이터 지원사업」), 표본 규모는 모두 **설명을 위한 가상의 명칭·수치**입니다. 실제 저널이나 자료를 가리키지 않습니다.

## 이 스킬이 특히 다루는 두 가지

**1. 이론과 분석의 관계.** 2차 자료 연구에서는 자료를 먼저 보는 일이 흔합니다. 그래도 논문은 이론 → 기대 → 분석 → 결과의 논증으로 쓸 수 있습니다. 이 스킬은 **서술 순서의 재구성**(정당)과 **시간 순서의 위장**(HARKing, 하지 않음)을 구분하고, 탐색 후 쓴 이론 메모가 주 분석을 지정하게 하는 절차, 공개 문장 틀, 심사위원이 위장을 알아채는 신호를 제공합니다. → [`references/02_theory_analysis_alignment.md`](references/02_theory_analysis_alignment.md)

**2. 끝나는 심사 루프.** 지적을 6유형(오류·형식·논리·자료 한계·개선·취향)으로 분류해 A·B·C만 수정 의무로 두고, 자료 한계(D)는 한 번 공개 후 동결합니다. 라운드 예산(전체 심사 3회 + 최종 점검)과 종료 기준 4개로 무한 반복을 막습니다. `review_gate.py`가 원장에서 수렴과 종료를 판정합니다. → [`references/06_review_loop.md`](references/06_review_loop.md)

## 구조

```
paper-writing/
  SKILL.md                       단계·관문·핵심 규칙 요약
  references/
    01_setup_and_data.md         저널·자료·문헌 착수 전 점검
    02_theory_analysis_alignment.md  이론 ↔ 분석 정렬 (핵심)
    03_statistical_analysis.md   모형 원칙, 강건성 상한, 재검증
    04_figures.md                그림 원칙과 스크립트
    05_drafting.md               분량 예산, 절별 요령, 인용, 선언문, 투고 파일
    06_review_loop.md            모의 심사 루프와 종료 (핵심)
    07_case_study.md             사례 타임라인·수렴·수정 분류·교훈
  templates/                     이론 메모, 분석 계획서, 재검증 기록, 가설–검정 원장, 심사 원장, 투고 점검표
  scripts/
    word_count.py                절별·전체·초록 단어 수
    cite_check.py                저자-연도 인용 ↔ 참고문헌 1:1
    check_numbers.py             본문 수치 ↔ 결과 파일 추적
    p_check.py                   가설–검정 원장 → 유의 수준·부트스트랩 해상도·BH·진단 판정
    review_gate.py               심사 원장 → 수렴·반복 쟁점·종료 판정
    coef_plot.py                 계열×문항 점-구간 그림
  examples/
    case_review_ledger.csv       사례 심사 4라운드 원장(재구성)
    case_figure1.png             coef_plot.py로 재현한 사례 그림
```

## 설치

```bash
# 개인 스킬로 설치 (Windows Git Bash 예)
git clone https://github.com/mhjoe/skills.git
cp -r skills/paper-writing ~/.claude/skills/
```

설치 후 Claude Code에서 「논문 작성」, 「이론적 논의」, 「심사위원 관점」, 「모의 심사」 같은 요청을 하면 스킬이 불립니다. 문서 이력관리는 [`docu-git`](../docu-git) 스킬과 함께 쓰도록 설계했습니다(없어도 동작).

## 스크립트 빠른 사용

```bash
python paper-writing/scripts/word_count.py drafts/manuscript_v0.3.md --limit 10000
python paper-writing/scripts/cite_check.py drafts/manuscript_v0.3.md
python paper-writing/scripts/check_numbers.py drafts/manuscript_v0.3.md results/ --ignore-before "**Title**" --percent
python paper-writing/scripts/p_check.py results/hypothesis_ledger.csv --md results/p_check.md
python paper-writing/scripts/p_check.py paper-writing/templates/hypothesis_ledger.csv   # 템플릿 예시로 시험
python paper-writing/scripts/review_gate.py review/review_ledger.csv --budget 3
python paper-writing/scripts/review_gate.py paper-writing/examples/case_review_ledger.csv   # 사례 원장으로 시험
```

요구 사항: Python 3.10+, `pandas`·`matplotlib`(coef_plot.py만). 나머지는 표준 라이브러리.

## 주의

- `07_case_study.md`와 `examples/`의 저널명·자료명·사업명·표본 규모는 **예시를 위한 가상 명칭·수치**입니다(실제 저널·자료명이 아님).
- 원자료(마이크로데이터)는 이 레포에 없으며 올리지 않습니다.
- 모의 심사는 예측이며 실제 심사 결과를 보장하지 않습니다.
