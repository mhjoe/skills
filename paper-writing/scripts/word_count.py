"""Manuscript word counter for journal length limits (Markdown manuscripts).

Counts words per top-level section and in total, between a start marker and an
end marker, so that working notes (header blocks, checklists) are excluded.
Most social-science journals count title + abstract + main text + tables +
references; check the journal's rule and choose markers accordingly.

Usage:
  python word_count.py manuscript.md
  python word_count.py manuscript.md --start "**Title**" --end "## Supplementary" --abstract "## Abstract"
  python word_count.py manuscript.md --exclude-tables

Rules:
  - A "word" is a whitespace-separated token containing at least one letter or digit,
    after Markdown syntax (*, _, ~, |, #, >, links, images) is stripped.
  - Image lines and Alt text lines are excluded (journals do not count them in the text).
"""
import argparse, re, sys

sys.stdout.reconfigure(encoding="utf-8")

def clean(line: str) -> str:
    line = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", line)          # images
    line = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line)       # links -> text
    line = re.sub(r"[*_~`#>|]", " ", line)                     # md syntax
    line = re.sub(r"\\", " ", line)
    return line

def words(line: str) -> int:
    return sum(1 for t in clean(line).split() if re.search(r"[A-Za-z0-9가-힣]", t))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--start", default="**Title**", help="first line (prefix) to count")
    ap.add_argument("--end", default="## Supplementary", help="line prefix where counting stops (exclusive)")
    ap.add_argument("--abstract", default="## Abstract", help="heading of the abstract section")
    ap.add_argument("--exclude-tables", action="store_true", help="do not count Markdown table rows")
    ap.add_argument("--limit", type=int, default=None, help="journal limit, to print the remaining margin")
    a = ap.parse_args()

    lines = open(a.path, encoding="utf-8").read().splitlines()
    on, sec, per, total = False, "(front matter)", {}, 0
    abstract_words, in_abs = 0, False
    for ln in lines:
        s = ln.strip()
        if not on and s.startswith(a.start):
            on = True
        if on and a.end and s.startswith(a.end):
            break
        if not on:
            continue
        if s.startswith("Alt text:") or s.startswith("!["):
            continue
        if s.startswith("|") and (a.exclude_tables or re.fullmatch(r"\|[\s:\-|]+\|?", s)):
            continue
        if s.startswith("## "):
            sec = s[3:].strip()
            in_abs = s.startswith(a.abstract)
            if in_abs:
                continue
        elif s.startswith("#"):
            in_abs = False if s.startswith("## ") else in_abs
        n = words(ln)
        per[sec] = per.get(sec, 0) + n
        total += n
        if in_abs and not s.startswith("#") and s != "---":
            abstract_words += n

    print(f"{'Section':<45}{'Words':>8}")
    for k, v in per.items():
        print(f"{k[:44]:<45}{v:>8,}")
    print("-" * 53)
    print(f"{'TOTAL (start..end)':<45}{total:>8,}")
    print(f"{'Abstract':<45}{abstract_words:>8,}")
    if a.limit:
        print(f"{'Margin to limit ' + format(a.limit, ','):<45}{a.limit - total:>8,}")

if __name__ == "__main__":
    main()
