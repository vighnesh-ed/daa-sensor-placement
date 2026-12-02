"""Live demo of the three ILP models and the Clique -> Vertex Cover reduction.

Run from the repo root:  python -m experiments.ilp_demo

Uses the 5-machine example from docs/np_completeness.md: a triangle 1-2-3
with a tail 3-4-5. Every answer is computed by the ILP solver (CBC via PuLP).
"""
import warnings

from sensorplace.ilp_models import (complement_edges, max_clique, max_independent_set,
                                    min_vertex_cover)

warnings.filterwarnings("ignore")  # PuLP prints harmless deprecation warnings

G = {(1, 2), (1, 3), (2, 3), (3, 4), (4, 5)}
V = [1, 2, 3, 4, 5]


def run():
    """Solve all four ILPs and return the answers, so the test can check them."""
    cover = min_vertex_cover(G, V)
    indep = max_independent_set(G, V)
    clique = max_clique(G, V)
    gbar = complement_edges(G, V)
    cover_bar = min_vertex_cover(gbar, V)
    return cover, indep, clique, gbar, cover_bar


def main():
    cover, indep, clique, gbar, cover_bar = run()
    n = len(V)
    print("Graph G: machines", V, "links", sorted(G))
    print()
    print("1. Minimum vertex cover (fewest sensors):", sorted(cover), "->", len(cover), "sensors")
    print("2. Maximum independent set:              ", sorted(indep), "->", len(indep))
    print("   check: cover + independent set =", len(cover), "+", len(indep), "=", n, "= n")
    print("3. Maximum clique:                       ", sorted(clique), "-> k =", len(clique))
    print()
    print("Reduction  Clique -> Vertex Cover")
    print("   complement graph links:", sorted(gbar))
    print("   minimum cover of the complement:", sorted(cover_bar), "->", len(cover_bar))
    print("   n - k =", n, "-", len(clique), "=", n - len(clique),
          "(matches)" if len(cover_bar) == n - len(clique) else "(MISMATCH)")


if __name__ == "__main__":
    main()
