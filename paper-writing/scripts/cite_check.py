"""Author-year citation cross-check for Markdown manuscripts.

Finds in-text citations such as (Flanagan et al., 2011), (Morley et al., 2020, 2023),
Gök and Edler (2012), (Ministry of Science and ICT, 2021a) and compares them with the
reference list. Reports:
  - cited but missing from the reference list
  - listed but never cited
It does not verify bibliographic details (use Crossref/DOI lookup for that).

Usage:
  python cite_check.py manuscript.md [--refs-heading "## References"] [--refs-end "---"]

Assumptions: reference entries are bullet lines starting with "- Surname, ..." and contain
"(YYYY[a-z]?)". Citation keys are (first-author surname, year+suffix).
"""
import argparse, re, sys, unicodedata

sys.stdout.reconfigure(encoding="utf-8")

def norm(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z]", "", s.lower())

YEAR = r"(?:19|20)\d{2}[a-z]?"

def name_key(first):
    """Surname key: drop leading lowercase particles (de, la, van ...); organisations keep full name."""
    toks = first.split()
    while len(toks) > 1 and toks[0][:1].islower():
        toks = toks[1:]
    return norm(" ".join(toks)) if len(toks) > 2 else norm(toks[-1]) if toks else ""

def ref_keys(ref_lines):
    keys = {}
    for ln in ref_lines:
        m = re.match(r"\s*[-*]\s+(.+?)\s*\((" + YEAR + r")\)", ln)
        if not m:
            continue
        authors, year = m.group(1), m.group(2)
        first = re.split(r",|\band\b|&", authors)[0].strip()
        # organisational authors: keep the whole name
        key = (name_key(first), year)
        keys[key] = ln.strip()[:90]
    return keys

def cited_keys(text):
    keys = set()
    # parenthetical groups: (A et al., 2011; B and C, 2012a, 2013)
    for grp in re.findall(r"\(([^()]*?" + YEAR + r"[^()]*?)\)", text):
        for part in grp.split(";"):
            m = re.match(r"\s*(?:e\.g\.,?\s*|see\s+|cf\.\s*)?(.+?),\s*((?:" + YEAR + r")(?:,\s*" + YEAR + r")*)\s*$", part.strip())
            if not m:
                continue
            name = m.group(1)
            first = re.split(r"\bet al\.|\band\b|&", name)[0].strip()
            for y in re.findall(YEAR, m.group(2)):
                keys.add((first, y))
    # narrative: Gök and Edler (2012); Flanagan et al. (2011); Bloom et al., 2013 handled above
    for name, ys in re.findall(r"([A-Z][\w'’\-À-ž]+(?:\s+(?:et al\.|and\s+[A-Z][\w'’\-À-ž]+))?)\s+\(((?:" + YEAR + r")(?:,\s*" + YEAR + r")*)\)", text):
        first = re.split(r"\bet al\.|\band\b", name)[0].strip()
        for y in re.findall(YEAR, ys):
            keys.add((first, y))
    out = set()
    for first, y in keys:
        out.add((name_key(first), y, first))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--refs-heading", default="## References")
    ap.add_argument("--refs-end", default="---")
    a = ap.parse_args()
    lines = open(a.path, encoding="utf-8").read().splitlines()
    try:
        i = next(k for k, l in enumerate(lines) if l.strip().startswith(a.refs_heading))
    except StopIteration:
        sys.exit(f"reference heading '{a.refs_heading}' not found")
    j = next((k for k in range(i + 1, len(lines)) if lines[k].strip() == a.refs_end), len(lines))
    body = "\n".join(lines[:i])
    refs = ref_keys(lines[i + 1:j])
    cites = cited_keys(body)

    ref_by_key = {k: v for k, v in refs.items()}
    matched, missing = set(), []
    for key_name, y, raw in sorted(cites):
        hit = [k for k in ref_by_key if k[1] == y and (k[0] == key_name or k[0].startswith(key_name) or key_name.startswith(k[0]))]
        if hit:
            matched.update(hit)
        else:
            missing.append(f"{raw} ({y})")
    uncited = [v for k, v in ref_by_key.items() if k not in matched]
    print(f"Reference entries: {len(refs)} | distinct in-text citation keys: {len(cites)}")
    print(f"\nCited but not in reference list ({len(missing)}):")
    for m in missing:
        print("  -", m)
    print(f"\nIn reference list but not cited ({len(uncited)}):")
    for u in uncited:
        print("  -", u)
    if not missing and not uncited:
        print("\nOK: citations and references match one-to-one.")

if __name__ == "__main__":
    main()
