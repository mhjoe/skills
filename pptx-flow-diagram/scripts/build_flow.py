#!/usr/bin/env python3
"""
build_flow.py — JSON 명세로 PPT 연구흐름도(도식) 슬라이드를 그린다.

  python build_flow.py SPEC.json --out OUT.pptx [--deck IN.pptx] [--position N]
                       [--preset editorial|hand-annotated|sketchbook]
                       [--on washi_tape,stamp] [--off sticky_note] [--seed 7]

- --deck 을 주면 그 덱에 슬라이드를 추가하고(기존 슬라이드는 그대로), 없으면 새 덱(A4 세로)을 만든다.
- --position 은 새 슬라이드가 들어갈 위치(1부터). 생략하면 맨 끝.
- 장식 요소(decor)는 프리셋 → 명세의 style.decor → --on/--off 순서로 덮어쓴다.
- 쪽 아래로 넘치면 행 간격을 줄여 다시 그리고, 그래도 넘치면 경고한다.
- 글자 폭을 추정해 상자 밖으로 넘칠 것 같은 줄을 경고한다(최종 판단은 렌더링 이미지로).
"""
import argparse, copy, json, math, random, sys
from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn
from lxml import etree

EMU = 12700

# --------------------------------------------------------------------------- presets
DECOR_KEYS = [
    "pen_stroke",      # 손그림 펜 테두리·화살표(자유형 도형으로 그림)
    "tilted_tile",     # 장 번호 타일을 1.5~3° 기울임
    "chapter_colors",  # 장마다 다른 차분한 색(끄면 먹색 + 회색 단색)
    "red_pen_circle",  # 핵심 노드를 빨간 펜으로 동그라미
    "highlighter",     # 형광펜(highlight: true 항목 뒤)
    "sticky_note",     # note 블록을 기울어진 메모지로
    "washi_tape",      # 핵심 산출 상자 모서리에 마스킹테이프
    "stamp",           # 핵심 산출 상자에 '확정' 같은 도장(stamp 텍스트가 있을 때)
    "pen_underline",   # underline: true 제목 아래 펜 밑줄
    "check_bullets",   # 목록 글머리를 펜 체크 표시로
    "paper_grid",      # 바탕에 옅은 점 격자(모눈 노트 느낌)
    "offset_shadow",   # 핵심 산출 상자 뒤에 어긋난 먹색 그림자 블록
]
PRESETS = {
    "editorial": dict.fromkeys(DECOR_KEYS, False),
    "hand-annotated": {**dict.fromkeys(DECOR_KEYS, False),
                       "pen_stroke": True, "tilted_tile": True, "chapter_colors": True,
                       "red_pen_circle": True, "highlighter": True, "sticky_note": True},
    "sketchbook": {**dict.fromkeys(DECOR_KEYS, True), "offset_shadow": False},
}
PALETTE = {
    "ink": "111111", "line": "333333", "gray": "5E5E5E", "fill": "ECECEA",
    "accent": "B8352A", "accent_editorial": "9B2B24",
    "highlighter": "F4D84E", "sticky": "FBEFB0", "tape": "E6D3A3",
    "chapters": ["5F8466", "B07F26", "B4553A", "3D5B7B", "76587E", "4F7C82", "8A6D3B"],
}
NAMED = {"sage": "5F8466", "ochre": "B07F26", "terracotta": "B4553A", "slate": "3D5B7B",
         "plum": "76587E", "teal": "4F7C82", "umber": "8A6D3B", "ink": "111111"}
TILT = [-3, 2, -2, 2.5, -1.5, 3, -2.5]


def mix(c, o, a):
    c = [int(c[i:i + 2], 16) for i in (0, 2, 4)]; o = [int(o[i:i + 2], 16) for i in (0, 2, 4)]
    return "".join("%02X" % round(c[i] * a + o[i] * (1 - a)) for i in range(3))
def tint(c, a=0.13): return mix(c, "FFFFFF", a)
def dark(c, a=0.72): return mix(c, "000000", a)
def rgb(h): return RGBColor.from_string(h)


def text_width(s, size):
    """한글은 글자 크기만큼, 영문·숫자는 약 0.56배로 폭을 추정한다(pt)."""
    w = 0
    for ch in s:
        if ch == " ": w += size * 0.3
        elif ord(ch) >= 0x1100: w += size * 1.0
        else: w += size * 0.56
    return w


# --------------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, slide, style, decor, seed):
        self.s = slide; self.SH = slide.shapes
        self.st = style; self.d = decor
        self.rnd = random.Random(seed)
        self.warn = []
        self.cc = PALETTE["ink"]
        self.serif = style["fonts"]["heading"]; self.sans = style["fonts"]["body"]
        self.lw = 1.0 if decor["pen_stroke"] else 0.75
        self.accent = PALETTE["accent"] if decor["pen_stroke"] else PALETTE["accent_editorial"]
        self.accent = style.get("accent", self.accent)
        # 손떨림 정도: 0이면 직선, 1이면 뚜렷한 손그림. 기본은 살짝(0.35/0.6)
        self.wobble = float(style.get("wobble", 0.35))          # 상자 테두리
        self.line_wobble = float(style.get("line_wobble", 0.6))  # 화살표·구분선

    # ---- low level
    def _strip(self, sp):
        st = sp._element.find(qn("p:style"))
        if st is not None: st.getparent().remove(st)

    def _font(self, run, face, size, bold, color):
        f = run.font; f.size = Pt(size); f.bold = bold; f.color.rgb = rgb(color); f.name = face
        rPr = run._r.get_or_add_rPr()
        for tag in ("a:ea", "a:cs"):
            e = rPr.find(qn(tag))
            if e is None: e = etree.SubElement(rPr, qn(tag))
            e.set("typeface", face)
        rPr.set("lang", "ko-KR"); rPr.set("spc", "-20")

    def _fill_text(self, tf, paras, align="l", anchor="t", m=(0, 0, 0, 0)):
        tf.word_wrap = True; tf.auto_size = None
        tf.margin_left, tf.margin_top, tf.margin_right, tf.margin_bottom = [Pt(v) for v in m]
        tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
        for i, para in enumerate(paras):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
            for (t, face, size, bold, color) in para:
                r = p.add_run(); r.text = t; self._font(r, face, size, bold, color)

    def P(self, t, size=9, bold=False, color=None, serif=False):
        return (t, self.serif if serif else self.sans, size, bold, color or PALETTE["ink"])

    def check_fit(self, paras, w, where):
        for para in paras:
            tw = sum(text_width(t, size) for (t, _, size, _, _) in para)
            if tw > w + 1:
                txt = "".join(t for (t, *_r) in para)
                self.warn.append(f"[넘침 위험] {where}: '{txt}' 추정 {tw:.0f}pt > 폭 {w:.0f}pt")

    def text(self, x, y, w, h, paras, nm, align="l", anchor="t"):
        self.check_fit(paras, w, nm)
        tb = self.SH.add_textbox(Pt(x), Pt(y), Pt(w), Pt(h))
        self._fill_text(tb.text_frame, paras, align, anchor)
        tb.name = nm; return tb

    def _alpha(self, sp, val):
        clr = sp.fill._xPr.find(qn("a:solidFill")).find(qn("a:srgbClr"))
        a = etree.SubElement(clr, qn("a:alpha")); a.set("val", str(int(val * 1000)))

    def _shadow(self, sp):
        el = etree.SubElement(sp._element.spPr, qn("a:effectLst"))
        sh = etree.SubElement(el, qn("a:outerShdw"))
        for k, v in dict(blurRad="38100", dist="19050", dir="5400000", algn="t", rotWithShape="0").items(): sh.set(k, v)
        c = etree.SubElement(sh, qn("a:srgbClr")); c.set("val", "000000")
        a = etree.SubElement(c, qn("a:alpha")); a.set("val", "22000")

    # ---- hand geometry
    def _u(self, a, b): return self.rnd.uniform(a, b)

    def hand_rect(self, x, y, w, h, amp=0.55):
        u = self._u
        j = 0.6 * min(1.0, amp / 0.55)
        c = [(x + u(-j, j), y + u(-j, j)), (x + w + u(-j, j), y + u(-j, j)),
             (x + w + u(-j, j), y + h + u(-j, j)), (x + u(-j, j), y + h + u(-j, j))]
        pts, start, order = [], u(0.04, 0.2), [0, 1, 2, 3, 0, 1]
        for k in range(5):
            (ax, ay), (bx, by) = c[order[k]], c[order[k + 1]]
            L = math.hypot(bx - ax, by - ay) or 1
            nx, ny = -(by - ay) / L, (bx - ax) / L
            f, ph, a = u(.4, 1.1), u(0, 6.3), amp * u(.6, 1.2)
            n = max(3, int(L / 5))
            t0 = start if k == 0 else 0
            t1 = 1 if k < 4 else start + u(0.05, 0.12) * min(1, 60 / L)
            for i in range(n + 1):
                t = t0 + (t1 - t0) * i / n
                o = a * math.sin(2 * math.pi * f * t + ph) + (0.7 * j / 0.6 if k == 4 else 0) * t
                pts.append((ax + (bx - ax) * t + nx * o, ay + (by - ay) * t + ny * o))
        return pts

    def hand_line(self, x1, y1, x2, y2, k=1.0):
        L = math.hypot(x2 - x1, y2 - y1) or 1
        nx, ny = -(y2 - y1) / L, (x2 - x1) / L
        bow = self._u(-1, 1) * min(1.2, L / 40) * k; ph = self._u(0, 6.3); n = max(2, int(L / 4))
        out = []
        for i in range(n + 1):
            t = i / n
            o = (bow * math.sin(math.pi * t) + 0.2 * k * math.sin(ph + i)) if 0 < i < n else 0
            out.append((x1 + (x2 - x1) * t + nx * o, y1 + (y2 - y1) * t + ny * o))
        return out

    def hand_ellipse(self, cx, cy, rx, ry, rot=-5):
        th0 = self._u(0, 6.3); r = math.radians(rot); pts = []
        for i in range(91):
            t = i / 90; th = th0 + 2 * math.pi * 1.13 * t
            k = 1 + 0.04 * math.sin(th * 1.7 + 1) + 0.07 * t
            ex, ey = rx * k * math.cos(th), ry * k * math.sin(th)
            pts.append((cx + ex * math.cos(r) - ey * math.sin(r), cy + ex * math.sin(r) + ey * math.cos(r)))
        return pts

    def pen(self, target, pts, nm, color, lw, head=False, dash=False):
        fb = target.build_freeform(int(pts[0][0] * EMU), int(pts[0][1] * EMU), scale=1.0)
        fb.add_line_segments([(int(px * EMU), int(py * EMU)) for px, py in pts[1:]], close=False)
        sp = fb.convert_to_shape(); self._strip(sp)
        sp.fill.background(); sp.line.color.rgb = rgb(color); sp.line.width = Pt(lw)
        ln = sp.line._get_or_add_ln(); ln.set("cap", "rnd")
        if dash:
            d = etree.SubElement(ln, qn("a:prstDash")); d.set("val", "dash")
        etree.SubElement(ln, qn("a:round"))
        if head:
            t = etree.SubElement(ln, qn("a:tailEnd")); t.set("type", "triangle"); t.set("w", "sm"); t.set("len", "sm")
        sp.name = nm; return sp

    # ---- primitives that respect decor
    def seg(self, x1, y1, x2, y2, nm, color=None, lw=None, head=False, dash=False):
        color = color or (PALETTE["line"] if self.d["pen_stroke"] else PALETTE["ink"])
        lw = lw or (0.9 if self.d["pen_stroke"] else 0.75)
        if self.d["pen_stroke"] and self.line_wobble > 0:
            return self.pen(self.SH, self.hand_line(x1, y1, x2, y2, self.line_wobble), nm, color, lw, head, dash)
        pts = [(x1, y1), (x2, y2)]
        return self.pen(self.SH, pts, nm, color, lw, head, dash)

    def path(self, pts, nm, color=None, lw=None):
        for i in range(len(pts) - 1):
            self.seg(*pts[i], *pts[i + 1], f"{nm} {i + 1}", color, lw, head=(i == len(pts) - 2))

    def box(self, x, y, w, h, nm, fill=None, line=None, lw=None, paras=None, align="l", anchor="m",
            m=(8, 4, 8, 4), rot=0, alpha=None, oval=False, shadow=False):
        lw = lw or self.lw
        if paras: self.check_fit(paras, w - m[0] - m[2], nm)
        target, grp = self.SH, None
        hand = self.d["pen_stroke"] and line and not rot and self.wobble > 0
        if hand:
            grp = self.SH.add_group_shape(); grp.name = nm; target = grp.shapes
        if oval and line and not fill:
            if self.d["pen_stroke"]:
                self.pen(target, self.hand_ellipse(x + w / 2, y + h / 2, w / 2, h / 2, rot or -5), nm, line, lw)
                return grp
            sp = self.SH.add_shape(MSO_SHAPE.OVAL, Pt(x), Pt(y), Pt(w), Pt(h)); self._strip(sp)
            sp.fill.background(); sp.line.color.rgb = rgb(line); sp.line.width = Pt(lw)
            if rot: sp.rotation = rot
            sp.name = nm; return sp
        sp = target.add_shape(MSO_SHAPE.RECTANGLE, Pt(x), Pt(y), Pt(w), Pt(h)); self._strip(sp)
        if fill:
            sp.fill.solid(); sp.fill.fore_color.rgb = rgb(fill)
            if alpha is not None: self._alpha(sp, alpha)
        else: sp.fill.background()
        sp.line.fill.background()
        if rot: sp.rotation = rot
        if shadow: self._shadow(sp)
        if paras: self._fill_text(sp.text_frame, paras, align, anchor, m)
        sp.name = nm
        if line:
            if hand:
                sp.name = nm + " 바탕"
                self.pen(target, self.hand_rect(x, y, w, h, amp=0.55 * self.wobble), nm + " 테두리", line, lw)
                return grp
            sp.line.color.rgb = rgb(line); sp.line.width = Pt(lw)
        return sp

    def highlight(self, x, y, w, h, nm, rot=-1.0):
        if self.d["highlighter"]:
            self.box(x, y, w, h, nm, fill=PALETTE["highlighter"], alpha=55, rot=rot)

    # ---- role styles
    def heading_color(self): return dark(self.cc) if self.d["chapter_colors"] else PALETTE["ink"]

    def kind_style(self, kind):
        """kind → (fill, line, 제목색)"""
        if kind == "process":
            if self.d["chapter_colors"]: return tint(self.cc), self.cc, dark(self.cc)
            return PALETTE["fill"], (PALETTE["line"] if self.d["pen_stroke"] else None), PALETTE["ink"]
        if kind == "key":
            if self.d["pen_stroke"]: return tint(self.accent, 0.12), self.accent, dark(self.accent, 0.8)
            return self.accent, None, "FFFFFF"
        if kind == "accent":
            return "FFFFFF", self.accent, self.accent
        return "FFFFFF", (PALETTE["line"] if self.d["pen_stroke"] else PALETTE["ink"]), PALETTE["ink"]


# --------------------------------------------------------------------------- layout engine
LH = 1.32  # 줄 높이 배수


class Builder:
    def __init__(self, cv, spec, W, H, gap):
        self.cv, self.spec, self.W, self.H, self.gap = cv, spec, W, H, gap
        M = spec.get("page", {}).get("margin", 34)
        self.M = M
        self.XA, self.WA = M, 58
        self.XB = M + 58 + 16
        self.WC = round((W - 2 * M) * spec.get("page", {}).get("output_ratio", 0.275))
        self.XC = W - M - self.WC
        self.WB = self.XC - 18 - self.XB
        self.anchors = {}
        self.used = set()

    # ---------------- header / footer
    def header(self):
        cv, sp = self.cv, self.spec
        y = 24
        cv.text(0, y, self.W, 40, [[cv.P(sp["title"], 24.8, True, "000000", True)]], "제목", align="c")
        y += 35
        if sp.get("subtitle"):
            cv.text(0, y, self.W, 18, [[cv.P(sp["subtitle"], 10.5)]], "부제", align="c"); y += 35
        else:
            y += 10
        lanes = sp.get("lanes", {})
        g = PALETTE["gray"]
        cv.text(self.XA, y, 60, 14, [[cv.P(lanes.get("stage", "단계"), 8.5, True, g)]], "열 제목 단계")
        cv.text(self.XB, y, 200, 14, [[cv.P(lanes.get("content", "연구 내용과 방법"), 8.5, True, g)]], "열 제목 내용")
        cv.text(self.XC, y, 140, 14, [[cv.P(lanes.get("output", "주요 산출"), 8.5, True, g)]], "열 제목 산출")
        cv.seg(self.XA, y + 17, self.XC + self.WC, y + 17, "머리 구분선", lw=1.0 if cv.d["pen_stroke"] else 0.75)
        return y + 30

    def footer(self, y):
        cv = self.cv
        y += 18
        cv.seg(self.XA, y, self.XC + self.WC, y, "바닥 구분선", "8A8A8A", 0.75)
        y += 10
        if self.spec.get("legend", True):
            items = [("process", "분석 · 검증 절차"), ("output", "중간 산출"), ("key", "핵심 산출")]
            if "loop" in self.used: items.append(("loop", "환류"))
            lx = self.XA
            for kind, lab in items:
                if kind == "loop":
                    cv.seg(lx, y + 6.5, lx + 14, y + 6.5, "범례 환류", cv.accent, 1.2, head=True)
                else:
                    saved = cv.cc
                    if kind == "process" and cv.d["chapter_colors"]:
                        cv.cc = self.row_colors[min(3, len(self.row_colors) - 1)]
                    f, l, _ = cv.kind_style(kind)
                    cv.box(lx, y + 2, 14, 9, "범례 " + lab, fill=f, line=l, lw=0.9)
                    cv.cc = saved
                cv.text(lx + 19, y, 80, 13, [[cv.P(lab, 7.5, False, PALETTE["gray"])]], "범례 글 " + lab)
                lx += 19 + text_width(lab, 7.5) + 22
            y += 18
        if self.spec.get("footnote"):
            cv.text(self.XA, y, self.XC + self.WC - self.XA, 13,
                    [[cv.P(self.spec["footnote"], 7.5, False, PALETTE["gray"])]], "주석")
            y += 13
        return y

    # ---------------- rows
    def tile(self, y, i, row):
        cv = self.cv
        col = self.row_colors[i]
        rot = TILT[i % len(TILT)] if cv.d["tilted_tile"] else 0
        fill = col if cv.d["chapter_colors"] else PALETTE["ink"]
        cv.box(self.XA, y, 23, 23, f"{row.get('num', i + 1)} 표지", fill=fill, rot=rot,
               paras=[[cv.P(str(row.get("num", i + 1)), 11.5, True, "FFFFFF", True)]], align="c", m=(0, 0, 0, 0))
        lab = row.get("label", [])
        if isinstance(lab, str): lab = [lab]
        cv.text(self.XA, y + 29, 66, 13 * len(lab) + 4,
                [[cv.P(l, 9, True, cv.heading_color(), True)] for l in lab], f"{row.get('num', i + 1)} 이름")
        return y + 29 + 13 * len(lab)

    def run(self):
        sp = self.spec
        rows = sp["rows"]
        self.row_colors = []
        for i, r in enumerate(rows):
            c = r.get("color")
            c = NAMED.get(c, c) if c else PALETTE["chapters"][i % len(PALETTE["chapters"])]
            self.row_colors.append(c)
        if self.cv.d["paper_grid"]:
            self.grid()
        y = self.header()
        cx = self.XB + self.WB / 2
        for i, row in enumerate(rows):
            self.cv.cc = self.row_colors[i]
            top = y
            tb = self.tile(top, i, row)
            cy, open_bracket = self.stack(row.get("content", []), self.XB, self.WB, top)
            oy = self.out_stack(row.get("output", []), top)
            if i < len(rows) - 1:
                nxt = max(cy + self.gap, oy + 10, tb + 4)
                if open_bracket:
                    xs, by = open_bracket
                    self.bracket(xs, by, nxt, f"{i + 1}-{i + 2} 묶음")
                else:
                    self.cv.seg(cx, cy, cx, nxt, f"{i + 1}-{i + 2} 화살표", head=True)
                y = nxt
            else:
                y = max(cy, oy, tb)
        return self.footer(y)

    def grid(self):
        cv = self.cv
        sp = cv.SH.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Pt(self.W), Pt(self.H)); cv._strip(sp)
        spPr = sp._element.spPr
        for tag in ("a:solidFill", "a:noFill"):
            e = spPr.find(qn(tag))
            if e is not None: spPr.remove(e)
        patt = etree.Element(qn("a:pattFill")); patt.set("prst", "dotGrid")
        fg = etree.SubElement(patt, qn("a:fgClr")); c = etree.SubElement(fg, qn("a:srgbClr")); c.set("val", "D6D6D2")
        bg = etree.SubElement(patt, qn("a:bgClr")); c = etree.SubElement(bg, qn("a:srgbClr")); c.set("val", "FFFFFF")
        geom = spPr.find(qn("a:prstGeom")); geom.addnext(patt)
        sp.line.fill.background(); sp.name = "모눈 바탕"

    def bracket(self, xs, y_top, y_end, nm):
        cv = self.cv
        cx = self.XB + self.WB / 2
        for k, x in enumerate(xs): cv.seg(x, y_top, x, y_top + 8, f"{nm} 세로 {k + 1}")
        cv.seg(xs[0], y_top + 8, xs[-1], y_top + 8, f"{nm} 가로")
        cv.seg(cx, y_top + 8, cx, y_end, f"{nm} 화살표", head=True)

    # ---------------- content blocks
    def stack(self, blocks, x, w, y, sp=9):
        """블록을 위에서 아래로 쌓는다. (아래 끝 y, 열린 묶음괄호 정보) 반환"""
        open_br = None
        for k, b in enumerate(blocks):
            if open_br:  # 앞 블록이 묶음괄호를 남겼으면 여기로 화살표
                xs, by = open_br
                self.bracket(xs, by, by + 18, f"묶음 {b.get('type')}")
                y = by + 18; open_br = None
            if b.get("id"): self.anchors[b["id"]] = y
            y, open_br = getattr(self, "c_" + b["type"])(b, x, w, y)
            if not open_br and k < len(blocks) - 1: y += sp
        return y, open_br

    def _box_h(self, b):
        n = len(b.get("lines", []))
        bs = b.get("size", 8.5 if n <= 2 else 8)
        return max(40, 10 + 12.5 + n * bs * 1.3)

    def c_box(self, b, x, w, y, h=None):
        cv = self.cv
        kind = b.get("kind", "process")
        f, l, hc = cv.kind_style(kind)
        n = len(b.get("lines", []))
        bs = b.get("size", 8.5 if n <= 2 else 8)
        h = h or self._box_h(b)
        body_c = "FFFFFF" if (kind == "key" and not cv.d["pen_stroke"]) else PALETTE["ink"]
        paras = ([[cv.P(b["title"], 9.5, True, hc, True)]] if b.get("title") else []) + \
                [[cv.P(t, bs, False, body_c)] for t in b.get("lines", [])]
        cv.box(x, y, w, h, b.get("name", b.get("title", "상자")), fill=f, line=l, paras=paras,
               anchor="t" if n > 2 else "m", m=(8, 6, 6, 4) if n > 2 else (8, 4, 8, 4))
        if b.get("circle") and cv.d["red_pen_circle"]:
            cv.box(x - 6, y - 5, w + 12, h + 10, "빨간 펜 동그라미", line=cv.accent, lw=1.1, oval=True, rot=-3)
        return y + h, None

    def c_columns(self, b, x, w, y):
        items = b["items"]
        n = len(items); g = b.get("gap", 10)
        cw = (w - g * (n - 1)) / n
        stacks = [it if isinstance(it, list) else [it] for it in items]
        firsts = [s[0] for s in stacks]
        eq = None
        if all(f.get("type") == "box" for f in firsts):
            eq = max(self._box_h(f) for f in firsts)
        bottoms = []
        for k, st in enumerate(stacks):
            cx = x + k * (cw + g); yy = y
            for j, blk in enumerate(st):
                if blk.get("id"): self.anchors[blk["id"]] = yy
                if j == 0 and eq and blk.get("type") == "box":
                    yy, _ = self.c_box(blk, cx, cw, yy, h=eq)
                else:
                    yy, _ = getattr(self, "c_" + blk["type"])(blk, cx, cw, yy)
                if j < len(st) - 1: yy += 9
            bottoms.append(yy)
        bottom = max(bottoms)
        if b.get("join", "bracket") == "bracket":
            return bottom, ([x + k * (cw + g) + cw / 2 for k in range(n)], bottom)
        return bottom, None

    def c_mediation(self, b, x, w, y):
        """매개모형 삼각형: x → m → y, 직접경로는 점선"""
        cv = self.cv
        if b.get("caption"):
            cv.text(x, y, w, 11, [[cv.P(b["caption"], 7.5, True, PALETTE["gray"])]], "매개 제목")
        nw = min(46, (w - 4) / 3); nh = 20
        L = (x, y + 42); T = (x + (w - nw) / 2, y + 15); R = (x + w - nw, y + 42)
        fo, lo, _ = cv.kind_style("output")
        cv.box(*L, nw, nh, "매개 독립", fill=fo, line=lo, paras=[[cv.P(b["x"], 7.5, True)]], align="c", m=(0, 0, 0, 0))
        if b.get("circle_m", True) and cv.d["red_pen_circle"]:
            cv.box(T[0] - 7, T[1] - 6, nw + 14, nh + 12, "빨간 펜 동그라미", line=cv.accent, lw=1.1, oval=True, rot=-5)
        mfill = cv.cc if cv.d["chapter_colors"] else PALETTE["ink"]
        cv.box(*T, nw, nh, "매개 매개", fill=mfill, paras=[[cv.P(b["m"], 7.5, True, "FFFFFF")]], align="c", m=(0, 0, 0, 0))
        cv.box(*R, nw, nh, "매개 종속", fill=fo, line=lo, paras=[[cv.P(b["y"], 7.5, True)]], align="c", m=(0, 0, 0, 0))
        cv.seg(L[0] + nw / 2, L[1], T[0], T[1] + nh / 2, "매개 a경로", head=True)
        cv.seg(T[0] + nw, T[1] + nh / 2, R[0] + nw / 2, R[1], "매개 b경로", head=True)
        cv.seg(L[0] + nw, L[1] + nh / 2, R[0], R[1] + nh / 2, "매개 직접경로", PALETTE["gray"], 0.75, head=True, dash=True)
        yy = y + 66
        for k, note in enumerate(b.get("notes", [])):
            note = note if isinstance(note, dict) else {"text": note}
            if note.get("highlight"):
                cv.highlight(x - 2, yy + 0.5, min(w, text_width(note["text"], 7.5) + 6), 8.5, "형광펜 " + note["text"][:8], rot=-0.6)
            cv.text(x, yy, w, 11, [[cv.P(note["text"], 7.5, note.get("bold", k == 0),
                                          PALETTE["ink"] if note.get("bold", k == 0) else PALETTE["gray"])]], f"매개 수치 {k + 1}")
            yy += 10.5
        return max(y + 90, yy), None

    def c_list(self, b, x, w, y):
        cv = self.cv
        yy = y
        if b.get("caption"):
            cv.text(x, y, w, 11, [[cv.P(b["caption"], 7.5, True, PALETTE["gray"])]], "목록 제목"); yy += 15
        mc = cv.cc if cv.d["chapter_colors"] else PALETTE["ink"]
        for k, it in enumerate(b["items"]):
            lines = it if isinstance(it, list) else [it]
            if cv.d["check_bullets"]:
                p = [(x, yy + 5), (x + 2.2, yy + 7.8), (x + 6.5, yy + 1.8)]
                cv.pen(cv.SH, p, f"체크 {k + 1}", mc, 1.1)
            else:
                cv.box(x, yy + 3.5, 4, 4, f"글머리 {k + 1}", fill=mc, rot=12 if cv.d["pen_stroke"] else 0)
            cv.text(x + 9, yy, w - 9, 11 * len(lines), [[cv.P(t, 8)] for t in lines], f"항목 {k + 1}")
            yy += 10.5 * len(lines) + 4
        return yy, None

    def c_bar(self, b, x, w, y):
        cv = self.cv
        f, l, _ = cv.kind_style("output")
        h = max(24, 10 + 11 * len(b.get("lines", [])))
        cv.box(x, y, w, h, b.get("title", "막대"), fill=f, line=l)
        cv.text(x + 8, y, 54, h, [[cv.P(b["title"], 9.5, True, cv.heading_color(), True)]], "막대 제목", anchor="m")
        cv.text(x + 64, y, w - 70, h, [[cv.P(t, 8, False, PALETTE["ink"] if k == 0 else PALETTE["gray"])]
                                        for k, t in enumerate(b.get("lines", []))], "막대 내용", anchor="m")
        return y + h, None

    def c_caption(self, b, x, w, y):
        cv = self.cv
        n = len(b["lines"])
        cv.text(x, y, w, 12 * n + 2, [[cv.P(t, 8, False, PALETTE["gray"])] for t in b["lines"]], "설명")
        return y + 12 * n + 2, None

    def c_divider(self, b, x, w, y):
        self.cv.seg(x, y + 2, x + w, y + 2, "구분선", "8C9BAB" if self.cv.d["chapter_colors"] else "9A9A9A", 0.75, dash=True)
        return y + 5, None

    def c_labeled(self, b, x, w, y):
        cv = self.cv
        n = len(b["lines"])
        cv.text(x, y, 52, 26, [[cv.P(b["label"], 9, True, cv.heading_color(), True)]], "라벨 " + b["label"])
        cv.text(x + 54, y, w - 54, 13 * n, [[cv.P(t, 8.5)] for t in b["lines"]], "라벨 내용 " + b["label"])
        return y + 13 * n, None

    def _loop(self, c1, c3, ybase, label, accent, nm):
        cv = self.cv
        col = cv.accent if accent else (cv.cc if cv.d["chapter_colors"] else PALETTE["gray"])
        cv.path([(c3, ybase), (c3, ybase + 10), (c1, ybase + 10), (c1, ybase)], nm, col, 1.2 if accent else 0.9)
        if label:
            cv.text(min(c1, c3), ybase + 11, abs(c3 - c1), 11,
                    [[cv.P(label, 7.5, False, col if accent else PALETTE["gray"])]], nm + " 설명", align="c")
        if accent: self.used.add("loop")

    def c_pipeline(self, b, x, w, y):
        cv = self.cv
        steps = b["steps"]; n = len(steps)
        nw = b.get("node_w", min(60, (w - 11 * (n - 1)) / n)); ng = (w - n * nw) / (n - 1) if n > 1 else 0
        for i, st in enumerate(steps):
            sx = x + i * (nw + ng)
            kind = st.get("kind", "output")
            f, l, hc = cv.kind_style(kind)
            cv.box(sx, y, nw, 40, f"절차 {i + 1}", fill=f, line=l,
                   paras=[[cv.P(t, 8.5, True, hc if kind == "process" else PALETTE["ink"], True)] for t in st["lines"]],
                   align="c", m=(1, 2, 1, 2))
            if i < n - 1: cv.seg(sx + nw, y + 20, sx + nw + ng, y + 20, f"절차 화살표 {i + 1}", head=True)
        yy = y + 40
        lp = b.get("loop")
        if lp:
            c_from = x + lp["from"] * (nw + ng) + nw / 2; c_to = x + lp["to"] * (nw + ng) + nw / 2
            self._loop(c_to, c_from, yy, lp.get("label"), lp.get("accent", False), "절차 고리")
            yy += 22
        return yy, None

    def c_stages(self, b, x, w, y):
        cv = self.cv
        steps = b["steps"]; n = len(steps); g = 16
        pw = (w - g * (n - 1)) / n
        for i, st in enumerate(steps):
            sx = x + i * (pw + g)
            head, sub = st[0], (st[1] if len(st) > 1 else "")
            if cv.d["chapter_colors"]:
                f, l = tint(cv.cc, 0.07 + 0.07 * i), cv.cc
            else:
                f, l = "FFFFFF", (PALETTE["line"] if cv.d["pen_stroke"] else PALETTE["ink"])
            cv.box(sx, y, pw, 30, f"단계 {head}", fill=f, line=l,
                   paras=[[cv.P(head, 9.5, True, cv.heading_color(), True), cv.P("  " + sub, 8.5, False, PALETTE["gray"])]],
                   align="c", m=(2, 2, 2, 2))
            if i < n - 1: cv.seg(sx + pw, y + 15, sx + pw + g, y + 15, f"단계 화살표 {i + 1}", head=True)
        yy = y + 30
        lp = b.get("loop")
        if lp:
            c1 = x + pw / 2; c3 = x + (n - 1) * (pw + g) + pw / 2
            self._loop(c1, c3, yy, lp.get("label"), lp.get("accent", True), "환류 고리")
            yy += 24
        return yy, None

    def c_frame(self, b, x, w, y):
        cv = self.cv
        inner_y, ob = self.stack(b["blocks"], x + 10, w - 20, y + 12, sp=6)
        h = inner_y + 4 - y
        col = cv.cc if cv.d["chapter_colors"] else PALETTE["ink"]
        fr = cv.box(x, y, w, h, b.get("name", "묶음 틀"), line=col, lw=1.25 if cv.d["pen_stroke"] else 0.75)
        el = fr._element; tree = el.getparent(); tree.remove(el); tree.insert(3, el)
        return y + h, None

    # ---------------- output blocks
    def out_stack(self, blocks, y):
        cv, x, w = self.cv, self.XC, self.WC
        yy = y + 2
        for b in blocks:
            if b.get("at") in self.anchors: yy = max(yy, self.anchors[b["at"]])
            yy = getattr(self, "o_" + b["type"])(b, x, w, yy) + b.get("space_after", 12)
        return yy - 12 if blocks else y

    def o_heading(self, b, x, w, y):
        cv = self.cv
        lines = b.get("lines", [])
        if b.get("highlight"):
            cv.highlight(x - 2, y + 7.5, min(w, text_width(b["title"], 9.5) + 4), 5.5, "형광펜 " + b["title"][:8], rot=-0.8)
        if b.get("underline") and cv.d["pen_underline"]:
            tw = min(w, text_width(b["title"], 9.5))
            cv.pen(cv.SH, cv.hand_line(x, y + 14.5, x + tw, y + 14.5), "펜 밑줄", cv.cc if cv.d["chapter_colors"] else cv.accent, 1.1)
        cv.text(x, y, w, 13 + 11 * len(lines) + 4,
                [[cv.P(b["title"], 9.5 if len(lines) else 9.5, True, cv.heading_color(), True)]] +
                [[cv.P(t, 8.5)] for t in lines], "산출 " + b["title"][:10])
        return y + 13 + 11 * len(lines)

    def o_stats(self, b, x, w, y):
        cv = self.cv
        cols = b.get("cols", 2); cw = w / cols
        for i, it in enumerate(b["items"]):
            sx = x + (i % cols) * cw; sy = y - 3 + (i // cols) * 42
            if it.get("highlight"):
                cv.highlight(sx - 2, sy + 11, text_width(it["value"], 17) + 4, 9, f"형광펜 수치 {i + 1}",
                             rot=-1.5 if i % 2 == 0 else 1)
            cv.text(sx, sy, cw, 22, [[cv.P(it["value"], 17, True, PALETTE["ink"], True)]], f"수치 {i + 1}")
            cv.text(sx, sy + 22, cw, 12, [[cv.P(it["label"], 7.5)]], f"수치 설명 {i + 1}")
        rows = math.ceil(len(b["items"]) / cols)
        return y + rows * 42 - 6

    def o_keybox(self, b, x, w, y):
        cv = self.cv
        f, l, hc = cv.kind_style("key")
        solid = not cv.d["pen_stroke"]
        lines = b.get("lines", [])
        h = 26 + 20 + 11 * len(lines)
        if cv.d["offset_shadow"]:
            cv.box(x + 3.5, y + 3.5, w, h, "핵심 산출 그림자", fill=PALETTE["ink"])
        paras = [[cv.P(b.get("eyebrow", ""), 8, not solid, "F3E3E1" if solid else cv.accent)],
                 [cv.P(b["value"], 15, True, "FFFFFF" if solid else hc, True)]] + \
                [[cv.P(t, 8, False, "FFFFFF" if solid else PALETTE["ink"])] for t in lines]
        cv.box(x, y, w, h, "핵심 산출", fill=f, line=l, lw=1.4 if cv.d["pen_stroke"] else None,
               paras=paras, anchor="t", m=(10, 8, 8, 6))
        if cv.d["washi_tape"]:
            cv.box(x - 6, y - 4, 34, 10, "마스킹테이프 1", fill=PALETTE["tape"], alpha=75, rot=-9)
            cv.box(x + w - 28, y + h - 6, 34, 10, "마스킹테이프 2", fill=PALETTE["tape"], alpha=75, rot=-9)
        if b.get("stamp") and cv.d["stamp"]:
            cv.box(x + w - 44, y - 9, 40, 17, "도장", fill="FFFFFF", line=cv.accent, lw=1.3, rot=-8,
                   paras=[[cv.P(b["stamp"], 8, True, cv.accent, True)]], align="c", m=(0, 0, 0, 0))
        return y + h

    def o_accentbox(self, b, x, w, y):
        cv = self.cv
        lines = b.get("lines", [])
        h = 20 + 11 * (len(lines) + 1)
        cv.box(x, y, w, h, "강조 산출", fill="FFFFFF", line=cv.accent, lw=1.2 if cv.d["pen_stroke"] else 1.0,
               paras=[[cv.P(b["title"], 9.5, True, cv.accent, True)]] + [[cv.P(t, 8.5)] for t in lines],
               m=(10, 4, 8, 4))
        return y + h

    def o_note(self, b, x, w, y):
        cv = self.cv
        lines = b.get("lines", [])
        h = 22 + 11 * len(lines)
        if cv.d["sticky_note"]:
            cv.box(x - 2, y, w - 25, h, "메모지 " + b.get("title", ""), fill=PALETTE["sticky"], rot=2.2, shadow=True,
                   paras=[[cv.P(b.get("title", ""), 8, True, "5A4A10")]] + [[cv.P(t, 8, False, "4A4A4A")] for t in lines],
                   m=(9, 4, 6, 4))
        else:
            cv.text(x, y + 4, w, h, [[cv.P(b.get("title", ""), 8, True, PALETTE["gray"])]] +
                    [[cv.P(t, 8, False, PALETTE["gray"])] for t in lines], "메모 " + b.get("title", ""))
        return y + h

    def o_spacer(self, b, x, w, y):
        return y + b.get("h", 10)


# --------------------------------------------------------------------------- deck helpers
def move_slide(prs, slide, position):
    lst = prs.slides._sldIdLst
    ids = list(lst)
    el = ids[-1]
    lst.remove(el)
    lst.insert(max(0, min(position - 1, len(ids) - 1)), el)


def new_slide(prs):
    layout = min(prs.slide_layouts, key=lambda l: len(l.placeholders))
    s = prs.slides.add_slide(layout)
    for ph in list(s.placeholders):
        ph._element.getparent().remove(ph._element)
    return s


def build_once(args, spec, decor, gap):
    if args.deck:
        prs = Presentation(args.deck)
    else:
        prs = Presentation()
        prs.slide_width, prs.slide_height = Emu(int(595.25 * EMU)), Emu(int(841.9 * EMU))
    W, H = prs.slide_width / EMU, prs.slide_height / EMU
    style = {"fonts": {"heading": "Noto Serif CJK KR", "body": "Noto Sans CJK KR"}}
    style.update(spec.get("style", {}))
    style["fonts"] = {**{"heading": "Noto Serif CJK KR", "body": "Noto Sans CJK KR"}, **style.get("fonts", {})}
    slide = new_slide(prs)
    cv = Canvas(slide, style, decor, args.seed)
    b = Builder(cv, spec, W, H, gap)
    last = b.run()
    if args.position:
        move_slide(prs, slide, args.position)
    return prs, last, H, cv.warn


def resolve_decor(spec, args):
    preset = args.preset or spec.get("style", {}).get("preset", "hand-annotated")
    if preset not in PRESETS:
        sys.exit(f"알 수 없는 프리셋: {preset} (가능: {', '.join(PRESETS)})")
    d = dict(PRESETS[preset])
    for k, v in spec.get("style", {}).get("decor", {}).items():
        if k not in d: print(f"[경고] 알 수 없는 decor 키 무시: {k}")
        else: d[k] = bool(v)
    for flag, val in ((args.on, True), (args.off, False)):
        for k in filter(None, (flag or "").split(",")):
            k = k.strip()
            if k not in d: sys.exit(f"알 수 없는 decor 키: {k} (가능: {', '.join(DECOR_KEYS)})")
            d[k] = val
    return preset, d


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", nargs="?"); ap.add_argument("--out")
    ap.add_argument("--deck"); ap.add_argument("--position", type=int)
    ap.add_argument("--preset", choices=list(PRESETS)); ap.add_argument("--on"); ap.add_argument("--off")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--list-decor", action="store_true", help="장식 요소 목록과 프리셋 출력")
    args = ap.parse_args()
    if args.list_decor:
        for p, d in PRESETS.items():
            print(f"{p:15s}", ", ".join(k for k, v in d.items() if v) or "(장식 없음)")
        return
    if not args.spec or not args.out:
        ap.error("spec 과 --out 이 필요합니다")
    spec = json.load(open(args.spec, encoding="utf-8"))
    preset, decor = resolve_decor(spec, args)
    bottom_limit = None
    for gap in (22, 18, 14, 12):
        prs, last, H, warns = build_once(args, spec, decor, gap)
        bottom_limit = H - 20
        if last <= bottom_limit: break
    prs.save(args.out)
    print(f"저장: {args.out}  (프리셋 {preset}, 행 간격 {gap}pt, 내용 끝 {last:.0f}pt / 쪽 높이 {H:.0f}pt)")
    print("켜진 장식:", ", ".join(k for k, v in decor.items() if v) or "없음")
    if last > bottom_limit:
        print(f"[넘침] 내용이 쪽 아래 여백을 {last - bottom_limit:.0f}pt 넘습니다. 행·줄을 줄이세요.")
    for w in dict.fromkeys(warns): print(w)


if __name__ == "__main__":
    main()
