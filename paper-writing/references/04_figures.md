# 04. 도식과 그림

## 원칙
1. **결과 파일 → 스크립트 → 그림.** 손으로 고친 그림은 수치가 바뀌면 틀린다. 그림 스크립트는 결과 파일 경로와 출력 폴더를 인자로 받는다.
2. **그림 하나에 주장 하나.** 사례 Figure 1은 「두 수단의 문항별 방향이 거울상」, Figure 2는 「실천은 사다리가 아니라 유형」.
3. **이론의 묶음을 그림에 표시**한다. 문항 순서를 크기순이 아니라 이론 묶음순(내부 기술 점검 / 양쪽 걸침 / 외부 검증·소통)으로 → 독자가 기대와 결과를 한눈에 대조.
4. **인쇄 호환**: 색 + 마커 모양 이중 부호화, 회색조에서도 구분. 0 기준선, 옅은 격자, 위·오른쪽 축 제거.
5. **PNG(300dpi) + PDF** 둘 다 저장. 저널 규격(해상도, 파일 형식, 컬러 비용)은 투고 전에 확인.
6. **그림 주석**에 모형 사양을 쓴다: 표본 수, 가중 여부, CI 산출식, 통제변수, 묶음 정의.
7. **대체 텍스트(Alt text)**: 그림이 보여 주는 결론을 2~3문장으로(많은 저널에서 필수).
8. 색은 검증된 범주형 팔레트에서(사례: `#2a78d6`, `#eb6834`). Claude Code의 `dataviz` 스킬이 있으면 먼저 읽는다.

## 자주 쓰는 형태
| 목적 | 형태 | 스크립트 |
|---|---|---|
| 여러 처치 × 여러 결과의 추정치 | 점-구간 그림(계열별 색·모양, 이론 묶음 머리글) | [`scripts/coef_plot.py`](../scripts/coef_plot.py) |
| 잠재계층 프로파일 | 계층별 패널의 가로 막대(조건부 응답확률), 점유율 순 | 사례 `make_figures.py` Figure 2 방식 |
| 연구 틀(개념도) | 상자-화살표: 수단 → 경로(역량·조건·신호) → 실천 묶음, 점선 = 검정 못 한 경로 | 필요 시 SVG/draw.io, 본문 그림 수 상한 확인 |

## coef_plot.py 사용 예 (사례 Figure 1 재현)
```bash
python scripts/coef_plot.py results/item_ame.csv figures/Figure1 \
  --series-col iv --keep tech,cert \
  --series-labels "tech=Technical support,cert=Certification support" \
  --est AME_unw --se se_AME_unw \
  --blocks "Internal technical checks:q3,q4,q7;Spanning both:q2,q5;External verification and communication:q1,q6,q8" \
  --labels "q1=Third-party verification,q2=Reliability R&D,q3=Model testing,q4=Data quality management,q5=Security management,q6=Transparency / explainability,q7=Monitoring and risk management,q8=Education and training" \
  --xlabel "Average marginal effect (percentage points) with 95% CI"
```

## 점검
- [ ] 그림 수치가 본문·표와 같은 결과 파일에서 왔는가
- [ ] 회색조 출력에서 계열 구분 가능
- [ ] 범례가 데이터를 가리지 않음(선행 원고: 독립 검수에서야 범례 깨짐 발견)
- [ ] 그림 번호가 본문 첫 인용 순서와 일치
- [ ] Alt text와 주석 작성
