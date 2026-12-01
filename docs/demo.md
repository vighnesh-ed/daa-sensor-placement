# Demo Script (10 minutes)

- Owner: Person 4
- Status: script written and every command in it run successfully. Not done: a rehearsal with a clock, and a teammate read-through
- Plan reference: PROJECT_PLAN.md, section 9 (demo plan) and task 4.6

## Before you start

Run everything from the repository root. Open the figures in an image viewer beforehand, so that nothing has to load during the talk. Check that the tests pass (about 20 seconds):

```bash
python -m pytest -q
```

Do **not** run the full benchmark live. It takes about 10 minutes: every solver runs 3 times on every graph, and the largest random graphs take up to 45 seconds per run. The plots are made from the saved `results.csv`, so they can be shown at once. Each other command below takes a few seconds (the longest, the weighted experiment, about 15). Times are measured on one laptop. If a command fails live, show the saved figure or text file named next to it.

### Interactive Web Dashboard

To launch the interactive graphical frontend instead of (or alongside) the terminal demo:

```bash
python -m streamlit run app/app.py
```

The frontend provides interactive controls for sensor placement policies, compromised machine selection for min-cut attacker isolation, real-time solver comparisons across graph families, and research finding plots.

## 1. The problem (1 minute)

**Show:** `figures/campus_min_cut.png`, ignoring the red dashes for now, or any drawing of the campus network.

**Say:** a company network is machines and links. A sensor on a machine sees every link attached to it. Two questions: what is the smallest set of machines that watches every link, and, if a machine is compromised, which links are cheapest to cut to protect the database?

**Takeaway:** both questions are about the same graph: the first is Minimum Vertex Cover, the second is Minimum Cut.

## 2. Four strategies and the placement they produce (2 minutes)

```bash
python -m experiments.scenario_demo
```

**Show:** the two SENSOR PLACEMENT parts of the output, then `figures/campus_sensor_placement.png` (the realistic placement).

**Say,** one sentence each:

- **2-approximation:** take both ends of links that share no machine; never more than twice the optimum, whatever the network.
- **Greedy:** take the machine with the most unwatched links, repeat; no guarantee.
- **Exact search:** try "v in the cover" and "v out, all its neighbours in", and cut off branches that cannot win.
- **ILP:** one 0/1 variable per machine, one constraint per link; a solver (CBC) does the search.

**Point out:** unrestricted, the optimum is 4 sensors, but one of them is on "internet", which a company does not own. With "internet" forbidden, both firewalls must carry a sensor and the optimum is 5, proved by the exact search. Greedy finds it, the 2-approximation uses 6 (both times).

**Takeaway:** a guarantee is not the same as a good answer; the method with the guarantee gave the worst placement here.

## 3. The key results (2 minutes)

```bash
python -m experiments.approx_ratio
```

**Show:** `figures/approx_ratio.png`, and the mean ratios in the output.

**Say:** on all 46 benchmark graphs greedy used fewer sensors than the 2-approximation. Greedy averages 3% above the optimum on hub-heavy graphs, 4% on random and real networks, 12% on grids; the 2-approximation 37% to 80%. On two real networks (Roedunet and Ulaknet) the 2-approximation is exactly twice the optimum.

**Takeaway:** the proven guarantee is a worst-case promise; in practice the simple greedy rule did better, but nothing promises that it always will.

```bash
python -m experiments.greedy_counterexample
```

**Show:** `figures/greedy_counterexample.png`.

**Takeaway:** greedy really can be wrong: on this 7-machine tree it needs 4 sensors where 3 are enough, whatever the tie-break.

Then the wall, from the saved figure (the experiment itself is not run live):

**Show:** `figures/exact_search_wall.png`.

**Say:** random graphs with average degree 8 get 2 to 3 times slower for every 10 machines and hit the 10-second limit of this experiment at 160 machines. Hub-heavy graphs with about the same number of links take 0.17 seconds there. The wall depends on the limit: with 60 seconds (the benchmark) all three random graphs with 160 machines finish, in 19 to 45 seconds.

**Takeaway:** hardness depends on the structure of the network, not only on its size.

If there is time, show why hub-heavy graphs are fast:

```bash
python -m experiments.pruning_ablation
```

**Takeaway:** the degree-1 rule alone cuts the search at n=50 from 17927 nodes to 41.

## 4. Weighted costs (1 minute)

```bash
python -m experiments.weighted
```

**Show:** `figures/weighted.png` and the last lines of the output.

**Say:** core machines (the top 20% by degree) cost 5 and the rest cost 1. We compare the cheapest placement with the cheapest among the *smallest* placements. Looking for price instead of size is on average 14.6% cheaper on hub-heavy graphs and 12.8% on random ones, although it uses more sensors. Only the objective of the ILP changes; the backtracking search would need new rules.

**Takeaway:** when prices differ, "fewest sensors" is the wrong question, and the ILP answers the right one without extra work.

## 5. Why one problem is hard and the other easy (2 minutes)

**Show:** the worked example in `docs/np_completeness.md`, part (b) (a 5-vertex graph and its complement).

**Say:** a clique of size k in a graph is the same as a vertex cover of size n - k in its complement. So a fast algorithm for sensor placement would solve Clique as well, and with it every problem in NP. Nobody has one.

**Takeaway:** that is why we compare strategies for sensor placement instead of looking for one perfect algorithm.

```bash
python -m experiments.flow_trace
```

**Show:** step 3 and the last three lines of the output. Then the ATTACKER ISOLATION part of the campus output from step 2 and `figures/campus_min_cut.png`.

**Say:** Edmonds-Karp sends flow along shortest paths. In step 3 it takes back 2 units sent in step 1; that is what residual edges are for. At the end the flow is 6 and the cut costs 6, so both are optimal. In the campus network the cheapest isolation of workstation-01 is to cut its two links, cost 4, and there are 2 link-disjoint routes to the database.

**Takeaway:** minimum cut is solved exactly in polynomial time on any network, and it comes with its own proof of optimality: the equal flow.

## 6. Questions (2 minutes)

Anyone may be asked about anything. To explain the exact search on a small graph:

```bash
python -m experiments.search_tree
```

The questions to prepare are in `PROJECT_PLAN.md`, section 11, and at the end of each person section (section 6).
