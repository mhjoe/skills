# 테마

테마는 `themes/<이름>.yaml` 파일이다. **이 폴더에 파일을 넣으면 바로 `theme: <이름>`으로 쓸 수 있다.**
목록 확인: `python scripts/diagram.py --list-themes`

## 기본 제공 테마

| 테마 | 기본 콘셉트 | 바탕 | 글꼴(제목/본문) | 성격 |
|---|---|---|---|---|
| `research-note` | hand-drawn | 흰색 | Noto Serif KR / Noto Sans KR | 단계별 5색 + 붉은 펜·노란 형광펜. 보고서 요약 도식 기본값 |
| `mono-ink` | hand-drawn | 흰색 | (research-note 상속) | 검정·회색만, 강조는 붉은 펜. 흑백 인쇄용 |
| `clean-corporate` | clean | 흰색 | Pretendard | 파랑 계열, 둥근 모서리. 기관 제출·발표용 |
| `warm-paper` | sketchy | 미색 | Noto Serif KR / Noto Sans KR | 갈색 잉크, 손그림 테두리. 워크숍 노트 |
| `blueprint` | clean | 짙은 청색 | Noto Sans KR | 흰 선, 노랑 강조. 구조·흐름도 |
| `chalkboard` | marker | 짙은 녹색 | Noto Sans KR | 분필 느낌 굵은 선. 강의 자료 |
| `editorial-serif` | clean | 아이보리 | Noto Serif KR / Noto Sans KR | 버건디와 먹색의 지면형 도식. 논문·정책 브리프 |
| `sage-field` | pencil | 연한 세이지 | Noto Serif KR / Noto Sans KR | 연필 선과 자연색. 환경·지역·시스템 관계 |
| `pastel-workshop` | marker | 흰색 | Noto Sans KR | 파스텔 카드와 부드러운 마커. 아이디어 맵 |
| `midnight-tech` | clean | 짙은 네이비 | Noto Sans KR | 청록·라임 신호색. 데이터·디지털 흐름 |
| `civic-contrast` | clean | 흰색 | Noto Sans KR | 높은 명도 대비와 선명한 강조. 공공 발표 |

테마는 색·글꼴·상자 기본형을, 콘셉트는 선 질감·기울기를 정한다. 모든 테마에 `clean`, `hand-drawn`, `sketchy`, `marker`, `pencil`을 별도로 지정할 수 있다. 콘셉트를 바꾸면 배경색이나 글꼴은 그대로다.

선택할 때는 용도와 배경부터 좁힌다. 인쇄 중심이면 `editorial-serif`·`mono-ink`·`research-note`, 회의나 워크숍이면 `pastel-workshop`·`warm-paper`, 환경·지역이면 `sage-field`, 화면 발표면 `civic-contrast`·`midnight-tech`·`blueprint`·`chalkboard`를 우선 보여 준다. 이는 추천이며 사용자가 다른 테마를 지정하면 그대로 따른다.

## 테마 파일의 키

```yaml
name: my-theme
description: 한 줄 설명(--list-themes에 표시)
extends: research-note        # 선택: 상속. 대부분 깊은 병합, hues만 통째로 교체
concept: hand-drawn           # 이 테마의 기본 콘셉트
concept_overrides: {tilt: 2}  # 선택
pens: {hand: {jitter: 0.02}}  # 선택
background: FFFFFF
fonts: {head: Noto Serif KR, body: Noto Sans KR}
sizes: {title: 20, subtitle: 10.5, heading: 9.5, body: 8, small: 7.5, label: 9, stat: 15}   # pt
ink: {title: '000000', text: '111111', text2: '333333', muted: 5E5E5E, line: '333333', guide: 8C9BAB}
accent: {main: B8352A, dark: 932A22, tint: F6E7E5}   # 붉은 펜
highlight: {color: F4D84E, alpha: 55}                 # 형광펜(alpha %)
note: {fill: FBEFB0, shadow: E2D58F, tape: E9E4D4}   # 메모 타일. text/title을 주면 글자색 고정(없으면 바탕 밝기로 자동)
hues:                                                 # 색 묶음. 순서가 c1, c2, … 가 된다
  green: {main: 5F8466, dark: 445F49}                 # main=테두리·채움 기준, dark=그 묶음의 글자색
  navy:  {main: 3D5B7B, dark: 2C4259}
default_hue: navy
box: {line_width: 1.0, shape: rect, shade: 1, pen_border: false}
arrow_head: triangle:sm
```

## 규칙

- **옅은 바탕(shade)은 계산된다.** `main`을 `background`에 7·13·21·30·42% 섞는다. 바탕이 어두운 테마에서는 자동으로 어두운 바탕이 된다.
- **다크 테마에서는 `dark`를 밝은 색으로** 준다. `dark`는 "그 묶음의 글자색"이라는 뜻이다.
- 배지·채운 칩·메모 위의 글자색은 바탕 밝기에 따라 흰색이나 어두운색으로 자동으로 정해진다.
- **글꼴은 PC에 설치된 이름이어야 한다.** 없으면 PowerPoint가 다른 글꼴로 바꿔 보여 준다(빌드 시 경고). 문서를 다른 PC로 보낼 거라면 PNG로 넘기거나 받는 쪽 글꼴을 확인한다.
- 사용자가 색이나 글꼴만 바꾸고 싶다면 새 파일을 만들 필요 없이 명세에 바로 쓴다:
  `theme: {extends: research-note, accent: {main: 1F6FEB}, fonts: {head: Pretendard}}`
