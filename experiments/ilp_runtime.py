"""ILP running time against graph size, next to the exact search.
Run from the project root:  python -m experiments.ilp_runtime
Reads results.csv (made by experiments.benchmark), writes figures/ilp_runtime.png
(log scale) and prints the mean times. A graph's time is the MEDIAN of its
repeats; the lines are means of these over the graphs that BOTH methods finished, so they always compare the same graphs. An exact-search
run that hit its time limit is left out of the lines and drawn as a cross: its
time is the limit, not the time it would need.
Real networks are drawn as separate points (different networks, no trend line)."""
import csv
from collections import defaultdict
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read_results(path="results.csv"):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def finished(rows):
    """The rows the exact search finished (the ILP has no time limit, so it
    always finishes). Only these are a fair time comparison."""
    return [r for r in rows if r["exact_finished"] == "True"]


def main(csv_path="results.csv", out="figures/ilp_runtime.png"):
    rows = read_results(csv_path)
    by = defaultdict(lambda: defaultdict(list))        # family -> n -> rows
    for r in rows:
        by[r["family"]][int(r["n"])].append(r)
    fams = list(by)
    fig, axes = plt.subplots(1, len(fams), figsize=(4 * len(fams), 3.6),
                             sharey=True, squeeze=False)
    for ax, fam in zip(axes[0], fams):
        ns = sorted(n for n in by[fam] if finished(by[fam][n]))
        ilp_t = [mean(float(r["ilp_s"]) for r in finished(by[fam][n])) for n in ns]
        ex_t = [mean(float(r["exact_s"]) for r in finished(by[fam][n])) for n in ns]
        line = "" if fam == "real" else "-"
        ax.plot(ns, ilp_t, marker="o", linestyle=line, label="ILP (CBC)")
        ax.plot(ns, ex_t, marker="s", linestyle=line, label="exact search")
        cut = [(n, float(r["exact_s"])) for n in sorted(by[fam]) for r in by[fam][n]
               if r["exact_finished"] != "True"]
        if cut:
            ax.plot(*zip(*cut), "kx", markersize=10, label="exact hit time limit")
        ax.set_yscale("log")
        ax.set_title(fam)
        ax.set_xlabel("n (vertices)")
        print(f"{fam:10} " + "  ".join(
            f"n={n}: ILP {a * 1000:.1f}ms / exact {b * 1000:.2f}ms"
            for n, a, b in zip(ns, ilp_t, ex_t)))
        for n in sorted(by[fam]):              # single graphs wherever a run was cut off
            if len(finished(by[fam][n])) < len(by[fam][n]):
                for r in by[fam][n]:
                    print(f"    {fam} n={n} seed={r['seed']}: ILP {float(r['ilp_s']):.1f}s / "
                          f"exact {float(r['exact_s']):.1f}s"
                          f"{'' if finished([r]) else ' (time limit, not proved optimal)'}"
                          f"  sizes {r['optimal']} / {r['exact_size']}")
    axes[0][0].set_ylabel("mean of median times (s, log scale)")
    # One legend for all panels: the cross exists only where a run timed out.
    entries = {label: h for ax in reversed(axes[0])
               for h, label in zip(*ax.get_legend_handles_labels())}
    axes[0][0].legend(entries.values(), entries.keys(), fontsize=8)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    print(f"saved {out}")


if __name__ == "__main__":
    main()
