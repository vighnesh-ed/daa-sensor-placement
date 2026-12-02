# CLAUDE.md

Context and rules for Claude Code in this repository. Read this fully at the start of every session. This file is local to the user and is not committed to the repository.

## 1. Git and attribution (strict)

- **Never run `git commit`, `git push`, `git add`, `git stash`, `git reset`, `git checkout`, `git rebase`, `git merge`, or any command that changes git history, the index, branches, or remotes.** The human user makes every commit and push. Read-only commands (`git status`, `git diff`, `git log`) are fine.
- **Never add a `Co-Authored-By` trailer, a "Generated with Claude Code" line, a Claude session link, or any other mention of Claude or AI as author** anywhere: not in commit messages, not in PR descriptions, not in file headers, code comments, or docs.
- If the user asks for a commit message, output plain message text only (one summary line, optional short body). No trailers.
- Do not edit git config, hooks, or `.gitignore` unless asked.

## 2. The project

**Title:** Optimal Security Sensor Placement in Computer Networks: Exact, Approximation and Flow-Based Algorithms

A college group project for **Design and Analysis of Algorithms (DAA)**, team of 4, about 4 weeks. We model a computer network as a graph and solve two problems:

1. **Sensor placement:** fewest machines to instrument so every link is monitored. This is **Minimum Vertex Cover** (NP-hard). We implement and compare four strategies: a 2-approximation, a greedy heuristic, exact branch-and-bound, and an ILP.
2. **Attacker isolation:** cheapest links to cut so a compromised machine can't reach a critical server. This is **Min-Cut / Max-Flow** (polynomial), solved with Edmonds-Karp.

The project also feeds a survey and comparison paper: a survey of monitor/sensor placement approaches plus an experimental comparison on synthetic and real topologies. We do not claim a new algorithm. The target venue and deadline are in `PROJECT_PLAN.md`.

The story of the report: the first problem is hard, so we compare strategies with real experiments; the second is easy; the contrast is the point. Syllabus units covered: I (asymptotic analysis), IV (greedy, backtracking), V (network flow), VI (NP-completeness, ILP modeling).

**Read `PROJECT_PLAN.md`** for the full plan: roles, tasks with "Done when" checks, timeline, report outline.

## 3. Who you are working with

- The team is **new to this topic**. Assume no prior knowledge of NP-completeness, approximation, flow, or ILP. Explain from basics.
- **The user owns all four roles (Persons 1 to 4).** Don't ask which person. Read all the Person sections of `PROJECT_PLAN.md` (section 6) and work within them. The file lists per person in section 5 still say which area a file belongs to, but the user owns every file.
- **Claude may edit every file in the repository** (the git rules in section 1 still apply). Existing solver behaviour must not change by accident: new options are off by default and tested.
- The course ends in a **viva**: every member must be able to explain every line they submit. This shapes how you help (section 4).

## 4. How to help (build mode)

- **Build the project.** The user studies the concepts on their own; Claude does the work for the user's persons (section 3): code, tests, experiments, plots, proofs and docs, following the Person sections of `PROJECT_PLAN.md`. Don't stop to quiz the user or wait for them to explain a concept before building.
- Make the work easy to study for the viva: plain, commented code, and docs that give the idea, a small concrete example, and why it works. When a task is finished, say in a few lines what was built, where it lives, and what to read to understand it.
- Ask the user only when a decision is theirs (licences, venue, scope, anything outward-facing). Otherwise pick the sensible default, say which, and continue.
- Be decisive. Recommend one approach and say why; don't dump a list of options.
- Keep changes small and focused. Run `python -m pytest -q` after any code change and report the result honestly.
- **Never invent numbers.** Every figure or statistic in the report must come from a script that can be re-run. If results contradict the expectations below, say so plainly.
- **Never invent references.** Cite only works whose existence has been verified by opening the link or DOI. If unsure, mark the entry "to verify". Literature summaries must be in the student's own words.
- **Don't claim novelty the experiments don't support.** The paper is a survey plus empirical comparison.
- Flag scope creep. If the user (or you) starts drifting toward extras, point back to the plan (section 7).

## 5. Repository layout and file ownership

`[exists]` = already in the repo; `[planned]` = to be created by its owner.

```
.
├── CLAUDE.md
├── README.md
├── PROJECT_PLAN.md
├── requirements.txt
├── pytest.ini
├── sensorplace/                  # library code
│   ├── __init__.py               [exists] shared; do NOT edit (import from modules directly)
│   ├── graphs.py                 [exists] generators + is_cover()
│   ├── vertex_cover.py           [exists] Person 3 is the only editor
│   ├── mincut.py                 [exists] Person 4
│   ├── topologies.py             [planned] Person 1
│   ├── ilp_models.py             [planned] Person 2
│   ├── local_search.py           [planned] Person 3
│   ├── scenario.py               [planned] Person 4
│   └── viz.py                    [planned] Person 4
├── tests/
│   ├── test_correctness.py       [exists] baseline; don't change except to fix a bug (tell the team)
│   ├── test_topologies.py        [planned] Person 1
│   └── test_ilp_models.py        [planned] Person 2
├── experiments/                  # run as: python -m experiments.<name> from the repo root
│   ├── benchmark.py              [exists] Person 1 owns it (may edit SIZES and add real topologies)
│   ├── greedy_counterexample.py  [planned] Person 1
│   ├── approx_ratio.py           [planned] Person 1
│   ├── weighted.py               [planned] Person 2
│   ├── pruning_ablation.py       [planned] Person 3
│   ├── wall.py                   [planned] Person 3
│   └── scenario_demo.py          [planned] Person 4
├── data/
│   └── topologies/               [planned] Person 1, small real topology files
├── docs/
│   ├── approximation_proof.md    [exists] Person 1
│   ├── complexity.md             [exists] Person 1 owns; others add their own row
│   ├── np_completeness.md        [exists] Person 2
│   ├── exact_search.md           [exists] Person 3
│   ├── flow.md                   [exists] Person 4
│   └── literature/               [planned] one literature review per person
│       ├── p1_approximation.md       [planned] Person 1
│       ├── p2_complexity_ilp.md      [planned] Person 2
│       ├── p3_exact_local_search.md  [planned] Person 3
│       └── p4_flow_security.md       [planned] Person 4
└── figures/                      # generated PNGs, committed
```

Report assembly, README status upkeep, and the demo script belong to Person 4. `docs/complexity.md`: when adding your row, pull first and keep every existing row if there is a merge conflict.

## 6. Commands and conventions

Run everything from the **repo root**. Python 3.10+.

```bash
python -m pip install -r requirements.txt
python -m pytest -q                # must pass before the user commits
python -m experiments.benchmark    # several minutes; writes results.csv
```

Use the `python -m` forms; on Windows they keep pip and pytest on the same Python install.

Conventions:

- A **graph** is a Python `set` of edges `(u, v)` with `u < v`; vertices are integers. Isolated vertices don't appear in an edge set, so functions that need the full vertex set (independent set, clique, complement graph) take an explicit `nodes` argument.
- **Solver shape:** edges in, set of vertices out. The exact solver returns `(cover, finished)`. Keep this so the benchmark stays a single loop.
- Always generate randomness with `random.Random(seed)`, never the global `random`, so every experiment is reproducible.
- Every new function gets a test: valid output, and equal to brute force on graphs of at most about 11 vertices where possible. `networkx` is allowed in tests as an independent check.
- Plots are produced by scripts into `figures/` and read from `results.csv`; never hand-typed.
- PuLP prints deprecation warnings; they are harmless.
- Short docstrings that say *why*, not just *what*. Plain, readable Python; students must be able to explain it.
- Keep `pulp<4`. The code uses the PuLP 3.x API; PuLP 4.x breaks `LpVariable(..., cat=...)`.

## 7. Out of scope

No GUI, web app, or login. No real network scanning or live traffic capture. No new algorithms or problems after the end of week 3. NuMVC and other state-of-the-art vertex cover solvers are cited in the survey, not implemented, unless the core is done by the end of week 2. No unexplained code. Week 4 is fixes, polish, and rehearsal only.

## 8. Key facts (don't get these wrong)

- **Vertex cover:** vertex set touching every edge. S is a vertex cover **iff** V \ S is an independent set, so min VC + max IS = |V|. A clique in G is an independent set in the complement graph.
- **2-approximation:** take both endpoints of every edge in a maximal matching. Output is a valid cover (an uncovered edge could be added to the matching), and OPT ≥ |M| (matched edges are disjoint), so output = 2|M| ≤ 2·OPT. It's tight on the path a-b-c-d with edge order (a,b),(b,c),(c,d).
- **Greedy by degree** has no constant-factor guarantee (worst case grows like log n). Beware that ties in degree can make a counterexample an artifact; real counterexamples fail under every tie-break.
- **NP-completeness:** Clique ≤p Vertex Cover via the complement graph: G has a clique of size k iff the complement has a vertex cover of size |V| − k.
- **ILP models:** vertex cover: minimise Σ cost_v·x_v with x_u + x_v ≥ 1 per edge. Independent set: maximise Σ x_v with x_u + x_v ≤ 1 per edge. Clique: maximise Σ x_v with x_u + x_v ≤ 1 per **non-edge**.
- **Edmonds-Karp:** Ford-Fulkerson with BFS augmenting paths; O(V·E²) time. Max-Flow Min-Cut: max flow value = min cut capacity. With unit capacities, max flow = number of edge-disjoint paths.
- **Preliminary observations (to be confirmed by the full benchmark; do not quote as results):** on hub-heavy graphs greedy is usually within a few percent of optimal while the 2-approximation is roughly 1.5 to 1.9 times optimal; the exact solver is very fast on hub-heavy graphs but times out around 160 vertices on random graphs with average degree 8.