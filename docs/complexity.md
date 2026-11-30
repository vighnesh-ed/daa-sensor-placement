# Complexity Table

- Owner: Person 1 (owns the table; the Row owner column names the area each row belongs to)
- Status: all six rows and their derivations written from the code. Timing check done for approx_matching and greedy_degree only; the exponential worst case of the exact search is checked by a test. Not done: a teammate read-through
- Plan reference: PROJECT_PLAN.md, section 6: task 1.3 (Person 1 rows), 3.5 and 3.6 (Person 3 rows), 4.6 (Person 4 row), and the Person 2 deliverables (ILP row)

## Complexity table

| Solver | Row owner | Time (best/worst) | Space | Derivation |
|---|---|---|---|---|
| approx_matching | P1 | Θ(E) best and worst | O(V) extra | One pass over the edges, constant work per edge; see below |
| greedy_degree | P1 | best Θ(V+E), worst Θ(V²) | O(V+E) | Up to min(V,E) rounds, each rescanning all vertices; see below |
| exact_branch_and_bound | P3 | best Θ(V+E) (one search node); worst exponential: at most O(1.47^V) search nodes of O(V²) each, at least 2^(V/3) - 1 nodes on separate triangles | O(V·(V+E)) | Branching recurrence plus the cost of one search node; see below |
| ilp | P2 | polynomial when the LP relaxation is integral (e.g. bipartite graphs); exponential in V in the worst case | O(V+E) for the model | NP-hard problem solved by LP-based branch-and-bound; see below |
| min_cut (Edmonds-Karp) | P4 | best Θ(V+E) (no augmenting path), worst O(V·E²) | O(V+E) | O(V·E) augmentations, one BFS of O(V+E) each; see below |
| local_search | P3 | best Θ(V log V + E) (one-vertex cover), worst O(V⁴·(V+E)) | O(V+E) | At most V improving rounds, each trying O(V³) swaps at O(V+E) per check; see below |

## Derivations

### approx_matching

The code is one `for` loop over the edges. For each edge it tests `u not in cover and v not in cover` (two set lookups, constant time on average) and at most adds two vertices (constant time). There is no early exit and no work that depends on what happened before, so the loop costs Θ(E) in the best case and in the worst case alike.

Space: besides the input, only the set `cover` is stored. It holds two vertices per matched edge, and matched edges share no vertices, so it has at most V vertices: O(V).

(A set iterates in some fixed internal order; the bound does not depend on that order. Only the *quality* of the answer does, see `docs/approximation_proof.md`.)

### greedy_degree

1. `adjacency(edges)` visits every edge once and builds one neighbour set per vertex: Θ(V+E) time and space.
2. The `while` loop. Each round picks a vertex with at least one remaining neighbour, adds it to the cover and empties its neighbour set. So every round removes at least one edge, and the chosen vertex never has links again: the loop runs at most min(V, E) times.
3. Cost of one round. `any(adj[v] for v in adj)` may scan all V vertices (it stops at the first non-empty set, but many sets can be empty already), and `max(adj, key=...)` always scans all V vertices. The inner `for u in adj[v]` costs the degree of v, and over the whole run each edge is removed once, so all inner loops together cost O(E). So a round costs Θ(V) for the scans.
4. Total: Θ(V+E) for step 1, plus up to min(V,E) rounds of Θ(V) for step 3, plus O(E) for the inner loops.

Best case: a star (one hub): a single round, so Θ(V+E). Worst case: V/2 separate links (a perfect matching). Every round removes just one link, so V/2 rounds each rescan about V vertices: Θ(V²). In general O(V·min(V,E) + E), which is O(V²).

Space: the adjacency structure is Θ(V+E); the cover adds at most V.

### exact_branch_and_bound

Before the search, `approx_matching(edges)` (Θ(E)) gives a first cover to beat, and `adjacency(edges)` builds the neighbour sets: Θ(V+E).

**Cost of one search node** (one call of `solve`):

1. Copying the graph, `{v: set(ns) ...}`, and the set `chosen`: O(V+E).
2. The degree-1 rule. Each pass of the `while changed` loop scans all vertices (O(V)) and rebuilds the dictionary (O(V)). Every pass except the last deletes at least one vertex, so there are at most V+1 passes: O(V²). The inner `discard` calls remove each edge once: O(E) in total.
3. The bound (`sum` and `max` over the vertices) and the choice of the branching vertex: O(V).
4. Building the two child graphs `a1` and `a2`: O(V+E) each.

Together O(V²+E), which is O(V²).

**Number of search nodes.** Let T(n) be the largest number of nodes for a graph with n vertices left. After the degree-1 rule every remaining vertex has degree at least 2, so the branching vertex v has degree at least 2.

- Branch 1 (v in the cover) removes v: at most n-1 vertices are left.
- Branch 2 (v out, so all its neighbours in) removes v and at least 2 neighbours: at most n-3 are left.

So T(n) <= T(n-1) + T(n-3) + 1, which grows like x^n where x³ = x² + 1, so x is about 1.47. That is an upper bound of O(1.47^V) nodes. (The simple bound is 2^V: every vertex is either in or out. With `use_degree1=False` the vertex v is only guaranteed degree 1, and T(n) <= T(n-1) + T(n-2) + 1 gives about 1.62^V.)

**The worst case really is exponential.** Take k separate triangles (V = 3k). Each triangle needs 2 of its 3 vertices, so OPT = 2k, and the degree-1 rule cannot fire at the start because every vertex has degree 2. Both branches settle one triangle at a cost of exactly 2, so neither branch is better. The bound is too weak to notice: with j triangles still to do, it asks for ceil(3j/2) more vertices, where 2j are really needed. The first cover already has 2k vertices, so the search prunes only when one triangle is left, where ceil(3/2) = 2 is exact. The tree is therefore a full binary tree with 2^k - 1 nodes, that is 2^(V/3) - 1. The test `test_separate_triangles_need_exponentially_many_nodes` checks this count.

**Why the pruning does not change the worst case but helps in practice.** The degree-1 rule needs a vertex with one link, and the bound needs a graph where (links) / (max degree) is close to the truth. A graph can be built to have neither, as above. Real and hub-heavy networks have many leaf machines, and each one settled removes its neighbour, which often leaves new leaves, so whole chains are decided without branching. See `docs/exact_search.md` for the measured effect.

**Best case.** If the degree-1 rule settles everything in the first node, there is no branching. On a star it finishes in one pass: Θ(V+E).

Space: the recursion is at most V levels deep (each branch decides at least one vertex), and each level keeps its own copies of the graph: O(V+E) per level, O(V·(V+E)) in total.

The time limit does not change the complexity; it only stops the search early and returns `finished = False`.

### ilp

The model (`ilp` in `sensorplace/vertex_cover.py`, written out for all three problems in `sensorplace/ilp_models.py`) has V binary variables and one constraint per edge (E constraints), so building it costs Θ(V+E) time and space. Solving it is the expensive part: the solver (PuLP with CBC) works by branch-and-bound on the LP relaxation, where each x_v is allowed to be any number between 0 and 1.

- **Best case, polynomial:** if the LP optimum already has every x_v equal to 0 or 1, no branching is needed and the cost is that of solving one linear program, which is polynomial. This is guaranteed for bipartite graphs, where the constraint matrix is totally unimodular. For any graph, the LP optimum can be taken with every x_v in {0, 1/2, 1}; the fractional vertices are what force branching.
- **Worst case, exponential:** vertex cover is NP-hard (`docs/np_completeness.md`), so no polynomial worst-case bound is known for any exact method, and for the ILP the search tree can have up to 2^V leaves, one per 0/1 assignment. In practice the LP bounds prune most of the tree, which is why the running time on real instances is an experimental question (`figures/ilp_runtime.png`). The measured answer is in part (f) of `docs/np_completeness.md`: 22 to 37 ms (mean per size) on hub-heavy, grid and real graphs, but seconds on random graphs with average degree 8 (5.1 to 18.3 s at n=160).
- **Weights do not change this.** `cost=` only changes the objective, so the weighted problem has the same constraints and the same complexity class. That is why the ILP adapts to prices with no extra work, while the backtracking solver's pruning rules assume every machine costs the same.

Space: the model is Θ(V+E); the memory used by the branch-and-bound tree is not bounded by this and depends on the solver.

### min_cut (Edmonds-Karp)

1. Setting up the residual capacities `res` and the neighbour sets goes over the edges once: Θ(E). Every undirected link becomes two residual entries, one per direction, both starting at the full capacity.
2. One round of the `while True` loop is one breadth-first search (BFS) and one update.
   - BFS puts each vertex in the queue at most once (the `v not in parent` test) and looks at each link at most twice, once from each end: O(V+E).
   - The bottleneck and the update walk back along the path, which has at most V-1 links: O(V).
   - Vertices without a path from s are never visited, so the BFS is O(E) on a connected network, where E >= V-1.
3. **Number of rounds: O(V·E).** Every augmentation uses up (*saturates*) at least one direction of a link, the bottleneck. Let d(v) be the BFS distance from s in the residual graph. Because the path is a *shortest* one, d(v) never decreases during the run. Suppose u→v is saturated when d(v) = d(u) + 1. It can be saturated again only after flow was pushed back along v→u, and at that moment d(u) = d(v) + 1 in the new distances. So between two saturations of u→v, d(u) has grown by at least 2. A distance is at most V-1, so each direction is saturated O(V) times, and there are 2E directions: O(V·E) rounds in total.
4. The final loop that collects the cut looks at each link once: O(E).

Total: O(V·E) rounds of O(E) each, so **O(V·E²)**. This does not depend on the capacities. With an arbitrary path instead of a shortest one, the number of rounds could depend on the flow value (for whole-number capacities it is only bounded by that value). That is why BFS is used.

Best case: t cannot be reached from s at all, so a single BFS is made: Θ(V+E), of which Θ(E) is the setup.

Space: `res` has 2E entries, the neighbour sets 2E, and `parent` and the queue at most V: O(V+E). The optional `trace` argument is for explanations only: it stores a copy of the residual capacities per round, so it uses O(E) extra per augmentation.

### local_search

Write C for the size of the current cover (C <= V). One call of `is_cover` costs up to E set lookups: O(E), and it stops at the first uncovered edge.

1. Start: `greedy_degree` costs O(V²) (its row above), sorting the vertices O(V log V).
2. **Redundant vertices.** Each pass of `while changed` tries every vertex of the cover: C times a copy (O(C)) and an `is_cover` (O(E)). It restarts after every success, and each success shrinks the cover, so there are at most C+1 passes: O(C²·(C+E)), at most O(V²·(V+E)).
3. **2-for-1 swaps.** One round tries every pair of cover vertices (C²/2) with every outside vertex (V-C), and each try costs a copy and an `is_cover`: O(C²·V·(V+E)), which is O(V³·(V+E)). A round that succeeds makes the cover one smaller, so there are at most C rounds plus the last one that finds nothing.

Total: O(V) rounds of O(V³·(V+E)), so **O(V⁴·(V+E))**. This is polynomial but expensive, which is why the comparison experiment uses graphs of 12 to 20 vertices. It is an upper bound: `is_cover` usually stops early, and few rounds succeed.

Best case: greedy returns a one-vertex cover (a star). There is one redundancy check and no pair to swap, so the cost is that of greedy plus the sort: Θ(V log V + E).

Space: the adjacency structure and the edge set, Θ(V+E); one candidate cover at a time, O(V).

Polynomial time has a price: the result is never worse than greedy, but it is **not** guaranteed optimal. The search stops at a cover that no single removal and no 2-for-1 swap can improve, and a better cover may need several changes at once (see `docs/exact_search.md`, task 3.5, for a measured case).

## Timing check on growing n

For `approx_matching` and `greedy_degree`, produced by `python -m experiments.complexity_timing` (graphs made of n/2 separate links, the worst case for `greedy_degree`; best of 3 runs; the absolute times are specific to the machine, the ratios are what matters; the script keeps itself on the fast cores). If a function is linear, doubling n should roughly double the time; if quadratic, roughly quadruple it.

| n | approx_matching | greedy_degree |
|---|---|---|
| 2000 | 0.08 ms | 153 ms |
| 4000 | 0.16 ms (x2.0) | 566 ms (x3.7) |
| 8000 | 0.47 ms (x3.0) | 2313 ms (x4.1) |
| 16000 | 0.96 ms (x2.0) | 9434 ms (x4.1) |

`greedy_degree` roughly quadruples at every doubling, as the derivation Θ(V²) predicts. `approx_matching` stays near doubling (the individual ratios are noisy because the times are below a millisecond), as expected for Θ(E).
