"""Print every results table of RESEARCH_PAPER.md, as Markdown.
Run from the project root:  python -m experiments.paper_tables

It only READS the saved files (results.csv, weighted_results.csv and the CSV
files in figures/); it runs no solver, so it is fast and never changes a result.
A test checks that the tables in RESEARCH_PAPER.md are exactly this output: if a
CSV changes, the test fails until the tables are pasted in again."""
import csv
from collections import defaultdict
from statistics import mean

from experiments.approx_ratio import graph_ratios
from experiments.ilp_runtime import finished
from experiments.local_search_comparison import summary
from experiments.pruning_ablation import MODES, savings
from experiments.wall import growth_per_10

FAMILIES = ["hub-heavy", "random", "grid", "real"]


def read(path, ints=(), floats=(), bools=()):
    """Rows of a CSV file, with the named columns turned into numbers/booleans."""
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r.update({k: int(r[k]) for k in ints})
        r.update({k: float(r[k]) for k in floats})
        r.update({k: r[k] == "True" for k in bools})
    return rows


def table(header, rows):
    lines = [header, ["---"] * len(header)] + rows
    return "\n".join("| " + " | ".join(str(x) for x in line) + " |" for line in lines)


def span(values):
    """"20 to 160", or just "20" if there is a single value."""
    lo, hi = min(values), max(values)
    return str(lo) if lo == hi else f"{lo} to {hi}"


def benchmark_rows():
    return read("results.csv", ints=("n", "links", "optimal", "approx_size", "greedy_size",
                                     "exact_size", "repeats"),
                floats=[f"{s}_{k}" for s in ("ilp", "exact") for k in ("s", "min_s", "max_s")])


def instances_table(rows):
    out = []
    for fam in FAMILIES:
        rs = [r for r in rows if r["family"] == fam]
        degree = [2 * r["links"] / r["n"] for r in rs]
        out.append([fam, len(rs), ", ".join(str(n) for n in sorted({r["n"] for r in rs})),
                    span([r["links"] for r in rs]), f"{min(degree):.1f} to {max(degree):.1f}"])
    return table(["Family", "Graphs", "n (vertices)", "Links", "Average degree (2 x links / n)"],
                 out + [["all", len(rows), "", "", ""]])


def ratio_table(rows):
    out = []
    for fam in FAMILIES:
        line = [fam, sum(r["family"] == fam for r in rows)]
        for col in ("approx_size", "greedy_size"):
            v = graph_ratios(rows, fam, col)
            line += [f"{mean(v):.3f} ({min(v):.3f} to {max(v):.3f})", f"{v.count(1)} of {len(v)}"]
        out.append(line)
    beats = sum(r["greedy_size"] < r["approx_size"] for r in rows)
    return table(["Family", "Graphs", "2-approximation: mean (min to max)", "optimal on",
                  "Greedy: mean (min to max)", "optimal on"], out) + (
        f"\n\nGreedy used fewer sensors than the 2-approximation on {beats} of {len(rows)} graphs "
        f"and was optimal on {sum(r['greedy_size'] == r['optimal'] for r in rows)}; "
        f"the 2-approximation was optimal on "
        f"{sum(r['approx_size'] == r['optimal'] for r in rows)} and exactly twice the optimum on "
        f"{sum(r['approx_size'] == 2 * r['optimal'] for r in rows)}.")


def ratio_by_size_table(rows):
    out = []
    for fam in FAMILIES[:3]:
        for n in sorted({r["n"] for r in rows if r["family"] == fam}):
            rs = [r for r in rows if r["family"] == fam and r["n"] == n]
            out.append([fam, n, len(rs)] + [f"{mean(graph_ratios(rs, fam, c)):.3f}"
                                            for c in ("approx_size", "greedy_size")])
    return table(["Family", "n", "Graphs", "2-approximation, mean ratio", "Greedy, mean ratio"], out)


def real_table(rows):
    return table(["Network", "n", "Links", "Optimum", "2-approximation (ratio)", "Greedy (ratio)"],
                 [[r["instance"], r["n"], r["links"], r["optimal"],
                   f"{r['approx_size']} ({r['approx_size'] / r['optimal']:.2f})",
                   f"{r['greedy_size']} ({r['greedy_size'] / r['optimal']:.2f})"]
                  for r in rows if r["family"] == "real"])


def ms(seconds_value):
    """Milliseconds, with enough digits that a short time does not print as 0.0."""
    value = 1000 * seconds_value
    return f"{value:.2f}" if value < 10 else f"{value:.1f}"


def time_table(rows):
    out = []
    for fam in FAMILIES:
        for n in sorted({r["n"] for r in rows if r["family"] == fam}):
            rs = [r for r in rows if r["family"] == fam and r["n"] == n]
            ok = finished(rs)
            if not ok:                       # nothing to compare at this size
                out.append([fam, n, f"0 of {len(rs)}", "", "", ""])
                continue
            ilp_s, exact_s = (mean(r[k] for r in ok) for k in ("ilp_s", "exact_s"))
            faster = (f"exact, {ilp_s / exact_s:.1f}x" if exact_s < ilp_s
                      else f"ILP, {exact_s / ilp_s:.1f}x")
            out.append([fam, n, f"{len(ok)} of {len(rs)}", ms(ilp_s), ms(exact_s), faster])
    return table(["Family", "n", "Graphs both finished", "ILP, ms", "Exact search, ms",
                  "Faster"], out) + (
        "\n\nEach time is the mean, over the graphs of that size, of the median of the repeats.")


def seconds(row, name):
    """Median (min to max) of the repeats, in seconds."""
    return f"{row[name + '_s']:.1f} ({row[name + '_min_s']:.1f} to {row[name + '_max_s']:.1f})"


def largest_random_table(rows):
    rs = [r for r in rows if r["family"] == "random" and r["n"] == 160]
    return table(["Seed", "Links", "Optimum", "ILP, s: median (min to max)",
                  "Exact search, s: median (min to max)", "Exact runs finished", "ILP faster by"],
                 [[r["seed"], r["links"], r["optimal"], seconds(r, "ilp"), seconds(r, "exact"),
                   f"{r['exact_runs_finished']} of {r['repeats']}",
                   f"{r['exact_s'] / r['ilp_s']:.1f}x"] for r in rs])


def ablation_table():
    rows = read("figures/pruning_ablation.csv", ints=("n", "nodes"))
    nodes = {(r["n"], r["mode"]): r["nodes"] for r in rows}
    return table(["n"] + [m.replace("_", " ") for m in MODES],
                 [[n] + [f"{nodes[n, m]}" + ("" if m == "no_pruning" else f" ({x:.1f}x)")
                         for m, x in by.items()] for n, by in savings(rows).items()])


def wall_table():
    rows = read("figures/exact_search_wall.csv", ints=("n", "edges", "search_nodes"),
                floats=("seconds", "seconds_min", "seconds_max"), bools=("finished",))
    out = []
    for fam in ("random_avg_degree_8", "hub_heavy"):
        rs = [r for r in rows if r["family"] == fam]
        growth = {b: f"x{x:.2f}" for _, b, x in growth_per_10(rs)}
        out += [[fam, r["n"], r["edges"],
                 f"{r['seconds']:.4f} ({r['seconds_min']:.4f} to {r['seconds_max']:.4f})"
                 if r["finished"] else f"stopped at 10 s ({r['runs_finished']} of {r['repeats']} finished)",
                 r["search_nodes"], growth.get(r["n"], "")] for r in rs]
    return table(["Family", "n", "Links", "Seconds: median (min to max)", "Search nodes",
                  "Slower per +10 vertices (from the size above)"], out)


def local_search_table():
    rows = read("figures/local_search_comparison.csv",
                ints=("greedy_size", "local_search_size", "exact_size"))
    return table(["Count", "Graphs"], [[k, v] for k, v in summary(rows).items()])


def weighted_table():
    rows = read("weighted_results.csv", ints=(
        "n", "smallest_size", "weighted_ilp_size", "cheapest_smallest_cost", "weighted_ilp_cost",
        "weighted_greedy_cost"), floats=("saving_pct",))
    groups = defaultdict(list)
    for r in rows:
        groups[r["family"], str(r["n"])].append(r)
    for fam in ("hub-heavy", "random"):
        groups[fam, "all"] = [r for r in rows if r["family"] == fam]
    out = []
    for (fam, n), rs in groups.items():
        saving = [r["saving_pct"] for r in rs]
        out.append([fam, n, len(rs)]
                   + [f"{mean(r[k] for r in rs):.1f}" for k in (
                       "smallest_size", "weighted_ilp_size", "cheapest_smallest_cost",
                       "weighted_ilp_cost", "weighted_greedy_cost")]
                   + [f"{mean(saving):.1f}% ({min(saving):.1f}% to {max(saving):.1f}%)"])
    return table(["Family", "n", "Graphs", "Sensors, smallest cover", "Sensors, weighted ILP",
                  "Cost, cheapest smallest cover", "Cost, weighted ILP", "Cost, weighted greedy",
                  "Saving of the ILP: mean (min to max)"], out) + (
        f"\n\nThe ILP saves nothing on {sum(r['saving_pct'] == 0 for r in rows)} of {len(rows)} "
        "graphs. Weighted greedy costs more than the cheapest smallest cover on "
        f"{sum(r['weighted_greedy_cost'] > r['cheapest_smallest_cost'] for r in rows)} of them.")


def all_tables():
    """[(title, source file, Markdown table)] in the order of the brief."""
    rows = benchmark_rows()
    return [
        ("Table 1. Benchmark graphs", "results.csv", instances_table(rows)),
        ("Table 2. Cover size divided by the optimum, per family", "results.csv", ratio_table(rows)),
        ("Table 3. Mean ratio per size, synthetic families", "results.csv",
         ratio_by_size_table(rows)),
        ("Table 4. The real networks one by one", "results.csv", real_table(rows)),
        ("Table 5. ILP and exact search times, only graphs both finished", "results.csv",
         time_table(rows)),
        ("Table 6. Random graphs with n = 160, one by one", "results.csv",
         largest_random_table(rows)),
        ("Table 7. Search nodes with and without the pruning rules",
         "figures/pruning_ablation.csv", ablation_table()),
        ("Table 8. The wall of the exact search (10 s limit)",
         "figures/exact_search_wall.csv", wall_table()),
        ("Table 9. Local search on small random graphs",
         "figures/local_search_comparison.csv", local_search_table()),
        ("Table 10. Sensor prices (core machines 5, others 1)", "weighted_results.csv",
         weighted_table()),
    ]


def main():
    for title, source, text in all_tables():
        print(f"**{title}** (source: `{source}`)\n\n{text}\n")


if __name__ == "__main__":
    main()
