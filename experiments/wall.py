"""Find the practical size limit ("wall") of exact vertex-cover search.

Run from the repository root:
    python -m experiments.wall [--repeats 3]

Every run is repeated; `seconds` is the MEDIAN time, seconds_min and seconds_max
the range. Cover sizes must be the same in every repeat (asserted), and so must
the search-node counts of finished runs.
"""
import argparse
import csv
import time
from pathlib import Path
from statistics import median, median_low

import matplotlib.pyplot as plt

from experiments.machine_info import power_state, use_fast_cores
from sensorplace import erdos_renyi, exact_branch_and_bound, preferential_attachment

SIZES = (20, 40, 60, 80, 100, 120, 160)
REPEATS = 3


def growth_per_10(rows):
    """[(n1, n2, factor)]: how many times slower the search gets per +10 vertices
    between neighbouring sizes. Only finished runs count: a run that was stopped
    has the time limit as its time, not the time it needs."""
    done = [r for r in rows if r["finished"]]
    return [(a["n"], b["n"], (b["seconds"] / a["seconds"]) ** (10 / (b["n"] - a["n"])))
            for a, b in zip(done, done[1:])]


def first_over(rows, seconds):
    """The smallest size whose run took longer than `seconds` (None if none did)."""
    return next((r["n"] for r in rows if r["seconds"] > seconds), None)


def measure(edges, time_limit, repeats):
    """Solve one graph `repeats` times and combine the runs into one record."""
    times, sizes, nodes, done = [], [], [], []
    for _ in range(repeats):
        stats = {}
        started = time.perf_counter()
        cover, finished = exact_branch_and_bound(edges, time_limit=time_limit, stats=stats)
        times.append(time.perf_counter() - started)
        sizes.append(len(cover))
        nodes.append(stats["nodes"])
        done.append(finished)
    assert len(set(sizes)) == 1, f"cover size changed between repeats: {sizes}"
    if all(done):                            # a stopped run counts as far as it got
        assert len(set(nodes)) == 1, f"search changed between repeats: {nodes}"
    return {
        "seconds": round(median(times), 6), "seconds_min": round(min(times), 6),
        "seconds_max": round(max(times), 6), "finished": all(done),
        "runs_finished": sum(done), "cover_size": sizes[0],
        "search_nodes": median_low(nodes), "repeats": repeats,
    }


def run(output_dir="figures", time_limit=10.0, seed=11, repeats=REPEATS):
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    cores = use_fast_cores()
    for family in ("random_avg_degree_8", "hub_heavy"):
        for n in SIZES:
            if family == "random_avg_degree_8":
                edges = erdos_renyi(n, 8 / (n - 1), seed=seed + n)
            else:
                edges = preferential_attachment(n, m=4, seed=seed + n)
            power_before = power_state()
            row = {"family": family, "n": n, "edges": len(edges),
                   **measure(edges, time_limit, repeats)}
            row["power"] = power_before if power_state() == power_before else "changed"
            row["cores"] = cores
            rows.append(row)
            print(f"{family:22s} n={n:3d} E={len(edges):4d} "
                  f"time={row['seconds']:7.3f}s ({row['seconds_min']:.3f} to "
                  f"{row['seconds_max']:.3f}) finished={row['finished']} "
                  f"nodes={row['search_nodes']} {row['power']}", flush=True)

    csv_path = output / "exact_search_wall.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    fig, ax = plt.subplots(figsize=(9, 5))
    for family in ("random_avg_degree_8", "hub_heavy"):
        selected = [r for r in rows if r["family"] == family]
        mid = [r["seconds"] for r in selected]
        ax.errorbar([r["n"] for r in selected], mid,       # bars: min to max of the repeats
                    yerr=[[m - r["seconds_min"] for m, r in zip(mid, selected)],
                          [r["seconds_max"] - m for m, r in zip(mid, selected)]],
                    marker="o", capsize=3, label=family)
    stopped = [(r["n"], r["seconds"]) for r in rows if not r["finished"]]
    if stopped:
        ax.plot(*zip(*stopped), "kx", markersize=10, label="stopped at the time limit")
    ax.axhline(5.0, color="gray", linestyle="--", label="5-second reference")
    ax.set_yscale("log")
    ax.set_xlabel("Number of vertices (n)")
    ax.set_ylabel("Median runtime in seconds (log scale)")
    ax.set_title("Practical scalability of exact vertex-cover search")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output / "exact_search_wall.png", dpi=200)
    plt.close(fig)
    for family in ("random_avg_degree_8", "hub_heavy"):
        selected = [r for r in rows if r["family"] == family]
        print(f"{family}: first size over 5 s: {first_over(selected, 5.0)}; slower per +10 "
              "vertices: " + ", ".join(f"{a}->{b} x{x:.2f}"
                                       for a, b, x in growth_per_10(selected)))
    print(f"Saved {csv_path} and {output / 'exact_search_wall.png'}")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Find the wall of the exact search.")
    parser.add_argument("--repeats", type=int, default=REPEATS,
                        help="runs per graph (default %(default)s)")
    run(repeats=parser.parse_args().repeats)
