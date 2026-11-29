"""Draw the search tree of the exact solver on one fixed 6-vertex graph.
Run from the project root:  python -m experiments.search_tree

The tree is not drawn by hand: exact_branch_and_bound records every search node
it visits (its `trace` argument) and this script only formats the record. It
prints the tree twice, with both pruning rules on (the default) and with both
off, and writes the same text to figures/search_tree.txt."""
from pathlib import Path

from sensorplace import approx_matching, exact_branch_and_bound

# Two triangles (0,1,2) and (3,4,5) joined by the link 0-3.
EDGES = {(0, 1), (0, 2), (1, 2), (3, 4), (3, 5), (4, 5), (0, 3)}


def names(vertices):
    return "{" + ", ".join(str(v) for v in vertices) + "}"


def describe(record):
    """The lines for one search node, in the order things happened there."""
    if record["branch"] is None:
        lines = ["start"]
    else:
        v, neighbours = record["branch"]
        lines = [f"{v} in cover" if neighbours is None
                 else f"{v} out, neighbours {names(neighbours)} in"]
    for leaf, partner in record["forced"]:
        lines.append(f"degree-1 rule: {leaf} has only {partner} left, take {partner}")
    if "chosen" in record:
        lines.append(f"chosen {names(record['chosen'])}, links left: {record['links_left']}")
    size, best = len(record.get("chosen", [])), record["best_before"]
    if "lower_bound" in record:
        need = record["lower_bound"]
        lines.append(f"bound: {record['links_left']} links / max degree {record['max_degree']}"
                     f" -> at least {need} more, so at least {size} + {need} = {size + need}"
                     f" (best known: {best})")
    lines.append({
        "branch": f"branch on {record.get('branch_on')}",
        "bound prune": "PRUNED by the bound",
        "not better than best": f"PRUNED: {size} chosen is not better than the best known ({best})",
        "new best": f"NEW BEST cover of size {size}",
        "time limit": "stopped by the time limit",
    }[record["outcome"]])
    return lines


def tree_text(trace):
    """The whole search tree as an indented text diagram."""
    out = []

    def show(record, prefix, connector, child_prefix):
        lines = describe(record)
        children = [r for r in trace if r["parent"] == record["id"]]
        out.append(f"{prefix}{connector}[{record['id'] + 1}] {lines[0]}")
        bar = "|     " if children else "      "
        out.extend(f"{child_prefix}{bar}{line}" for line in lines[1:])
        for i, child in enumerate(children):
            last = i == len(children) - 1
            out.append(f"{child_prefix}|")
            show(child, child_prefix, "+-- ", child_prefix + ("    " if last else "|   "))

    show(trace[0], "", "", "")
    return "\n".join(out)


def run_tree(edges=EDGES, **flags):
    """(text of the tree, cover, stats) for one run of the exact solver."""
    trace, stats = [], {}
    cover, finished = exact_branch_and_bound(edges, stats=stats, trace=trace, **flags)
    assert finished
    return tree_text(trace), cover, stats


def report():
    parts = [f"links: {sorted(EDGES)}",
             f"starting cover (2-approximation): {names(sorted(approx_matching(EDGES)))}"]
    for title, flags in [("both pruning rules on (default)", {}),
                         ("both pruning rules off", dict(use_degree1=False, use_bound=False))]:
        text, cover, stats = run_tree(**flags)
        parts += ["", f"=== {title}: {stats['nodes']} search nodes ===", text,
                  f"result: {names(sorted(cover))}, size {len(cover)}"]
    return "\n".join(parts)


def main():
    text = report()
    print(text)
    path = Path("figures/search_tree.txt")
    path.write_text(text + "\n", encoding="utf-8")
    print(f"saved {path}")


if __name__ == "__main__":
    main()
