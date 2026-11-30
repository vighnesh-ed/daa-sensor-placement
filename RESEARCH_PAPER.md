# Reference brief for the paper

**What this is.** A collection of facts for the teammates who write the paper: definitions, methods, results, limits, and where each thing lives in the repository. It is not the paper, and its sentences are not meant to be pasted into it.

**Rules for using it.**

- Every number below comes from a file in this repository, named next to it. If you need a number that is not here, get it from a file or a script, never from memory.
- All tables in section 6 are the output of `python -m experiments.paper_tables`, which only reads the saved CSV files. A test (`tests/test_paper_tables.py`) fails if this brief and the CSV files disagree.
- If you re-run an experiment, its times change (section 5). Take all times in the paper from one set of saved files.
- References are marked **checked** or **to verify** (section 8). Do not cite anything "to verify" before you have opened it.

## 1. Problem and motivation

A company network is a set of machines joined by links, and attackers move along links. A **sensor** (an intrusion-detection tool) on a machine sees all traffic on every link attached to that machine. Sensors cost money. Two questions follow (`PROJECT_PLAN.md`, section 1):

1. **Sensor placement.** What is the smallest set of machines such that every link has a sensor on at least one end?
2. **Attacker isolation.** If one machine is compromised, what is the cheapest set of links to cut so that it can no longer reach a critical server?

**Small example.** Four machines in a row: a - b - c - d (`docs/approximation_proof.md`).

- Sensors on b and c watch all three links: 2 sensors, and 1 is not enough, because links a-b and c-d share no machine.
- The 2-approximation, if it meets the links in the order a-b, b-c, c-d, returns all 4 machines: exactly twice the optimum.
- If a is compromised and d must be protected, cutting any one of the three links is enough.

**Why it is interesting.** Both questions are about the same graph, but the first is NP-hard and the second is solvable in polynomial time. So for the first we compare several strategies by experiment; for the second one exact algorithm is enough. That contrast is the story of the paper (`PROJECT_PLAN.md`, section 1).

## 2. Formal definitions

G = (V, E) is an undirected graph without self-loops or parallel edges; n = |V|.

- **Vertex cover:** S ⊆ V such that every edge has at least one endpoint in S. *Minimum vertex cover* asks for the smallest one; its size is written OPT. This is the sensor placement problem. *Weighted* version: each vertex v has a cost c_v, minimise the sum of c_v over S.
- **Independent set:** I ⊆ V with no edge between any two of its vertices.
- **Clique:** K ⊆ V with an edge between every two of its vertices.
- **How they are related** (`docs/np_completeness.md`, part (c)): S is a vertex cover of G if and only if V \ S is an independent set of G, so |minimum vertex cover| + |maximum independent set| = n. A set is a clique in G if and only if it is an independent set in the complement graph.
- **Minimum s-t cut:** each edge has a capacity (here: the cost of cutting the link). An s-t cut is a set of edges whose removal leaves no path from s to t; a minimum cut has the smallest total capacity. By the max-flow min-cut theorem its capacity equals the largest flow from s to t. With all capacities equal to 1, the maximum flow is the number of paths from s to t that share no edge (`docs/flow.md`).
- **Approximation ratio** of a cover C: |C| / OPT. A value of 1 is optimal. An algorithm is a *2-approximation* if its ratio is at most 2 on every graph.

## 3. Methods

Complexities are from `docs/complexity.md`, where each is derived from the code.

| Method | Code | Time (best / worst) | Space | Guarantee |
|---|---|---|---|---|
| 2-approximation | `approx_matching` in `sensorplace/vertex_cover.py` | Θ(E) / Θ(E) | O(V) extra | at most 2·OPT, always |
| Greedy | `greedy_degree` in `sensorplace/vertex_cover.py` | Θ(V+E) / Θ(V²) | O(V+E) | valid cover; no constant factor is proved |
| Exact search | `exact_branch_and_bound` in `sensorplace/vertex_cover.py` | Θ(V+E) / exponential: at most O(1.47^V) search nodes of O(V²) each, and at least 2^(V/3) - 1 nodes on separate triangles | O(V·(V+E)) | optimal if it finishes within its time limit |
| ILP | `ilp` in `sensorplace/vertex_cover.py` | polynomial if the LP relaxation is integral (e.g. bipartite graphs) / exponential | O(V+E) for the model | optimal |
| Local search | `local_search` in `sensorplace/local_search.py` | Θ(V log V + E) / O(V⁴·(V+E)) | O(V+E) | never larger than greedy; not always optimal |
| Minimum cut | `min_cut` (Edmonds-Karp) in `sensorplace/mincut.py` | Θ(V+E) / O(V·E²) | O(V+E) | optimal |

- **2-approximation.** Go through the links; whenever neither end is chosen yet, choose both. The links that triggered a choice form a maximal matching. The guarantee holds for any link order, but the result depends on the order.
- **Greedy.** Repeatedly choose the machine with the most unwatched links. It is simple and has no proved constant factor. It can be wrong: on a 7-machine tree it needs 4 sensors where 3 are enough, whatever the tie-break (`docs/approximation_proof.md`, `figures/greedy_counterexample.png`).
- **Exact search.** Pick a machine v of highest degree and try two branches: v is in the cover, or v is out and all its neighbours are in. Two rules cut branches: the **degree-1 rule** (if a machine has one link left, choose its neighbour) and a **lower bound** (at least links left / maximum degree more machines are needed). See `docs/exact_search.md` and the generated search tree in `figures/search_tree.txt`.
- **ILP.** One 0/1 variable x_v per machine; minimise Σ c_v·x_v with x_u + x_v ≥ 1 for every link. PuLP builds the model and the CBC solver solves it. Different sensor prices only change the objective. Independent set and clique are modelled the same way in `sensorplace/ilp_models.py`.
- **Local search.** Start from greedy, drop machines whose links are all watched from the other end, then look for 2-for-1 swaps (remove two, add one) that keep the cover valid. It stops when no swap works, which may be a local optimum.
- **Edmonds-Karp.** While there is a path from s to t with room on every link, take a *shortest* one (BFS) and send as much as its tightest link allows. Residual capacities let later paths cancel earlier flow. A generated step-by-step run is in `docs/flow.md` and `figures/flow_trace.txt`.
- **Forbidden machines.** A machine that cannot carry a sensor forces all its neighbours into the cover; their links are removed and any solver runs on the rest (`cover_without` in `sensorplace/scenario.py`). This loses nothing, because every allowed cover contains the forced machines (`docs/flow.md`).

## 4. Theory (sketches)

**Vertex Cover is NP-complete** (full proof: `docs/np_completeness.md`).

- *In NP:* a proposed cover is checked in one pass over the edges.
- *Reduction Clique ≤p Vertex Cover:* from (G, k) build the complement graph and ask for a cover of size n - k. If K is a clique of size k in G, any edge of the complement joins two vertices not adjacent in G, so not both are in K; hence V \ K is a cover of the complement. Conversely, if S is a cover of the complement with n - k vertices, two vertices outside S cannot be joined in the complement, so they are adjacent in G, and V \ S is a clique of size k. Building the complement takes O(n²) time.
- *Where hardness starts:* Cook-Levin and 3-SAT ≤p Clique are cited, not proved (`docs/np_completeness.md`, part (d)).
- *Meaning:* a worst-case statement. It does not say that every network is hard.

**The 2-approximation** (full proof: `docs/approximation_proof.md`).

- *Valid:* a link with neither end chosen would have been accepted when it was met.
- *Lower bound:* the accepted links M share no machine, so any cover needs a different machine for each: OPT ≥ |M|.
- *Ratio:* the output has exactly 2|M| machines, so it has at most 2·OPT.
- *Tight:* the path a-b-c-d in section 1, and the complete bipartite graph K(3,3) for every link order.

**Exact search is exponential in the worst case** (`docs/complexity.md`). On k separate triangles it visits exactly 2^k - 1 search nodes (test `test_separate_triangles_need_exponentially_many_nodes` in `tests/test_person3.py`).

**Minimum cut is easy** (`docs/flow.md`, `docs/complexity.md`). Every flow is at most every cut, and Edmonds-Karp ends with a flow and a cut of equal value, so each proves the other optimal. The number of augmentations is O(V·E), because shortest distances never decrease.

## 5. Experimental setup

**Benchmark** (`experiments/benchmark.py`, results in `results.csv`): every solver **3 times** on every graph (column `repeats`).

| Family | Generator | Sizes and seeds |
|---|---|---|
| hub-heavy | preferential attachment, 2 links per new machine (`preferential_attachment` in `sensorplace/graphs.py`) | n = 20, 40, 80, 120, 160; seeds 1, 2, 3 |
| random | Erdős-Rényi with p = 8/n, average degree about 8 | n = 20, 40, 80, 120, 160; seeds 1, 2, 3 |
| grid | square grid | 16, 36, 64, 100, 144 machines; no randomness, so one graph per size |
| real | 11 Internet Topology Zoo networks from the TopoHub package (`TOPOHUB_KEYS` in `sensorplace/topologies.py`) | 20 to 143 machines, one fixed graph each |

- **The optimum** used for all ratios is the ILP's. The exact search finished every run and found the same size on all 46 graphs (`results.csv`, columns `optimal`, `exact_size`, `exact_finished`).
- **Time limits differ between experiments; always state which one.** Benchmark: exact search **60 s** (never reached), ILP **no limit** (`experiments/benchmark.py`, `results.csv`). Wall experiment: **10 s** (`experiments/wall.py`). Pruning ablation: **5 s**, and every run finished (`experiments/pruning_ablation.py`, `figures/pruning_ablation.csv`). Local search comparison: exact search 10 s, all finished (`experiments/local_search_comparison.py`, `figures/local_search_comparison.csv`).

**Other experiments.**

| Experiment | Graphs | Script | Data |
|---|---|---|---|
| Pruning ablation | random, average degree about 4, n = 20, 30, 40, 50, one graph each | `experiments/pruning_ablation.py` | `figures/pruning_ablation.csv` |
| Wall | random with average degree about 8, and hub-heavy with **4** links per new machine (not 2 as in the benchmark); n = 20 to 160, one graph each, every graph solved **3 times** | `experiments/wall.py` | `figures/exact_search_wall.csv` |
| Local search | random, average degree about 4, n = 12, 16, 20, five graphs each | `experiments/local_search_comparison.py` | `figures/local_search_comparison.csv` |
| Sensor prices | hub-heavy (2 links) and random (p = 8/n), n = 20, 40, 80, seeds 1 to 5; the 20% of machines with highest degree cost 5, the others 1. Baseline: the cheapest cover among those of minimum size (`cheapest_smallest_cover` in `sensorplace/ilp_models.py`) | `experiments/weighted.py` | `weighted_results.csv` |
| Greedy counterexample | all graphs with up to 7 vertices | `experiments/greedy_counterexample.py` | `figures/greedy_counterexample.png` |
| Campus scenario | hand-made network, 24 machines and 29 links, made-up cut costs | `experiments/scenario_demo.py` | `docs/flow.md` |

**Real topologies: say this in the paper** (`docs/approximation_proof.md`, "Data sources").

- They are **TopoHub's versions** (package version 1.5.1), not the raw Topology Zoo files. TopoHub's converter **drops every node without geographic coordinates, together with its links**, so a network may be smaller than the original.
- They were picked by size only, before any solver was run.
- Our own cleaning (undirected, no self-loops or parallel links, largest component, relabelled) changed nothing except the labels on these 11.
- They are not stored in the repository; they come from the package.

**Timing protocol: say this in the paper.**

- **Repeats:** 3 runs per solver and graph in the benchmark, and per graph in the wall experiment (column `repeats`). Times are **medians**; the minimum and maximum are in the CSV files. Cover sizes were identical across repeats in every case; the scripts stop if they are not.
- **Power:** mains for every row of both files (column `power`).
- **Cores:** every row was measured with Python and CBC kept on the fast cores of a hybrid processor and opted out of power throttling (column `cores` = `fast`; `use_fast_cores` in `experiments/machine_info.py`). Without this, Windows slows down a program without a window after a few seconds of work, so long runs are penalised, and Python and CBC by different factors. Anyone who repeats the timings without it will get a different comparison.
- **Machine and versions:** `docs/machine.md`.
- The ILP time includes writing the model and starting the CBC program, which is probably most of it on small graphs (`docs/np_completeness.md`, part (f); reasoning, not measured separately).
- The shortest times vary most in relative terms (the slowest of 3 runs is up to about 3 times the fastest; `docs/np_completeness.md`, part (f)). The long runs are stable (Table 6). The other CSV files are single runs: from those, use only sizes, costs and node counts, not times.
- Search nodes and cover sizes do not depend on the machine's speed, except the node count of a run stopped by its limit. Prefer them to times where possible.
- The 2-approximation goes through a Python set in its internal order, so another Python version may give slightly different covers; these results are from Python 3.14 (`docs/approximation_proof.md`).

## 6. Results

All tables: `python -m experiments.paper_tables`. The source file is named with each.

**Table 1. Benchmark graphs** (source: `results.csv`)

| Family | Graphs | n (vertices) | Links | Average degree (2 x links / n) |
| --- | --- | --- | --- | --- |
| hub-heavy | 15 | 20, 40, 80, 120, 160 | 36 to 316 | 3.6 to 4.0 |
| random | 15 | 20, 40, 80, 120, 160 | 72 to 674 | 7.2 to 8.4 |
| grid | 5 | 16, 36, 64, 100, 144 | 24 to 264 | 3.0 to 3.7 |
| real | 11 | 20, 25, 28, 33, 35, 40, 47, 50, 76, 91, 143 | 27 to 181 | 2.0 to 4.5 |
| all | 46 |  |  |  |

The random family is the only dense one. Real networks are about as sparse as hub-heavy graphs and grids.

### 6.1 Guarantee against practice

**Table 2. Cover size divided by the optimum, per family** (source: `results.csv`)

| Family | Graphs | 2-approximation: mean (min to max) | optimal on | Greedy: mean (min to max) | optimal on |
| --- | --- | --- | --- | --- | --- |
| hub-heavy | 15 | 1.595 (1.273 to 1.889) | 0 of 15 | 1.031 (1.000 to 1.100) | 6 of 15 |
| random | 15 | 1.367 (1.200 to 1.538) | 0 of 15 | 1.039 (1.000 to 1.074) | 3 of 15 |
| grid | 5 | 1.804 (1.667 to 2.000) | 0 of 5 | 1.117 (1.000 to 1.188) | 1 of 5 |
| real | 11 | 1.670 (1.250 to 2.000) | 0 of 11 | 1.039 (1.000 to 1.182) | 6 of 11 |

Greedy used fewer sensors than the 2-approximation on 46 of 46 graphs and was optimal on 16; the 2-approximation was optimal on 0 and exactly twice the optimum on 3.

**Table 3. Mean ratio per size, synthetic families** (source: `results.csv`)

| Family | n | Graphs | 2-approximation, mean ratio | Greedy, mean ratio |
| --- | --- | --- | --- | --- |
| hub-heavy | 20 | 3 | 1.491 | 1.064 |
| hub-heavy | 40 | 3 | 1.679 | 1.019 |
| hub-heavy | 80 | 3 | 1.586 | 1.036 |
| hub-heavy | 120 | 3 | 1.618 | 1.006 |
| hub-heavy | 160 | 3 | 1.604 | 1.032 |
| random | 20 | 3 | 1.341 | 1.000 |
| random | 40 | 3 | 1.358 | 1.049 |
| random | 80 | 3 | 1.381 | 1.045 |
| random | 120 | 3 | 1.381 | 1.059 |
| random | 160 | 3 | 1.372 | 1.042 |
| grid | 16 | 1 | 2.000 | 1.000 |
| grid | 36 | 1 | 1.667 | 1.111 |
| grid | 64 | 1 | 1.750 | 1.188 |
| grid | 100 | 1 | 1.800 | 1.120 |
| grid | 144 | 1 | 1.806 | 1.167 |

**Table 4. The real networks one by one** (source: `results.csv`)

| Network | n | Links | Optimum | 2-approximation (ratio) | Greedy (ratio) |
| --- | --- | --- | --- | --- | --- |
| HiberniaUs | 20 | 27 | 11 | 18 (1.64) | 13 (1.18) |
| AttMpls | 25 | 56 | 16 | 20 (1.25) | 16 (1.00) |
| Iij | 28 | 54 | 10 | 14 (1.40) | 10 (1.00) |
| BtNorthAmerica | 33 | 70 | 18 | 26 (1.44) | 18 (1.00) |
| Niif | 35 | 40 | 13 | 22 (1.69) | 14 (1.08) |
| Roedunet | 40 | 44 | 7 | 14 (2.00) | 7 (1.00) |
| Garr201107 | 47 | 62 | 19 | 36 (1.89) | 19 (1.00) |
| Surfnet | 50 | 68 | 24 | 38 (1.58) | 25 (1.04) |
| Ulaknet | 76 | 76 | 7 | 14 (2.00) | 7 (1.00) |
| VtlWavenet2011 | 91 | 93 | 44 | 82 (1.86) | 48 (1.09) |
| TataNld | 143 | 181 | 70 | 112 (1.60) | 73 (1.04) |

![Approximation ratio](figures/approx_ratio.png)

*Figure `figures/approx_ratio.png` (script `experiments/approx_ratio.py`, data `results.csv`). Cover size divided by the optimum against n, one panel per family, with the guarantee of 2 as a dashed line; real networks are separate points.* Shows: greedy stays close to 1 in every family, and the 2-approximation is far above it and touches 2 on a grid and two real networks.

![Greedy counterexample](figures/greedy_counterexample.png)

*Figure `figures/greedy_counterexample.png` (script `experiments/greedy_counterexample.py`). The smallest graph where greedy fails under every tie-break.* Shows: greedy chooses the hub and needs 4 sensors (left); 3 are enough (right).

### 6.2 ILP against exact search

**Table 5. ILP and exact search times, only graphs both finished** (source: `results.csv`)

| Family | n | Graphs both finished | ILP, ms | Exact search, ms | Faster |
| --- | --- | --- | --- | --- | --- |
| hub-heavy | 20 | 3 of 3 | 24.3 | 0.05 | exact, 509.7x |
| hub-heavy | 40 | 3 of 3 | 32.0 | 0.08 | exact, 407.8x |
| hub-heavy | 80 | 3 of 3 | 29.7 | 0.15 | exact, 197.3x |
| hub-heavy | 120 | 3 of 3 | 31.0 | 0.29 | exact, 106.0x |
| hub-heavy | 160 | 3 of 3 | 36.3 | 0.37 | exact, 98.2x |
| random | 20 | 3 of 3 | 31.3 | 0.23 | exact, 138.2x |
| random | 40 | 3 of 3 | 58.1 | 1.69 | exact, 34.3x |
| random | 80 | 3 of 3 | 573.5 | 52.1 | exact, 11.0x |
| random | 120 | 3 of 3 | 3376.7 | 2160.8 | exact, 1.6x |
| random | 160 | 3 of 3 | 10959.4 | 32589.9 | ILP, 3.0x |
| grid | 16 | 1 of 1 | 22.5 | 0.06 | exact, 362.4x |
| grid | 36 | 1 of 1 | 24.3 | 0.34 | exact, 71.6x |
| grid | 64 | 1 of 1 | 28.7 | 3.52 | exact, 8.2x |
| grid | 100 | 1 of 1 | 30.5 | 37.6 | ILP, 1.2x |
| grid | 144 | 1 of 1 | 33.9 | 668.8 | ILP, 19.8x |
| real | 20 | 1 of 1 | 27.0 | 0.07 | exact, 364.1x |
| real | 25 | 1 of 1 | 30.5 | 0.18 | exact, 169.7x |
| real | 28 | 1 of 1 | 28.3 | 0.03 | exact, 860.7x |
| real | 33 | 1 of 1 | 29.2 | 0.15 | exact, 191.3x |
| real | 35 | 1 of 1 | 26.3 | 0.02 | exact, 1160.2x |
| real | 40 | 1 of 1 | 24.9 | 0.03 | exact, 842.4x |
| real | 47 | 1 of 1 | 27.7 | 0.05 | exact, 518.5x |
| real | 50 | 1 of 1 | 29.6 | 0.08 | exact, 379.7x |
| real | 76 | 1 of 1 | 29.8 | 0.04 | exact, 747.9x |
| real | 91 | 1 of 1 | 27.6 | 0.08 | exact, 329.6x |
| real | 143 | 1 of 1 | 32.2 | 0.19 | exact, 170.5x |

Each time is the mean, over the graphs of that size, of the median of the repeats.

**Table 6. Random graphs with n = 160, one by one** (source: `results.csv`)

| Seed | Links | Optimum | ILP, s: median (min to max) | Exact search, s: median (min to max) | Exact runs finished | ILP faster by |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 674 | 104 | 9.6 (9.5 to 9.7) | 33.7 (33.6 to 34.1) | 3 of 3 | 3.5x |
| 2 | 631 | 101 | 5.1 (5.0 to 5.4) | 19.2 (18.2 to 20.2) | 3 of 3 | 3.8x |
| 3 | 626 | 104 | 18.3 (18.0 to 18.3) | 44.9 (44.9 to 44.9) | 3 of 3 | 2.5x |

Factors on times well below a millisecond are dominated by fixed costs; quote the times, not the factors, there.

![ILP and exact search times](figures/ilp_runtime.png)

*Figure `figures/ilp_runtime.png` (script `experiments/ilp_runtime.py`, data `results.csv`). Time against n on a log scale: the mean, over the graphs of a size, of the median of 3 runs.* Shows: exact search is far faster on hub-heavy and real networks; the lines cross on grids (between 64 and 100 machines) and on random graphs (between 120 and 160).

### 6.3 What makes the exact search fast, and where it stops

**Table 7. Search nodes with and without the pruning rules** (source: `figures/pruning_ablation.csv`)

| n | no pruning | degree1 only | bound only | both |
| --- | --- | --- | --- | --- |
| 20 | 79 | 7 (11.3x) | 27 (2.9x) | 7 (11.3x) |
| 30 | 977 | 27 (36.2x) | 155 (6.3x) | 21 (46.5x) |
| 40 | 2803 | 13 (215.6x) | 399 (7.0x) | 11 (254.8x) |
| 50 | 17927 | 41 (437.2x) | 1539 (11.6x) | 33 (543.2x) |

In brackets: how many times fewer search nodes than with no pruning.

![Pruning ablation](figures/pruning_ablation.png)

*Figure `figures/pruning_ablation.png` (script `experiments/pruning_ablation.py`). Search nodes with no rule, each rule alone, and both, on a log scale.* Shows: the degree-1 rule does most of the work, and its effect grows with the graph.

**Table 8. The wall of the exact search (10 s limit)** (source: `figures/exact_search_wall.csv`)

| Family | n | Links | Seconds: median (min to max) | Search nodes | Slower per +10 vertices (from the size above) |
| --- | --- | --- | --- | --- | --- |
| random_avg_degree_8 | 20 | 90 | 0.0003 (0.0003 to 0.0004) | 17 |  |
| random_avg_degree_8 | 40 | 170 | 0.0022 (0.0022 to 0.0024) | 111 | x2.78 |
| random_avg_degree_8 | 60 | 229 | 0.0107 (0.0104 to 0.0108) | 437 | x2.20 |
| random_avg_degree_8 | 80 | 322 | 0.0609 (0.0606 to 0.0636) | 2601 | x2.38 |
| random_avg_degree_8 | 100 | 403 | 0.3347 (0.3164 to 0.3402) | 10237 | x2.34 |
| random_avg_degree_8 | 120 | 486 | 2.6667 (2.5915 to 2.6980) | 77257 | x2.82 |
| random_avg_degree_8 | 160 | 631 | stopped at 10 s (0 of 3 finished) | 233977 |  |
| hub_heavy | 20 | 64 | 0.0002 (0.0002 to 0.0002) | 13 |  |
| hub_heavy | 40 | 144 | 0.0008 (0.0008 to 0.0009) | 39 | x2.09 |
| hub_heavy | 60 | 224 | 0.0022 (0.0021 to 0.0025) | 91 | x1.64 |
| hub_heavy | 80 | 304 | 0.0041 (0.0038 to 0.0041) | 127 | x1.36 |
| hub_heavy | 100 | 384 | 0.0119 (0.0117 to 0.0124) | 305 | x1.70 |
| hub_heavy | 120 | 464 | 0.0169 (0.0153 to 0.0178) | 347 | x1.19 |
| hub_heavy | 160 | 624 | 0.1728 (0.1706 to 0.1881) | 3519 | x1.79 |

![Wall of the exact search](figures/exact_search_wall.png)

*Figure `figures/exact_search_wall.png` (script `experiments/wall.py`). Median time of the exact search against n, log scale, bars from the fastest to the slowest of 3 runs; the dashed line is 5 seconds.* Shows: random graphs climb steadily; the cross marks the 10 s limit, not a finishing time. Hub-heavy graphs with a similar number of links stay fast.

Text figure `figures/search_tree.txt` (script `experiments/search_tree.py`): the complete search tree of a 6-machine graph. Shows: 3 search nodes with both rules, 15 with none (`figures/search_tree.txt`).

### 6.4 Local search

**Table 9. Local search on small random graphs** (source: `figures/local_search_comparison.csv`)

| Count | Graphs |
| --- | --- |
| graphs | 15 |
| greedy optimal | 11 |
| local search smaller than greedy | 3 |
| local search optimal | 14 |

There is no figure. One graph (n = 20, repeat 3) stays at 11 where the optimum is 10 (`figures/local_search_comparison.csv`): a local optimum.

### 6.5 Sensor prices

**Table 10. Sensor prices (core machines 5, others 1)** (source: `weighted_results.csv`)

| Family | n | Graphs | Sensors, smallest cover | Sensors, weighted ILP | Cost, cheapest smallest cover | Cost, weighted ILP | Cost, weighted greedy | Saving of the ILP: mean (min to max) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hub-heavy | 20 | 5 | 10.4 | 12.2 | 24.0 | 20.2 | 23.0 | 15.6% (13.0% to 19.2%) |
| hub-heavy | 40 | 5 | 18.4 | 23.8 | 46.4 | 39.8 | 44.2 | 14.1% (10.9% to 20.4%) |
| hub-heavy | 80 | 5 | 37.4 | 48.6 | 94.2 | 80.6 | 90.0 | 14.1% (6.9% to 23.8%) |
| random | 20 | 5 | 13.8 | 15.4 | 26.6 | 23.4 | 25.2 | 11.4% (0.0% to 20.7%) |
| random | 40 | 5 | 27.2 | 30.4 | 52.8 | 45.6 | 49.4 | 13.5% (7.7% to 23.6%) |
| random | 80 | 5 | 52.0 | 57.4 | 107.2 | 92.6 | 102.2 | 13.5% (7.7% to 17.4%) |
| hub-heavy | all | 15 | 22.1 | 28.2 | 54.9 | 46.9 | 52.4 | 14.6% (6.9% to 23.8%) |
| random | all | 15 | 31.0 | 34.4 | 62.2 | 53.9 | 58.9 | 12.8% (0.0% to 23.6%) |

The ILP saves nothing on 1 of 30 graphs. Weighted greedy costs more than the cheapest smallest cover on 6 of them.

![Sensor prices](figures/weighted.png)

*Figure `figures/weighted.png` (script `experiments/weighted.py`, data `weighted_results.csv`). Mean total cost of three placements per family and size.* Shows: the weighted ILP is the cheapest in every group; weighted greedy lies between it and the cheapest smallest cover on average, but not on every graph (sentence below Table 10).

### 6.6 Campus scenario and minimum cut

From `docs/flow.md` (output of `python -m experiments.scenario_demo`; the sizes 4 and 5 are also checked in `tests/test_scenario_flow.py`):

| | Unrestricted | No sensor on "internet" |
|---|---|---|
| 2-approximation | 6 | 6 |
| Greedy, exact search, ILP | 4 | 5 |

The unrestricted optimum is unrealistic, because it puts a sensor on "internet". Isolating workstation-01 from the database costs 4 (cut its two links), equal to the maximum flow, and there are 2 edge-disjoint paths (`docs/flow.md`).

![Campus sensor placement](figures/campus_sensor_placement.png)

*Figure `figures/campus_sensor_placement.png` (script `experiments/scenario_demo.py`). The realistic placement: 5 sensors in red.* Shows: both firewalls and the three switches watch every link.

![Campus minimum cut](figures/campus_min_cut.png)

*Figure `figures/campus_min_cut.png` (script `experiments/scenario_demo.py`). The cheapest links to cut, dashed red.* Shows: the cheapest isolation is to unplug the compromised workstation.

Text figure `figures/flow_trace.txt` (script `experiments/flow_trace.py`): Edmonds-Karp step by step on 6 nodes. Shows: the third path takes back 2 of the 3 units sent by the first, and the flow value and the cut capacity are both 6 (`figures/flow_trace.txt`).

## 7. Findings, limitations, and what we must not claim

### Findings the data support

1. **The method with the guarantee gave the worse placements.** Greedy used fewer sensors than the 2-approximation on all 46 graphs; on average the 2-approximation is 37% (random) to 80% (grid) above the optimum, greedy 3% to 12% (Table 2, `results.csv`).
2. **The factor 2 is reached on real networks**, not only on constructed examples: Roedunet and Ulaknet (Table 4, `results.csv`).
3. **Greedy's quality depends on the family.** It is weakest on grids (mean 1.117, worst 1.188), and 1.182 on the real network HiberniaUs (Tables 2 and 4, `results.csv`).
4. **No exact method wins everywhere.** Exact search is faster on every hub-heavy and real graph; on grids the ILP takes over between 64 and 100 machines; on random graphs exact search is faster up to 120 machines, and at 160 the ILP is faster on all three graphs, by 2.5 to 3.8 times (Tables 5 and 6, `results.csv`).
5. **The number of links alone does not decide how hard a graph is.** At n = 160 with 631 and 624 links the random graph is stopped at 10 s in all 3 runs and the hub-heavy one takes 0.17 s (Table 8, `figures/exact_search_wall.csv`; one graph each).
6. **A simple rule can be worth more than a bound.** At n = 50 the degree-1 rule alone needs 41 search nodes instead of 17927; the bound alone needs 1539 (Table 7, `figures/pruning_ablation.csv`).
7. **When prices differ, the smallest cover is not the cheapest.** Compared with the *cheapest* cover of minimum size, the weighted ILP is on average 14.6% (hub-heavy) and 12.8% (random) cheaper, with more sensors: 28.2 instead of 22.1 and 34.4 instead of 31.0 on average (Table 10, `weighted_results.csv`). It saves nothing on 1 of 30 graphs.
8. **The plain model can give an unusable answer**: the campus optimum of 4 needs a sensor on "internet"; the realistic optimum is 5 (`docs/flow.md`).

### Limitations

- Three seeds per size in the synthetic families, one graph per size for grids, the ablation and the wall, and 11 real networks. There are no significance tests or confidence intervals.
- Families differ in density as well as in shape (Table 1, `results.csv`), so a difference between hub-heavy and random in the benchmark is not caused by shape alone.
- All times are from one laptop, with 3 repeats (section 5).
- The sensor prices (5 and 1, by degree) are invented (`experiments/weighted.py`), and the saving depends on them.
- The campus network and its cut costs are invented, and its minimum cut is trivial because workstation links are the cheapest (`docs/flow.md`).
- The model assumes that a sensor sees every link of its machine, that all links matter equally, and that the network does not change.

### We must NOT claim

- **A new algorithm, reduction or bound.** Everything here is known; the contribution is a survey plus a reproducible comparison (`PROJECT_PLAN.md`, section 1).
- **That the ILP scales better than exact search on random graphs in general.** We measured three graphs per size, up to 160 machines. There the ILP is faster at 160 and grows more slowly between 120 and 160 (Table 5, `results.csv`). Nothing larger was run, and both methods are exponential in the worst case.
- **That greedy is always good, or that it has a guarantee.** Its logarithmic worst case is a known result that we neither proved nor measured (`docs/approximation_proof.md`, "Stretch").
- **That hub-heavy graphs stay easy beyond 160 machines.** Nothing larger was run (`docs/exact_search.md`). The remark in `experiments/benchmark.py` about the ILP at 320 machines is a code comment, not a saved result.
- **That local search is optimal or nearly so in general.** 14 of 15 is on small random graphs (`figures/local_search_comparison.csv`); it was never run on the benchmark graphs or the real networks.
- **That the pruning factors hold on other graphs.** One sparse family, one graph per size (`docs/exact_search.md`).
- **Results on the original Topology Zoo files**, or that 11 networks represent real networks in general.
- **Why greedy is weaker on grids.** The explanation in `docs/approximation_proof.md` is reasoning, not a measurement.
- **LP-relaxation rounding or NuMVC results.** Neither was implemented (`docs/np_completeness.md` status line; `PROJECT_PLAN.md`, task 2.6).
- **Anything about real attacks or real traffic.** No network was scanned (`PROJECT_PLAN.md`, section 10).

## 8. Related work (starting points only)

**The literature reviews are still to be written** (one per person, 8 to 10 sources each; `PROJECT_PLAN.md`, Task L). The list below is only where to start. "Checked" means the document or its official page was opened on 2026-11-30 and its abstract read. "Record checked" means only the bibliographic record was confirmed. Whoever cites a work must still read it.

| Work | Status | What to know |
|---|---|---|
| K. Suh, Y. Guo, J. Kurose, D. Towsley, "Locating network monitors: complexity, heuristics, and coverage", UMass Computer Science Technical Report 2004-61, 2004. https://web.cs.umass.edu/publication/docs/2004/UM-CS-2004-061.pdf | **checked** (report opened, abstract read) | Where to place monitors and how to set their sampling rates, under cost and coverage budgets; the authors show their problems are NP-hard and that greedy heuristics come close to optimal on synthetic and real topologies. **Different problem from ours:** it samples *flows*, mainly with monitors on links, and does not ask for every link to be watched from a machine. If it also appeared in a journal or conference, that version still has to be found |
| S. Cai, K. Su, C. Luo, A. Sattar, "NuMVC: An Efficient Local Search Algorithm for Minimum Vertex Cover", JAIR 46, 687-716, 2013. https://arxiv.org/abs/1402.0584, doi:10.1613/jair.3907 (as listed on arXiv) | **checked** (arXiv page opened, abstract read) | Local search for our exact problem, with two-stage exchange and edge weighting with forgetting. Much stronger than our simple local search; cited, not implemented |
| A. Casado, N. Mladenović, J. Sánchez-Oro, A. Duarte, "A Metaheuristic Approach for Solving Monitor Placement Problem", in *Variable Neighborhood Search*, LNCS, 1-13, 2023. doi:10.1007/978-3-031-34500-5_1 | **to verify** (record checked on Crossref; abstract not read) | Confirm which monitor placement problem it solves before describing it |
| S. Knight, H. X. Nguyen, N. Falkner, R. Bowden, M. Roughan, "The Internet Topology Zoo", IEEE JSAC 29(9), 1765-1775, 2011. doi:10.1109/JSAC.2011.111002 | **to verify** (record checked on Crossref, including the year; paper not opened) | Source of the real topologies |
| P. Jurkiewicz, "TopoHub: A repository of reference Gabriel graph and real-world topologies for networking research", SoftwareX 24, 101540, 2023. doi:10.1016/j.softx.2023.101540 | **to verify** (record checked on Crossref; paper not opened) | The package we load the topologies from; it asks to be cited (`docs/approximation_proof.md`) |
| R. M. Karp, "Reducibility Among Combinatorial Problems", 1972 | **to verify** | NP-completeness of the problems involved |
| L. R. Ford Jr., D. R. Fulkerson, "Maximal Flow through a Network", 1956 | **to verify** | Max-flow min-cut |
| J. Edmonds, R. M. Karp, 1972 (full title to be found; named in `PROJECT_PLAN.md`) | **to verify** | The flow algorithm we use |
| Papadimitriou and Steiglitz, *Combinatorial Optimization: Algorithms and Complexity* (named in `PROJECT_PLAN.md`) | **to verify** | Greedy lower bound |
| Cormen, Leiserson, Rivest, Stein, *Introduction to Algorithms*; Kleinberg and Tardos, *Algorithm Design* | **to verify** | Textbook sources. Chapter numbers in `README.md` and `PROJECT_PLAN.md` must be checked against the edition you cite |
| PuLP and NetworkX documentation (links in `README.md`) | **to verify** | Tools |

## 9. Suggested paper outline

6 to 8 pages, usually a two-column IEEE or ACM template; full proofs go to an appendix or stay in `docs/` (`PROJECT_PLAN.md`, section 8). Page shares are suggestions.

| Section | Pages | Content | Supported by |
|---|---|---|---|
| Abstract and keywords | 0.25 | written last | sections 6 and 7 of this brief |
| 1 Introduction | 0.75 | problem, the hard/easy contrast, contribution: survey and comparison | `PROJECT_PLAN.md` section 1; sections 1 and 7 here |
| 2 Related work | 1 | monitor placement, vertex cover algorithms, flow and cuts in security | `docs/literature/` (**to be written**); section 8 here |
| 3 Problem and theory | 1 | definitions, NP-completeness, relation to independent set and clique | `docs/np_completeness.md`, `sensorplace/ilp_models.py` |
| 4 Methods | 1.25 | the four solvers, local search, Edmonds-Karp; one table of guarantees and complexities | `docs/approximation_proof.md`, `docs/exact_search.md`, `docs/complexity.md`, `docs/flow.md`, `sensorplace/` |
| 5 Experimental setup | 0.5 | families, real topologies, limits, timing protocol, machine | `experiments/benchmark.py`, `sensorplace/topologies.py`, `docs/machine.md`, `docs/approximation_proof.md` (data sources) |
| 6.1 Guarantee against practice | 0.75 | Table 2, part of Table 4 | `results.csv`, `figures/approx_ratio.png` |
| 6.2 Exact methods and prices | 0.75 | Tables 5, 6 and 10, shortened | `results.csv`, `weighted_results.csv`, `figures/ilp_runtime.png`, `figures/weighted.png` |
| 6.3 Pruning, wall, local search | 0.5 | Tables 7, 8 and 9, shortened | `docs/exact_search.md`, `figures/pruning_ablation.csv`, `figures/exact_search_wall.csv`, `figures/local_search_comparison.csv` |
| 6.4 Campus scenario | 0.5 | forbidden machine, minimum cut | `docs/flow.md`, `figures/campus_sensor_placement.png`, `figures/campus_min_cut.png` |
| 7 Discussion and limitations | 0.5 | what holds and what does not | section 7 here |
| 8 Conclusion | 0.25 | hard against easy; which method to deploy | section 7 here |

Every figure in the paper needs a caption that says what it shows and one sentence of interpretation (`PROJECT_PLAN.md`, section 8).

## 10. Reproducibility

Python 3.10 or newer (`README.md`). From the repository root:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

| Command | Writes |
|---|---|
| `python -m experiments.benchmark [--repeats 3]` (about 10 minutes) | `results.csv` |
| `python -m experiments.approx_ratio` (reads `results.csv`) | `figures/approx_ratio.png` |
| `python -m experiments.ilp_runtime` (reads `results.csv`) | `figures/ilp_runtime.png` |
| `python -m experiments.greedy_counterexample` | `figures/greedy_counterexample.png` |
| `python -m experiments.weighted` | `weighted_results.csv`, `figures/weighted.png` |
| `python -m experiments.pruning_ablation` | `figures/pruning_ablation.csv`, `figures/pruning_ablation.png` |
| `python -m experiments.wall [--repeats 3]` | `figures/exact_search_wall.csv`, `figures/exact_search_wall.png` |
| `python -m experiments.local_search_comparison` | `figures/local_search_comparison.csv` |
| `python -m experiments.search_tree` | `figures/search_tree.txt` |
| `python -m experiments.flow_trace` | `figures/flow_trace.txt` |
| `python -m experiments.scenario_demo` | `figures/campus_sensor_placement.png`, `figures/campus_min_cut.png` |
| `python -m experiments.complexity_timing` | prints only |
| `python -m experiments.machine_info` | `docs/machine.md` |
| `python -m experiments.paper_tables` (reads the CSV files) | prints the tables of section 6 |

Graphs, cover sizes and the node counts of finished runs are reproducible, because every random graph has a fixed seed. Times are not. After re-running `benchmark`, `wall` or `pruning_ablation`, run `paper_tables`, paste the new tables into section 6, and update the numbers quoted in `docs/` and `README.md`.

## 11. Open items

- [ ] **Literature reviews:** four files in `docs/literature/`, none written yet.
- [ ] **References to verify:** every "to verify" row of section 8. `docs/approximation_proof.md` still says the DOIs of the Topology Zoo and TopoHub papers were not looked up; their records have been checked since (section 8), the papers have not been read.
- [ ] **Data licence:** MIT covers the TopoHub package; the terms of the Topology Zoo data itself have not been checked (`docs/approximation_proof.md`).
- [ ] **Venue and deadline:** blank at the top of `PROJECT_PLAN.md`; the venue must be peer-reviewed.
- [ ] **Author names:** blank in `PROJECT_PLAN.md` and `README.md`.
- [ ] **Teammate read-throughs** of all docs, and a timed demo rehearsal (status lines in `docs/`).
- [ ] **Optional, not done:** logarithmic greedy construction (task 1.2 stretch), LP relaxation (task 2.6), local search on the benchmark graphs (task 3.5 asked for it) (`PROJECT_PLAN.md`).
