"""Tests for the labelled campus scenario and unit-capacity edge paths."""
import random
from itertools import combinations
from pathlib import Path

import networkx as nx
import pytest

from sensorplace.mincut import min_cut
from experiments.flow_trace import report
from experiments.scenario_demo import place_sensors
from sensorplace import preferential_attachment
from sensorplace import (approx_matching, erdos_renyi, exact_branch_and_bound,
                         greedy_degree, ilp, is_cover, local_search)
from sensorplace.scenario import (FORBIDDEN_SENSORS, build_campus_network,
                                  campus_summary, cover_without, force_neighbours)


def test_campus_network_has_expected_named_components():
    edges, name_to_id, capacities = build_campus_network()
    assert len(name_to_id) == 24
    assert len(edges) == len(capacities)
    assert "internet" in name_to_id
    assert "firewall-1" in name_to_id
    assert "switch-3" in name_to_id
    assert "workstation-15" in name_to_id
    assert "database" in name_to_id
    assert all(u < v for u, v in edges)
    assert all(capacities[e] > 0 for e in edges)


def test_campus_compromised_workstation_cut_cost_matches_flow():
    edges, names, capacities = build_campus_network()
    source, target = names["workstation-01"], names["database"]
    value, cut = min_cut(edges, source, target, capacities)
    assert value == sum(capacities[e] for e in cut)
    remaining = [e for e in edges if e not in set(cut)]
    graph = nx.Graph()
    graph.add_nodes_from(names.values())
    graph.add_edges_from(remaining)
    seen, stack = {source}, [source]
    while stack:
        current = stack.pop()
        for neighbour in graph.neighbors(current):
            if neighbour not in seen:
                seen.add(neighbour)
                stack.append(neighbour)
    assert target not in seen


@pytest.mark.parametrize("seed", range(10))
def test_unit_capacity_flow_matches_edge_disjoint_paths(seed):
    graph = nx.gnp_random_graph(12, 0.32, seed=seed)
    largest = max(nx.connected_components(graph), key=len)
    graph = graph.subgraph(largest).copy()
    nodes = sorted(graph.nodes)
    if len(nodes) < 2:
        pytest.skip("generated graph has fewer than two connected vertices")
    source, target = nodes[0], nodes[-1]
    edges = {(min(u, v), max(u, v)) for u, v in graph.edges}
    unit_capacities = {edge: 1 for edge in edges}

    flow, _ = min_cut(edges, source, target, unit_capacities)
    expected = len(list(nx.edge_disjoint_paths(graph, source, target)))
    assert flow == expected


@pytest.mark.parametrize("seed", range(10))
def test_trace_does_not_change_min_cut_and_records_a_valid_run(seed):
    rng = random.Random(seed)
    edges = preferential_attachment(20, seed=seed)
    cap = {e: rng.randint(1, 5) for e in edges}
    trace = []
    assert min_cut(edges, 0, 19, cap, trace=trace) == min_cut(edges, 0, 19, cap)
    flow, _ = min_cut(edges, 0, 19, cap)
    # The steps add up to the flow, and every path really had room for its step.
    assert sum(step["bottleneck"] for step in trace) == flow
    residual = {}
    for u, v in edges:
        residual[u, v] = residual[v, u] = cap[u, v]
    lengths = []
    for step in trace:
        path, b = step["path"], step["bottleneck"]
        assert path[0] == 0 and path[-1] == 19
        links = list(zip(path, path[1:]))
        assert min(residual[x] for x in links) == b > 0
        for u, v in links:
            residual[u, v] -= b
            residual[v, u] += b
        assert step["residual"] == residual
        lengths.append(len(path))
    assert lengths == sorted(lengths)          # BFS paths never get shorter


def test_trace_is_empty_when_there_is_no_path():
    trace = []
    assert min_cut({(0, 1), (2, 3)}, 0, 3, trace=trace) == (0, [])
    assert trace == []


def test_flow_run_in_the_doc_is_the_generated_one():
    doc = Path("docs/flow.md").read_text(encoding="utf-8")
    assert report() in doc


def test_campus_summary_is_one_item_per_line():
    edges, names, capacities = build_campus_network()
    lines = campus_summary(edges, names, capacities).split("\n")
    assert len(lines) == 5 + len(edges)       # five header lines, then one per link


ALL_SOLVERS = {
    "approx": approx_matching, "greedy": greedy_degree, "ilp": ilp,
    "exact": lambda edges: exact_branch_and_bound(edges)[0],
    "local_search": local_search,
}


def independent_forbidden(edges, seed):
    """Up to three machines, no two of them linked."""
    nodes = sorted({v for e in edges for v in e})
    random.Random(seed).shuffle(nodes)
    chosen = []
    for v in nodes:
        if len(chosen) < 3 and not any((min(u, v), max(u, v)) in edges for u in chosen):
            chosen.append(v)
    return set(chosen)


def brute_force_without(edges, forbidden):
    allowed = sorted({v for e in edges for v in e} - forbidden)
    for k in range(len(allowed) + 1):
        for subset in combinations(allowed, k):
            if is_cover(edges, set(subset)):
                return k


@pytest.mark.parametrize("seed", range(12))
@pytest.mark.parametrize("solver", ALL_SOLVERS)
def test_no_solver_places_a_sensor_on_a_forbidden_machine(solver, seed):
    edges = erdos_renyi(10, 0.3, seed=seed)
    forbidden = independent_forbidden(edges, seed)
    assert forbidden
    cover = cover_without(edges, forbidden, ALL_SOLVERS[solver])
    assert not cover & forbidden
    assert is_cover(edges, cover)
    best = brute_force_without(edges, forbidden)
    if solver in ("exact", "ilp"):
        assert len(cover) == best                # still optimal under the restriction
    assert best <= len(cover)
    if solver == "approx":
        assert len(cover) <= 2 * best            # the guarantee survives


def test_campus_solvers_never_use_the_internet():
    edges, names, _ = build_campus_network()
    forbidden = {names[n] for n in FORBIDDEN_SENSORS}
    assert forbidden == {names["internet"]}
    covers, finished = place_sensors(edges, forbidden)
    assert finished and len(covers) == 4
    for _, cover in covers:
        assert not cover & forbidden
        assert is_cover(edges, cover)
    sizes = {name: len(cover) for name, cover in covers}
    assert sizes["ILP"] == sizes["Exact Branch-and-Bound"] == 5
    unrestricted = {name: len(cover) for name, cover in place_sensors(edges)[0]}
    assert unrestricted["ILP"] == unrestricted["Exact Branch-and-Bound"] == 4


def test_nothing_forbidden_leaves_the_problem_unchanged():
    edges = erdos_renyi(10, 0.3, seed=1)
    assert force_neighbours(edges, set()) == (set(), edges)


def test_two_linked_forbidden_machines_are_rejected():
    with pytest.raises(ValueError):
        force_neighbours({(0, 1), (1, 2)}, {0, 1})
