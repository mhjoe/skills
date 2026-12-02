"""Cross-check decimal numbers in a manuscript against analysis result files.

Every decimal number in the manuscript text (up to the reference list) should be traceable
to a result file produced by code. This script lists the numbers it could NOT trace, so a
human (or agent) checks only those. It is a screening tool, not a proof:
  - a match can be coincidental (common values such as 0.5),
  - derived numbers (differences, means, AME ± 1.96·SE intervals) will show as unmatched
    unless the result files also contain them -> write such derived values to the result
    files in code, then they become traceable (recommended practice).

Matching: a manuscript value x with d decimals matches if some result value v satisfies
round(v, d) == x, or round(100·v, d) == x (proportion reported as percent) when --percent.
Signs are compared as written; unicode minus (−) is treated as '-'.

Usage:
  python check_numbers.py manuscript.md results_dir [more_dirs_or_files ...]
      [--stop "## References"] [--percent] [--min-decimals 1] [--ignore-before "**Title**"]
Exit code 0 always; read the report.
"""
import argparse, os, re, sys

sys.stdout.reconfigure(encoding="utf-8")
NUM = re.compile(r"(?<![\w.])([-−+]?\d{1,3}(?:,\d{3})+(?:\.\d+)?|[-−+]?\d+\.\d+)(?![\w.]*\d)")

def to_float(tok):
    return float(tok.replace("−", "-").replace(",", "").replace("+", ""))

def decimals(tok):
    return len(tok.split(".")[1]) if "." in tok else 0

def collect_results(paths):
    vals = []
    for p in paths:
        files = [p] if os.path.isfile(p) else [os.path.join(r, f) for r, _, fs in os.walk(p) for f in fs]
        for f in files:
            if not f.lower().endswith((".txt", ".csv", ".json", ".md", ".tsv")):
                continue
            try:
                txt = open(f, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            for m in re.finditer(r"[-−]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", txt.replace(",", "")):
                try:
                    vals.append(float(m.group(0).replace("−", "-")))
                except ValueError:
                    pass
    return vals

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("manuscript")
    ap.add_argument("results", nargs="+")
    ap.add_argument("--stop", default="## References")
    ap.add_argument("--ignore-before", default=None, help="skip lines before this prefix (e.g. a working header)")
    ap.add_argument("--percent", action="store_true", help="also match proportions reported as percentages")
    ap.add_argument("--min-decimals", type=int, default=1)
    a = ap.parse_args()

    vals = collect_results(a.results)
    index = {d: set() for d in range(0, 5)}
    for v in vals:
        for d in index:
            index[d].add(round(v, d))
            index[d].add(round(abs(v), d))
            if a.percent:
                index[d].add(round(100 * v, d))
                index[d].add(round(abs(100 * v), d))
    lines = open(a.manuscript, encoding="utf-8").read().splitlines()
    on = a.ignore_before is None
    checked, unmatched = 0, []
    for no, ln in enumerate(lines, 1):
        s = ln.strip()
        if not on:
            on = s.startswith(a.ignore_before)
            if not on:
                continue
        if a.stop and s.startswith(a.stop):
            break
        if s.startswith("![") or s.startswith("Alt text"):
            continue
        for m in NUM.finditer(ln):
            tok = m.group(1)
            d = decimals(tok)
            if d < a.min_decimals:
                continue
            x = to_float(tok)
            checked += 1
            if round(abs(x), d) not in index[min(d, 4)]:
                ctx = ln[max(0, m.start() - 40): m.end() + 30].replace("\n", " ")
                unmatched.append((no, tok, ctx))
    print(f"Result values indexed: {len(vals):,} | manuscript numbers checked: {checked:,} | untraced: {len(unmatched)}")
    for no, tok, ctx in unmatched:
        print(f"  L{no:<5} {tok:<10} …{ctx}…")

if __name__ == "__main__":
    main()
