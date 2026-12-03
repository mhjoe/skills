"""Significance check for a hypothesis–test ledger (how strong is the evidence, and can we say so?).

Input: a CSV ledger, one row per test. Columns (only hypothesis, label, estimate are required):
  hypothesis     e.g. P1, P2 (rows with the same id are summarised together)
  label          the specification (e.g. "TWFE main", "CS covariate-adjusted")
  role           primary | robustness | secondary | exploratory | diagnostic  (default: robustness)
                 primary    = the single pre-specified test of the hypothesis
                 diagnostic = an assumption test (pre-trend, balance, overidentification):
                              a small p means the ASSUMPTION FAILS, not that the hypothesis is supported
  expected_sign  + | - | (blank = two-sided, no direction)
  estimate, se   point estimate and standard error (se gives a normal-approximation p)
  p              analytic p-value, if available (preferred)
  p_boot, B      bootstrap / permutation p and number of replications
  ci_lo, ci_hi   confidence interval (used for a consistency check)
  family         multiple-testing family for Benjamini–Hochberg (default: hypothesis + role)
  posthoc        yes if the test was added after seeing results
  kind           effect (default) | contrast (difference between estimates) | test (a test statistic,
                 e.g. Wald/chi2). Only 'effect' rows enter the sign and estimate-range summary.

Rules applied:
  1. p used = analytic p; else bootstrap p; else normal approximation from estimate/se.
  2. A bootstrap/permutation p of 0 is NOT 0: two-sided resolution is 2/(B+1). With B = 999 the
     smallest claimable p is 0.002, so "p < 0.001" cannot be claimed from that bootstrap alone
     (needs B >= 1999; 9,999 recommended). The normal-approximation p is shown next to it.
  3. Levels: *** p<0.001, ** p<0.01, * p<0.05, n.s. — a level is claimed only if the p (or its
     resolution bound) is below it.
  4. Benjamini–Hochberg within each family of secondary / exploratory tests that has more than one test.
     The primary test (one pre-specified test) and robustness re-estimations are not adjusted.
  5. Consistency: CI excluding 0 should agree with p<0.05; estimate sign should match expected_sign.
  6. Per hypothesis: primary-test level, sign agreement across all specifications, weakest specification,
     and diagnostics that reject their assumption.
Significance is necessary, not sufficient, for a publishable claim; see references/03 §3-1.

Usage:
  python p_check.py ledger.csv [--md report.md]
"""
import argparse
import csv
import math
import sys

sys.stdout.reconfigure(encoding="utf-8")
LEVELS = [(0.001, "***", "p<0.001"), (0.01, "**", "p<0.01"), (0.05, "*", "p<0.05")]


def fnum(x):
    try:
        x = (x or "").strip()
        return float(x) if x not in ("", "nan", "NaN", "NA") else None
    except ValueError:
        return None


def norm_p(z):
    return math.erfc(abs(z) / math.sqrt(2))


def bh(ps):
    n = len(ps)
    order = sorted(range(n), key=lambda i: ps[i])
    adj, running = [0.0] * n, 1.0
    for rank in range(n, 0, -1):
        i = order[rank - 1]
        running = min(running, ps[i] * n / rank)
        adj[i] = min(running, 1.0)
    return adj


def level(p):
    for cut, star, txt in LEVELS:
        if p < cut:
            return star, txt
    return "n.s.", "p≥0.05"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ledger")
    ap.add_argument("--md", default=None, help="write a markdown report here")
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.ledger, encoding="utf-8-sig")))
    if not rows:
        sys.exit("empty ledger")

    out = []
    for r in rows:
        est, se = fnum(r.get("estimate")), fnum(r.get("se"))
        p_an, p_bt, B = fnum(r.get("p")), fnum(r.get("p_boot")), fnum(r.get("B"))
        lo, hi = fnum(r.get("ci_lo")), fnum(r.get("ci_hi"))
        role = (r.get("role") or "robustness").strip().lower()
        z = est / se if (est is not None and se) else None
        p_norm = norm_p(z) if z is not None else None
        notes, resolution = [], None
        if p_an is not None:
            p_used, source = p_an, "analytic"
        elif p_bt is not None:
            source = "bootstrap"
            if B:
                resolution = 2 / (B + 1)
            if p_bt == 0 and resolution:
                p_used = resolution          # claim only "p < resolution"
                notes.append(f"bootstrap p=0 → only p<{resolution:.4f} claimable (B={int(B)})")
                if resolution >= 0.001:
                    notes.append("cannot certify p<0.001 by bootstrap: use B≥1999 (9,999 recommended)")
            else:
                p_used = p_bt
        elif p_norm is not None:
            p_used, source = p_norm, "normal approx."
        else:
            p_used, source = None, "none"
            notes.append("no p, se or bootstrap p given")
        bound = source == "bootstrap" and p_bt == 0
        star, txt = level(p_used) if p_used is not None else ("?", "unknown")
        if bound and p_used is not None:
            # p is only known to be below the resolution bound: claim the strictest level the bound clears
            star, _ = level(p_used * (1 - 1e-12)) if p_used > 0 else ("***", "")
            txt = f"p<{p_used:.4f}"
        if role == "diagnostic" and p_used is not None:
            star, txt = ("", "assumption rejected (p<0.05)") if p_used < 0.05 else ("", "not rejected (p≥0.05)")
        exp = (r.get("expected_sign") or "").strip()
        if est is not None and exp in ("+", "-") and role != "diagnostic" and (r.get("kind") or "effect").strip().lower() == "effect":
            if (est > 0) != (exp == "+"):
                notes.append("sign opposite to expectation")
        if lo is not None and hi is not None and p_used is not None and role != "diagnostic":
            excl = lo > 0 or hi < 0
            if excl != (p_used < 0.05):
                notes.append("CI and p disagree at 0.05")
        if role == "diagnostic" and p_used is not None and p_used < 0.05:
            notes.append("ASSUMPTION REJECTED at 0.05")
        if (r.get("posthoc") or "").strip().lower() in ("yes", "y", "true", "1"):
            notes.append("post hoc")
        kind = (r.get("kind") or "effect").strip().lower()
        out.append({**r, "role": role, "kind": kind, "z": z, "p_norm": p_norm, "p_used": p_used, "source": source,
                    "resolution": resolution, "star": star, "level": txt, "notes": notes,
                    "family": (r.get("family") or f"{r.get('hypothesis')}|{role}").strip()})

    # BH within families with >1 test (skip primary)
    fams = {}
    for i, o in enumerate(out):
        # BH only across distinct tests (secondary / exploratory); robustness rows re-estimate the same
        # hypothesis and the primary test is a single pre-specified test, so neither is adjusted
        if o["role"] in ("secondary", "exploratory") and o["p_used"] is not None:
            fams.setdefault(o["family"], []).append(i)
    for idx in fams.values():
        if len(idx) > 1:
            for i, q in zip(idx, bh([out[i]["p_used"] for i in idx])):
                out[i]["p_bh"] = q

    def fmt(x, d=4):
        if x is None:
            return "—"
        return f"{x:.2e}" if (abs(x) < 1e-4 and x != 0) else f"{x:.{d}f}"

    L = ["# Significance check", "",
         "| hypothesis | role | specification | estimate | z | p (used) | source | level | BH p | notes |",
         "|---|---|---|--:|--:|--:|---|---|--:|---|"]
    for o in out:
        L.append(f"| {o.get('hypothesis')} | {o['role']} | {o.get('label')} | {fmt(fnum(o.get('estimate')))} | "
                 f"{fmt(o['z'], 2)} | {fmt(o['p_used'])} | {o['source']} | {o['level']} {o['star'] if o['star'] not in ('n.s.', '?') else ''} | "
                 f"{fmt(o.get('p_bh'))} | {'; '.join(o['notes'])} |")
    L += ["", "## Per hypothesis", "",
          "| hypothesis | primary test | tests | same sign in all effects | effect range | p<0.05 | p<0.01 | p<0.001 | weakest spec (p) | diagnostics rejected |",
          "|---|---|--:|---|---|--:|--:|--:|---|---|"]
    for h in dict.fromkeys(o.get("hypothesis") for o in out):
        hs = [o for o in out if o.get("hypothesis") == h and o["role"] != "diagnostic"]
        he = [o for o in hs if o["kind"] == "effect"]
        dg = [o for o in out if o.get("hypothesis") == h and o["role"] == "diagnostic"]
        prim = [o for o in hs if o["role"] == "primary"]
        ests = [fnum(o.get("estimate")) for o in he if fnum(o.get("estimate")) is not None]
        ps = [o["p_used"] for o in hs if o["p_used"] is not None]
        same = "yes" if ests and (all(e > 0 for e in ests) or all(e < 0 for e in ests)) else ("—" if not ests else "NO")
        weakest = max((o for o in hs if o["p_used"] is not None), key=lambda o: o["p_used"], default=None)
        rej = [o.get("label") for o in dg if o["p_used"] is not None and o["p_used"] < 0.05]
        L.append(f"| {h} | {prim[0]['level'] if prim else '— (none marked)'} | {len(hs)} | {same} | "
                 f"{fmt(min(ests), 3) if ests else '—'} ~ {fmt(max(ests), 3) if ests else '—'} | "
                 f"{sum(p < 0.05 for p in ps)}/{len(ps)} | {sum(p < 0.01 for p in ps)}/{len(ps)} | {sum(p < 0.001 for p in ps)}/{len(ps)} | "
                 f"{(weakest.get('label') + ' (' + fmt(weakest['p_used']) + ')') if weakest else '—'} | {', '.join(rej) if rej else 'none'} |")
    L += ["", "Levels are claimed only below the stated cut-off; a bootstrap p of 0 is reported as p<2/(B+1).",
          "Significance is necessary but not sufficient: report effect sizes with CIs, robustness agreement, "
          "and identification diagnostics (references/03 §3-1)."]
    text = "\n".join(L)
    print(text)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(text + "\n")


if __name__ == "__main__":
    main()
