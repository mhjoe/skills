"""Dot-and-interval plot of estimates (e.g. AMEs) for several series across outcome items.

Generalised from the case figure (AMEs of two support instruments on eight practices).
Print-safe: each series is encoded by colour AND marker shape; items can be grouped into
theory-defined blocks (put the theoretical grouping on the figure, not a data-driven order).

Input: a long CSV with one row per (series, item). Column names are mapped by options.
Output: <out>.png (300 dpi) and <out>.pdf.

Example (case data):
  python coef_plot.py item_ame.csv fig1 --series-col iv --keep tech,cert \
     --series-labels "tech=Technical support,cert=Certification support" \
     --est AME_unw --se se_AME_unw \
     --blocks "Internal technical checks:q3,q4,q7;Spanning both:q2,q5;External verification and communication:q1,q6,q8" \
     --labels "q1=Third-party verification,q2=Reliability R&D,q3=Model testing,q4=Data quality management,q5=Security management,q6=Transparency / explainability,q7=Monitoring and risk management,q8=Education and training" \
     --xlabel "Average marginal effect (percentage points) with 95% CI"
CI = est ± z·se (default z = 1.96) unless --lo/--hi columns are given.
"""
import argparse, os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PALETTE = ["#2a78d6", "#eb6834", "#2f9e6a", "#8a5cd1"]   # categorical slots, validated for light mode
MARKERS = ["o", "s", "D", "^"]
INK, MUTED, GRID = "#1a1a19", "#6b6b68", "#e3e3e0"

def kv(s):
    return dict(p.split("=", 1) for p in s.split(",")) if s else {}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv"); ap.add_argument("out")
    ap.add_argument("--series-col", default="series"); ap.add_argument("--item-col", default="item")
    ap.add_argument("--est", default="estimate"); ap.add_argument("--se", default="se")
    ap.add_argument("--lo", default=None); ap.add_argument("--hi", default=None)
    ap.add_argument("--z", type=float, default=1.96)
    ap.add_argument("--keep", default=None, help="comma list of series to plot, in legend order")
    ap.add_argument("--series-labels", default=None); ap.add_argument("--labels", default=None)
    ap.add_argument("--blocks", default=None, help="'Block A:i1,i2;Block B:i3' (sets item order)")
    ap.add_argument("--xlabel", default="Estimate with 95% CI")
    ap.add_argument("--width", type=float, default=7.0); ap.add_argument("--height", type=float, default=5.0)
    a = ap.parse_args()

    df = pd.read_csv(a.csv)
    series = a.keep.split(",") if a.keep else list(dict.fromkeys(df[a.series_col]))
    slab, ilab = kv(a.series_labels), kv(a.labels)
    if a.blocks:
        blocks = [(b.split(":")[0], b.split(":")[1].split(",")) for b in a.blocks.split(";")]
    else:
        blocks = [("", list(dict.fromkeys(df[a.item_col])))]

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": INK, "text.color": INK})
    fig, ax = plt.subplots(figsize=(a.width, a.height))
    ypos, y, heads = [], 0.0, []
    for name, items in blocks:
        heads.append((name, y))
        for it in items:
            ypos.append((it, y)); y += 1.0
        y += 0.6
    n = len(series); step = 0.34 / max(n - 1, 1) if n > 1 else 0
    xmin, xmax = 0.0, 0.0
    for k, s in enumerate(series):
        off = -0.17 + k * step if n > 1 else 0
        xs, ys, lo, hi = [], [], [], []
        for it, yy in ypos:
            r = df[(df[a.series_col].astype(str) == s) & (df[a.item_col].astype(str) == it)]
            if r.empty:
                continue
            r = r.iloc[0]; m = float(r[a.est])
            l = float(r[a.lo]) if a.lo else m - a.z * float(r[a.se])
            h = float(r[a.hi]) if a.hi else m + a.z * float(r[a.se])
            xs.append(m); ys.append(yy + off); lo.append(l); hi.append(h)
        xmin, xmax = min([xmin] + lo), max([xmax] + hi)
        col = PALETTE[k % len(PALETTE)]
        ax.hlines(ys, lo, hi, color=col, lw=1.6, zorder=3)
        ax.plot(xs, ys, MARKERS[k % len(MARKERS)], color=col, ms=6.5, mec="white", mew=0.8, zorder=4, label=slab.get(s, s))
    ax.axvline(0, color=INK, lw=0.9, zorder=2)
    ax.set_yticks([yy for _, yy in ypos]); ax.set_yticklabels([ilab.get(i, i) for i, _ in ypos])
    pad = 0.08 * (xmax - xmin)
    ax.set_xlim(xmin - pad, xmax + pad); ax.set_ylim(y - 0.6 + 0.3, -0.8)
    ax.set_xlabel(a.xlabel)
    ax.xaxis.grid(True, color=GRID, lw=0.7, zorder=0); ax.set_axisbelow(True)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(axis="y", length=0)
    for name, y0 in heads:
        if name:
            ax.text(xmin - pad * 0.9, y0 - 0.62, name, ha="left", va="center", fontsize=8, color=MUTED,
                    style="italic", bbox=dict(fc="white", ec="none", pad=1.5), zorder=5)
    ax.legend(loc="lower left", frameon=False, handletextpad=0.4)
    fig.tight_layout()
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    fig.savefig(a.out + ".png", dpi=300); fig.savefig(a.out + ".pdf")
    print("saved", a.out + ".png", a.out + ".pdf")

if __name__ == "__main__":
    main()
