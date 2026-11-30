# Exact Search: Search Tree, Pruning, the Wall, and Local Search

- Owner: Person 3
- Status: tasks 3.1, 3.3, 3.4 and 3.5 written from generated data. Not done: a teammate read-through, and the literature review (Task L)
- Plan reference: PROJECT_PLAN.md, section 6 (Person 3), tasks 3.1 (search tree), 3.3 (pruning ablation experiment), 3.4 ("where does it break?" experiment) and 3.5 (local search)

The code is `exact_branch_and_bound` in `sensorplace/vertex_cover.py`. Its running time is derived in `docs/complexity.md`.

## The search in 5 lines

1. Start with a valid cover to beat (the 2-approximation).
2. **Degree-1 rule:** while some machine u has exactly one link left, to w, put w in the cover. One of u and w must be chosen, and w covers that link and possibly more, so w is never worse.
3. **Stop** if the machines chosen so far are already as many as the best known cover.
4. **Lower bound:** one machine covers at most (max degree) links, so at least ceil(links left / max degree) more are needed. Stop if that cannot beat the best known cover.
5. **Branch** on a machine v of highest degree. Either v is in the cover, or it is not, and then **all** its neighbours must be in, because every link of v needs an end that is chosen.

## Search tree of a 6-vertex graph (task 3.1)

### The graph

Two triangles, 0-1-2 and 3-4-5, joined by the link 0-3:

```
1           4
| \       / |
|  0 --- 3  |
| /       \ |
2           5
```

Each triangle needs 2 machines, so OPT = 4.

### The search tree diagram

The tree below is the output of `python -m experiments.search_tree` (also in `figures/search_tree.txt`). The solver records every search node it visits (its `trace` argument) and the script only formats the record; a test checks that this text is the generated one. Numbers in square brackets are the order of the visits. "Best known" is the size of the best cover when the node was reached.

```
links: [(0, 1), (0, 2), (0, 3), (1, 2), (3, 4), (3, 5), (4, 5)]
starting cover (2-approximation): {0, 1, 4, 5}

=== both pruning rules on (default): 3 search nodes ===
[1] start
|     chosen {}, links left: 7
|     bound: 7 links / max degree 3 -> at least 3 more, so at least 0 + 3 = 3 (best known: 4)
|     branch on 0
|
+-- [2] 0 in cover
|         degree-1 rule: 1 has only 2 left, take 2
|         chosen {0, 2}, links left: 3
|         bound: 3 links / max degree 2 -> at least 2 more, so at least 2 + 2 = 4 (best known: 4)
|         PRUNED by the bound
|
+-- [3] 0 out, neighbours {1, 2, 3} in
          degree-1 rule: 4 has only 5 left, take 5
          chosen {1, 2, 3, 5}, links left: 0
          PRUNED: 4 chosen is not better than the best known (4)
result: {0, 1, 4, 5}, size 4

=== both pruning rules off: 15 search nodes ===
[1] start
|     chosen {}, links left: 7
|     branch on 0
|
+-- [2] 0 in cover
|   |     chosen {0}, links left: 4
|   |     branch on 4
|   |
|   +-- [3] 4 in cover
|   |   |     chosen {0, 4}, links left: 2
|   |   |     branch on 1
|   |   |
|   |   +-- [4] 1 in cover
|   |   |   |     chosen {0, 1, 4}, links left: 1
|   |   |   |     branch on 5
|   |   |   |
|   |   |   +-- [5] 5 in cover
|   |   |   |         chosen {0, 1, 4, 5}, links left: 0
|   |   |   |         PRUNED: 4 chosen is not better than the best known (4)
|   |   |   |
|   |   |   +-- [6] 5 out, neighbours {3} in
|   |   |             chosen {0, 1, 3, 4}, links left: 0
|   |   |             PRUNED: 4 chosen is not better than the best known (4)
|   |   |
|   |   +-- [7] 1 out, neighbours {2} in
|   |       |     chosen {0, 2, 4}, links left: 1
|   |       |     branch on 5
|   |       |
|   |       +-- [8] 5 in cover
|   |       |         chosen {0, 2, 4, 5}, links left: 0
|   |       |         PRUNED: 4 chosen is not better than the best known (4)
|   |       |
|   |       +-- [9] 5 out, neighbours {3} in
|   |                 chosen {0, 2, 3, 4}, links left: 0
|   |                 PRUNED: 4 chosen is not better than the best known (4)
|   |
|   +-- [10] 4 out, neighbours {3, 5} in
|       |     chosen {0, 3, 5}, links left: 1
|       |     branch on 1
|       |
|       +-- [11] 1 in cover
|       |         chosen {0, 1, 3, 5}, links left: 0
|       |         PRUNED: 4 chosen is not better than the best known (4)
|       |
|       +-- [12] 1 out, neighbours {2} in
|                 chosen {0, 2, 3, 5}, links left: 0
|                 PRUNED: 4 chosen is not better than the best known (4)
|
+-- [13] 0 out, neighbours {1, 2, 3} in
    |     chosen {1, 2, 3}, links left: 1
    |     branch on 4
    |
    +-- [14] 4 in cover
    |         chosen {1, 2, 3, 4}, links left: 0
    |         PRUNED: 4 chosen is not better than the best known (4)
    |
    +-- [15] 4 out, neighbours {5} in
              chosen {1, 2, 3, 5}, links left: 0
              PRUNED: 4 chosen is not better than the best known (4)
result: {0, 1, 4, 5}, size 4
```

### Branches: "v in cover" and "v out, neighbours in"

The numbers refer to the first tree (the default solver).

- **[1] start.** Vertices 0 and 3 both have degree 3, the highest. The bound says at least ceil(7/3) = 3 machines are needed, and the best known cover has 4, so a cover of size 3 is not ruled out and the search has to branch. It takes 0.
- **[2] 0 in cover.** The three links of 0 are covered and 0 disappears. What is left is the link 1-2 and the triangle 3-4-5.
- **[3] 0 out, neighbours in.** Links 0-1, 0-2 and 0-3 must be covered from the other end, so 1, 2 and 3 are all in. Only the link 4-5 is left.

### Where the degree-1 rule fires

- In [2], vertex 1 has only the link 1-2 left, so the rule takes 2 without branching. Now 2 machines are chosen and only the triangle 3-4-5 is left. Every vertex in it has degree 2, so the rule stops there.
- In [3], vertex 4 has only the link 4-5 left, so the rule takes 5. All links are covered, with 4 machines.

### Where the lower bound prunes

- In [2], the triangle has 3 links and maximum degree 2, so at least ceil(3/2) = 2 more machines are needed: 2 + 2 = 4. The best known cover already has 4, so this branch cannot do better and is **pruned by the bound**.
- [3] is not pruned by the bound but by the simpler check: it has chosen 4 machines, which is not better than 4.

Nothing beat the starting cover, so {0, 1, 4, 5} is returned, and the 3 search nodes are the proof that 4 is optimal. On this graph the 2-approximation happened to be optimal; that is luck, not a guarantee.

**What the rules saved.** With both rules off (the second tree) the same proof takes 15 nodes instead of 3. Node [2] of the first tree alone replaces nodes [2] to [12] of the second.

## Pruning ablation (task 3.3)

### Setup

`python -m experiments.pruning_ablation`. One random graph per size (n = 20, 30, 40, 50, average degree about 4, fixed seed), solved four times: no pruning, degree-1 rule only, bound only, both. The measure is the number of **search nodes**, which is the same on every computer, not the time. The time limit was **5 s**, and every run finished, so no count is cut short. "No pruning" still has the check in line 3 of the summary above.

### Results table

Search nodes, from `figures/pruning_ablation.csv`. In brackets: how many times fewer than with no pruning (printed by the script).

| n | no pruning | degree-1 only | bound only | both |
|---|---|---|---|---|
| 20 | 79 | 7 (11.3x) | 27 (2.9x) | 7 (11.3x) |
| 30 | 977 | 27 (36.2x) | 155 (6.3x) | 21 (46.5x) |
| 40 | 2803 | 13 (215.6x) | 399 (7.0x) | 11 (254.8x) |
| 50 | 17927 | 41 (437.2x) | 1539 (11.6x) | 33 (543.2x) |

All four versions return the same cover size for every graph, as they must: pruning only skips branches that cannot win.

### Bar chart

![Search nodes for the four versions of the solver](../figures/pruning_ablation.png)

*Search nodes per graph size on a log scale. The degree-1 rule does most of the work, and the gap grows with the graph.*

### Why each rule saves nodes

- **Degree-1 rule.** With average degree about 4 there are often machines with one link, and more appear as the search removes machines. Each firing settles a machine *without* branching. A branch avoided near the top of the tree removes everything below it, so the saving multiplies: 11 times fewer nodes at n=20 and 437 times fewer at n=50.
- **Lower bound.** It cuts branches that cannot beat the best known cover. It is weaker because links / (max degree) assumes every further choice is as good as the best hub, which is rarely true: 3 to 12 times fewer nodes.
- **Both.** The combination adds little on top of the degree-1 rule (41 down to 33 nodes at n=50), because the degree-1 rule has already removed most of what the bound would have cut.

Limits: one graph per size and one family (sparse random graphs). On denser graphs there are fewer degree-1 vertices, so the same factors should not be expected there.

## Where does it break? (task 3.4)

### Setup

`python -m experiments.wall`. One graph per size, n = 20, 40, 60, 80, 100, 120, 160, in two families: random with average degree about 8, and hub-heavy (preferential attachment with 4 links per new machine, which gives a similar number of links). The time limit was **10 s** per run. Every graph was solved **3 times**, on mains power (columns `repeats` and `power`); the times are medians and the bars in the plot are the range of the 3 runs. Cover sizes were the same in every repeat, and so were the node counts of finished runs (the script checks both). The whole run is kept on the fast cores of the processor, for Python and for CBC (`use_fast_cores` in `experiments/machine_info.py`). Without this, Windows slows down a program without a window after a few seconds of work, which would penalise long runs, and the two methods by different factors. The machine is described in `docs/machine.md`.

### Log-scale plot

![Time of the exact search against n, both families](../figures/exact_search_wall.png)

*Median time on a log scale with the range of 3 runs; the dashed line is 5 seconds. The random family climbs steadily and is stopped at n=160 (the cross: the limit, not a finishing time); the hub-heavy family stays below 0.2 seconds.*

From `figures/exact_search_wall.csv` (median seconds; the ranges are in Table 8 of `RESEARCH_PAPER.md`):

| n | 20 | 40 | 60 | 80 | 100 | 120 | 160 |
|---|---|---|---|---|---|---|---|
| random | 0.0003 | 0.0022 | 0.0107 | 0.0609 | 0.3347 | 2.6667 | stopped at 10 s |
| hub-heavy | 0.0002 | 0.0008 | 0.0022 | 0.0041 | 0.0119 | 0.0169 | 0.1728 |

### The wall for each graph family

- **Random, average degree 8:** still under 5 s at n=120 (2.7 s) and stopped at 10 s at n=160 in all 3 runs, so it passes 5 seconds somewhere **between 120 and 160 vertices**. No size in between was run.
- **Hub-heavy:** no wall found up to n=160 (0.17 s). The early statement that hub-heavy graphs stay fast at more than 300 vertices was not tested here, so it is not confirmed.

**The "wall" depends on the time limit.** A random graph of 160 vertices is "unsolvable" at 10 s (this experiment). In the benchmark the limit is **60 s**, and all three of its random graphs of that size finish, in 33.7 s, 19.2 s and 44.9 s (`results.csv`). So a limit moves the wall only a little: at x2.2 to x2.8 per 10 vertices, a limit six times larger (10 s to 60 s) buys roughly 17 to 23 more vertices. The comparison with the ILP is in `docs/np_completeness.md`, part (f) (task 2.5).

### Growth per +10 vertices

Printed by the script, using finished runs only. A factor x2 per +10 vertices means twice as slow for every 10 machines added.

- **Random:** 20 to 40: x2.78, 40 to 60: x2.20, 60 to 80: x2.38, 80 to 100: x2.34, 100 to 120: x2.82. So roughly 2 to 3 times slower per +10 vertices at every step: steady multiplication, which is exponential growth.
- **Hub-heavy:** 20 to 40: x2.09, 40 to 60: x1.64, 60 to 80: x1.36, 80 to 100: x1.70, 100 to 120: x1.19, 120 to 160: x1.79. Smaller and more uneven factors, on times that are a few milliseconds for most sizes.

Absolute times depend on the machine (`docs/machine.md`). The node counts in the CSV do not, except for a stopped run, where they only show how far it got.

## Local search (task 3.5)

### The idea

`sensorplace/local_search.py` improves the greedy cover. It first drops every machine whose links are all covered from the other end. Then it looks for **2-for-1 swaps**: remove two chosen machines, add one that was not chosen, and keep the change if every link is still covered. It repeats until no swap works. So the result is never larger than the greedy cover, and it is always valid (both are tested).

Example (the tree of `docs/approximation_proof.md`): greedy chooses the hub 0 and one machine on each of the three legs, 4 in all, where {1, 3, 4} is enough. If greedy took 0, 1, 3, 4, the hub is redundant and dropping it gives 3.

### Results

`python -m experiments.local_search_comparison`, on 15 small random graphs (n = 12, 16, 20, five of each, average degree about 4). The optimum is from the exact search, which finished on all 15 (limit 10 s). From `figures/local_search_comparison.csv`:

| | Graphs |
|---|---|
| greedy is already optimal | 11 of 15 |
| local search improves on greedy | 3 of 15 |
| local search matches the optimum | 14 of 15 |

So greedy was one machine too large on 4 graphs, and local search repaired 3 of them. The fourth (n=20, repeat 3) stays at 11 while the optimum is 10: a **local optimum**. No single removal and no 2-for-1 swap improves it, although a better cover exists. That is why local search is not guaranteed to be optimal.

Limits: these graphs are small and from one family. Local search was not run on the benchmark graphs (the plan asked for that comparison), because its worst case is O(V^4 (V+E)) and it has not been timed there. Do not read "14 of 15" as a general success rate.
