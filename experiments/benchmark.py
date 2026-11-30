"""Compare all four solvers across graph families and sizes.
Run from the project root:  python -m experiments.benchmark [--repeats 3]
Writes results.csv (for plots/report) and prints a table.

Every solver runs `repeats` times on every graph. The *_s columns are MEDIAN
times; *_min_s and *_max_s give the range. The answers may not change between
repeats, so cover sizes are asserted equal. The whole run is kept on the fast
cores of the processor, see use_fast_cores() in experiments/machine_info.py."""
import argparse
import csv
import time
from statistics import median

from sensorplace import (approx_matching, greedy_degree, exact_branch_and_bound,
                         ilp, is_cover, preferential_attachment, erdos_renyi, grid)
from experiments.machine_info import power_state, use_fast_cores
from sensorplace.topologies import (TOPOHUB_KEYS, list_topologies, load_topohub,
                                    load_topology)

FAMILIES = {
    "hub-heavy": lambda n, seed: preferential_attachment(n, seed=seed),
    "random":    lambda n, seed: erdos_renyi(n, 4 / n * 2, seed=seed),
    "grid":      lambda n, seed: grid(int(n ** 0.5), int(n ** 0.5)),
}
SIZES = [20, 40, 80, 120, 160]          # 320 dropped: ILP on random graphs of degree 8 takes hours there
SEEDS = [1, 2, 3]                       # average over several graphs per size
REPEATS = 3
TIME_LIMIT = 60.0                       # exact search only, seconds; the ILP has no limit


def timed(fn, *a):
    t0 = time.perf_counter()
    r = fn(*a)
    return r, time.perf_counter() - t0


def repeated(fn, repeats, *a):
    """Run fn(*a) several times: (list of results, list of times)."""
    runs = [timed(fn, *a) for _ in range(repeats)]
    return [r for r, _ in runs], [t for _, t in runs]


def same_size(covers):
    """The common size of the covers. Repeats are supposed to be identical, so a
    difference means the timings are not comparable: stop."""
    sizes = {len(c) for c in covers}
    assert len(sizes) == 1, f"cover size changed between repeats: {sorted(sizes)}"
    return sizes.pop()


def time_columns(name, times):
    return {f"{name}_s": median(times), f"{name}_min_s": min(times),
            f"{name}_max_s": max(times)}


def instances():
    """Yield (family, n, seed, name, edges): the synthetic families first, then
    every real topology: GraphML files in data/topologies/, then the TopoHub
    networks in TOPOHUB_KEYS. One list feeds one loop, so a real network is
    measured exactly like a generated one. A real network is a fixed graph, so
    its n is its vertex count, its seed is 0 and `name` is the network name.
    A grid is fixed too (no randomness), so each size is yielded once with
    seed 0. Its n is also the actual vertex count, because a square grid can
    only come close to the requested size (160 gives 12 x 12 = 144)."""
    for fam, gen in FAMILIES.items():
        for n in SIZES:
            if fam == "grid":
                E = gen(n, 0)
                yield fam, len({v for e in E for v in e}), 0, "", E
                continue
            for seed in SEEDS:
                yield fam, n, seed, "", gen(n, seed)
    for path in list_topologies():
        E = load_topology(path)
        yield "real", len({v for e in E for v in e}), 0, path.stem, E
    for key in TOPOHUB_KEYS:
        E = load_topohub(key)
        yield "real", len({v for e in E for v in e}), 0, key.split("/")[-1], E


def main(repeats=REPEATS):
    rows = []
    cores = use_fast_cores()
    for fam, n, seed, name, E in instances():
        if not E:
            continue
        power_before = power_state()
        opts, t_ilp = repeated(ilp, repeats, E)
        exacts, t_ex = repeated(exact_branch_and_bound, repeats, E, TIME_LIMIT)
        aps, t_ap = repeated(approx_matching, repeats, E)
        grs, t_gr = repeated(greedy_degree, repeats, E)
        power = power_state() if power_state() == power_before else "changed"
        covers = [cover for cover, _ in exacts]
        done = [finished for _, finished in exacts]
        for c in opts + covers + aps + grs:
            assert is_cover(E, c)
        opt, ex, ap, gr = map(same_size, (opts, covers, aps, grs))
        rows.append(dict(
            family=fam, n=n, seed=seed, links=len(E), optimal=opt,
            **time_columns("ilp", t_ilp), exact_size=ex, **time_columns("exact", t_ex),
            # finished only if EVERY repeat finished; the count shows mixed cases
            exact_finished=all(done), exact_runs_finished=sum(done),
            approx_size=ap, **time_columns("approx", t_ap),
            greedy_size=gr, **time_columns("greedy", t_gr),
            instance=name, repeats=repeats, power=power, cores=cores))
        print(f"{fam:10} n={n:<4} seed={seed} opt={opt:<4} "
              f"approx={ap/opt:.2f}x greedy={gr/opt:.2f}x "
              f"ilp={median(t_ilp)*1000:.0f}ms exact={median(t_ex)*1000:.0f}ms"
              f"{'' if all(done) else f' (TIMEOUT in {repeats - sum(done)} of {repeats})'} "
              f"{power} {name}", flush=True)
    with open("results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print("saved results.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compare all four solvers.")
    parser.add_argument("--repeats", type=int, default=REPEATS,
                        help="runs per solver and graph (default %(default)s)")
    main(parser.parse_args().repeats)