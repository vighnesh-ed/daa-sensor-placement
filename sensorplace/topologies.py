"""Load real network topologies into our graph format: a set of edges (u, v)
with u < v and integer vertices 0..n-1. They come from GraphML files in
data/topologies/ or from the topohub package (Internet Topology Zoo networks)."""
from pathlib import Path

import networkx as nx
import topohub

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "topologies"


def _name_key(name):
    """Sort numeric node ids numerically ("2" before "10"), other names as text,
    so the relabelling is the same on every machine."""
    s = str(name)
    return (0, int(s), s) if s.isdigit() else (1, 0, s)


# Topology Zoo networks used in the benchmark. Picked by size only (20 to 143
# vertices, before any solver was run on them), so the choice does not favour
# any algorithm. Vertex counts are in the comments.
TOPOHUB_KEYS = [
    "topozoo/HiberniaUs",       # 20
    "topozoo/AttMpls",          # 25
    "topozoo/Iij",              # 28
    "topozoo/BtNorthAmerica",   # 33
    "topozoo/Niif",             # 35
    "topozoo/Roedunet",         # 40
    "topozoo/Garr201107",       # 47
    "topozoo/Surfnet",          # 50
    "topozoo/Ulaknet",          # 76
    "topozoo/VtlWavenet2011",   # 91
    "topozoo/TataNld",          # 143
]


def _clean_edges(G):
    """Turn any NetworkX graph into a clean edge set. Both loaders use this, so
    a real network is treated the same way wherever it came from.

    Real data is messy, and the solvers assume a clean simple graph, so we:
    - merge parallel links and ignore direction (nx.Graph),
    - drop self-loops (a link from a machine to itself would force it into
      every cover and is not a link between two machines),
    - keep only the largest connected component (one network, not stray
      fragments; ties go to the component with the smallest node name),
    - relabel the remaining nodes to 0..n-1 in a fixed order.
    Isolated machines have no links, so they disappear with the edge set.
    """
    G = nx.Graph(G)
    G.remove_edges_from(list(nx.selfloop_edges(G)))
    G.remove_nodes_from([v for v in list(G) if G.degree(v) == 0])
    if G.number_of_edges() == 0:
        return set()
    keep = min(nx.connected_components(G),
               key=lambda c: (-len(c), _name_key(min(c, key=_name_key))))
    label = {name: i for i, name in enumerate(sorted(keep, key=_name_key))}
    return {(min(label[a], label[b]), max(label[a], label[b]))
            for a, b in G.subgraph(keep).edges()}


def load_topology(path):
    """Edges of the network in a GraphML file (cleaned, see _clean_edges)."""
    return _clean_edges(nx.read_graphml(path))


def load_topohub(key):
    """Edges of a network bundled with topohub, e.g. "topozoo/AttMpls" (cleaned,
    see _clean_edges). The data ships inside the package: no download, and no
    data file in our repository. An unknown key raises KeyError."""
    return _clean_edges(nx.node_link_graph(topohub.get(key), edges="edges"))


def list_topologies(folder=DATA_DIR):
    """All .graphml files in `folder`, sorted by name (empty list if none)."""
    return sorted(Path(folder).glob("*.graphml"))
