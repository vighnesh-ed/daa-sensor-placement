# Approximation Proof and Greedy Counterexample

- Owner: Person 1
- Status: proof, counterexample, findings and data sources written. Not done: a teammate read-through (the "Done when" of task 1.1), checking the two references marked "to verify", the Topology Zoo data licence, the literature review (Task L), and the log n stretch goal
- Plan reference: PROJECT_PLAN.md, section 6 (Person 1), tasks 1.1 (2-approximation proof), 1.2 (greedy: find where it fails), 1.5 (findings) and 1.6 (real topologies)

Notation: a graph has vertices V (machines) and edges E (links). A vertex cover C is a set of vertices such that every edge has at least one endpoint in C. OPT is the size of a smallest vertex cover. The code is `approx_matching` in `sensorplace/vertex_cover.py`.

## The algorithm in 3 lines

1. Start with an empty cover C and an empty matching M.
2. Go through the edges one by one. If neither endpoint of the edge (u, v) is in C yet, put the edge in M and put **both** u and v in C.
3. Return C.

M is a *matching* (no two edges in it share a vertex) because as soon as an edge enters M, both its endpoints enter C, and an edge touching either of them is skipped afterwards. M is *maximal* (no further edge can be added) because every edge that was skipped already had an endpoint in C, that is, it touches an edge of M.

## Lemma 1: the output is a valid vertex cover

Take any edge e = (u, v). When the algorithm reaches e, one of two things holds.

- u or v is already in C. Then e is covered, and C only ever grows, so e stays covered.
- Neither is in C. Then the algorithm adds both, so e is covered.

Either way e ends up covered, so C is a vertex cover. (Another way to say it: if some edge were uncovered at the end, it could have been added to M, which contradicts M being maximal.)

## Lemma 2: OPT is at least |M|

Let C* be any vertex cover, for example a smallest one. C* must contain at least one endpoint of every edge of M. The edges of M share no vertices, so these endpoints are all different vertices. Hence C* contains at least |M| vertices, and in particular OPT >= |M|.

This is the key trick: we cannot compute OPT (that is the hard part), but we can compute a number that OPT is never below.

## Theorem: the output has size 2|M| <= 2*OPT

Every edge added to M puts two vertices into C, and both are new (neither endpoint was in C when the edge was accepted). So |C| = 2|M|. By Lemma 2, |M| <= OPT, therefore

    |C| = 2|M| <= 2 * OPT.

So the algorithm is a 2-approximation: it never uses more than twice the optimal number of sensors, on every graph, whatever the edge order. Together with Lemma 1 the answer is always a valid cover.

## Tight example: the path a-b-c-d

Take the path a-b-c-d with edges processed in the order (a,b), (b,c), (c,d).

- (a,b): neither in C, so take both. C = {a, b}, M = {ab}.
- (b,c): b is in C, skip.
- (c,d): neither in C, so take both. C = {a, b, c, d}, M = {ab, cd}.

The output has 4 vertices, but {b, c} covers all three edges, so OPT = 2. The ratio is exactly 2, so the bound in the theorem cannot be improved for this algorithm. (Checked by the test `test_tight_example_path` in `tests/test_approximation.py`.)

## Why the tight example depends on edge order

The algorithm goes through the edges in the order it is given, so the matching it builds depends on that order. If the same path is processed in the order (b,c), (a,b), (c,d):

- (b,c): take both. C = {b, c}.
- (a,b) and (c,d): each has an endpoint in C, skip.

Now the output is {b, c}, which is optimal. So the ratio of 2 on the path is a worst case over orders, not what happens every time.

Some graphs are bad for **every** order. In the complete bipartite graph K(3,3), every maximal matching has 3 edges (each accepted edge removes one vertex from each side), so the output always has 6 vertices, while one side alone, 3 vertices, covers everything. The ratio is 2 whatever the order (checked in `test_complete_bipartite_is_tight_for_every_order`).

## Greedy counterexample: smallest graph where greedy is worse than optimal

Found by `python -m experiments.greedy_counterexample`. The search covers every graph with up to 7 vertices (NetworkX's graph atlas, so it is exhaustive), and it reports the first graph where greedy-by-degree is worse than optimal. It is a tree on 7 vertices and 6 edges:

    edges: (0,1) (0,3) (0,4) (1,2) (3,6) (4,5)

Vertex 0 is a hub with three neighbours 1, 3, 4, and each neighbour has one extra leaf (2, 6, 5).

- Optimal cover: {1, 3, 4}, 3 sensors.
- Greedy: 4 sensors, for example {0, 1, 3, 4}.

No graph with 6 or fewer vertices is a counterexample, and no 7-vertex graph with fewer than 6 edges is one. The picture is `figures/greedy_counterexample.png`.

## Why the counterexample is not a tie-break artifact

Greedy picks a vertex of maximum degree, and when several vertices tie the choice is arbitrary, so a graph where greedy only fails after an unlucky tie-break would prove nothing. The script therefore tries **every** tie-break (`best_greedy_run`) and only accepts a graph if even the best run is worse than optimal.

Here there is nothing to tie-break in the first step: vertex 0 has degree 3 and every other vertex has degree at most 2, so greedy must pick 0. After that, the three remaining edges (1,2), (3,6), (4,5) share no vertices, so they need three more sensors whatever is chosen. Greedy always ends with 4.

## Why greedy picks wrong

Degree counts how many links a vertex covers *right now*, and the hub looks like the best deal with 3 links. But those 3 links are covered anyway by the three neighbours 1, 3, 4, which we need regardless, because each of them also has a leaf edge. The hub buys nothing that is not already paid for. Greedy cannot see this because it only looks one step ahead: it measures the immediate gain of a vertex, not what the rest of the graph forces later.

## Stretch: greedy ratio grows like log n

Not done. It is a stretch goal in the plan. The project notes state the known result that greedy's worst-case ratio grows like log n, and the construction behind it (a bipartite graph where the greedy hub choices keep beating the optimal side) is not implemented here. Do not quote this as a result of our experiments.

## Findings: does the 2-approximation beat greedy in practice? (task 1.5)

Numbers from `results.csv` (`python -m experiments.benchmark`), summarised by `python -m experiments.approx_ratio`; picture in `figures/approx_ratio.png`. A ratio is cover size divided by optimal size, and the optimum comes from the ILP. Every mean is over single graphs. The exact search had a 60-second limit in this run; the ratios do not depend on it, because the optimum comes from the ILP, which has no limit and finished on every graph.

| Family | Graphs | 2-approximation: mean (min to max) | Greedy: mean (min to max) | Greedy optimal on |
|---|---|---|---|---|
| hub-heavy | 15 | 1.595 (1.273 to 1.889) | 1.031 (1.000 to 1.100) | 6 of 15 |
| random | 15 | 1.367 (1.200 to 1.538) | 1.039 (1.000 to 1.074) | 3 of 15 |
| grid | 5 | 1.804 (1.667 to 2.000) | 1.117 (1.000 to 1.188) | 1 of 5 |
| real | 11 | 1.670 (1.250 to 2.000) | 1.039 (1.000 to 1.182) | 6 of 11 |

**No: the 2-approximation does not beat greedy in practice.** Greedy used fewer sensors on all 46 graphs. On average the 2-approximation needs 60% more sensors than the optimum on hub-heavy graphs, 37% more on random graphs, 80% more on grids and 67% more on the real networks, and it never found an optimal cover. Greedy averages 3% above the optimum on hub-heavy graphs, 4% on random graphs and on the real networks, and 12% on grids, and it is exactly optimal on 16 of the 46 graphs. On the real networks the 2-approximation reaches its worst case: ratio 2.00 on Roedunet (14 sensors instead of 7) and on Ulaknet (14 instead of 7). So the bound of 2 is not only tight on paper. What the 2-approximation still has is the guarantee. Greedy stayed below 1.2 on these graphs, but nothing proves that it must, and the counterexample tree above (4 against 3, ratio 1.33) is already worse than anything in the benchmark.

### Where this does not match the early observations

- **"Greedy is within a few percent of optimal"** was said about hub-heavy graphs. The mean there agrees (3.1%), but single graphs go up to 10% (n=20, seed 1: 11 sensors instead of 10). It does **not** carry over to grids, where greedy is 11.7% above the optimum on average and 18.8% at worst, nor to every real network: HiberniaUs is 18.2% above (13 instead of 11) and VtlWavenet2011 is 9.1% above (48 instead of 44).
- **"The 2-approximation is roughly 1.5 to 1.9 times optimal"** on hub-heavy graphs: the mean (1.595) and the maximum (1.889) agree, but the lower end does not. Single graphs go down to 1.273 (n=20, seed 3).
- **"Roughly 60% worse on average"** holds for hub-heavy graphs only. The random family is milder (37%), and grids (80%) and real networks (67%) are worse.

A likely reason for the grid result (reasoning, not measured): almost every inner machine of a grid has degree 4, so "take the highest degree" says little about which machine is right, and many choices are tie-breaks.

### Limits of these results

- A grid has no randomness, so there is only one grid per size: 5 graphs against 15 for the hub-heavy and random families. Grid sizes are the nearest square below the requested size, so they are 16, 36, 64, 100 and 144 vertices, not 20, 40, 80, 120 and 160. Compare the grid with the other families at similar sizes, not position by position.
- The families differ in density as well as in shape: at n=160 the hub-heavy graphs have 316 links and the random ones 626 to 674. A difference between these two families is not caused by shape alone.
- `approx_matching` depends on edge order (see above), and it goes through a Python set in its internal order. Another Python version could give slightly different 2-approximation sizes. These results are from Python 3.14.
- Each real network is one fixed graph, so there is nothing to average, and 11 networks are a sample, not a proof about all networks.

## Data sources for the real networks (task 1.6)

The "real" family is 11 Internet Topology Zoo networks with 20 to 143 vertices, loaded by `load_topohub` in `sensorplace/topologies.py` from the Python package **TopoHub** (version 1.5.1). The list is `TOPOHUB_KEYS`. The networks were picked by size only, before any solver was run on them. No data files are stored in our repository: the package contains them.

- **TopoHub** (software): P. Jurkiewicz, `topohub` 1.5.1, MIT licence, https://pypi.org/project/topohub/ (package installed, its code and licence metadata read). The package asks users to cite: P. Jurkiewicz, "TopoHub: A repository of reference Gabriel graph and real-world topologies for networking research", SoftwareX 24, 101540, 2023, doi:10.1016/j.softx.2023.101540. **To verify** (copied from the package metadata, DOI not opened yet).
- **Internet Topology Zoo** (original data): S. Knight, H. X. Nguyen, N. Falkner, R. Bowden, M. Roughan, "The Internet Topology Zoo", IEEE Journal on Selected Areas in Communications 29(9), 1765-1775, 2011, doi:10.1109/JSAC.2011.111002. **To verify** (copied from TopoHub's source code, which does not give the year; DOI not opened yet).
- **Licence, still open:** MIT is the licence of the TopoHub package. The terms of the Topology Zoo data itself have not been checked. Check them before the paper is submitted.

Cleaning, the same for every real network (`_clean_edges`): ignore direction and merge parallel links, drop self-loops, drop isolated nodes, keep the largest connected component, relabel to 0..n-1. The 11 networks were already clean, so this changed nothing except the labels.

**Say this in the paper:** these are TopoHub's versions, not the raw Topology Zoo files. TopoHub's converter leaves out every node without geographic coordinates, together with its links, so a network here can be slightly smaller than in the original collection.
