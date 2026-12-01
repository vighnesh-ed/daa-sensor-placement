# Optimal Security Sensor Placement in Computer Networks

**Exact, Approximation and Flow-Based Algorithms**

Group project for **Design and Analysis of Algorithms (DAA)**.

## Overview

A company network is a set of machines connected by links. A security **sensor** installed on a machine sees all traffic on every link attached to it. Sensors cost money, so the question is: **what is the fewest number of sensors that still watches every link?** A second question follows: if one machine is compromised, **which links should be cut, at minimum cost, to stop the attacker reaching a critical server?**

Both questions are modelled on a graph, where machines are vertices and links are edges:

| Real-world problem | Algorithm problem | Difficulty |
|---|---|---|
| Fewest sensors that watch every link | Minimum Vertex Cover | NP-hard |
| Cheapest links to cut to isolate an attacker | Minimum Cut / Maximum Flow | Polynomial |

The project implements several strategies for the hard problem, compares them experimentally, and contrasts them with the easy one.

## Research paper

The project also produces a survey and experimental comparison paper on sensor/monitor placement in networks. The comparison uses both synthetic graphs and real network topologies. We make no claim of a new algorithm: the paper surveys existing approaches and compares them under identical, reproducible conditions.

## Approach

**Sensor placement (Minimum Vertex Cover):**

1. **2-approximation:** take both endpoints of each edge in a maximal matching. Provably never worse than twice the optimum.
2. **Greedy:** repeatedly instrument the machine with the most unmonitored links. No guarantee, but often strong in practice.
3. **Exact branch-and-bound:** backtracking search with pruning (degree-1 rule and a lower bound).
4. **Integer Linear Programming:** solved with PuLP and the CBC solver; also handles per-machine sensor costs.
5. **Local search** that improves a greedy solution by dropping redundant sensors and trying 2-for-1 swaps. No guarantee of optimality.

**Attacker isolation:** Edmonds-Karp max-flow, with the min-cut giving the cheapest set of links to remove. With unit capacities, the flow value counts independent attack routes.

**Theory:** proof of the 2-approximation guarantee, NP-completeness of Vertex Cover (via Clique), and the equivalence of Vertex Cover, Independent Set and Clique, shown as ILP models.

**Experiments:** all solvers are benchmarked on three synthetic graph families (hub-heavy, random, grid) across increasing sizes, plus 11 real network topologies (Internet Topology Zoo networks from the TopoHub package), measuring solution quality (ratio to optimal) and running time.

## Syllabus mapping

| Unit | Where it appears |
|---|---|
| I: Asymptotic analysis, correctness | Complexity analysis of every solver; correctness proofs |
| IV: Greedy and backtracking | Greedy heuristic, branch-and-bound, 2-approximation |
| V: Network flow | Edmonds-Karp, Max-Flow Min-Cut, attacker isolation |
| VI: NP-completeness | Vertex Cover NP-completeness, ILP modeling of Vertex Cover / Independent Set / Clique |

## Repository structure

```
sensorplace/     library code: graph generators, solvers, min-cut, ILP models, visualisation
tests/           correctness tests (brute force and NetworkX cross-checks)
experiments/     benchmark and experiment scripts; run as: python -m experiments.<name>
data/            optional GraphML topologies (none stored; the real networks come from the topohub package)
docs/            proofs and write-ups (approximation, NP-completeness, exact search, flow, complexity)
docs/literature/ per-person literature reviews for the paper
figures/         generated plots and network drawings
PROJECT_PLAN.md  team plan: roles, tasks, timeline, report outline
```

A graph is a Python `set` of edges `(u, v)` with `u < v`. Every solver takes the edges and returns a set of vertices.

## Getting started

Requires Python 3.10 or newer.

```bash
git clone <repo-url>
cd <repo-folder>
python -m pip install -r requirements.txt
python -m pytest -q                # all tests should pass
python -m experiments.benchmark    # about 10 minutes; writes results.csv
```

To run the interactive web dashboard:
```bash
python -m pip install -r requirements-app.txt
python -m streamlit run app/app.py
```

Run all commands from the repository root.

## Team and roles

Work is split into four areas of roughly equal effort. Details, tasks, and deadlines for each are in [`PROJECT_PLAN.md`](PROJECT_PLAN.md).

| Person | Name | Area |
|---|---|---|
| 1 | | Approximation and greedy: 2-approximation proof, greedy counterexample, ratio experiments |
| 2 | | NP-completeness and ILP: reduction proof, ILP models, weighted-cost experiment |
| 3 | | Exact search and local search: pruning analysis, scaling limits, local-search solver |
| 4 | | Network flow, scenario, visualisation, report and demo assembly |

## Workflow

- Each person edits only the files they own (listed in `PROJECT_PLAN.md`).
- Pull before you start working; commit small and often.
- Work on your own branch `person-N`; merge into `main` through a pull request once the tests pass.
- Every new function has a test. Run `python -m pytest -q` before every commit.
- Every number in the report comes from a script, never typed by hand.
- Each member must be able to explain every part of the project at the viva.

## Status

- [x] Starter code: graph generators, four vertex cover solvers, min-cut, correctness tests
- [x] Proof: 2-approximation guarantee
- [x] Proof: NP-completeness of Vertex Cover
- [x] ILP models for Vertex Cover, Independent Set, Clique
- [x] Full benchmark across graph families (`results.csv`)
- [x] Plots: approximation ratio, exact-search scaling, ILP runtime, pruning ablation
- [x] Weighted sensor-cost experiment
- [x] Local-search solver
- [x] Campus network scenario and visualisation
- [x] Demo script (`docs/demo.md`; not yet rehearsed)
- [ ] Report
- [ ] Literature reviews (one per person, 8 to 10 sources each)
- [x] Real-topology benchmark (11 Topology Zoo networks via TopoHub)
- [ ] Venue and deadline confirmed
- [ ] Paper draft
- [ ] Paper submitted

## Results

All numbers come from scripts: `results.csv` (46 graphs: 35 synthetic and 11 real networks), `weighted_results.csv` and the CSV files in `figures/`. Times are medians of 3 runs on mains power, on the machine described in [`docs/machine.md`](docs/machine.md). The exact search had a 60-second limit in the benchmark and finished every run; the ILP had none.

**Guaranteed versus greedy.** Greedy used fewer sensors than the 2-approximation on all 46 graphs and was optimal on 16 of them. The 2-approximation was never optimal, and on two real networks (Roedunet, Ulaknet) it reached its worst case of exactly twice the optimum. Sizes divided by the optimum, as mean (worst graph):

| Family | 2-approximation | Greedy |
|---|---|---|
| hub-heavy | 1.595 (1.889) | 1.031 (1.100) |
| random | 1.367 (1.538) | 1.039 (1.074) |
| grid | 1.804 (2.000) | 1.117 (1.188) |
| real | 1.670 (2.000) | 1.039 (1.182) |

![Approximation ratio per family](figures/approx_ratio.png)

**Exact methods.** There is no single winner. On hub-heavy and real networks the exact search takes under 1 ms and the ILP 23 to 43 ms. On grids the ILP takes over between 64 and 100 vertices. On random graphs (average degree 8) the exact search is faster up to 120 vertices; at 160 the ILP is faster on all three graphs, by 2.5 to 3.8 times. Nothing larger was run.

![ILP and exact search running times](figures/ilp_runtime.png)

**What makes the exact search fast, and where it stops.** At n=50 the degree-1 rule alone cuts the search from 17927 nodes to 41 (both rules: 33). Random graphs get 2 to 3 times slower per 10 vertices. Where the "wall" is depends on the time limit (10 s in the plot below).

![Search nodes with and without pruning](figures/pruning_ablation.png)
![Exact search time against graph size](figures/exact_search_wall.png)

**Local search.** On 15 small random graphs it improved on greedy 3 times and matched the optimum on 14 (greedy alone: 11). It was not run on the benchmark graphs.

**Prices.** When core machines cost 5 and the others 1, the cheapest placement (ILP) costs on average 14.6% less than the cheapest *smallest* placement on hub-heavy graphs and 12.8% less on random ones, using more sensors.

![Total sensor cost](figures/weighted.png)

**Campus network.** Unrestricted, the optimum is 4 sensors, but one of them is on "internet", which a company cannot instrument. With "internet" forbidden the optimum is **5** (greedy, exact search and ILP agree; the 2-approximation uses 6 in both cases). To isolate workstation-01 from the database the cheapest cut is its two links, cost 4, equal to the maximum flow; there are 2 edge-disjoint attack paths.

![Campus sensor placement](figures/campus_sensor_placement.png)
![Campus minimum cut](figures/campus_min_cut.png)

The limits of these results (one graph per size in some experiments, few real networks, one laptop) are listed in the docs.

## References

- T. H. Cormen, C. E. Leiserson, R. L. Rivest, C. Stein, *Introduction to Algorithms* (CLRS), ch. 26, 34, 35.
- J. Kleinberg, E. Tardos, *Algorithm Design*, ch. 7, 8, 10, 11.
- R. M. Karp, "Reducibility Among Combinatorial Problems", 1972.
- L. R. Ford Jr., D. R. Fulkerson, "Maximal Flow through a Network", 1956.
- [PuLP documentation](https://coin-or.github.io/pulp/) and [NetworkX documentation](https://networkx.org/).

### Related work (starting points)

- Suh, Guo, Kurose, Towsley, "Locating network monitors: complexity, heuristics, and coverage" ([link](https://web.cs.umass.edu/publication/docs/2004/UM-CS-2004-061.pdf)).
- Casado et al., "A Metaheuristic Approach for Solving Monitor Placement Problem" ([doi:10.1007/978-3-031-34500-5_1](https://doi.org/10.1007/978-3-031-34500-5_1)).
- Cai et al., "NuMVC: An Efficient Local Search Algorithm for Minimum Vertex Cover", JAIR 2013 ([link](https://arxiv.org/pdf/1402.0584)).