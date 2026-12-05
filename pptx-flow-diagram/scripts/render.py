#!/usr/bin/env python3
"""
render.py — 슬라이드를 PNG로 렌더링해 눈으로 점검한다.

  python render.py DECK.pptx --slide 3 --out slide3.png [--width 2000]
  python render.py DECK.pptx --slide 3 --out crop.png --crop 100,300,400,420   # pt 단위 확대

1순위: Windows + PowerPoint(COM). 도형·글꼴이 사용자가 보는 화면과 가장 가깝다.
2순위: LibreOffice(soffice) → PDF → PyMuPDF. 글꼴 대체로 폭이 달라질 수 있다.
"""
import argparse, os, shutil, subprocess, sys, tempfile


def via_powerpoint(deck, slide, out, width):
    ps = (
        "$pp=New-Object -ComObject PowerPoint.Application;"
        f"$p=$pp.Presentations.Open('{deck}',$true,$false,$false);"
        f"$p.Slides({slide}).Export('{out}','PNG',{width},0);"
        "$p.Close();$pp.Quit()"
    )
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
    return r.returncode == 0 and os.path.exists(out)


def via_soffice(deck, slide, out, width):
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return False
    import fitz  # PyMuPDF
    tmp = tempfile.mkdtemp()
    subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", tmp, deck], capture_output=True)
    pdf = os.path.join(tmp, os.path.splitext(os.path.basename(deck))[0] + ".pdf")
    if not os.path.exists(pdf):
        return False
    page = fitz.open(pdf)[slide - 1]
    zoom = width / page.rect.width
    page.get_pixmap(matrix=fitz.Matrix(zoom, zoom)).save(out)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("deck"); ap.add_argument("--slide", type=int, default=1)
    ap.add_argument("--out", required=True); ap.add_argument("--width", type=int, default=2000)
    ap.add_argument("--crop", help="x0,y0,x1,y1 (pt). 렌더 후 그 영역만 잘라 저장")
    a = ap.parse_args()
    deck, out = os.path.abspath(a.deck), os.path.abspath(a.out)
    ok = (sys.platform == "win32" and via_powerpoint(deck, a.slide, out, a.width)) or via_soffice(deck, a.slide, out, a.width)
    if not ok:
        sys.exit("렌더링 실패: PowerPoint(COM)도 LibreOffice도 쓸 수 없습니다.")
    if a.crop:
        from PIL import Image
        from pptx import Presentation
        W = Presentation(deck).slide_width / 12700
        im = Image.open(out); s = im.width / W
        x0, y0, x1, y1 = [float(v) for v in a.crop.split(",")]
        im.crop((int(x0 * s), int(y0 * s), int(x1 * s), int(y1 * s))).save(out)
    print(out)


if __name__ == "__main__":
    main()
