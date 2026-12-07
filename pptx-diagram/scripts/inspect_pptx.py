"""기존 PPTX 살펴보기 — 디자인을 '따라 만들' 때와 사용자가 손으로 고친 도식을 다시 생성할 때 쓴다.

usage:
  python inspect_pptx.py style 원본.pptx [--slide N]   # 색·글꼴·글자 크기·선 굵기 빈도 → 테마 파일 초안(YAML) 출력
  python inspect_pptx.py text  도식.pptx [--slide N]   # 글 상자별 좌표(cm)와 글 → 사용자 수정 확인용
  python inspect_pptx.py diff  이전.pptx 수정본.pptx    # 두 파일의 글 차이(추가·삭제·변경)
"""
import argparse, collections, re, sys, zipfile

from pptx import Presentation

CM = 360000


def slide_xml(path, n):
    with zipfile.ZipFile(path) as z:
        return z.read(f'ppt/slides/slide{n}.xml').decode('utf-8')


def style(path, n):
    s = slide_xml(path, n)
    prs = Presentation(path)
    print(f'# 슬라이드 크기: {prs.slide_width / CM:.2f} × {prs.slide_height / CM:.2f} cm')
    fills = collections.Counter(re.findall(r'<a:solidFill><a:srgbClr val="(\w{6})"', s))
    lines = collections.Counter(re.findall(r'<a:ln[^>]*>\s*<a:solidFill><a:srgbClr val="(\w{6})"', s))
    fonts = collections.Counter(re.findall(r'<a:(?:latin|ea) typeface="([^"]+)"', s))
    sizes = collections.Counter(int(x) / 100 for x in re.findall(r'<a:rPr[^>]* sz="(\d+)"', s))
    widths = collections.Counter(round(int(x) / 12700, 2) for x in re.findall(r'<a:ln w="(\d+)"', s))
    custom = s.count('<a:custGeom>')
    rot = len(re.findall(r'<a:xfrm rot="', s))
    alpha = collections.Counter(re.findall(r'srgbClr val="(\w{6})"><a:alpha val="(\d+)"', s))
    print('# 색(채움·글자 포함) 빈도:', ', '.join(f'{c}×{k}' for c, k in fills.most_common(24)))
    print('# 선 색:', ', '.join(f'{c}×{k}' for c, k in lines.most_common(10)))
    print('# 글꼴:', ', '.join(f'{f}×{k}' for f, k in fonts.most_common()))
    print('# 글자 크기(pt):', ', '.join(f'{z:g}×{k}' for z, k in sorted(sizes.items())))
    print('# 선 굵기(pt):', ', '.join(f'{w:g}×{k}' for w, k in sorted(widths.items())))
    print(f'# 자유곡선(손그림 선일 가능성) {custom}개, 회전된 도형 {rot}개, 반투명 채움 {dict(alpha)}')
    print('\n# ↓ 테마 초안 — 색 역할(어느 색이 어느 단계·강조인지)은 그림을 보고 직접 배정할 것')
    top = [c for c, _ in fills.most_common(40) if c not in ('FFFFFF', '000000')]
    fl = list(fonts)
    head = next((f for f in fl if 'serif' in f.lower() and 'sans' not in f.lower()), fl[0] if fl else 'Noto Serif KR')
    body = next((f for f in fl if f != head), head)
    base = re.split(r'[\/]', path)[-1]
    print(f'''name: from-{re.sub(r"[^A-Za-z0-9]+", "-", base)[:20].strip("-").lower() or "pptx"}
description: {base} 에서 추출
extends: research-note
fonts: {{head: {head}, body: {body}}}
# 후보 색: {' '.join(top[:16])}
hues:
  c1: {{main: {top[0] if top else '3D5B7B'}, dark: {top[1] if len(top) > 1 else '2C4259'}}}''')


def texts(path, n=None):
    prs = Presentation(path)
    out = []
    for i, sl in enumerate(prs.slides, 1):
        if n and i != n:
            continue
        for sh in sl.shapes:
            if sh.has_text_frame and sh.text_frame.text.strip():
                out.append((i, round(sh.left / CM, 2), round(sh.top / CM, 2), round(sh.width / CM, 2),
                            sh.text_frame.text.replace('\n', ' / ')))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['style', 'text', 'diff'])
    ap.add_argument('files', nargs='+')
    ap.add_argument('--slide', type=int, default=None)
    a = ap.parse_args()
    for st in (sys.stdout, sys.stderr):
        if hasattr(st, 'reconfigure'):
            st.reconfigure(encoding='utf-8')
    if a.mode == 'style':
        style(a.files[0], a.slide or 1)
    elif a.mode == 'text':
        for r in texts(a.files[0], a.slide):
            print(f'[s{r[0]}] x={r[1]:<6} y={r[2]:<6} w={r[3]:<6} | {r[4]}')
    else:
        old = collections.Counter(r[4] for r in texts(a.files[0], a.slide))
        new = collections.Counter(r[4] for r in texts(a.files[1], a.slide))
        gone, added = old - new, new - old
        print(f'삭제·변경 전 {sum(gone.values())}건 / 추가·변경 후 {sum(added.values())}건')
        for t in gone:
            print('  -', t)
        for t in added:
            print('  +', t)


if __name__ == '__main__':
    main()
