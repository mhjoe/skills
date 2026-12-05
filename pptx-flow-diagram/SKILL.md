---
name: pptx-flow-diagram
description: >-
  연구 흐름도·추진체계도·분석 절차도 같은 '단계 × 내용 × 산출' 도식을 PPT 슬라이드에 도형으로
  그린다. 내용은 JSON 명세로 고정하고, 디자인은 프리셋(editorial·hand-annotated·sketchbook)과
  장식 요소 스위치(펜 선, 기울어진 번호 타일, 빨간 펜 동그라미, 형광펜, 메모지, 마스킹테이프,
  도장, 펜 밑줄, 체크 글머리, 모눈 바탕, 어긋난 그림자, 장별 색)로 켜고 끈다. 사용 시점: 사용자가
  "연구흐름도를 도식화해줘", "이 장표를 그림으로 정리해줘", "연구설계를 한 장으로", "도식을 사람이
  손댄 느낌으로", "AI 티 안 나게 도식 디자인", "같은 내용으로 디자인만 바꿔서 새 장표" 같은 요청을
  할 때. 기존 .pptx에 슬라이드를 원하는 위치로 끼워 넣을 수 있고, 새 덱(A4 세로)도 만든다.
---

# PPT 연구흐름도 도식화

보고서·연구계획의 흐름을 **세 열(단계 | 연구 내용과 방법 | 주요 산출)** 한 장으로 그린다.
핵심은 **내용과 디자인의 분리**다. 내용은 JSON 명세에 고정하고, 디자인은 프리셋과 장식 스위치로만
바꾼다. 그래서 "내용은 그대로, 디자인만 바꿔 새 장표로"가 명세 한 줄 수정으로 끝난다.

## 언제 쓰나
- 연구설계·연구흐름·추진절차를 도형과 화살표로 한 장에 정리할 때
- 이미 만든 도식을 같은 내용으로 다른 분위기(정제된 보고서형 ↔ 손으로 다듬은 형)로 다시 그릴 때
- 특정 장(章)만 더 자세히 펼쳐 그리고 싶을 때(장마다 블록을 더 쌓으면 된다)

쓰지 않는 경우: 숫자 차트(→ 네이티브 차트), 자유 배치 다이어그램(조직도·네트워크), 16:9 가로
슬라이드에 행이 5개를 넘는 흐름(세로 공간이 모자란다. 행을 줄이거나 A4 세로 덱을 쓴다).

## 작업 순서

### 1. 내용부터 확정한다 (디자인보다 먼저)
- 원자료(보고서 본문, 결과표)에서 **수치·표본·기준값을 직접 확인**해 명세에 넣는다. 기억이나
  요약본의 숫자를 쓰지 않는다. 출처가 다른 수치는 무엇에서 왔는지 사용자에게 밝힌다.
- 장(행)마다 "무엇을 했나(내용)"와 "무엇이 나왔나(산출)"를 나눈다. 빈약한 장은 원자료의
  결과 절·소결·결론에서 **결과 수치, 경로, 한계**를 더 가져와 블록을 늘린다.
- 공개 저장소에 예시를 남길 때는 기관·사업명·수치를 가상 값으로 바꾼다.

### 2. JSON 명세를 쓴다
`examples/research_flow.example.json`을 복사해 고친다. 블록 종류와 필드는
[`references/spec.md`](references/spec.md). 요점:
- `rows[]` 한 개 = 한 장(章). `content[]`는 가운데 열에 위→아래로 쌓이고, `output[]`은 오른쪽 열.
- 나란한 두 분석은 `columns`로 묶고 `join: "bracket"`이면 아래에서 묶음괄호로 모인다.
- 오른쪽 블록을 가운데 특정 블록 높이에 맞추려면 가운데 블록에 `id`, 오른쪽 블록에 `at`.
- 한 줄은 **열 폭에 맞게 짧게** 쓴다(가운데 열 상자는 한 줄 약 14~16자, 오른쪽 열은 약 16자).
  빌더가 넘칠 것 같은 줄을 `[넘침 위험]`으로 알려 준다.

### 3. 디자인을 고른다
| 프리셋 | 느낌 | 켜지는 장식 |
|---|---|---|
| `editorial` | 흑백 보고서, 인주색 강조 하나 | 없음 |
| `hand-annotated` | 연구자가 펜·형광펜으로 손본 원고 | pen_stroke, tilted_tile, chapter_colors, red_pen_circle, highlighter, sticky_note |
| `sketchbook` | 작업 노트, 워크숍 자료 | offset_shadow 외 전부 |

장식은 개별로 켜고 끈다: 명세의 `style.decor` 또는 `--on`/`--off`. 각 요소의 쓰임과 남용 한도는
[`references/decor.md`](references/decor.md). 테두리 흔들림은 `style.wobble`(0=직선, 기본 0.35),
화살표 흔들림은 `style.line_wobble`로 조절한다. **사용자가 "너무 흔들린다"고 하면 wobble을 0으로**.

### 4. 빌드한다
```bash
python scripts/build_flow.py spec.json --out out.pptx                       # 새 덱(A4 세로)
python scripts/build_flow.py spec.json --deck 원본.pptx --out out.pptx --position 3   # 3쪽에 끼워 넣기
python scripts/build_flow.py spec.json --out out.pptx --preset editorial --on highlighter
python scripts/build_flow.py --list-decor                                    # 프리셋별 장식 목록
```
- 쪽 아래로 넘치면 행 간격을 22→18→14→12pt로 줄여 다시 그린다. 그래도 넘치면 `[넘침]` 경고.
  이때는 줄을 줄이거나 블록을 합친다(글자 크기를 8pt 아래로 내리지 않는다).
- 원본 덱은 덮어쓰지 않는다. `--out`은 새 파일로 하고, 사용자의 버전 규칙(예: docu-git)에 맞춰 이름 짓는다.
- 글꼴 기본값은 `Noto Serif CJK KR`(제목)·`Noto Sans CJK KR`(본문). 덱에 쓰인 글꼴로 맞추려면
  `style.fonts`를 바꾼다.

### 5. 렌더링해서 눈으로 점검한다 (필수)
```bash
python scripts/render.py out.pptx --slide 3 --out check.png
python scripts/render.py out.pptx --slide 3 --out zoom.png --crop 100,300,400,420   # pt 영역 확대
```
점검 목록은 [`references/design-rules.md`](references/design-rules.md)의 "QA" 절. 특히:
글자 넘침, 형광펜이 아랫줄을 덮는지, 메모지·도장이 다른 글자를 가리는지, 아래 여백(20pt 이상).
첫 렌더에서 문제가 한두 개는 나온다. 고친 뒤 해당 영역만 다시 확대해 본다.

### 6. 보고한다
무엇을 그렸는지, 어떤 장식을 켰는지, 내용 수치의 출처, 점검 결과를 짧게 알린다.
테두리를 자유형 도형으로 그렸다면 "크기를 바꾸면 테두리는 따라 늘지 않는다"는 점을 알린다.

## 스크립트
| 파일 | 역할 |
|---|---|
| `scripts/build_flow.py` | 명세 → 슬라이드. 프리셋·장식 해석, 자동 배치, 쪽 넘침 재시도, 글자 넘침 경고 |
| `scripts/render.py` | 슬라이드 PNG 렌더(PowerPoint COM 우선, LibreOffice 대체), pt 영역 확대 |
| `examples/research_flow.example.json` | 모든 블록 종류를 쓴 가상 예시 명세 |

의존성: `python-pptx`, `lxml`, (렌더 점검) PowerPoint 또는 LibreOffice + `PyMuPDF`, `Pillow`.

## 함정 (실제로 겪은 것)
- **PowerPoint의 '스케치' 선 스타일(`ask:lineSketchStyleProps`)은 쓰지 않는다.** PowerPoint가
  저장은 하지만 이미지 내보내기와 구버전 Office에서 직선으로 그린다. 손그림 선은 자유형 도형으로
  직접 그린다(`pen_stroke`). 이 테두리는 상자와 그룹으로 묶여 함께 움직인다.
- 상자 크기를 PowerPoint에서 바꾸면 자유형 테두리는 따라 늘지 않는다. 배치를 바꿀 땐 명세를
  고쳐 다시 빌드한다.
- Windows에서 한글·괄호가 든 경로를 Git Bash 경유 파이썬에 넘기면 파일을 못 찾을 때가 있다.
  작업 폴더(영문 경로)로 복사해 빌드한 뒤 결과만 원래 위치로 복사한다.
- PowerShell `Copy-Item "원본" -LiteralPath "대상"`은 **`-LiteralPath`가 원본 자리**라 방향이
  뒤집힌다. 한글 경로 복사는 `[System.IO.File]::Copy(src, dst, $true)`를 쓴다.
- 덮어쓰기 전에는 대상 파일이 내가 읽은 뒤 바뀌지 않았는지(해시·수정 시각) 확인한다.
