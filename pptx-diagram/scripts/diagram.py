"""pptx-diagram — YAML/JSON 명세를 손그림 느낌(또는 깔끔한) 도식 1장짜리 PPTX로 그린다.

usage:
  uv run --python 3.12 --with python-pptx --with pyyaml --with fonttools python diagram.py spec.yaml -o out.pptx [--png]
  python diagram.py --list-themes

명세 구조와 요소 목록은 ../references/spec.md, 테마는 ../themes/*.yaml, 디자인 요소 해설은 ../references/elements.md.
좌표 단위는 cm, 원점은 왼쪽 위.
"""
import argparse, copy, json, math, os, random, re, sys

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
THEME_DIR = os.path.join(os.path.dirname(HERE), 'themes')
CM = 360000
PT_CM = 2.54 / 72

PAGES = {  # cm
    'a4-portrait': (21.0, 29.7), 'a4-landscape': (29.7, 21.0), 'a4-half': (21.0, 14.85),
    '16:9': (33.867, 19.05), '4:3': (25.4, 19.05), 'square': (20.0, 20.0),
}

# 콘셉트 = 펜·기울기·흔들림의 기본값 묶음. 테마나 명세의 concept_overrides로 일부만 바꿀 수 있다.
CONCEPTS = {
    'clean':      {'pen': 'clean', 'tilt': 0.0, 'highlight_tilt': 0.0, 'circle_wobble': 0.0, 'circle_overshoot': 0,
                   'cap': 'flat'},
    'hand-drawn': {'pen': 'hand', 'tilt': 1.6, 'highlight_tilt': 0.6, 'circle_wobble': 0.05, 'circle_overshoot': 28,
                   'cap': 'rnd'},
    'sketchy':    {'pen': 'sketchy', 'tilt': 3.0, 'highlight_tilt': 1.2, 'circle_wobble': 0.09, 'circle_overshoot': 45,
                   'cap': 'rnd'},
    'marker':     {'pen': 'marker', 'tilt': 2.0, 'highlight_tilt': 0.8, 'circle_wobble': 0.06, 'circle_overshoot': 30,
                   'cap': 'rnd'},
    'pencil':     {'pen': 'pencil', 'tilt': 1.1, 'highlight_tilt': 0.4, 'circle_wobble': 0.035, 'circle_overshoot': 18,
                   'cap': 'rnd'},
}
# 펜 = 선 하나의 질감. jitter(cm)=흔들림 폭, wave=굽이 주기(cm), strokes=겹쳐 긋는 횟수, width=기본 굵기(pt)
PENS = {
    'clean':   {'jitter': 0.0,   'wave': 1.0, 'strokes': 1, 'width': 1.0},
    'hand':    {'jitter': 0.014, 'wave': 0.9, 'strokes': 1, 'width': 1.0},
    'sketchy': {'jitter': 0.03,  'wave': 0.7, 'strokes': 2, 'width': 0.8},
    'marker':  {'jitter': 0.02,  'wave': 1.2, 'strokes': 1, 'width': 2.2},
    'pencil':  {'jitter': 0.012, 'wave': 0.6, 'strokes': 2, 'width': 0.6},
}
SHADES = [0.07, 0.13, 0.21, 0.30, 0.42]   # 옅은 바탕(0) → 짙은 바탕(4): 주색이 섞이는 비율


# ----------------------------------------------------------------- 공통 유틸
def deep_merge(a, b):
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out


def load_data(path):
    with open(path, encoding='utf-8') as f:
        txt = f.read()
    if path.lower().endswith('.json'):
        return json.loads(txt)
    import yaml
    return _fix_keys(yaml.safe_load(txt))


def _fix_keys(o):
    """YAML 1.1은 'on:'을 True로 읽는다 → 'on'으로 되돌림"""
    if isinstance(o, dict):
        return {('on' if k is True else 'off' if k is False else k): _fix_keys(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_fix_keys(v) for v in o]
    return o


def list_themes():
    return sorted(f[:-5] for f in os.listdir(THEME_DIR) if f.endswith('.yaml'))


def load_theme(ref, base_dir='.'):
    """ref: 테마 이름 / 테마 파일 경로 / {extends: 이름, ...덮어쓸 값} 사전"""
    if isinstance(ref, dict):
        return _extend(load_theme(ref.get('extends', 'research-note'), base_dir), ref)
    cand = [os.path.join(base_dir, ref), ref, os.path.join(THEME_DIR, ref + '.yaml')]
    path = next((c for c in cand if os.path.isfile(c)), None)
    if path is None:
        sys.exit(f'테마를 찾을 수 없음: {ref} (사용 가능: {", ".join(list_themes())})')
    t = load_data(path)
    if t.get('extends'):
        return _extend(load_theme(t['extends'], os.path.dirname(path)), t)
    return t


def _extend(parent, child):
    """상속: 대부분은 깊은 병합, hues(색 묶음)는 자식이 주면 통째로 교체"""
    child = {k: v for k, v in child.items() if k != 'extends'}
    out = deep_merge(parent, child)
    if 'hues' in child:
        out['hues'] = copy.deepcopy(child['hues'])
        if 'default_hue' not in child:
            out['default_hue'] = next(iter(child['hues']))
    return out


def hexclean(h):
    return str(h).lstrip('#').upper()


def luminance(h):
    h = hexclean(h)
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def mix(c1, c2, t):
    """c1을 t 비율로 c2에 섞음 (t=0 → c2)"""
    a, b = hexclean(c1), hexclean(c2)
    v = [round(int(a[i:i + 2], 16) * t + int(b[i:i + 2], 16) * (1 - t)) for i in (0, 2, 4)]
    return ''.join(f'{x:02X}' for x in v)


# ----------------------------------------------------------------- 렌더러
class Diagram:
    def __init__(self, spec, base_dir='.'):
        self.spec = spec
        self.T = load_theme(spec.get('theme', 'research-note'), base_dir)
        self.concept_name = spec.get('concept') or self.T.get('concept', 'hand-drawn')
        if self.concept_name not in CONCEPTS:
            sys.exit(f'알 수 없는 concept: {self.concept_name} (가능: {", ".join(CONCEPTS)})')
        self.C = deep_merge(deep_merge(CONCEPTS[self.concept_name], self.T.get('concept_overrides', {})),
                            spec.get('concept_overrides', {}))
        self.pens = deep_merge(PENS, self.T.get('pens', {}))
        self.pens = deep_merge(self.pens, spec.get('pens', {}))
        self.rng = random.Random(spec.get('seed', 7))
        pg = spec.get('page', 'a4-half')
        if isinstance(pg, str):
            self.W, self.H = PAGES[pg]
        else:
            self.W, self.H = float(pg['width']), float(pg['height'])
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Emu(int(self.W * CM)), Emu(int(self.H * CM))
        self.slide = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        self.sh = self.slide.shapes
        self.ids = {}        # id -> (x, y, w, h)
        self.first_el = {}   # id -> 그 요소의 첫 도형 XML (형광펜을 그 뒤에 깔 때 사용)
        self.line_h = {}     # text 요소 id -> 첫 줄 높이(cm)
        self.warnings = []
        bg = self.T.get('background')
        if bg and hexclean(bg) != 'FFFFFF':
            f = self.slide.background.fill; f.solid(); f.fore_color.rgb = RGBColor.from_string(hexclean(bg))

    # ---------- 색
    def color(self, name, default='text'):
        """'text','muted','accent','accent.tint','navy','navy.dark','navy.shade2','#AABBCC','AABBCC'"""
        name = default if name is None else str(name)
        T = self.T
        if re.fullmatch(r'#?[0-9A-Fa-f]{6}', name):
            return hexclean(name)
        base, _, part = name.partition('.')
        ink = T.get('ink', {})
        if base in ink and not part:
            return hexclean(ink[base])
        if base == 'accent':
            a = T['accent']
            return hexclean(a.get(part or 'main') or a['main'])
        if base == 'highlight':
            return hexclean(T['highlight']['color'])
        if base == 'note':
            return hexclean(T['note'].get(part or 'fill'))
        if base == 'background' or base == 'paper':
            return hexclean(T.get('background', 'FFFFFF'))
        if base == 'white':
            return 'FFFFFF'
        hues = T.get('hues', {})
        base = self.hue_name(base)
        if base in hues:
            h = hues[base]
            if not part or part == 'main':
                return hexclean(h['main'])
            if part == 'dark':
                return hexclean(h.get('dark', h['main']))
            m = re.fullmatch(r'shade(\d)', part)
            if m:
                return mix(h['main'], T.get('background', 'FFFFFF'), SHADES[min(int(m.group(1)), 4)])
            if part == 'tint':
                return mix(h['main'], T.get('background', 'FFFFFF'), SHADES[1])
        self.warn(f'알 수 없는 색 이름 "{name}" → 본문색 사용')
        return hexclean(ink.get('text', '111111'))

    def on_color(self, fill):
        """fill 위에 얹을 글자색: 밝은 바탕엔 어두운 글자, 어두운 바탕엔 흰 글자"""
        if luminance(fill) < 0.55:
            return 'FFFFFF'
        bg = hexclean(self.T.get('background', 'FFFFFF'))
        return bg if luminance(bg) < 0.4 else hexclean(self.T.get('ink', {}).get('text', '111111'))

    def hue_name(self, h):
        """색 묶음 이름 해석: 'hue'=기본색, 'c1'~'c9' 또는 정수 = 테마 hues의 순번(어느 테마에서나 통함),
        그 밖의 이름은 테마에 있으면 그대로, 없으면 기본색으로 대체(경고 1회)"""
        hues = list(self.T.get('hues', {}))
        h = str(h)
        if h == 'hue':
            return self.T.get('default_hue') or hues[0]
        m = re.fullmatch(r'c?(\d)', h)
        if m:
            return hues[(int(m.group(1)) - 1) % len(hues)]
        if h in hues:
            return h
        if re.fullmatch(r'[a-z]+', h) and h not in ('text', 'title', 'muted', 'line', 'guide', 'text2', 'accent', 'highlight',
                                                     'note', 'background', 'paper', 'white'):
            self.warn(f'테마 {self.T.get("name")}에 색 묶음 "{h}"이 없음 → 기본색({self.T.get("default_hue") or hues[0]}) 사용. '
                      f'테마를 바꿔 쓸 명세는 c1~c{len(hues)} 순번을 쓰면 안전')
            return self.T.get('default_hue') or hues[0]
        return h

    def warn(self, msg):
        if msg not in self.warnings:
            self.warnings.append(msg)

    def hue_of(self, el):
        return self.hue_name(el.get('hue', 'hue'))

    # ---------- 기본 도형
    def _rect(self, x, y, w, h, fill=None, line=None, lw=1.0, dash=False, shape='rect', rot=0.0, alpha=None):
        geom = MSO_SHAPE.ROUNDED_RECTANGLE if shape == 'round' else MSO_SHAPE.RECTANGLE
        sp = self.sh.add_shape(geom, Emu(int(x * CM)), Emu(int(y * CM)), Emu(int(w * CM)), Emu(int(h * CM)))
        sp.shadow.inherit = False
        if shape == 'round':
            sp.adjustments[0] = min(0.5, 0.18 / max(min(w, h), 0.01))
        if fill:
            sp.fill.solid(); sp.fill.fore_color.rgb = RGBColor.from_string(fill)
            if alpha is not None:
                c = sp.fill._xPr.find(qn('a:solidFill')).find(qn('a:srgbClr'))
                etree.SubElement(c, qn('a:alpha')).set('val', str(int(alpha * 1000)))
        else:
            sp.fill.background()
        if line:
            sp.line.color.rgb = RGBColor.from_string(line); sp.line.width = Pt(lw)
            if dash:
                ln = sp.line._get_or_add_ln()
                etree.SubElement(ln, qn('a:prstDash')).set('val', 'dash' if dash is True else dash)
        else:
            sp.line.fill.background()
        if rot:
            sp.rotation = rot
        sp.text_frame.text = ''
        return sp

    def _font_of(self, kind):
        f = self.T['fonts']
        return f.get(kind, f['body'])

    def _runs(self, p, text, size, color, bold, font, italic=False):
        """인라인 표기: {b|굵게} {i|기울임} {accent|빨강} {muted|회색} {head|제목체} {navy.dark|색} {s9|9pt} — 쉼표로 겹침 {b,accent|..}"""
        pos = 0
        for m in re.finditer(r'\{([\w.#,]+)\|([^{}]*)\}', text):
            if m.start() > pos:
                self._run(p, text[pos:m.start()], size, color, bold, font, italic)
            sz, col, b, fn, it = size, color, bold, font, italic
            for tag in m.group(1).split(','):
                if tag == 'b': b = True
                elif tag == 'n': b = False
                elif tag == 'i': it = True
                elif tag == 'head': fn = self._font_of('head')
                elif tag == 'body': fn = self._font_of('body')
                elif re.fullmatch(r's\d+(\.\d+)?', tag): sz = float(tag[1:])
                else: col = self.color(tag)
            self._run(p, m.group(2), sz, col, b, fn, it)
            pos = m.end()
        if pos < len(text):
            self._run(p, text[pos:], size, color, bold, font, italic)

    def _run(self, p, t, size, color, bold, font, italic=False):
        if not t:
            return
        r = p.add_run(); r.text = t
        r.font.size = Pt(size); r.font.bold = bold; r.font.italic = italic
        r.font.color.rgb = RGBColor.from_string(color); r.font.name = font
        rPr = r._r.get_or_add_rPr()
        for tag in ('a:ea', 'a:cs'):
            e = rPr.find(qn(tag))
            if e is None:
                e = etree.SubElement(rPr, qn(tag))
            e.set('typeface', font)

    def _text(self, x, y, w, h, paras, align='l', anchor='t', spacing=None, pad=(0, 0, 0, 0), rot=0.0):
        """paras: [(text, size, color, bold, font)] — 문단 하나에 기본 서식 하나, 안쪽은 인라인 표기로 섞는다"""
        tb = self.sh.add_textbox(Emu(int(x * CM)), Emu(int(y * CM)), Emu(int(w * CM)), Emu(int(h * CM)))
        tf = tb.text_frame; tf.word_wrap = True
        tf.margin_left, tf.margin_top, tf.margin_right, tf.margin_bottom = [Emu(int(v * CM)) for v in pad]
        tf.vertical_anchor = {'t': MSO_ANCHOR.TOP, 'm': MSO_ANCHOR.MIDDLE, 'b': MSO_ANCHOR.BOTTOM}[anchor[0]]
        for i, (t, sz, col, b, fn) in enumerate(paras):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = {'l': PP_ALIGN.LEFT, 'c': PP_ALIGN.CENTER, 'r': PP_ALIGN.RIGHT}[align[0]]
            if spacing:
                p.line_spacing = spacing
            self._runs(p, str(t), sz, col, b, fn)
        if rot:
            tb.rotation = rot
        return tb

    # ---------- 펜 선
    def _noise(self):
        a1, a2 = self.rng.uniform(0, 6.28), self.rng.uniform(0, 6.28)
        k = self.rng.uniform(0.6, 1.4)
        return lambda s, wave: (0.65 * math.sin(2 * math.pi * s / wave + a1) +
                                0.35 * math.sin(2 * math.pi * s * k * 2.3 / wave + a2))

    def _densify(self, pts, pen):
        P = self.pens[pen]
        if P['jitter'] <= 0:
            return pts
        out, s0 = [], 0.0
        nz = self._noise()
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            if L == 0:
                continue
            nx, ny = -(y1 - y0) / L, (x1 - x0) / L
            n = max(2, int(L / 0.12))
            for k in range(n):
                t = k / n
                taper = min(1.0, t * L / 0.25, (1 - t) * L / 0.25)   # 꼭짓점·끝점은 제자리
                d = P['jitter'] * nz(s0 + t * L, P['wave']) * max(taper, 0.0)
                out.append((x0 + (x1 - x0) * t + nx * d, y0 + (y1 - y0) * t + ny * d))
            s0 += L
        out.append(pts[-1])
        return out

    def _poly(self, pts, color, width, dash=False, head=None, tail=None, closed=False, cap=None, fill=None, alpha=None):
        ff = self.sh.build_freeform(Emu(int(pts[0][0] * CM)), Emu(int(pts[0][1] * CM)), scale=1.0)
        ff.add_line_segments([(Emu(int(a * CM)), Emu(int(b * CM))) for a, b in pts[1:]], close=closed)
        sp = ff.convert_to_shape()
        sp.shadow.inherit = False
        if fill:
            sp.fill.solid(); sp.fill.fore_color.rgb = RGBColor.from_string(fill)
            if alpha is not None:
                c = sp.fill._xPr.find(qn('a:solidFill')).find(qn('a:srgbClr'))
                etree.SubElement(c, qn('a:alpha')).set('val', str(int(alpha * 1000)))
        else:
            sp.fill.background()
        if color is None:
            sp.line.fill.background(); return sp
        sp.line.color.rgb = RGBColor.from_string(color); sp.line.width = Pt(width)
        ln = sp.line._get_or_add_ln(); ln.set('cap', cap or self.C.get('cap', 'rnd'))
        if dash:
            etree.SubElement(ln, qn('a:prstDash')).set('val', 'dash' if dash is True else dash)
        etree.SubElement(ln, qn('a:round'))
        for tag, spec in (('a:headEnd', head), ('a:tailEnd', tail)):
            if spec:
                kind, _, size = str(spec).partition(':')
                e = etree.SubElement(ln, qn(tag)); e.set('type', kind)
                e.set('w', size or 'sm'); e.set('len', size or 'sm')
        return sp

    def pen_line(self, pts, color, pen=None, width=None, dash=False, start=None, end=None):
        pen = pen or self.C['pen']
        if pen not in self.pens:
            self.warn(f'알 수 없는 pen "{pen}" → {self.C["pen"]}'); pen = self.C['pen']
        P = self.pens[pen]
        w = width if width is not None else P['width']
        shapes = []
        for i in range(P['strokes']):
            dp = self._densify(pts, pen)
            last = i == P['strokes'] - 1
            shapes.append(self._poly(dp, color, w, dash=dash, head=start if last else None, tail=end if last else None))
        return shapes[0]

    # ---------- 앵커
    def anchor(self, a):
        """'id.right' / 'id.bottom@0.3' / 'id.center' / [x, y]  (+ 'id.right+0.1,-0.2' 오프셋)"""
        if isinstance(a, (list, tuple)):
            return float(a[0]), float(a[1])
        m = re.fullmatch(r'([\w-]+)\.(left|right|top|bottom|center|tl|tr|bl|br)(?:@([\d.]+))?(?:\+(-?[\d.]+),(-?[\d.]+))?', a)
        if not m or m.group(1) not in self.ids:
            sys.exit(f'앵커를 해석할 수 없음: {a} (먼저 id가 정의돼야 함)')
        x, y, w, h = self.ids[m.group(1)]
        side, t = m.group(2), float(m.group(3)) if m.group(3) else 0.5
        pt = {'left': (x, y + h * t), 'right': (x + w, y + h * t), 'top': (x + w * t, y), 'bottom': (x + w * t, y + h),
              'center': (x + w / 2, y + h / 2), 'tl': (x, y), 'tr': (x + w, y), 'bl': (x, y + h), 'br': (x + w, y + h)}[side]
        if m.group(4):
            pt = (pt[0] + float(m.group(4)), pt[1] + float(m.group(5)))
        return pt

    def rect_of(self, el):
        if 'on' in el:
            if el['on'] not in self.ids:
                sys.exit(f'on: {el["on"]} — 정의되지 않은 id')
            x, y, w, h = self.ids[el['on']]
            if 'x' in el: x = float(el['x'])
            if 'y' in el: y = float(el['y'])
            if 'w' in el: w = float(el['w'])
            if 'h' in el: h = float(el['h'])
            return x, y, w, h
        return float(el['x']), float(el['y']), float(el.get('w', 0)), float(el.get('h', 0))

    def register(self, el, rect, first_shape=None):
        if el.get('id'):
            self.ids[el['id']] = rect
            if first_shape is not None:
                self.first_el[el['id']] = first_shape._element

    # ---------- 글자 폭 추정(넘침 경고용)
    @staticmethod
    def text_width(s, size):
        s = re.sub(r'\{[\w.#,]+\|([^{}]*)\}', r'\1', s)
        em = 0.0
        for ch in s:
            o = ord(ch)
            if 0xAC00 <= o <= 0xD7A3 or 0x3130 <= o <= 0x318F or 0x4E00 <= o <= 0x9FFF: em += 0.92
            elif ch == ' ': em += 0.28
            elif ch in '·•': em += 0.8
            elif ch.isdigit(): em += 0.56
            elif ch.isupper(): em += 0.64
            elif ch.isalpha(): em += 0.52
            elif o > 0x2000: em += 0.9
            else: em += 0.32
        return em * size * PT_CM

    def check_fit(self, label, lines, width, height=None):
        """lines: [(text, size)] — 줄이 넘어가거나 상자 높이를 넘으면 경고"""
        if width <= 0:
            return
        total = 0.0
        for t, sz in lines:
            wd = self.text_width(str(t), sz)
            n = max(1, math.ceil(wd / (width * 0.97)))
            if n > 1:
                self.warn(f'[{label}] 줄바꿈 예상(글 폭 약 {wd:.2f}cm, 칸 {width:.2f}cm): "{t}"')
            total += n * sz * PT_CM * 1.25
        if height and total > height + 0.05:
            self.warn(f'[{label}] 글이 상자 높이를 넘을 수 있음(약 {total:.2f}cm > {height:.2f}cm)')

    # ================================================================= 요소
    def el_title(self, el):
        y = float(el.get('y', 0.55))
        S = self.T['sizes']
        al = el.get('align', 'c')
        x0, w = (0, self.W) if al[0] == 'c' else (float(el.get('x', 1.2)), self.W - 2 * float(el.get('x', 1.2)))
        first = self._text(x0, y, w, 1.0, [(el['text'], el.get('size', S['title']), self.color(el.get('color', 'title')),
                                            True, self._font_of('head'))], align=al)
        yy = y + el.get('size', S['title']) * PT_CM * 1.45
        if el.get('subtitle'):
            self._text(x0, yy, w, 0.6, [(el['subtitle'], S['subtitle'], self.color('text'), False, self._font_of('body'))], align=al)
            yy += S['subtitle'] * PT_CM * 1.6
        if el.get('rule', True):
            ry = float(el.get('rule_y', yy + 0.35))
            m = float(el.get('margin', 1.2))
            self.pen_line([(m, ry), (self.W - m, ry)], self.color('line'), pen=el.get('pen'), width=el.get('width', 1.0))
        self.register(el, (x0, y, w, yy - y), first)

    def el_text(self, el):
        S = self.T['sizes']
        x, y, w, h = self.rect_of(el)
        h = h or 1.0
        lines = el.get('lines', el.get('text', ''))
        if isinstance(lines, str):
            lines = lines.split('\n')
        style = el.get('style', 'body')
        size = el.get('size', S.get(style, S['body']))
        font = self._font_of('head' if el.get('font') == 'head' or style in ('heading', 'label') else 'body')
        bold = el.get('bold', style in ('heading', 'label'))
        col = self.color(el.get('color', 'hue.dark' if style == 'label' else 'text'))
        paras = [(t, size, col, bold, font) for t in lines]
        tb = self._text(x, y, w, h, paras, align=el.get('align', 'l'), anchor=el.get('anchor', 't'),
                        spacing=el.get('spacing'), rot=el.get('rotate', 0))
        if el.get('check', True) and w:
            self.check_fit(el.get('id', 'text'), [(t, size) for t in lines], w)
        self.register(el, (x, y, w, h), tb)
        if el.get('id'):
            self.line_h[el['id']] = size * PT_CM * 1.25

    def el_box(self, el):
        S = self.T['sizes']; B = self.T.get('box', {})
        x, y, w, h = self.rect_of(el)
        hue = self.hue_of(el)
        shade = el.get('shade', B.get('shade', 1))
        fill = None if el.get('fill') in ('none', False) else self.color(el['fill']) if el.get('fill') else \
            self.color(f'{hue}.shade{shade}')
        border = el.get('border', {})
        if border in ('none', False):
            line = None
        else:
            border = border if isinstance(border, dict) else {}
            line = self.color(border.get('color', f'{hue}.main'))
        lw = (border or {}).get('width', B.get('line_width', 1.0)) if isinstance(border, dict) else 1.0
        dash = (border or {}).get('dash', False) if isinstance(border, dict) else False
        shape = el.get('shape', B.get('shape', 'rect'))
        rot = el.get('rotate', 0)
        first = None
        sh = el.get('shadow', B.get('shadow', 'none'))
        if sh and sh != 'none':
            off = 0.12 if sh is True or sh == 'offset' else float(sh)
            first = self._rect(x + off, y + off, w, h, fill=self.color(el.get('shadow_color', f'{hue}.shade3')), shape=shape,
                               rot=rot)
        if self.C['pen'] != 'clean' and el.get('pen_border', B.get('pen_border', False)) and line:
            # 테두리를 손그림 펜으로 — 바탕만 사각형으로 깔고 선은 펜으로 긋는다
            s = self._rect(x, y, w, h, fill=fill, shape='rect', rot=rot)
            self.pen_line([(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y - 0.01)], line, pen=el.get('pen'), width=lw,
                          dash=dash)
        else:
            s = self._rect(x, y, w, h, fill=fill, line=line, lw=lw, dash=dash, shape=shape, rot=rot)
        first = first or s
        pad = float(el.get('padding', 0.3))
        title, sub, body = el.get('title'), el.get('subtitle'), el.get('body', [])
        if isinstance(body, str):
            body = body.split('\n')
        chip = el.get('chip')
        align = el.get('align', 'l')
        layout = el.get('layout', 'stack')   # stack: 제목 위·본문 아래 / side: 제목 왼쪽·본문 오른쪽 / center: 가운데 한 덩어리
        tcol = self.color(el.get('title_color', f'{hue}.dark'))
        tsize = el.get('title_size', S['heading'])
        bsize = el.get('body_size', S['body'])
        bcol = self.color(el.get('body_color', 'text'))
        inner_w = w - 2 * pad
        cy = y + pad * 0.6
        bottom = y + h - (0.62 if chip else pad * 0.5)
        if layout == 'side' and title:
            tw = float(el.get('title_width', 2.6))
            self._text(x + pad, y, tw, h, [(title, tsize, tcol, True, self._font_of('head'))], anchor='m')
            if body:
                self._text(x + pad + tw, y, w - 2 * pad - tw, h, [(t, bsize, bcol, False, self._font_of('body')) for t in body],
                           anchor='m', spacing=el.get('spacing'))
                self.check_fit(el.get('id', 'box'), [(t, bsize) for t in body], w - 2 * pad - tw, h)
        elif layout == 'center':
            paras = []
            if title:
                paras.append((title + (f'  {{n,muted,s{S["body"]}|{sub}}}' if sub else ''), tsize, tcol, True, self._font_of('head')))
            paras += [(t, bsize, bcol, False, self._font_of('body')) for t in body]
            self._text(x + pad * 0.5, y, w - pad, h - (0.62 if chip else 0), paras, align='c', anchor='m', spacing=el.get('spacing'))
            self.check_fit(el.get('id', 'box'), [(p[0], p[1]) for p in paras], w - pad, h)
        else:
            if title:
                head = title + (f'  {{n,muted,s{S["body"] + 0.5}|{sub}}}' if sub else '')
                th = tsize * PT_CM * 1.5
                self._text(x + pad, cy, inner_w, th, [(head, tsize, tcol, True, self._font_of('head'))],
                           align=el.get('title_align', align))
                self.check_fit(el.get('id', 'box'), [(head, tsize)], inner_w)
                cy += th
                if el.get('divider'):
                    self.pen_line([(x + pad, cy + 0.04), (x + w - pad, cy + 0.04)], self.color('guide'), pen=el.get('pen'),
                                  width=0.75, dash=True)
                    cy += 0.16
            if body:
                paras = [(t, bsize, bcol, False, self._font_of('body')) for t in body]
                self._text(x + pad, cy, inner_w, max(bottom - cy, 0.3), paras, align=align, spacing=el.get('spacing', 1.1))
                self.check_fit(el.get('id', 'box'), [(t, bsize) for t in body], inner_w, bottom - cy)
        if chip:
            cw = w - 2 * min(pad, 0.25)
            self._rect(x + (w - cw) / 2, y + h - 0.6, cw, 0.42, fill=self.color('background'), line=line or self.color(f'{hue}.main'),
                       lw=0.75)
            self._text(x + (w - cw) / 2, y + h - 0.6, cw, 0.42, [(chip, S['small'], self.color(f'{hue}.dark'), True,
                                                                  self._font_of('body'))], align='c', anchor='m')
            self.check_fit(el.get('id', 'box') + '.chip', [(chip, S['small'])], cw - 0.1)
        self.register(el, (x, y, w, h), first)

    def el_note(self, el):
        """기울어진 메모 타일(포스트잇) — rotate 생략 시 콘셉트의 tilt를 따름"""
        S = self.T['sizes']; N = self.T['note']
        x, y, w, h = self.rect_of(el)
        rot = el.get('rotate', self.C['tilt'] * self.rng.choice([-1, 1]))
        fill = self.color(el.get('fill', 'note.fill'))
        first = None
        if el.get('shadow', True):
            first = self._rect(x + 0.07, y + 0.1, w, h, fill=self.color(el.get('shadow_color', 'note.shadow')), rot=rot)
        s = self._rect(x, y, w, h, fill=fill, line=self.color(el['border']) if el.get('border') else None, rot=rot)
        first = first or s
        if el.get('tape'):
            tw = min(1.6, w * 0.35)
            self._rect(x + w / 2 - tw / 2, y - 0.18, tw, 0.4, fill=self.color(N.get('tape', 'E9E4D4')), rot=rot - 3, alpha=80)
        pad = float(el.get('padding', 0.3))
        paras = []
        auto = N.get('text') or self.on_color(fill)
        dark_fill = luminance(fill) < 0.55
        if el.get('title'):
            tc = el.get('title_color') or N.get('title') or ('hue.dark' if luminance(self.color('hue.dark')) < 0.5 != dark_fill
                                                             else None)
            paras.append((el['title'], el.get('title_size', S['heading'] - 1), self.color(tc) if tc else auto, True,
                          self._font_of('head')))
        body = el.get('body', [])
        paras += [(t, el.get('body_size', S['body']), self.color(el['body_color']) if el.get('body_color') else auto, False,
                   self._font_of('body'))
                  for t in (body.split('\n') if isinstance(body, str) else body)]
        self._text(x + pad, y + pad * 0.6, w - 2 * pad, h - pad, paras, rot=rot, anchor=el.get('anchor', 't'),
                   spacing=el.get('spacing', 1.05))
        self.check_fit(el.get('id', 'note'), [(p[0], p[1]) for p in paras], w - 2 * pad, h - pad)
        self.register(el, (x, y, w, h), first)

    def el_badge(self, el):
        """번호 사각형(단계 번호) + 아래 라벨"""
        S = self.T['sizes']
        x, y = float(el['x']), float(el['y'])
        sz = float(el.get('size', 0.95))
        hue = self.hue_of(el)
        shape = el.get('shape', 'rect')
        rot = el.get('rotate', -self.C['tilt'] * 0.6)
        s = self._rect(x, y, sz, sz, fill=self.color(f'{hue}.main'), shape='round' if shape == 'round' else 'rect', rot=rot)
        if shape == 'circle':
            s._element.getparent().remove(s._element)
            s = self.sh.add_shape(MSO_SHAPE.OVAL, Emu(int(x * CM)), Emu(int(y * CM)), Emu(int(sz * CM)), Emu(int(sz * CM)))
            s.fill.solid(); s.fill.fore_color.rgb = RGBColor.from_string(self.color(f'{hue}.main')); s.line.fill.background()
            s.shadow.inherit = False
        self._text(x, y, sz, sz, [(str(el.get('text', '')), el.get('text_size', S['heading'] + 2),
                                   self.on_color(self.color(f'{hue}.main')), True,
                                   self._font_of('head'))], align='c', anchor='m', rot=rot)
        hh = sz
        if el.get('label'):
            lab = el['label'] if isinstance(el['label'], list) else str(el['label']).split('\n')
            self._text(x, y + sz + 0.15, float(el.get('label_width', 2.2)), 1.2,
                       [(t, S['label'], self.color(f'{hue}.dark'), True, self._font_of('head')) for t in lab])
            hh += 0.15 + len(lab) * S['label'] * PT_CM * 1.3
        self.register(el, (x, y, sz, hh), s)

    def el_chip(self, el):
        S = self.T['sizes']
        x, y, w, h = self.rect_of(el)
        h = h or 0.45
        hue = self.hue_of(el)
        filled = el.get('filled', False)
        s = self._rect(x, y, w, h, fill=self.color(f'{hue}.main') if filled else self.color(el.get('fill', 'background')),
                       line=None if filled else self.color(f'{hue}.main'), lw=0.75, shape=el.get('shape', 'rect'))
        self._text(x, y, w, h, [(el['text'], el.get('size', S['small']),
                                 self.on_color(self.color(f'{hue}.main')) if filled else self.color(f'{hue}.dark'), True,
                                 self._font_of('body'))], align='c', anchor='m')
        self.check_fit(el.get('id', 'chip'), [(el['text'], el.get('size', S['small']))], w - 0.1)
        self.register(el, (x, y, w, h), s)

    def el_stat(self, el):
        """큰 수치 + 설명. highlight: true 이면 수치 아래에 형광펜"""
        S = self.T['sizes']
        x, y = float(el['x']), float(el['y'])
        w = float(el.get('w', 3.0))
        vs = el.get('size', S['stat'])
        first = None
        if el.get('highlight'):
            first = self._marker(x - 0.08, y + vs * PT_CM * 0.78, min(w, self.text_width(str(el['value']), vs) + 0.35), vs * PT_CM * 0.45,
                                 el.get('highlight_color'))
        tb = self._text(x, y, w, 1.4, [(el['value'], vs, self.color(el.get('color', 'text')), True, self._font_of('head')),
                                       (el.get('label', ''), S['small'], self.color('text'), False, self._font_of('body'))])
        self.register(el, (x, y, w, vs * PT_CM * 1.3 + S['small'] * PT_CM * 1.4), first or tb)

    def _marker(self, x, y, w, h, color=None, rot=None, alpha=None):
        H = self.T['highlight']
        rot = rot if rot is not None else self.C['highlight_tilt'] * self.rng.choice([-1, 1])
        return self._rect(x, y, w, h, fill=self.color(color or 'highlight'), rot=rot, alpha=alpha or H.get('alpha', 55))

    def el_highlight(self, el):
        """형광펜. on: id 이면 그 요소 바로 뒤(아래)에 깔리고, 높이는 대상 아래쪽 band 비율"""
        x, y, w, h = self.rect_of(el)
        if 'on' in el and 'y' not in el:
            band = float(el.get('band', 0.45))
            if el['on'] in self.line_h and 'h' not in el:     # 글 요소면 상자 높이가 아니라 첫 줄 높이 기준
                h = self.line_h[el['on']]
            y, h = y + h * (1 - band), h * band
        s = self._marker(x - 0.05, y, w + 0.1, h or 0.25, el.get('color'), el.get('rotate'), el.get('alpha'))
        tgt = self.first_el.get(el.get('on'))
        if tgt is not None:
            tgt.addprevious(s._element)
        elif el.get('behind'):
            tree = s._element.getparent(); tree.remove(s._element); tree.insert(2, s._element)
        self.register(el, (x, y, w, h), s)

    def el_circle(self, el):
        """붉은 펜 동그라미 — 대상(on) 또는 사각형을 손으로 두른 타원. 끝이 겹쳐 지나가도록 overshoot"""
        x, y, w, h = self.rect_of(el)
        pad = float(el.get('pad', 0.18))
        cx, cy, rx, ry = x + w / 2, y + h / 2, w / 2 + pad, h / 2 + pad
        wob = float(el.get('wobble', self.C['circle_wobble']))
        over = math.radians(float(el.get('overshoot', self.C['circle_overshoot'])))
        loops = int(el.get('loops', 2 if self.C['pen'] == 'sketchy' else 1))
        th0 = math.radians(float(el.get('start', 200)))
        col = self.color(el.get('color', 'accent'))
        width = float(el.get('width', 1.5 if self.C['pen'] != 'marker' else 2.4))
        first = None
        for lp in range(loops):
            ph = self.rng.uniform(0, 6.28)
            total = 2 * math.pi + over
            n = 120
            pts = []
            for k in range(n + 1):
                t = k / n
                th = th0 + total * t + lp * 0.3
                drift = 1 + wob * 1.2 * t          # 끝으로 갈수록 바깥으로 — 시작점과 어긋나 겹쳐 지나감
                r = 1 + wob * math.sin(2 * th + ph)
                pts.append((cx + rx * r * drift * math.cos(th), cy + ry * r * drift * math.sin(th)))
            s = self._poly(pts, col, width)
            first = first or s
        self.register(el, (cx - rx, cy - ry, 2 * rx, 2 * ry), first)

    def el_underline(self, el):
        """밑줄 — style: straight(펜 선) | wave(물결) | double"""
        x, y, w, h = self.rect_of(el)
        yy = y + h + float(el.get('offset', 0.05)) if 'on' in el else y
        col = self.color(el.get('color', 'accent'))
        style = el.get('style', 'straight')
        width = float(el.get('width', 1.2))
        if style == 'wave':
            amp, per = float(el.get('amp', 0.06)), float(el.get('period', 0.35))
            n = max(8, int(w / 0.04))
            pts = [(x + w * k / n, yy + amp * math.sin(2 * math.pi * (w * k / n) / per)) for k in range(n + 1)]
            s = self._poly(pts, col, width)
        else:
            s = self.pen_line([(x, yy), (x + w, yy)], col, pen=el.get('pen'), width=width)
            if style == 'double':
                self.pen_line([(x + 0.1, yy + 0.09), (x + w - 0.05, yy + 0.09)], col, pen=el.get('pen'), width=width * 0.8)
        self.register(el, (x, yy, w, 0.1), s)

    def el_rule(self, el):
        x1, x2, y = float(el.get('x', 1.2)), float(el.get('x2', self.W - 1.2)), float(el['y'])
        s = self.pen_line([(x1, y), (x2, y)], self.color(el.get('color', 'line')), pen=el.get('pen'), width=el.get('width', 1.0),
                          dash=el.get('dash', False))
        self.register(el, (x1, y, x2 - x1, 0), s)

    def el_bullets(self, el):
        """작은 사각 표지(▪) 목록 — 표지 색은 accent 기본"""
        S = self.T['sizes']
        x, y, w = float(el['x']), float(el['y']), float(el.get('w', 6))
        size = el.get('size', S['body'])
        gap = float(el.get('gap', 0.22))
        mc = self.color(el.get('marker', 'accent'))
        cy = y
        first = None
        for it in el['items']:
            lines = it if isinstance(it, list) else str(it).split('\n')
            m = self._rect(x, cy + size * PT_CM * 0.42, 0.16, 0.16, fill=mc, rot=self.C['tilt'] * 3)
            first = first or m
            hgt = len(lines) * size * PT_CM * 1.3
            self._text(x + 0.4, cy, w - 0.4, hgt + 0.1, [(t, size, self.color('text'), False, self._font_of('body')) for t in lines])
            self.check_fit(el.get('id', 'bullets'), [(t, size) for t in lines], w - 0.4)
            cy += hgt + gap
        self.register(el, (x, y, w, cy - y), first)

    def el_arrow(self, el):
        """from/to: 앵커. route: straight | hv | vh | u | via   (u: from→depth만큼 dir 방향→to)"""
        a, b = self.anchor(el['from']), self.anchor(el['to'])
        route = el.get('route', 'straight')
        gap = float(el.get('gap', 0.06))
        if route == 'hv':
            pts = [a, (b[0], a[1]), b]
        elif route == 'vh':
            pts = [a, (a[0], b[1]), b]
        elif route == 'u':
            d = float(el.get('depth', 0.4)); dr = el.get('dir', 'down')
            if dr in ('down', 'up'):
                yy = (max(a[1], b[1]) + d) if dr == 'down' else (min(a[1], b[1]) - d)
                pts = [a, (a[0], yy), (b[0], yy), b]
            else:
                xx = (max(a[0], b[0]) + d) if dr == 'right' else (min(a[0], b[0]) - d)
                pts = [a, (xx, a[1]), (xx, b[1]), b]
        elif route == 'via':
            pts = [a] + [tuple(map(float, p)) for p in el['via']] + [b]
        else:
            pts = [a, b]
        # 끝을 상자에서 조금 띄움
        def shrink(p, q, g):
            L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
            return (p[0] + (q[0] - p[0]) * g / L, p[1] + (q[1] - p[1]) * g / L)
        pts = list(pts)
        if gap:
            pts[0] = shrink(pts[0], pts[1], gap * float(el.get('gap_start', 1)))
            pts[-1] = shrink(pts[-1], pts[-2], gap)
        head = el.get('head', self.T.get('arrow_head', 'triangle'))
        ends = el.get('ends', 'end')
        st = head if ends in ('start', 'both') else None
        en = head if ends in ('end', 'both') else None
        col = self.color(el.get('color', 'line'))
        s = self.pen_line(pts, col, pen=el.get('pen'), width=el.get('width'), dash=el.get('dash', False), start=st, end=en)
        lab = el.get('label')
        if lab:
            S = self.T['sizes']
            labs = lab if isinstance(lab, list) else [lab]
            # 가장 긴 구간의 가운데에 라벨
            segs = sorted(zip(pts, pts[1:]), key=lambda pq: -math.hypot(pq[1][0] - pq[0][0], pq[1][1] - pq[0][1]))
            (p, q) = segs[0]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            size = el.get('label_size', S['small'])
            lc = self.color(el.get('label_color', el.get('color', 'text2')))
            bold = el.get('label_bold', False)
            lw = float(el.get('label_width', max(abs(q[0] - p[0]) + 0.4, 2.0)))
            lh = size * PT_CM * 1.35
            side = el.get('label_side', 'below' if abs(q[1] - p[1]) < 1e-6 else 'right')
            if side == 'split' and len(labs) >= 2:      # 수평 화살표 위·아래로 한 줄씩
                self._text(mx - lw / 2, my - lh - 0.08, lw, lh, [(labs[0], size, lc, bold, self._font_of('body'))], align='c', anchor='b')
                self._text(mx - lw / 2, my + 0.06, lw, lh, [(labs[1], size, lc, bold, self._font_of('body'))], align='c')
                for t in labs[:2]:
                    self.check_fit(el.get('id', 'arrow') + '.label', [(t, size)], lw)
            else:
                paras = [(t, size, lc, bold, self._font_of('body')) for t in labs]
                hh = lh * len(labs)
                if side == 'above':
                    box = (mx - lw / 2, my - hh - 0.08, lw, hh, 'c', 'b')
                elif side == 'below':
                    box = (mx - lw / 2, my + 0.1, lw, hh, 'c', 't')
                elif side == 'left':
                    box = (mx - lw - 0.15, my - hh / 2, lw, hh, 'r', 'm')
                else:
                    box = (mx + 0.15, my - hh / 2, lw, hh, 'l', 'm')
                self._text(*box[:4], paras, align=box[4], anchor=box[5])
                for t in labs:
                    self.check_fit(el.get('id', 'arrow') + '.label', [(t, size)], lw)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        self.register(el, (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)), s)

    def el_merge(self, el):
        """여러 상자 아래에서 모아 하나의 화살표로 내리는 묶음 괄호(연구 흐름도의 ⌴ 모양)"""
        froms = [self.anchor(a) for a in el['from']]
        to = self.anchor(el['to'])
        d = float(el.get('depth', 0.3))
        yy = max(p[1] for p in froms) + d
        col = self.color(el.get('color', 'line'))
        xs = [p[0] for p in froms]
        first = None
        for p in froms:
            s = self.pen_line([(p[0], p[1] + 0.05), (p[0], yy)], col, pen=el.get('pen'), width=el.get('width'))
            first = first or s
        self.pen_line([(min(xs), yy), (max(xs), yy)], col, pen=el.get('pen'), width=el.get('width'))
        self.pen_line([(to[0], yy), (to[0], to[1] - 0.06)], col, pen=el.get('pen'), width=el.get('width'),
                      end=el.get('head', self.T.get('arrow_head', 'triangle')))
        self.register(el, (min(xs), min(p[1] for p in froms), max(xs) - min(xs), to[1] - min(p[1] for p in froms)), first)

    def el_flow(self, el):
        """가로 흐름 배치 도우미: items(상자 명세)를 같은 크기로 늘어놓고 사이를 화살표로 잇는다.
        links: [{label: [...], ...화살표 속성}] — 항목 사이 수만큼. 각 항목 id가 없으면 '<flow id>-<번호>'"""
        x, y, w, h = float(el['x']), float(el['y']), float(el['w']), float(el['h'])
        items = el['items']
        n = len(items)
        gap = float(el.get('gap', 1.2))
        direction = el.get('direction', 'h')
        bw = (w - gap * (n - 1)) / n if direction == 'h' else w
        bh = h if direction == 'h' else (h - gap * (n - 1)) / n
        common = {k: v for k, v in el.items() if k not in ('type', 'id', 'x', 'y', 'w', 'h', 'items', 'links', 'gap',
                                                           'direction', 'shades')}
        ids = []
        shades = el.get('shades')
        for i, it in enumerate(items):
            box = deep_merge(common, it)
            box.setdefault('id', f'{el.get("id", "flow")}-{i + 1}')
            if shades and 'shade' not in it:
                box['shade'] = shades[i % len(shades)]
            if direction == 'h':
                box.update(x=x + i * (bw + gap), y=y, w=bw, h=bh)
            else:
                box.update(x=x, y=y + i * (bh + gap), w=bw, h=bh)
            getattr(self, 'el_' + box.pop('type', 'box'))(box)
            ids.append(box['id'])
        links = el.get('links', [{}] * (n - 1))
        for i in range(n - 1):
            lk = dict(links[i] if i < len(links) else {})
            if lk.get('none'):
                continue
            if direction == 'h':
                lk.setdefault('from', f'{ids[i]}.right@{lk.pop("at", 0.5)}'); lk.setdefault('to', f'{ids[i + 1]}.left@{lk.get("to_at", 0.5)}')
                if isinstance(lk.get('label'), list) and len(lk['label']) == 2:
                    lk.setdefault('label_side', 'split')
                lk.setdefault('label_width', gap + 0.3)
            else:
                lk.setdefault('from', f'{ids[i]}.bottom'); lk.setdefault('to', f'{ids[i + 1]}.top')
            lk.pop('to_at', None)
            self.el_arrow(lk)
        self.register(el, (x, y, w, h))

    # ---------- 실행
    def build(self):
        for i, el in enumerate(self.spec.get('elements', [])):
            t = el.get('type')
            fn = getattr(self, 'el_' + str(t), None)
            if fn is None:
                sys.exit(f'elements[{i}]: 알 수 없는 type "{t}"')
            fn(dict(el))
        self.check_fonts()
        return self

    def check_fonts(self):
        try:
            from fontTools.ttLib import TTFont, TTCollection
        except ImportError:
            return
        names = set()
        dirs = [os.path.join(os.environ.get('WINDIR', 'C:/Windows'), 'Fonts'),
                os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'Fonts'),
                '/usr/share/fonts', '/usr/local/share/fonts', os.path.expanduser('~/.fonts'), os.path.expanduser('~/Library/Fonts'),
                '/Library/Fonts', '/System/Library/Fonts']
        want = {v for k, v in self.T['fonts'].items() if isinstance(v, str)}
        for d in dirs:
            if not os.path.isdir(d):
                continue
            for root, _, files in os.walk(d):
                for f in files:
                    if not f.lower().endswith(('.ttf', '.otf', '.ttc')):
                        continue
                    stem = re.sub(r'[\s_-]', '', f.lower())
                    if not any(re.sub(r'\s', '', w.lower())[:6] in stem for w in want):
                        continue
                    try:
                        fonts = TTCollection(os.path.join(root, f)).fonts if f.lower().endswith('.ttc') else [
                            TTFont(os.path.join(root, f), lazy=True)]
                        for ft in fonts:
                            for rec in ft['name'].names:
                                if rec.nameID in (1, 4, 16):
                                    try:
                                        names.add(rec.toUnicode().strip().lower())
                                    except Exception:
                                        pass
                    except Exception:
                        pass
        for w in sorted(want):
            if w.lower() not in names:
                self.warnings.append(f'글꼴 "{w}"이(가) 이 PC에 설치돼 있지 않은 것으로 보임 → 다른 글꼴로 대체돼 보일 수 있음')

    def save(self, out):
        self.prs.save(out)


# ----------------------------------------------------------------- 미리보기 PNG
def render_png(pptx, png, width_px=1600):
    pptx, png = os.path.abspath(pptx), os.path.abspath(png)
    if sys.platform == 'win32':
        try:
            import win32com.client as w
            app = w.dynamic.Dispatch('PowerPoint.Application')
            pr = app.Presentations.Open(pptx, True, False, False)
            ratio = pr.PageSetup.SlideHeight / pr.PageSetup.SlideWidth
            pr.Slides(1).Export(png, 'PNG', width_px, int(width_px * ratio))
            pr.Close()
            return png
        except Exception as e:
            print('PowerPoint 렌더 실패, LibreOffice 시도:', e)
    import shutil, subprocess, tempfile
    so = shutil.which('soffice') or shutil.which('libreoffice')
    if not so:
        print('PNG 생략: PowerPoint(pywin32)나 LibreOffice가 필요'); return None
    td = tempfile.mkdtemp()
    subprocess.run([so, '--headless', '--convert-to', 'pdf', '--outdir', td, pptx], check=True, capture_output=True)
    pdf = os.path.join(td, os.path.splitext(os.path.basename(pptx))[0] + '.pdf')
    import pymupdf
    page = pymupdf.open(pdf)[0]
    page.get_pixmap(matrix=pymupdf.Matrix(width_px / page.rect.width, width_px / page.rect.width)).save(png)
    return png


def main():
    ap = argparse.ArgumentParser(description='YAML/JSON 명세 → 도식 PPTX')
    ap.add_argument('spec', nargs='?')
    ap.add_argument('-o', '--out')
    ap.add_argument('--png', action='store_true', help='같은 이름의 PNG 미리보기도 만든다(PowerPoint 또는 LibreOffice)')
    ap.add_argument('--theme', help='명세의 theme를 덮어씀')
    ap.add_argument('--concept', help='명세의 concept를 덮어씀')
    ap.add_argument('--list-themes', action='store_true')
    a = ap.parse_args()
    for st in (sys.stdout, sys.stderr):
        if hasattr(st, 'reconfigure'):
            st.reconfigure(encoding='utf-8')
    if a.list_themes:
        for n in list_themes():
            t = load_data(os.path.join(THEME_DIR, n + '.yaml'))
            print(f'{n:16} concept={t.get("concept", "-"):11} {t.get("description", "")}')
        print('\nconcepts:', ', '.join(CONCEPTS), '\npens:', ', '.join(PENS))
        return
    if not a.spec:
        ap.error('spec 파일이 필요함')
    spec = load_data(a.spec)
    if a.theme: spec['theme'] = a.theme
    if a.concept: spec['concept'] = a.concept
    out = a.out or os.path.splitext(a.spec)[0] + '.pptx'
    d = Diagram(spec, os.path.dirname(os.path.abspath(a.spec))).build()
    d.save(out)
    print('saved', out, f'({d.W:.2f}×{d.H:.2f}cm, theme={spec.get("theme", "research-note")}, concept={d.concept_name})')
    for w in d.warnings:
        print('  ⚠', w)
    if a.png:
        p = render_png(out, os.path.splitext(out)[0] + '.png')
        if p:
            print('png', p)


if __name__ == '__main__':
    main()
