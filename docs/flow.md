# Network Flow and Attacker Isolation

- Owner: Person 4
- Status: tasks 4.1, 4.2 and 4.3 written from generated output. Not done: a teammate read-through, and the literature review (Task L)
- Plan reference: PROJECT_PLAN.md, section 6 (Person 4), tasks 4.1 (hand-run Edmonds-Karp), 4.2 (realistic labelled network) and 4.3 (scenario demo)

The code is `min_cut` in `sensorplace/mincut.py`. Its running time, O(V·E²), is derived in `docs/complexity.md`.

## The idea

We want the cheapest set of links to cut so that the attacker's machine s can no longer reach the server t. Give every link a *capacity* equal to the cost of cutting it, and ask a different question: how much "flow" can be sent from s to t if no link carries more than its capacity? Every unit of flow has to cross any cut, so **flow value <= capacity of any cut**. The **max-flow min-cut theorem** says that the largest flow and the cheapest cut are equal. So if we find a flow and a cut with the same value, both are optimal.

**Edmonds-Karp** finds the flow: while there is a path from s to t with room on every link, take a *shortest* such path (found by BFS) and send as much as its tightest link (the *bottleneck*) allows.

## Step-by-step Edmonds-Karp (task 4.1)

### The flow network

6 nodes, 8 links, the number on each link is its capacity:

```
      a ---3--- c
     / \       / \
    3   3     2   3
   /     \   /     \
  s        X        t        (a-d and b-c cross at X, they do not touch)
   \     /   \     /
    4   2     3   4
     \ /       \ /
      b ---1--- d

links: s-a 3, s-b 4, a-c 3, a-d 3, b-c 2, b-d 1, c-t 3, d-t 4
```

The links are undirected: traffic may go either way, so each link starts with its full capacity as room in both directions.

### Augmentation steps and residual graphs

This is the output of `python -m experiments.flow_trace` (also in `figures/flow_trace.txt`). `min_cut` records each path (its `trace` argument) and the script only formats the record; a test checks that this text is the generated one. "Residual ->" is the room left in the direction the link is written, "residual <-" the room in the opposite direction.

```
Start (no flow):
    link  capacity  residual ->  residual <-  net flow
    s-a   3         3            3            0
    s-b   4         4            4            0
    a-c   3         3            3            0
    a-d   3         3            3            0
    b-c   2         2            2            0
    b-d   1         1            1            0
    c-t   3         3            3            0
    d-t   4         4            4            0

Step 1: path s -> a -> c -> t
    room on each link: s->a 3, a->c 3, c->t 3   bottleneck: 3   flow so far: 3
    link  capacity  residual ->  residual <-  net flow
    s-a   3         0            6            3 s->a
    s-b   4         4            4            0
    a-c   3         0            6            3 a->c
    a-d   3         3            3            0
    b-c   2         2            2            0
    b-d   1         1            1            0
    c-t   3         0            6            3 c->t
    d-t   4         4            4            0

Step 2: path s -> b -> d -> t
    room on each link: s->b 4, b->d 1, d->t 4   bottleneck: 1   flow so far: 4
    link  capacity  residual ->  residual <-  net flow
    s-a   3         0            6            3 s->a
    s-b   4         3            5            1 s->b
    a-c   3         0            6            3 a->c
    a-d   3         3            3            0
    b-c   2         2            2            0
    b-d   1         0            2            1 b->d
    c-t   3         0            6            3 c->t
    d-t   4         3            5            1 d->t

Step 3: path s -> b -> c -> a -> d -> t
    room on each link: s->b 3, b->c 2, c->a 6, a->d 3, d->t 3   bottleneck: 2   flow so far: 6
    UNDO: 3 units were flowing a->c; sending 2 the other way leaves 1
    link  capacity  residual ->  residual <-  net flow
    s-a   3         0            6            3 s->a
    s-b   4         1            7            3 s->b
    a-c   3         2            4            1 a->c
    a-d   3         1            5            2 a->d
    b-c   2         0            4            2 b->c
    b-d   1         0            2            1 b->d
    c-t   3         0            6            3 c->t
    d-t   4         1            7            3 d->t

No path from s to t is left.
Still reachable from s: {s, b}
Cut (links leaving that set): s-a (capacity 3), b-c (capacity 2), b-d (capacity 1)
Cut capacity: 3 + 2 + 1 = 6   Flow value: 6   Equal: True
```

In words:

1. The shortest path is s-a-c-t (3 links). Its tightest link has room 3, so 3 units are sent. Links s-a, a-c and c-t are now full in this direction.
2. s-b-d-t has room 1 (the link b-d), so 1 unit is sent. The total is 4.
3. Now c-t and s-a are full, so no 3-link path is left. The shortest remaining path is s-b-c-a-d-t, and its bottleneck is 2 (the link b-c). The total is 6.

Paths never get shorter (3, 3, 5 links): this is the fact behind the O(V·E²) bound.

### The minimum cut

After step 3 the vertices s can still reach through links with room left are {s, b}. Every link from this set to the rest is full, so those links are the cut: **s-a (3), b-c (2) and b-d (1)**. The link s-b is not in the cut, because both its ends are on the s side.

### Cut capacity equals flow value

3 + 2 + 1 = 6, and the flow value is 3 + 1 + 2 = 6. They are equal, so by the argument above no larger flow and no cheaper cut can exist. (The program checks this, see the last line of the output.)

### Residual edges and undoing earlier decisions

A *residual edge* says how much the flow on a link can still change in one direction. Sending f units u->v takes f from the room u->v and **adds** f to the room v->u, because those f units can be cancelled again later.

Step 1 sent 3 units a->c. That was a guess: it filled c-t and left nothing for b's link to c. Step 3 uses the link in the direction c->a, where there is room 6 (the 3 of capacity plus the 3 units that can be cancelled). It sends 2 units back: the flow on a-c drops from 3 to 1, the 2 units that a no longer sends to c go to d instead (a-d), and c passes on to t the 2 units that came from b. Nobody had to guess the final routing correctly in step 1. If the link a-c simply counted as full (3 of 3 used, nothing can be cancelled), the algorithm would be stuck after step 2 with a flow of 4: from s only b can be reached, b-d is full, and from c both c-t and a-c are full. The true maximum is 6.

## Campus network (task 4.2)

### Network layout

`sensorplace/scenario.py` builds a small company network by hand (it is not a real network): 24 machines and 29 links.

- **internet**, linked to **firewall-1** and **firewall-2**.
- **3 switches.** firewall-1 goes to switch-1 and switch-2, firewall-2 to switch-2 and switch-3. The switches are linked to each other.
- **15 workstations**, five per switch. workstation-01 is linked to two switches (switch-1 and switch-2), all others to one.
- **3 servers:** app-server on switch-1, file-server on switch-2, and the **database** on switch-2 and switch-3.

### Cut costs

Every link has a cost of cutting it, which is the capacity in the min-cut. The costs are **made up for this example**, to be higher where more of the company depends on the link:

| Links | Cost each |
|---|---|
| internet to a firewall | 20 |
| server links (including the database's two) | 10 |
| firewall to switch | 8 |
| switch to switch | 6 |
| workstation to switch | 2 |

## Scenario demo (task 4.3)

`python -m experiments.scenario_demo` prints the whole story. The part after the list of links:

```
SENSOR PLACEMENT, unrestricted (a sensor may go anywhere, even on the internet: unrealistic)
2-approximation: 6 sensors
  Sensors go on: internet, firewall-2, switch-1, switch-2, switch-3, workstation-11
Greedy degree: 4 sensors
  Sensors go on: internet, switch-1, switch-2, switch-3
Exact Branch-and-Bound: 4 sensors
  Sensors go on: internet, switch-1, switch-2, switch-3
ILP: 4 sensors
  Sensors go on: internet, switch-1, switch-2, switch-3

SENSOR PLACEMENT, realistic (no sensor on: internet)
Forced sensors (its neighbours): firewall-1, firewall-2
Links left for the solvers: 23 of 29
2-approximation: 6 sensors
  Sensors go on: firewall-1, firewall-2, switch-1, switch-2, switch-3, workstation-11
Greedy degree: 5 sensors
  Sensors go on: firewall-1, firewall-2, switch-1, switch-2, switch-3
Exact Branch-and-Bound: 5 sensors
  Sensors go on: firewall-1, firewall-2, switch-1, switch-2, switch-3
ILP: 5 sensors
  Sensors go on: firewall-1, firewall-2, switch-1, switch-2, switch-3

Optimum: 4 sensors unrestricted, 5 realistic

ATTACKER ISOLATION
Compromised machine: workstation-01
Protected server: database
Cheapest cut cost / max-flow value: 4
Links to cut:
  switch-2 -- workstation-01 (cost 2)
  switch-1 -- workstation-01 (cost 2)
Verified total cut cost: 4
Edge-disjoint attack paths: 2
```

### Sensor placement from the four solvers

Two numbers, because the plain model is unrealistic here:

| Solver | Unrestricted | Realistic: no sensor on "internet" |
|---|---|---|
| 2-approximation | 6: internet, firewall-2, switch-1, switch-2, switch-3, workstation-11 | 6: firewall-1, firewall-2, switch-1, switch-2, switch-3, workstation-11 |
| greedy | 4: internet, switch-1, switch-2, switch-3 | 5: firewall-1, firewall-2, switch-1, switch-2, switch-3 |
| exact search | 4: the same four | 5: the same five |
| ILP | 4: the same four | 5: the same five |

**Unrestricted, the optimum is 4, but it is not a placement anyone can build.** One of the four sensors is on "internet", which the company does not own. The plain model cannot know that: to it, every vertex is a machine that could carry a sensor. The 4-sensor placement is the only one of that size (checked by trying all sets of 4), so there is no other choice with 4.

**Realistic, the optimum is 5.** It costs one more sensor: instead of one sensor on "internet" watching both its links, both firewalls get one.

![Realistic sensor placement on the campus network](../figures/campus_sensor_placement.png)

*The realistic placement: the 5 sensors (red) of the exact search, none on "internet". Every link has a red end.*

### How a forbidden machine is handled

`cover_without` in `sensorplace/scenario.py` does this before any solver runs; the solvers themselves are unchanged.

1. A link of a forbidden machine can only be watched from its other end. So all neighbours of the forbidden machines are **forced** into the cover: firewall-1 and firewall-2.
2. The forced machines watch all their own links, which includes every link of "internet". Those links are removed: 23 of the 29 links are left.
3. Each solver runs on the links that are left. It cannot choose "internet", because "internet" has no link left.
4. The forced machines are added back.

**Why this loses nothing.** Step 1 is not a choice: *every* cover that avoids the forbidden machines contains all their neighbours. So the best such cover is the forced machines plus a smallest cover of the links that are left, and an optimal solver stays optimal. The 2-approximation keeps its guarantee too: the forced machines are in every allowed cover, and the rest is at most twice its own optimum. (The tests check both against brute force.)

If two forbidden machines were linked to each other, nobody could watch that link. The code reports that as an error instead of returning a wrong answer.

### Cheapest links to cut

With workstation-01 compromised and the database to be protected, the cheapest cut is the two links **workstation-01 to switch-1** and **workstation-01 to switch-2**, total cost **4**. The max-flow value is also 4, so no cheaper cut exists.

![Cheapest links to cut](../figures/campus_min_cut.png)

*The two links to cut (dashed red). The cheapest isolation is to unplug the workstation.*

This answer is simple because workstation links are the cheapest in the network. Cutting around the database instead would cost 20 (its two links of 10).

### Edge-disjoint attack paths

With every capacity set to 1, the max-flow value counts the routes from s to t that share no link (Menger's theorem). From workstation-01 to the database there are **2 edge-disjoint paths**, so the attacker has two independent ways in, and cutting any single link is not enough.

### The contrast with sensor placement

The min-cut is solved in polynomial time on any network, with a proof of optimality (the equal flow). Sensor placement on the same network is a minimum vertex cover, which is NP-hard in general. It is easy here only because the network is small.
