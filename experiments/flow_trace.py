"""Step-by-step run of Edmonds-Karp on one fixed 6-node network.
Run from the project root:  python -m experiments.flow_trace

Nothing is worked out by hand: min_cut records each augmenting path and the
residual capacities (its `trace` argument) and this script only formats them.
It prints the run and writes the same text to figures/flow_trace.txt.

The network is chosen so that the third path has to push flow BACK over a link
that the first path used, which shows why residual capacities are needed."""
from pathlib import Path

from sensorplace import min_cut

NAMES = {0: "s", 1: "a", 2: "b", 3: "c", 4: "d", 5: "t"}
CAP = {(0, 1): 3, (0, 2): 4, (1, 3): 3, (1, 4): 3,
       (2, 3): 2, (2, 4): 1, (3, 5): 3, (4, 5): 4}
S, T = 0, 5


def link(u, v):
    return f"{NAMES[u]}-{NAMES[v]}"


def flow_on(u, v, residual):
    """Net flow u->v. A link of capacity c starts with residual c both ways, and
    sending f units makes that c - f and c + f."""
    return CAP[u, v] - residual[u, v]


def residual_lines(residual):
    lines = ["    link  capacity  residual ->  residual <-  net flow"]
    for u, v in sorted(CAP):
        f = flow_on(u, v, residual)
        flow = "0" if f == 0 else (f"{f} {NAMES[u]}->{NAMES[v]}" if f > 0
                                   else f"{-f} {NAMES[v]}->{NAMES[u]}")
        lines.append(f"    {link(u, v):<6}{CAP[u, v]:<10}{residual[u, v]:<13}"
                     f"{residual[v, u]:<13}{flow}")
    return lines


def reachable(residual):
    """Vertices s can still reach through links with residual capacity left."""
    seen, stack = {S}, [S]
    while stack:
        u = stack.pop()
        for (x, y), room in residual.items():
            if x == u and room > 0 and y not in seen:
                seen.add(y)
                stack.append(y)
    return seen


def report():
    trace = []
    edges = set(CAP)
    value, cut = min_cut(edges, S, T, CAP, trace=trace)
    start = {}
    for (u, v), c in CAP.items():
        start[u, v] = start[v, u] = c
    lines = ["Start (no flow):"] + residual_lines(start)
    before = start
    for i, step in enumerate(trace, 1):
        links = list(zip(step["path"], step["path"][1:]))
        lines += ["", f"Step {i}: path " + " -> ".join(NAMES[v] for v in step["path"]),
                  "    room on each link: " + ", ".join(
                      f"{NAMES[u]}->{NAMES[v]} {before[u, v]}" for u, v in links)
                  + f"   bottleneck: {step['bottleneck']}   flow so far: {step['flow']}"]
        for u, v in links:                   # did this step push against earlier flow?
            a, b = (u, v) if (u, v) in CAP else (v, u)
            old = flow_on(a, b, before) if (u, v) == (a, b) else -flow_on(a, b, before)
            if old < 0:
                lines.append(f"    UNDO: {-old} units were flowing {NAMES[v]}->{NAMES[u]}; "
                             f"sending {step['bottleneck']} the other way leaves "
                             f"{abs(old + step['bottleneck'])}")
        lines += residual_lines(step["residual"])
        before = step["residual"]
    side = reachable(before)
    lines += ["", "No path from s to t is left.",
              f"Still reachable from s: {{{', '.join(NAMES[v] for v in sorted(side))}}}",
              "Cut (links leaving that set): " + ", ".join(
                  f"{link(u, v)} (capacity {CAP[u, v]})" for u, v in sorted(cut)),
              f"Cut capacity: {' + '.join(str(CAP[e]) for e in sorted(cut))}"
              f" = {sum(CAP[e] for e in cut)}   Flow value: {value}   "
              f"Equal: {sum(CAP[e] for e in cut) == value}"]
    # The cut reported by min_cut must be the one derived from reachability.
    assert set(cut) == {e for e in CAP if (e[0] in side) != (e[1] in side)}
    return "\n".join(lines)


def main():
    text = report()
    print(text)
    path = Path("figures/flow_trace.txt")
    path.write_text(text + "\n", encoding="utf-8")
    print(f"saved {path}")


if __name__ == "__main__":
    main()
