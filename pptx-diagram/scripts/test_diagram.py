"""회귀 점검: 예제 명세를 모든 테마·콘셉트로 빌드해 오류·색 경고가 없는지 확인한다(PNG는 만들지 않음).
usage: uv run --python 3.12 --with python-pptx --with pyyaml python test_diagram.py"""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diagram as D

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
ex = os.path.join(os.path.dirname(D.HERE), 'examples')
td = tempfile.mkdtemp()
fail = 0
for name in sorted(f for f in os.listdir(ex) if f.endswith('.yaml')):
    spec0 = D.load_data(os.path.join(ex, name))
    for theme in D.list_themes():
        for concept in [None] + list(D.CONCEPTS):
            spec = dict(spec0, theme=theme)
            if concept:
                spec['concept'] = concept
            d = D.Diagram(spec, ex)
            d.check_fonts = lambda: None          # 글꼴 설치 여부는 PC마다 달라 제외
            d.build(); d.save(os.path.join(td, 'x.pptx'))
            bad = [w for w in d.warnings if '색' in w or 'pen' in w]
            if bad:
                fail += 1; print('FAIL', name, theme, concept, bad[:3])
    print('ok', name)
# 앵커·색 해석 단위 점검
d = D.Diagram({'theme': 'research-note', 'elements': []})
assert d.color('c4') == '3D5B7B' and d.color('c4.dark') == '2C4259'
assert d.color('c4.shade0') == 'F1F4F6', d.color('c4.shade0')      # 연구 흐름도의 실제 바탕색과 일치
assert d.color('#abcdef') == 'ABCDEF' and d.color('accent') == 'B8352A'
d.ids['A'] = (1, 2, 4, 2)
assert d.anchor('A.right@0.25') == (5, 2.5) and d.anchor('A.bottom+0.5,0.1') == (3.5, 4.1)
print('FAILED' if fail else 'ALL OK')
sys.exit(1 if fail else 0)
