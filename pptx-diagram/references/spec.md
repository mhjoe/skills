# 명세(spec) 레퍼런스

명세는 YAML(또는 JSON) 파일 하나다. 단위는 **cm**, 원점은 **왼쪽 위**.
요소는 적힌 순서대로 그려지며, 뒤에 적힌 요소가 위에 놓인다(형광펜 `on:`만 예외).

```yaml
page: {width: 21, height: 10.25}   # 또는 a4-portrait | a4-landscape | a4-half | 16:9 | 4:3 | square
theme: research-note               # 테마 이름 / 테마 파일 경로 / {extends: 이름, ...덮어쓸 값}
concept: hand-drawn                # clean | hand-drawn | sketchy | marker | pencil (생략하면 테마 기본값)
concept_overrides: {tilt: 2.5}     # 콘셉트 값 일부만 바꾸기
pens: {hand: {jitter: 0.02}}       # 펜 질감 일부만 바꾸기
seed: 7                            # 손그림 흔들림의 난수 씨앗. 바꾸면 선 모양만 달라진다
elements: [...]
```

## 색 지정

어느 속성이든 색 자리에는 다음을 쓸 수 있다.

| 표기 | 뜻 |
|---|---|
| `c1` ~ `c5` (또는 숫자 `1`~`5`) | 테마 `hues`의 순번. **테마를 바꿔도 깨지지 않으므로 기본으로 이것을 쓴다** |
| `c4.dark` / `c4.main` | 그 색 묶음의 진한 글자색 / 주색(테두리) |
| `c4.shade0` ~ `c4.shade4` | 주색을 바탕색에 섞은 옅은 바탕(0이 가장 옅음) |
| `hue`, `hue.dark` … | 테마의 기본 색 묶음(`default_hue`) |
| `navy`, `rust.dark` … | 테마 고유 이름. 그 테마에서만 통한다(다른 테마면 기본색으로 대체되고 경고) |
| `text` `text2` `muted` `title` `line` `guide` | 잉크(글자·선) |
| `accent` `accent.dark` `accent.tint` | 붉은 펜(강조) |
| `highlight` `note` `background` `white` | 형광펜 / 메모 타일 / 바탕 / 흰색 |
| `#B8352A` 또는 `B8352A` | 직접 지정 |

## 인라인 글자 서식

모든 글 속성에서 `{태그|글}`로 일부만 서식을 바꾼다. 태그는 쉼표로 겹친다.

- `{b|굵게}`, `{n|굵게 해제}`, `{i|기울임}`
- `{accent|붉게}`, `{muted|흐리게}`, `{c4.dark|색}`, `{#2563EB|직접색}`
- `{head|제목 글꼴}`, `{s9|9pt}`
- 예: `'{muted|중점}  {b,c4.dark|참여 확대 · 접근성}'`

## 앵커(화살표 끝점)

`id.side` 꼴. side = `left right top bottom center tl tr bl br`.

- `P.right@0.3`: 오른쪽 변의 위에서 30% 지점(top/bottom이면 왼쪽에서 30%).
- `P.bottom+0.2,-0.1`: 그 점에서 x +0.2, y −0.1cm.
- `[12.5, 6.0]`: 좌표를 바로 지정.

앵커로 쓰려면 그 요소가 **먼저** 정의돼 있어야 한다.
YAML 한 줄 표기(`{...}`) 안에서는 쉼표가 구분자이므로, 오프셋이 있는 앵커는 따옴표로 감싼다.

## 요소 목록

공통으로 `id`를 줄 수 있다. id가 있으면 앵커·`on:` 대상이 된다.

### title — 제목·부제·머리 구분선
`text`, `subtitle`, `y`(0.55), `size`, `align`(c|l), `rule`(true), `rule_y`, `margin`(1.2), `pen`

### text — 글 상자
`x y w h`, `text`(줄바꿈 `\n`) 또는 `lines: [...]`, `style`(body|small|heading|label), `size`, `bold`,
`color`, `align`(l|c|r), `anchor`(t|m|b), `spacing`(줄 간격 배수), `rotate`, `check`(false면 넘침 검사 생략)
- `style: label`: 왼쪽 구분 열 라벨(제목체·굵게·기본색 dark).

### box — 상자
`x y w h`, `hue`, `shade`(0~4), `fill`(색|none), `border`(none 또는 `{color, width, dash}`), `shape`(rect|round),
`shadow`(none|offset|숫자cm), `pen_border`(true면 테두리를 펜 선으로), `rotate`
- 글: `title`, `subtitle`(제목 옆 흐린 글), `body`(줄 목록), `chip`(바닥의 작은 꼬리표), `divider`(제목 아래 점선)
- 배치: `layout`
  - `stack`(제목 위·본문 아래, 기본)
  - `side`(제목 왼쪽·본문 오른쪽, `title_width`)
  - `center`(가운데 한 덩어리)
- 정렬: `align`, `title_align`
- 크기·색: `padding`(0.3), `title_size`, `body_size`, `title_color`, `body_color`, `spacing`

### flow — 같은 크기 상자를 늘어놓고 화살표로 잇기(배치 도우미)
- 자리와 방향: `x y w h`, `gap`(상자 사이), `direction`(h|v)
- 상자: `items: [box 명세…]`. 좌표는 자동으로 정해진다.
- 공통 속성: flow에 적은 box 속성(`hue`, `divider`, `layout`, `fill`, `border`, `title_color` …)은 모든 상자에 적용되고, 항목 쪽 값이 우선한다.
- 단계별 짙기: `shades: [0, 2, 3]`
- 연결선: `links: [{화살표 속성}, …]`. 상자 사이 개수만큼 쓰고, `{none: true}`이면 연결하지 않는다.
  - 라벨이 두 줄 목록이면 화살표 위·아래에 나눠 붙는다(`label_side: split`).
- 이름: 항목에 id가 없으면 `<flow id>-1`, `-2` …

### arrow — 화살표(손그림 펜)
- 끝점과 경로: `from`, `to`(앵커), `route`, `depth`, `dir`(u의 방향), `via: [[x,y], …]`
  - `straight`: 직선
  - `hv`: 가로 먼저 꺾기
  - `vh`: 세로 먼저 꺾기
  - `u`: 괄호 모양 순환·환류. `depth`, `dir`(down|up|left|right)
  - `via`: 꺾이는 점을 직접 지정
- 선: `color`(line), `width`, `pen`, `dash`
- 머리: `head`(triangle|stealth|arrow|oval, 뒤에 `:sm|:med|:lg`), `ends`(end|start|both|none), `gap`(상자와 띄우는 거리, 0.06)
- 라벨: `label`(글 또는 줄 목록), `label_side`(above|below|left|right|split), `label_color`, `label_size`, `label_bold`, `label_width`

### merge — 여러 상자를 묶어 하나의 화살표로(⌴ 괄호)
`from: [앵커, …]`, `to: 앵커`, `depth`(0.3), `color`, `pen`

### badge — 단계 번호 사각형 + 아래 라벨
`x y`, `text`, `hue`, `size`(0.95), `shape`(rect|round|circle), `rotate`(생략 시 콘셉트 기울기의 일부), `label`(줄바꿈 `\n`), `label_width`

### chip — 작은 꼬리표·용어 상자
`x y w h`, `text`, `hue`, `filled`(true면 주색으로 채움), `fill`, `shape`, `size`

### stat — 큰 수치 + 설명
`x y w`, `value`, `label`, `size`, `color`, `highlight`(true면 수치 아래 형광펜), `highlight_color`

### bullets — 사각 표지 목록
`x y w`, `items: [글 | 줄 목록]`, `marker`(표지 색, accent), `size`, `gap`

### rule — 가로 구분선
`y`, `x`(1.2), `x2`(page−1.2), `color`, `width`, `pen`, `dash`

### 꾸밈 요소 (자세한 쓰임은 elements.md)
- **note**: 기울어진 메모 타일
  - 자리와 기울기: `x y w h`, `rotate`
  - 글: `title`, `body`, `title_color`, `body_color`
  - 꾸밈: `tape`, `shadow`(true), `fill`, `border`
- **circle**: 붉은 펜 동그라미
  - 대상: `on: id` 또는 `x y w h`
  - 모양: `pad`, `wobble`, `overshoot`(도), `loops`, `start`(도)
  - 선: `color`(accent), `width`
- **highlight**: 형광펜
  - 대상: `on: id`. 그 요소 바로 아래 층에 깔리고, 글 요소면 첫 줄 높이 기준이다.
  - 자리와 모양: `x y w h`, `band`(아래쪽 비율 0.45), `color`, `alpha`, `rotate`, `behind`
- **underline**: 밑줄
  - 대상: `on: id` 또는 `x y w`
  - 모양: `style`(straight|wave|double), `color`, `width`, `amp`, `period`, `offset`

## 출력과 경고

- 빌드하면 줄바꿈이 예상되는 글, 상자 높이를 넘는 글, 테마에 없는 색 이름, 설치되지 않은 글꼴을 경고한다.
- 글 폭은 한글 0.92em 기준의 **추정치**다. 최종 판단은 `--png`로 만든 미리보기를 눈으로 보고 한다.
