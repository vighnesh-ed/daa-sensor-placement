"""Reproducible graph visualisation for the campus security scenario."""
from pathlib import Path

from matplotlib.lines import Line2D
import matplotlib.pyplot as plt
import networkx as nx


def draw(
    edges,
    sensors=None,
    cut=None,
    labels=None,
    path="figure.png",
    return_fig=False,
    title=None,
    show_legend=False,
):
    """Draw a network, highlighting selected sensor vertices and cut links.

    Sensors are red, other vertices blue, and cut links are dashed red.
    A fixed spring-layout seed makes repeated figures reproducible.
    Returns the output path (str) by default, or the matplotlib Figure if return_fig=True.
    """
    graph = nx.Graph()
    graph.add_edges_from(edges)
    sensors = set(sensors or ())
    cut_edges = {frozenset(edge) for edge in (cut or [])}
    labels = labels or {v: str(v) for v in graph.nodes}

    positions = nx.spring_layout(graph, seed=42)
    if show_legend:
        node_colours = [
            "#F87171" if node in sensors else "#93C5FD" for node in graph.nodes
        ]
        node_size = 650 if len(graph.nodes) <= 50 else 380
        font_size = 8 if len(graph.nodes) <= 50 else 6
        font_weight = "bold"
    else:
        node_colours = [
            "red" if node in sensors else "steelblue" for node in graph.nodes
        ]
        node_size = 650
        font_size = 7
        font_weight = "normal"

    fig, ax = plt.subplots(figsize=(13, 9))
    nx.draw_networkx_edges(
        graph, positions, ax=ax, edge_color="#94A3B8" if show_legend else "gray",
        width=1.4, alpha=0.75
    )
    highlighted = [
        (u, v) for u, v in graph.edges
        if frozenset((u, v)) in cut_edges
    ]
    if highlighted:
        nx.draw_networkx_edges(
            graph, positions, ax=ax, edgelist=highlighted,
            edge_color="red", style="dashed", width=3.0
        )
    nx.draw_networkx_nodes(
        graph, positions, ax=ax, node_color=node_colours,
        node_size=node_size, edgecolors="#1E293B" if show_legend else "black",
        linewidths=0.9 if show_legend else 0.7
    )
    nx.draw_networkx_labels(
        graph, positions, ax=ax, labels=labels, font_size=font_size,
        font_weight=font_weight, font_color="#0F172A" if show_legend else "black"
    )

    if show_legend:
        handles = [
            Line2D([0], [0], marker="o", color="w", label=f"Sensor Placed ({len(sensors)})",
                   markerfacecolor="#F87171", markeredgecolor="#1E293B", markersize=11),
            Line2D([0], [0], marker="o", color="w",
                   label=f"Monitored Node ({len(graph.nodes) - len(sensors)})",
                   markerfacecolor="#93C5FD", markeredgecolor="#1E293B", markersize=11),
        ]
        if highlighted:
            handles.append(
                Line2D([0], [0], color="red", lw=2.8, linestyle="--",
                       label=f"Min-Cut Link ({len(highlighted)})")
            )
        ax.legend(
            handles=handles, loc="upper center", bbox_to_anchor=(0.5, 1.02),
            ncol=len(handles), frameon=True, facecolor="#F8FAFC",
            edgecolor="#CBD5E1", fontsize=10,
        )

    if title:
        ax.set_title(title, fontsize=14, fontweight="bold", pad=22 if show_legend else 10, color="#0F172A")

    ax.set_axis_off()
    fig.tight_layout()

    if path is not None:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output, dpi=220, bbox_inches="tight")
        result_path = str(output)
    else:
        result_path = None

    if return_fig:
        return fig
    plt.close(fig)
    return result_path
