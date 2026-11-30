"""Tests for the helper functions behind the weighted, greedy-counterexample,
approximation-ratio and ILP-runtime experiments."""
from itertools import combinations
from pathlib import Path

import pytest

from experiments.approx_ratio import graph_ratios, mean_ratios
from experiments.benchmark import repeated, same_size, time_columns
from experiments.greedy_counterexample import best_greedy_run, brute_force_cover
from experiments.ilp_runtime import finished
from experiments.local_search_comparison import summary
from experiments.machine_info import collect, fast_cores, power_state
from experiments.pruning_ablation import MODES, savings
from experiments.search_tree import report
from experiments.wall import first_over, growth_per_10, measure
from experiments.weighted import make_costs, total_cost, weighted_greedy
from sensorplace import erdos_renyi, greedy_degree, ilp, is_cover

SMALL = [E for E in (erdos_renyi(10, 0.35, seed=s) for s in range(15)) if E]
SPIDER = {(0, 1), (0, 3), (0, 4), (1, 2), (3, 6), (4, 5)}   # hub with three 2-edge legs


@pytest.mark.parametrize("edges", SMALL)
def test_make_costs_is_deterministic_and_prices_the_core(edges):
    cost = make_costs(edges)
    assert cost == make_costs(edges)
    assert set(cost) == {x for e in edges for x in e}
    assert set(cost.values()) <= {1, 5}
    assert 1 <= sum(c == 5 for c in cost.values()) <= len(cost)


@pytest.mark.parametrize("edges", SMALL)
def test_weighted_greedy_is_valid_and_never_beats_the_weighted_ilp(edges):
    cost = make_costs(edges)
    cover = weighted_greedy(edges, cost)
    assert is_cover(edges, cover)
    assert total_cost(ilp(edges, cost), cost) <= total_cost(cover, cost)


@pytest.mark.parametrize("edges", SMALL)
def test_weighted_ilp_is_no_dearer_than_pricing_the_unweighted_optimum(edges):
    cost = make_costs(edges)
    assert total_cost(ilp(edges, cost), cost) <= total_cost(ilp(edges), cost)


def test_weighted_greedy_avoids_an_expensive_hub():
    star = {(0, i) for i in range(1, 5)}              # hub 0 linked to 4 leaves
    assert weighted_greedy(star, {0: 100, 1: 1, 2: 1, 3: 1, 4: 1}) == {1, 2, 3, 4}
    assert weighted_greedy(star, {0: 1, 1: 1, 2: 1, 3: 1, 4: 1}) == {0}


@pytest.mark.parametrize("edges", SMALL)
def test_best_greedy_run_is_between_optimal_and_greedy_degree(edges):
    picks = best_greedy_run(edges)
    assert is_cover(edges, set(picks)) and len(picks) == len(set(picks))
    assert len(brute_force_cover(edges)) <= len(picks) <= len(greedy_degree(edges))


def test_spider_is_a_real_counterexample():
    assert len(best_greedy_run(SPIDER)) == 4          # even the best tie-break
    assert len(brute_force_cover(SPIDER)) == 3        # the hub's three neighbours


def test_brute_force_cover_is_minimum():
    for edges in SMALL[:6]:
        nodes = sorted({x for e in edges for x in e})
        smaller = [s for k in range(len(brute_force_cover(edges)))
                   for s in combinations(nodes, k) if is_cover(edges, set(s))]
        assert smaller == []


def test_ratios_per_graph_and_per_size():
    rows = [dict(family="f", n="10", optimal="4", approx_size="8", greedy_size="4"),
            dict(family="f", n="10", optimal="4", approx_size="4", greedy_size="5"),
            dict(family="g", n="10", optimal="1", approx_size="2", greedy_size="1")]
    assert graph_ratios(rows, "f", "approx_size") == [2, 1]      # g is left out
    assert graph_ratios(rows, "f", "greedy_size") == [1, 1.25]
    assert mean_ratios(rows)["f"]["approx_size"] == {10: 1.5}


def test_runs_that_hit_the_time_limit_are_left_out():
    rows = [dict(exact_finished="True", seed="1"), dict(exact_finished="False", seed="2")]
    assert [r["seed"] for r in finished(rows)] == ["1"]


def test_local_search_summary_counts():
    rows = [dict(greedy_size=8, local_search_size=7, exact_size=7),
            dict(greedy_size=7, local_search_size=7, exact_size=7),
            dict(greedy_size=8, local_search_size=8, exact_size=7)]
    assert summary(rows) == {"graphs": 3, "greedy optimal": 1,
                             "local search smaller than greedy": 1,
                             "local search optimal": 2}


def test_savings_are_relative_to_no_pruning():
    rows = [dict(n=20, mode=m, nodes=x) for m, x in zip(MODES, (100, 20, 50, 10))]
    assert savings(rows) == {20: dict(zip(MODES, (1, 5, 2, 10)))}


def test_wall_growth_ignores_stopped_runs():
    rows = [dict(n=20, seconds=1.0, finished=True), dict(n=40, seconds=4.0, finished=True),
            dict(n=60, seconds=10.0, finished=False)]
    assert growth_per_10(rows) == [(20, 40, 2.0)]        # x4 over 20 vertices = x2 per 10
    assert first_over(rows, 5.0) == 60 and first_over(rows, 50.0) is None


def test_search_tree_in_the_doc_is_the_generated_one():
    doc = Path("docs/exact_search.md").read_text(encoding="utf-8")
    assert report() in doc


def test_repeated_runs_the_solver_the_asked_number_of_times():
    calls = []
    results, times = repeated(lambda x: calls.append(x) or {x}, 3, 7)
    assert calls == [7, 7, 7] and results == [{7}] * 3
    assert len(times) == 3 and all(t >= 0 for t in times)


def test_cover_sizes_must_agree_between_repeats():
    assert same_size([{1, 2}, {3, 4}]) == 2
    with pytest.raises(AssertionError):
        same_size([{1}, {1, 2}])


def test_time_columns_are_median_and_range():
    assert time_columns("ilp", [3.0, 1.0, 2.0]) == {
        "ilp_s": 2.0, "ilp_min_s": 1.0, "ilp_max_s": 3.0}


def test_wall_measure_combines_repeats():
    row = measure(SMALL[0], time_limit=10, repeats=3)
    assert row["repeats"] == row["runs_finished"] == 3 and row["finished"]
    assert row["seconds_min"] <= row["seconds"] <= row["seconds_max"]
    assert row["cover_size"] == len(brute_force_cover(SMALL[0]))


def test_wall_measure_reports_stopped_runs():
    row = measure(SMALL[0], time_limit=-1, repeats=2)        # stopped at once
    assert not row["finished"] and row["runs_finished"] == 0


def test_machine_record_is_complete():
    info = collect()
    assert {"CPU", "RAM", "Python", "PuLP", "NetworkX", "Date recorded"} <= set(info)
    assert all(str(v).strip() for v in info.values())
    assert power_state() in {"mains", "battery", "unknown"}
    assert all(isinstance(i, int) for i in fast_cores())
