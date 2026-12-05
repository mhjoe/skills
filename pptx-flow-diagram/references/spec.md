# 명세(JSON) 형식

```jsonc
{
  "title": "연구 흐름도",
  "subtitle": "…연구",                     // 생략 가능
  "lanes": {"stage": "단계", "content": "연구 내용과 방법", "output": "주요 산출"},
  "page": {"margin": 34, "output_ratio": 0.275},   // 생략 가능. 오른쪽 열 폭 비율
  "style": {
    "preset": "hand-annotated",            // editorial | hand-annotated | sketchbook
    "decor": {"sticky_note": false},       // 프리셋 위에 덮어쓰기 (decor.md)
    "wobble": 0.35,                        // 상자 테두리 흔들림. 0 = 직선, 1 = 뚜렷한 손그림
    "line_wobble": 0.6,                    // 화살표·구분선 흔들림. 0 = 직선
    "accent": "B8352A",                    // 강조색(빨간 펜·핵심 산출)
    "fonts": {"heading": "Noto Serif CJK KR", "body": "Noto Sans CJK KR"}
  },
  "rows": [ … ],
  "legend": true,                          // 쓰인 요소만 범례에 표시(환류는 강조 고리가 있을 때)
  "footnote": "※ …"                        // 생략 가능
}
```

## rows[]

```jsonc
{"num": 3, "label": ["실증", "분석"], "color": "terracotta",   // color 생략 시 순서대로 기본 색
 "content": [ 블록… ], "output": [ 블록… ]}
```
기본 장 색: sage `5F8466`, ochre `B07F26`, terracotta `B4553A`, slate `3D5B7B`, plum `76587E`,
teal `4F7C82`, umber `8A6D3B`. 이름이나 6자리 hex를 쓴다(`#` 없이).

행과 행 사이에는 가운데 열 아래에서 다음 행으로 화살표가 자동으로 그려진다. 마지막 블록이
`columns`(join=bracket)이면 화살표 대신 묶음괄호가 다음 행으로 이어진다.

## 가운데 열 블록 (`content`)

| type | 필드 | 모양 |
|---|---|---|
| `box` | `title`, `lines[]`, `kind`(`process`·`output`·`key`), `circle`(빨간 펜) | 상자. 3줄 이상이면 위 정렬 |
| `columns` | `items[]`(블록 또는 블록 배열), `join`(`bracket`·`none`), `gap` | 나란한 열. 각 열 첫 상자는 높이를 맞춤 |
| `mediation` | `caption`, `x`, `m`, `y`, `notes[]`({text, bold, highlight}), `circle_m` | 매개모형 삼각형, 직접경로 점선 |
| `list` | `caption`, `items[]`(문자열 또는 줄 배열) | 글머리 목록(check_bullets면 체크) |
| `bar` | `title`, `lines[]` | 왼쪽 제목 + 오른쪽 1~2줄 가로 막대(통합 해석 등) |
| `pipeline` | `steps[]`({lines[2], kind}), `loop`({from, to, label, accent}), `node_w` | 가로 절차 노드 + 되돌림 고리 |
| `stages` | `steps[]`([단계, 부제]), `loop`({label, accent}) | 단계 상자(옅은 색이 점점 진해짐) + 환류 고리 |
| `caption` | `lines[]` | 회색 설명 |
| `labeled` | `label`, `lines[]` | 왼쪽 라벨 + 내용 |
| `divider` | – | 점선 구분 |
| `frame` | `blocks[]`, `name` | 안쪽 블록을 테두리로 묶음(세부 절차) |

모든 블록에 `id`를 달 수 있다(오른쪽 열 `at`으로 높이 맞춤).

`kind`: `process`=분석·검증 절차(장 색 옅은 바탕), `output`=중간 산출(흰 바탕+먹선),
`key`=핵심 산출(강조색).

## 오른쪽 열 블록 (`output`)

| type | 필드 | 모양 |
|---|---|---|
| `heading` | `title`, `lines[]`, `highlight`, `underline` | 제목 + 설명 |
| `stats` | `items[]`({value, label, highlight}), `cols` | 큰 숫자 격자 |
| `keybox` | `eyebrow`, `value`, `lines[]`, `stamp` | 핵심 산출 상자(washi_tape·stamp·offset_shadow 대상) |
| `accentbox` | `title`, `lines[]` | 강조색 테두리 상자 |
| `note` | `title`, `lines[]` | sticky_note가 켜지면 기울어진 메모지, 꺼지면 회색 글 |
| `spacer` | `h` | 빈칸 |

공통: `at`(가운데 블록 id의 높이에서 시작), `space_after`(기본 12).

## 분량 기준 (A4 세로)
- 행 5개, 가운데 열 블록 합계 약 18개가 한 쪽에 들어간다.
- 가운데 열 상자 한 줄 ≈ 14~16자(8~8.5pt), 반폭(`columns` 2열) ≈ 14자, 오른쪽 열 ≈ 16자.
- 넘치면 빌더가 행 간격부터 줄이고, 그래도 넘치면 경고한다.
