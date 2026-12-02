"""The ILP demo must show the identities it claims on screen."""
from experiments.ilp_demo import V, run
from sensorplace.graphs import is_cover


def test_ilp_demo_identities():
    cover, indep, clique, gbar, cover_bar = run()
    n = len(V)
    assert len(cover) + len(indep) == n          # min VC + max IS = |V|
    assert len(cover_bar) == n - len(clique)     # Clique -> Vertex Cover
    assert is_cover(gbar, set(V) - set(clique))  # V \ clique covers the complement
