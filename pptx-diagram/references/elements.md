# 디자인 요소 사전 — 사용자가 부르는 이름 → 명세

사용자는 디자인을 자연어로 지정한다("펜 느낌으로", "빨간 펜으로 동그라미", "포스트잇처럼 기울여서").
아래 표에서 해당 요소를 찾아 명세로 옮긴다. 그림 견본은 `examples/previews/gallery_*.png`.

## 1. 세 층으로 나눠 지정한다

| 층 | 바꾸는 것 | 지정 위치 | 예 |
|---|---|---|---|
| **테마**(theme) | 바탕색, 글꼴, 잉크·강조·형광펜 색, 색 묶음(c1~c5) | `theme:` | research-note, warm-paper, blueprint |
| **콘셉트**(concept) | 선의 질감, 기울기, 흔들림 같은 '손맛'의 기본값 | `concept:` / `concept_overrides:` | clean, hand-drawn, sketchy, marker |
| **요소**(element) | 각 도형 하나하나 | `elements:` 안에서 개별 속성 | `pen: marker`, `rotate: -3`, `circle` |

테마와 콘셉트는 서로 독립이다. 예를 들어 `theme: research-note` + `concept: clean`이면 같은 색에 직선만 남는다.
요소에 적은 값은 언제나 콘셉트 기본값보다 우선한다.

## 2. 콘셉트

| concept | 기본 펜 | 메모 기울기 | 형광펜 기울기 | 동그라미 | 어울리는 곳 |
|---|---|---|---|---|---|
| `clean` | clean(직선) | 0° | 0° | 매끈한 타원 | 기관 제출, 정형화된 보고서 |
| `hand-drawn` | hand(살짝 흔들림) | ±1.6° | ±0.6° | 28° 겹쳐 지나감 | 연구 요약 도식(기본) |
| `sketchy` | sketchy(두 번 그음) | ±3° | ±1.2° | 두 바퀴 | 워크숍, 아이디어 노트 |
| `marker` | marker(굵게) | ±2° | ±0.8° | 굵은 선 | 강의, 칠판, 발표 화면 |

`concept_overrides`로 일부만 조정한다(키: `pen tilt highlight_tilt circle_wobble circle_overshoot cap`).

## 3. 펜 스타일(pen style)

선 하나의 질감이다. 화살표·구분선·밑줄·`pen_border` 상자 테두리에 쓰인다.

| pen | 흔들림(cm) | 굵기(pt) | 겹쳐 긋기 | 느낌 |
|---|---|---|---|---|
| `clean` | 0 | 1.0 | 1 | 자로 그은 직선 |
| `hand` | 0.014 | 1.0 | 1 | 펜으로 천천히 그은 선 |
| `sketchy` | 0.03 | 0.8 | 2 | 빠르게 두 번 그은 스케치 |
| `marker` | 0.02 | 2.2 | 1 | 굵은 마커·분필 |
| `pencil` | 0.012 | 0.6 | 2 | 가는 연필 |

- 요소 하나만: `pen: marker`, `width: 1.5`, `dash: true`
- 펜 자체를 고침: `pens: {hand: {jitter: 0.02, width: 1.2}}`(명세 최상위 또는 테마)

## 4. 꾸밈 요소

| 사용자 표현 | 요소 | 핵심 속성 | 쓰는 자리 |
|---|---|---|---|
| 빨간 펜 동그라미, 강조 원 | `circle` | `on: id`, `pad`, `overshoot`, `loops`, `color` | 핵심 매개 변수, 결론 하나 |
| 기울어진 타일, 포스트잇, 메모 | `note` | `rotate`, `tape: true`, `shadow` | 보조 해석, 덧붙이는 말 |
| 형광펜, 노란 줄 | `highlight` 또는 `stat.highlight` | `on: id`, `w`, `band`, `alpha` | 핵심 수치, 핵심 구절 |
| 물결 밑줄, 두 줄 밑줄 | `underline` | `style: wave\|double` | 강조 구절 하나 |
| 단계 번호 사각형 | `badge` | `text`, `hue`, `label`, `shape` | 왼쪽 단계 열 |
| 묶음 괄호(⌴) | `merge` | `from: [...]`, `to` | 여러 결과를 하나로 모을 때 |
| 순환·환류 괄호 | `arrow route: u` | `depth`, `dir`, `color: accent` | 되돌아가는 흐름 |
| 점선 화살표 | `arrow dash: true` | `color: muted` | 직접효과·보조 경로 |
| 그림자 상자 | `box shadow: offset` | `shadow_color` | 최종 산출물 하나 |
| 손그림 테두리 상자 | `box pen_border: true` | `pen` | 스케치 콘셉트 전체 |
| 꼬리표 | `chip` / `box chip:` | `filled` | 유형·분류 표시 |
| 사각 표지 목록 | `bullets` | `marker` | 인터뷰 진술, 요점 |

## 5. 절제 규칙(도식이 산만해지지 않도록)

- **붉은 펜(동그라미·환류·강조 상자)은 한 도식에 한두 곳.** 모든 것을 강조하면 아무것도 강조되지 않는다.
- **형광펜은 수치나 짧은 구절에만**, 한 도식에 세 곳 이하.
- **기울인 메모는 한두 장.** 본 흐름 상자는 기울이지 않는다.
- **색 묶음은 의미 단위(단계·장)마다 하나.** 같은 단계 안에서는 `shade`로 짙기만 바꾼다.
- 상자 안 글은 **한 줄에 들어가게 줄인다.** 빌드 경고의 "줄바꿈 예상"이 나오면 문구를 줄이거나 칸을 넓힌다.
- 요약 도식은 원 보고서보다 **단순하고 작게** 만든다. 같은 계열 도식이면 테마·콘셉트·크기 비율을 맞춘다.
