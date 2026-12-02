"""Review-loop gate: decides whether another simulated review round is justified.

Reads a review ledger (CSV, one row per reviewer comment) and reports convergence,
recurring root issues and the exit decision defined in references/06_review_loop.md.

Ledger columns (header required; extra columns are ignored):
  round      integer, 1 = first full review of a complete draft
  version    manuscript version reviewed (e.g. v0.16)
  issue_id   unique id (e.g. R4-M1)
  root_id    id shared by comments that stem from the same underlying problem
  severity   fatal | major | minor
  class      A (error) | B (compliance) | C (logic/claim>evidence) |
             D (data limit, unfixable with current data) | E (enhancement) | F (preference)
  origin     new | repeat | revision  (revision = created by the previous round's change)
  status     open | fixed | disclosed | reserved | rejected
  note       free text

Usage:
  python review_gate.py ledger.csv [--budget 3]
"""
import argparse, csv, sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")
MUST_FIX = {"A", "B", "C"}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ledger")
    ap.add_argument("--budget", type=int, default=3, help="max full review rounds (default 3)")
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.ledger, encoding="utf-8-sig")))
    if not rows:
        sys.exit("empty ledger")
    for r in rows:
        r["round"] = int(r["round"])
        r["class"] = r["class"].strip().upper()[:1]
        r["severity"] = r["severity"].strip().lower()
        r["origin"] = r["origin"].strip().lower()
        r["status"] = r["status"].strip().lower()
    rounds = sorted({r["round"] for r in rows})
    last = rounds[-1]

    print("== Convergence by round ==")
    print(f"{'round':<6}{'ver':<8}{'fatal':>6}{'major':>6}{'minor':>6} | {'new A/B/C (≥major)':>19} {'repeat':>7} {'by-revision':>12} {'D':>4} {'E/F':>5}")
    for k in rounds:
        rr = [r for r in rows if r["round"] == k]
        sev = Counter(r["severity"] for r in rr)
        new_must = sum(1 for r in rr if r["class"] in MUST_FIX and r["origin"] == "new" and r["severity"] in ("fatal", "major"))
        rep = sum(1 for r in rr if r["origin"] == "repeat")
        rev = sum(1 for r in rr if r["origin"] == "revision")
        d = sum(1 for r in rr if r["class"] == "D")
        ef = sum(1 for r in rr if r["class"] in ("E", "F"))
        print(f"{k:<6}{rr[0]['version']:<8}{sev['fatal']:>6}{sev['major']:>6}{sev['minor']:>6} | {new_must:>19} {rep:>7} {rev:>12} {d:>4} {ef:>5}")

    print("\n== Recurring root issues (appear in ≥2 rounds) ==")
    roots = defaultdict(set)
    rclass = defaultdict(set)
    for r in rows:
        roots[r["root_id"]].add(r["round"])
        rclass[r["root_id"]].add(r["class"])
    recurring = {k: v for k, v in roots.items() if len(v) >= 2}
    if not recurring:
        print("  none")
    for k, v in sorted(recurring.items()):
        cls = "".join(sorted(rclass[k]))
        advice = "FREEZE: disclose once in limitations, do not re-raise" if "D" in cls else "check whether the fix actually addressed the root"
        print(f"  {k:<14} rounds {sorted(v)} classes {cls:<4} -> {advice}")

    lr = [r for r in rows if r["round"] == last]
    open_must = [r for r in lr if r["class"] in MUST_FIX and r["status"] == "open"]
    new_must_last = [r for r in lr if r["class"] in MUST_FIX and r["origin"] in ("new", "revision") and r["severity"] in ("fatal", "major")]
    by_rev = [r for r in lr if r["origin"] == "revision"]
    reraised_d = [r for r in lr if r["class"] == "D" and r["origin"] == "repeat" and r["severity"] in ("fatal", "major")]

    print(f"\n== Decision after round {last} (budget {a.budget}) ==")
    if reraised_d:
        print(f"  ! {len(reraised_d)} disclosed data-limit item(s) were re-raised as major: "
              + ", ".join(r["issue_id"] for r in reraised_d) + " -> downgrade; they do not block exit.")
    if by_rev:
        print(f"  ! {len(by_rev)} item(s) were created by the previous revision: "
              + ", ".join(r["issue_id"] for r in by_rev) + " -> before adding analyses/claims, ask what new critique they open.")
    if open_must:
        print(f"  FIX FIRST: {len(open_must)} open A/B/C item(s): " + ", ".join(r["issue_id"] for r in open_must))
    another = bool(new_must_last) and last < a.budget
    if last >= a.budget:
        print(f"  Budget reached ({last}/{a.budget} rounds): no further full review. Fix open A/B/C items, run the final check (numbers, citations, format) and FREEZE.")
    elif not new_must_last:
        print("  Converged: the last round found no new A/B/C issue of major severity. Fix open items, run the final check and FREEZE.")
    elif another:
        print("  One more full review is justified after fixing the open A/B/C items.")
    reserve = [r for r in lr if r["class"] in ("D", "E", "F") and r["status"] in ("open", "reserved")]
    if reserve:
        print(f"  Move {len(reserve)} D/E/F item(s) to the R&R reserve file (answer them if real reviewers ask): "
              + ", ".join(r["issue_id"] for r in reserve))
    print("  Exit criteria: (1) no numerical/factual errors (2) journal requirements met "
          "(3) no internal contradictions (4) data limits disclosed. 'Zero predicted major comments' is NOT a criterion.")

if __name__ == "__main__":
    main()
