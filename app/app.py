"""Streamlit Web Application for Optimal Security Sensor Placement & Attacker Isolation.

Course: Design and Analysis of Algorithms (DAA)
Run with:
    python -m streamlit run app/app.py
"""
import json
import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

# Ensure repository root is on sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.search_tree import EDGES as TREE_DEMO_EDGES
from experiments.search_tree import tree_text
from experiments.weighted import make_costs, total_cost, weighted_greedy
from sensorplace import (
    approx_matching,
    erdos_renyi,
    exact_branch_and_bound,
    greedy_degree,
    grid,
    ilp,
    is_cover,
    local_search,
    min_cut,
    preferential_attachment,
)
from sensorplace.ilp_models import (
    cheapest_smallest_cover,
    max_clique,
    max_independent_set,
    min_vertex_cover,
)
from sensorplace.scenario import (
    FORBIDDEN_SENSORS,
    build_campus_network,
    cover_without,
    force_neighbours,
)
from sensorplace.topologies import TOPOHUB_KEYS, load_topohub
from sensorplace.viz import draw

# --- Page Configuration & Styling ---
st.set_page_config(
    page_title="Network Security Sensor Placement & Isolation",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    @keyframes fadeSlideIn {
        from { opacity: 0; transform: translateY(8px); }
        to { opacity: 1; transform: translateY(0); }
    }
    @keyframes livePulse {
        0%, 100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.55); }
        50% { box-shadow: 0 0 0 7px rgba(16, 185, 129, 0); }
    }
    .header-wrap {
        animation: fadeSlideIn 0.45s ease-out;
        margin-bottom: 0.75rem;
    }
    .main-title {
        font-size: 2.05rem;
        font-weight: 700;
        color: var(--text-color);
        margin-bottom: 0.2rem;
    }
    .sub-title {
        font-size: 1.0rem;
        opacity: 0.82;
        color: var(--text-color);
        margin-bottom: 0.55rem;
    }
    .live-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        padding: 0.22rem 0.7rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        background: rgba(16, 185, 129, 0.14);
        color: #10B981;
        border: 1px solid rgba(16, 185, 129, 0.35);
    }
    .live-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #10B981;
        animation: livePulse 1.8s infinite;
    }
    .motive-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 0.9rem;
        margin-bottom: 1.05rem;
        animation: fadeSlideIn 0.5s ease-out;
    }
    .motive-card-hard {
        background: linear-gradient(135deg, rgba(239, 68, 68, 0.11), rgba(239, 68, 68, 0.03));
        border: 1px solid rgba(239, 68, 68, 0.35);
        border-left: 4px solid #EF4444;
        border-radius: 8px;
        padding: 0.75rem 1.0rem;
        color: var(--text-color);
        font-size: 0.9rem;
        line-height: 1.45;
    }
    .motive-card-easy {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.11), rgba(16, 185, 129, 0.03));
        border: 1px solid rgba(16, 185, 129, 0.35);
        border-left: 4px solid #10B981;
        border-radius: 8px;
        padding: 0.75rem 1.0rem;
        color: var(--text-color);
        font-size: 0.9rem;
        line-height: 1.45;
    }
    .intro-callout {
        background-color: rgba(59, 130, 246, 0.12);
        border-left: 4px solid #3B82F6;
        padding: 0.9rem 1.2rem;
        border-radius: 6px;
        margin-bottom: 1.3rem;
        font-size: 0.95rem;
        color: var(--text-color);
        line-height: 1.55;
        animation: fadeSlideIn 0.35s ease-out;
    }
    .diff-callout {
        background-color: rgba(16, 185, 129, 0.10);
        border-left: 4px solid #10B981;
        padding: 0.85rem 1.1rem;
        border-radius: 6px;
        margin-top: 0.75rem;
        font-size: 0.92rem;
        color: var(--text-color);
        line-height: 1.5;
    }
    .badge {
        display: inline-block;
        padding: 0.25rem 0.55rem;
        margin: 0.15rem;
        border-radius: 5px;
        font-size: 0.84rem;
        font-weight: 600;
        transition: transform 0.15s ease;
    }
    .badge:hover { transform: translateY(-1px); }
    .badge-sensor {
        background-color: rgba(239, 68, 68, 0.18);
        color: #F87171;
        border: 1px solid rgba(239, 68, 68, 0.45);
    }
    .badge-forced {
        background-color: rgba(245, 158, 11, 0.18);
        color: #FBBF24;
        border: 1px solid rgba(245, 158, 11, 0.45);
    }
    .badge-forbidden {
        background-color: rgba(148, 163, 184, 0.20);
        color: var(--text-color);
        opacity: 0.75;
        border: 1px solid rgba(148, 163, 184, 0.4);
        text-decoration: line-through;
    }
    .badge-attacker {
        background-color: rgba(239, 68, 68, 0.22);
        color: #F87171;
        border: 1px solid rgba(239, 68, 68, 0.55);
    }
    .badge-compromised {
        background-color: rgba(245, 158, 11, 0.20);
        color: #FBBF24;
        border: 1px solid rgba(245, 158, 11, 0.50);
    }
    .badge-safe {
        background-color: rgba(59, 130, 246, 0.18);
        color: #60A5FA;
        border: 1px solid rgba(59, 130, 246, 0.45);
    }
    .badge-target {
        background-color: rgba(16, 185, 129, 0.20);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.50);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _compute_layout(edges):
    """Compute normalized [0..1] node positions using the same spring_layout seed as viz.py."""
    G = nx.Graph()
    G.add_edges_from(edges)
    if G.number_of_nodes() == 0:
        return G, {}
    pos = nx.spring_layout(G, seed=42)
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    span_x = (max_x - min_x) or 1.0
    span_y = (max_y - min_y) or 1.0
    norm_pos = {
        v: ((p[0] - min_x) / span_x, (p[1] - min_y) / span_y)
        for v, p in pos.items()
    }
    return G, norm_pos


def render_sensor_canvas(
    edges,
    sensors,
    forced,
    forbidden,
    labels,
    title,
    extra_sensors=None,
    height=530,
    show_diff_legend=False,
):
    """Render an interactive animated HTML5 Canvas for sensor placement or solver diffing."""
    G, norm_pos = _compute_layout(edges)
    extra_sensors = set(extra_sensors or ())
    nodes_json = []
    for v in sorted(G.nodes):
        x, y = norm_pos[v]
        if v in forbidden:
            role = "forbidden"
        elif v in extra_sensors:
            role = "extra"
        elif v in forced:
            role = "forced"
        elif v in sensors:
            role = "sensor"
        else:
            role = "normal"
        nodes_json.append({
            "id": int(v),
            "label": labels.get(v, str(v)),
            "x": float(x),
            "y": float(y),
            "role": role,
            "degree": G.degree(v),
        })
    edges_json = [{"u": int(u), "v": int(v)} for u, v in sorted(edges)]

    legend_items = (
        '<span><span class="dot" style="background:#EF4444; box-shadow:0 0 8px #EF4444;"></span>Shared Sensor</span>'
        '<span><span class="dot" style="background:#F59E0B; box-shadow:0 0 8px #F59E0B;"></span>Extra Sensor (Diff vs Ref)</span>'
        '<span><span class="dot" style="background:#3B82F6;"></span>Normal Monitored</span>'
        if show_diff_legend
        else
        '<span><span class="dot" style="background:#EF4444; box-shadow:0 0 8px #EF4444;"></span>Sensor Placed</span>'
        '<span><span class="dot" style="background:#F59E0B; box-shadow:0 0 8px #F59E0B;"></span>Forced Sensor</span>'
        '<span><span class="dot" style="background:#3B82F6;"></span>Normal Monitored</span>'
        '<span><span class="dot" style="background:#64748B;"></span>Forbidden</span>'
    )

    payload = json.dumps({"nodes": nodes_json, "edges": edges_json, "title": title})
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
      body {{ margin: 0; padding: 0; background: transparent; font-family: system-ui, -apple-system, sans-serif; color: #E2E8F0; }}
      .card {{
        background: radial-gradient(circle at 20% 20%, #111C33 0%, #090F1D 100%);
        border: 1px solid #1E293B;
        border-radius: 12px;
        padding: 12px 14px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
      }}
      .topbar {{
        display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;
        margin-bottom: 8px; padding-bottom: 8px; border-bottom: 1px solid rgba(148,163,184,0.16);
      }}
      .title {{ font-size: 13.5px; font-weight: 700; color: #F8FAFC; }}
      .legend {{ display: flex; gap: 11px; flex-wrap: wrap; font-size: 11.5px; color: #CBD5E1; }}
      .dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 4px; vertical-align: middle; }}
      .wrap {{ position: relative; }}
      canvas {{ width: 100%; height: {height - 76}px; display: block; border-radius: 8px; cursor: crosshair; }}
      .tip {{
        position: absolute; pointer-events: none; display: none;
        background: rgba(15, 23, 42, 0.94); border: 1px solid #475569; color: #F8FAFC;
        padding: 6px 10px; border-radius: 6px; font-size: 12px; box-shadow: 0 4px 14px rgba(0,0,0,0.45);
      }}
    </style>
    </head>
    <body>
      <div class="card">
        <div class="topbar">
          <div class="title">{title}</div>
          <div class="legend">{legend_items}</div>
        </div>
        <div class="wrap">
          <canvas id="c"></canvas>
          <div id="tip" class="tip"></div>
        </div>
      </div>
    <script>
      const DATA = {payload};
      const canvas = document.getElementById('c');
      const ctx = canvas.getContext('2d');
      const tip = document.getElementById('tip');
      let hovered = null;

      function resize() {{
        const dpr = window.devicePixelRatio || 1;
        const rect = canvas.getBoundingClientRect();
        canvas.width = rect.width * dpr;
        canvas.height = rect.height * dpr;
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      }}
      window.addEventListener('resize', resize);
      resize();

      const byId = {{}};
      DATA.nodes.forEach(n => byId[n.id] = n);
      const compact = DATA.nodes.length > 50;

      function coords(n, w, h) {{
        const padX = compact ? 38 : 62, padY = compact ? 32 : 42;
        return [padX + n.x * (w - 2 * padX), padY + (1 - n.y) * (h - 2 * padY)];
      }}

      canvas.addEventListener('mousemove', e => {{
        const rect = canvas.getBoundingClientRect();
        const mx = e.clientX - rect.left, my = e.clientY - rect.top;
        hovered = null;
        for (const n of DATA.nodes) {{
          const [nx, ny] = coords(n, rect.width, rect.height);
          if (Math.hypot(mx - nx, my - ny) < 15) {{ hovered = n; break; }}
        }}
        if (hovered) {{
          const roleName = {{
            sensor: '🛡️ Sensor Installed (watches all attached links)',
            forced: '🔒 Forced Sensor (watches forbidden neighbor)',
            extra: 'Extra / Different Sensor compared to Reference',
            forbidden: '🚫 Forbidden Node (external, cannot host sensor)',
            normal: '🔵 Normal Node (monitored by neighbor sensor)'
          }}[hovered.role];
          tip.style.display = 'block';
          tip.style.left = Math.min(rect.width - 215, mx + 12) + 'px';
          tip.style.top = Math.max(8, my - 36) + 'px';
          tip.innerHTML = `<b>${{hovered.label}}</b><br>${{roleName}}<br>Links: ${{hovered.degree}}`;
        }} else {{
          tip.style.display = 'none';
        }}
      }});
      canvas.addEventListener('mouseleave', () => {{ hovered = null; tip.style.display = 'none'; }});

      function frame(ts) {{
        const t = ts * 0.001;
        const rect = canvas.getBoundingClientRect();
        const w = rect.width, h = rect.height;
        ctx.clearRect(0, 0, w, h);

        ctx.strokeStyle = 'rgba(148, 163, 184, 0.06)';
        ctx.lineWidth = 1;
        for (let x = 0; x < w; x += 36) {{ ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); }}
        for (let y = 0; y < h; y += 36) {{ ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke(); }}

        DATA.edges.forEach((e, idx) => {{
          const nu = byId[e.u], nv = byId[e.v];
          if (!nu || !nv) return;
          const [x1, y1] = coords(nu, w, h);
          const [x2, y2] = coords(nv, w, h);
          const isHoverEdge = hovered && (hovered.id === e.u || hovered.id === e.v);

          ctx.beginPath();
          ctx.moveTo(x1, y1);
          ctx.lineTo(x2, y2);
          ctx.strokeStyle = isHoverEdge ? 'rgba(96, 165, 250, 0.85)' : 'rgba(148, 163, 184, 0.28)';
          ctx.lineWidth = isHoverEdge ? 2.2 : 1.15;
          ctx.stroke();

          if (!compact || idx % 2 === 0) {{
            const p = (t * 0.45 + idx * 0.17) % 1;
            const uIsSensor = (nu.role === 'sensor' || nu.role === 'forced' || nu.role === 'extra');
            const px = uIsSensor ? x2 + (x1 - x2) * p : x1 + (x2 - x1) * p;
            const py = uIsSensor ? y2 + (y1 - y2) * p : y1 + (y2 - y1) * p;
            ctx.beginPath();
            ctx.arc(px, py, compact ? 1.7 : 2.2, 0, Math.PI * 2);
            ctx.fillStyle = 'rgba(56, 189, 248, 0.68)';
            ctx.fill();
          }}
        }});

        DATA.nodes.forEach((n, idx) => {{
          const [nx, ny] = coords(n, w, h);
          const isSens = (n.role === 'sensor' || n.role === 'forced' || n.role === 'extra');
          const color = n.role === 'sensor' ? '#EF4444'
                      : (n.role === 'forced' || n.role === 'extra') ? '#F59E0B'
                      : n.role === 'forbidden' ? '#475569'
                      : '#3B82F6';
          const baseR = compact ? (isSens ? 7.5 : 5.5) : (isSens ? 11 : 8.5);

          if (isSens) {{
            const phase = (t * 0.78 + idx * 0.21) % 1;
            const r = baseR + phase * (compact ? 12 : 20);
            ctx.beginPath();
            ctx.arc(nx, ny, r, 0, Math.PI * 2);
            ctx.strokeStyle = (n.role === 'forced' || n.role === 'extra')
              ? `rgba(245, 158, 11, ${{(1 - phase) * 0.65}})`
              : `rgba(239, 68, 68, ${{(1 - phase) * 0.55}})`;
            ctx.lineWidth = compact ? 1.5 : 2;
            ctx.stroke();
          }}

          ctx.save();
          if (isSens) {{
            ctx.shadowColor = color;
            ctx.shadowBlur = compact ? 8 : 13;
          }}
          ctx.beginPath();
          ctx.arc(nx, ny, hovered && hovered.id === n.id ? baseR + 2.5 : baseR, 0, Math.PI * 2);
          ctx.fillStyle = color;
          ctx.fill();
          ctx.lineWidth = n.role === 'forbidden' ? 1.5 : 1.8;
          ctx.setLineDash(n.role === 'forbidden' ? [3, 2] : []);
          ctx.strokeStyle = '#F8FAFC';
          ctx.stroke();
          ctx.restore();

          if (!compact || isSens || (hovered && hovered.id === n.id)) {{
            ctx.font = isSens ? '600 10.5px system-ui, sans-serif' : '500 9.5px system-ui, sans-serif';
            ctx.textAlign = 'center';
            ctx.fillStyle = n.role === 'extra' || n.role === 'forced' ? '#FCD34D'
                          : n.role === 'sensor' ? '#FCA5A5'
                          : n.role === 'forbidden' ? '#94A3B8' : '#CBD5E1';
            ctx.fillText(n.label, nx, ny + baseR + 11);
          }}
        }});

        requestAnimationFrame(frame);
      }}
      requestAnimationFrame(frame);
    </script>
    </body>
    </html>
    """
    components.html(html, height=height)


def render_isolation_canvas(
    edges,
    capacities,
    cut,
    trace,
    source_id,
    target_id,
    attacker_zone,
    labels,
    cut_cost,
    height=570,
):
    """Render an interactive animated HTML5 Canvas showing Attacker vs Normal nodes,
    live attack paths (Edmonds-Karp trace), and animated Min-Cut link severance."""
    G, norm_pos = _compute_layout(edges)
    cut_set = {frozenset((u, v)) for u, v in cut}

    nodes_json = []
    for v in sorted(G.nodes):
        x, y = norm_pos[v]
        if v == source_id:
            role = "attacker"
        elif v == target_id:
            role = "target"
        elif v in attacker_zone:
            role = "compromised"
        else:
            role = "normal"
        nodes_json.append({
            "id": int(v),
            "label": labels.get(v, str(v)),
            "x": float(x),
            "y": float(y),
            "role": role,
        })

    edges_json = []
    for u, v in sorted(edges):
        cap = capacities.get((u, v), capacities.get((v, u), 1))
        edges_json.append({
            "u": int(u),
            "v": int(v),
            "cost": int(cap),
            "is_cut": frozenset((u, v)) in cut_set,
        })

    paths_json = [[int(x) for x in step["path"]] for step in trace]
    payload = json.dumps({
        "nodes": nodes_json,
        "edges": edges_json,
        "paths": paths_json,
        "source": labels[source_id],
        "target": labels[target_id],
        "cut_cost": int(cut_cost),
    })

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
      body {{ margin: 0; padding: 0; background: transparent; font-family: system-ui, -apple-system, sans-serif; color: #E2E8F0; }}
      .card {{
        background: radial-gradient(circle at 25% 15%, #181326 0%, #090F1D 100%);
        border: 1px solid #1E293B;
        border-radius: 12px;
        padding: 12px 14px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
      }}
      .topbar {{
        display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;
        margin-bottom: 8px; padding-bottom: 8px; border-bottom: 1px solid rgba(148,163,184,0.16);
      }}
      .controls {{ display: flex; gap: 8px; align-items: center; }}
      .btn {{
        background: #1E293B; color: #F8FAFC; border: 1px solid #334155; border-radius: 6px;
        padding: 5px 11px; font-size: 12px; font-weight: 600; cursor: pointer; transition: all 0.15s;
      }}
      .btn:hover {{ background: #334155; }}
      .btn.active-attack {{ background: rgba(239, 68, 68, 0.25); border-color: #EF4444; color: #FCA5A5; }}
      .btn.active-cut {{ background: rgba(16, 185, 129, 0.25); border-color: #10B981; color: #6EE7B7; }}
      .legend {{ display: flex; gap: 11px; flex-wrap: wrap; font-size: 12px; color: #CBD5E1; }}
      .dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 4px; vertical-align: middle; }}
      .wrap {{ position: relative; }}
      canvas {{ width: 100%; height: {height - 82}px; display: block; border-radius: 8px; cursor: crosshair; }}
      .tip {{
        position: absolute; pointer-events: none; display: none;
        background: rgba(15, 23, 42, 0.95); border: 1px solid #475569; color: #F8FAFC;
        padding: 6px 10px; border-radius: 6px; font-size: 12px; box-shadow: 0 4px 14px rgba(0,0,0,0.45);
      }}
    </style>
    </head>
    <body>
      <div class="card">
        <div class="topbar">
          <div class="controls">
            <button id="btnAuto" class="btn active-cut">▶ Auto Cycle</button>
            <button id="btnAttack" class="btn">⚡ Attack Flowing</button>
            <button id="btnIsolated" class="btn">✂️ Isolated (After Min-Cut)</button>
          </div>
          <div class="legend">
            <span><span class="dot" style="background:#EF4444; box-shadow:0 0 8px #EF4444;"></span>Attacker Origin</span>
            <span><span class="dot" style="background:#F59E0B;"></span>Compromised Reach</span>
            <span><span class="dot" style="background:#3B82F6;"></span>Normal / Safe Node</span>
            <span><span class="dot" style="background:#10B981; box-shadow:0 0 8px #10B981;"></span>Protected Target</span>
            <span style="color:#F87171; font-weight:600;">✂️ Min-Cut Link</span>
          </div>
        </div>
        <div class="wrap">
          <canvas id="c"></canvas>
          <div id="tip" class="tip"></div>
        </div>
      </div>
    <script>
      const DATA = {payload};
      const canvas = document.getElementById('c');
      const ctx = canvas.getContext('2d');
      const tip = document.getElementById('tip');
      const btnAuto = document.getElementById('btnAuto');
      const btnAttack = document.getElementById('btnAttack');
      const btnIsolated = document.getElementById('btnIsolated');

      let mode = 'auto';
      let hovered = null;

      function setMode(m) {{
        mode = m;
        btnAuto.className = 'btn' + (m === 'auto' ? ' active-cut' : '');
        btnAttack.className = 'btn' + (m === 'attack' ? ' active-attack' : '');
        btnIsolated.className = 'btn' + (m === 'isolated' ? ' active-cut' : '');
      }}
      btnAuto.onclick = () => setMode('auto');
      btnAttack.onclick = () => setMode('attack');
      btnIsolated.onclick = () => setMode('isolated');

      function resize() {{
        const dpr = window.devicePixelRatio || 1;
        const rect = canvas.getBoundingClientRect();
        canvas.width = rect.width * dpr;
        canvas.height = rect.height * dpr;
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      }}
      window.addEventListener('resize', resize);
      resize();

      const byId = {{}};
      DATA.nodes.forEach(n => byId[n.id] = n);

      function coords(n, w, h) {{
        const padX = 72, padY = 46;
        return [padX + n.x * (w - 2 * padX), padY + (1 - n.y) * (h - 2 * padY)];
      }}

      canvas.addEventListener('mousemove', e => {{
        const rect = canvas.getBoundingClientRect();
        const mx = e.clientX - rect.left, my = e.clientY - rect.top;
        hovered = null;
        for (const n of DATA.nodes) {{
          const [nx, ny] = coords(n, rect.width, rect.height);
          if (Math.hypot(mx - nx, my - ny) < 16) {{ hovered = n; break; }}
        }}
        if (hovered) {{
          const desc = {{
            attacker: '💀 ATTACKER ORIGIN (Compromised entry machine)',
            target: '🛡️ PROTECTED TARGET (Crown-jewel server)',
            compromised: '⚠️ COMPROMISED REACH (Attacker can reach this side)',
            normal: '🔵 NORMAL / SAFE NODE (Disconnected after min-cut)'
          }}[hovered.role];
          tip.style.display = 'block';
          tip.style.left = Math.min(rect.width - 230, mx + 12) + 'px';
          tip.style.top = Math.max(8, my - 36) + 'px';
          tip.innerHTML = `<b>${{hovered.label}}</b><br>${{desc}}`;
        }} else {{
          tip.style.display = 'none';
        }}
      }});
      canvas.addEventListener('mouseleave', () => {{ hovered = null; tip.style.display = 'none'; }});

      function frame(ts) {{
        const t = ts * 0.001;
        const rect = canvas.getBoundingClientRect();
        const w = rect.width, h = rect.height;
        ctx.clearRect(0, 0, w, h);

        const cycle = (t % 7.0);
        const isCutActive = mode === 'isolated' || (mode === 'auto' && cycle >= 3.2);

        ctx.strokeStyle = 'rgba(148, 163, 184, 0.06)';
        ctx.lineWidth = 1;
        for (let x = 0; x < w; x += 36) {{ ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); }}
        for (let y = 0; y < h; y += 36) {{ ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke(); }}

        ctx.font = '600 12px system-ui, sans-serif';
        ctx.textAlign = 'left';
        ctx.fillStyle = isCutActive ? '#34D399' : '#FCA5A5';
        ctx.fillText(
          isCutActive
            ? `✂️ MIN-CUT APPLIED (Cost = ${{DATA.cut_cost}}) — Target "${{DATA.target}}" is 100% isolated from "${{DATA.source}}"`
            : `⚡ ATTACK ACTIVE — Malicious traffic flowing across ${{DATA.paths.length}} augmenting route(s) toward "${{DATA.target}}"`,
          14, 20
        );

        DATA.edges.forEach(e => {{
          const nu = byId[e.u], nv = byId[e.v];
          const [x1, y1] = coords(nu, w, h);
          const [x2, y2] = coords(nv, w, h);

          ctx.save();
          ctx.beginPath();
          ctx.moveTo(x1, y1);
          ctx.lineTo(x2, y2);
          if (e.is_cut) {{
            if (isCutActive) {{
              ctx.setLineDash([7, 6]);
              ctx.lineDashOffset = -t * 28;
              ctx.strokeStyle = '#EF4444';
              ctx.lineWidth = 3.2;
              ctx.shadowColor = '#EF4444';
              ctx.shadowBlur = 10;
            }} else {{
              ctx.strokeStyle = 'rgba(248, 113, 113, 0.72)';
              ctx.lineWidth = 2.4;
            }}
          }} else {{
            const bothSafe = (nu.role === 'normal' || nu.role === 'target') && (nv.role === 'normal' || nv.role === 'target');
            ctx.strokeStyle = (isCutActive && bothSafe) ? 'rgba(59, 130, 246, 0.36)' : 'rgba(148, 163, 184, 0.28)';
            ctx.lineWidth = 1.4;
          }}
          ctx.stroke();
          ctx.restore();

          if (e.is_cut) {{
            const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
            ctx.fillStyle = isCutActive ? '#DC2626' : '#7F1D1D';
            ctx.beginPath();
            ctx.roundRect(mx - 30, my - 10, 60, 20, 6);
            ctx.fill();
            ctx.strokeStyle = '#FCA5A5';
            ctx.lineWidth = 1;
            ctx.stroke();
            ctx.fillStyle = '#FFFFFF';
            ctx.font = '700 10px system-ui, sans-serif';
            ctx.textAlign = 'center';
            ctx.fillText(isCutActive ? `✂️ cost ${{e.cost}}` : `cost ${{e.cost}}`, mx, my + 3.5);
          }}
        }});

        if (!isCutActive && DATA.paths.length > 0) {{
          DATA.paths.forEach((path, pIdx) => {{
            if (path.length < 2) return;
            ctx.save();
            ctx.beginPath();
            path.forEach((nid, i) => {{
              const [px, py] = coords(byId[nid], w, h);
              if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
            }});
            ctx.strokeStyle = 'rgba(249, 115, 22, 0.35)';
            ctx.lineWidth = 4;
            ctx.stroke();
            ctx.restore();

            const segCount = path.length - 1;
            const prog = ((t * 0.55 + pIdx * 0.33) % 1) * segCount;
            const segIdx = Math.min(segCount - 1, Math.floor(prog));
            const localT = prog - segIdx;
            const [ax, ay] = coords(byId[path[segIdx]], w, h);
            const [bx, by] = coords(byId[path[segIdx + 1]], w, h);
            const px = ax + (bx - ax) * localT;
            const py = ay + (by - ay) * localT;

            ctx.save();
            ctx.shadowColor = '#F97316';
            ctx.shadowBlur = 12;
            ctx.beginPath();
            ctx.arc(px, py, 5, 0, Math.PI * 2);
            ctx.fillStyle = '#FB923C';
            ctx.fill();
            ctx.restore();
          }});
        }}

        DATA.nodes.forEach(n => {{
          const [nx, ny] = coords(n, w, h);
          const role = (!isCutActive && n.role === 'normal') ? 'normal' : n.role;

          let color = '#3B82F6';
          let radius = 9.5;
          if (role === 'attacker') {{ color = '#EF4444'; radius = 13.5; }}
          else if (role === 'target') {{ color = '#10B981'; radius = 13.5; }}
          else if (role === 'compromised') {{ color = isCutActive ? '#F59E0B' : '#FB923C'; radius = 10.5; }}

          if (role === 'attacker' || role === 'target') {{
            const phase = (t * 0.9 + (role === 'target' ? 0.45 : 0)) % 1;
            ctx.beginPath();
            ctx.arc(nx, ny, radius + phase * 24, 0, Math.PI * 2);
            ctx.strokeStyle = role === 'attacker'
              ? `rgba(239, 68, 68, ${{(1 - phase) * 0.72}})`
              : `rgba(16, 185, 129, ${{(1 - phase) * 0.72}})`;
            ctx.lineWidth = 2.4;
            ctx.stroke();
          }}

          ctx.save();
          if (role === 'attacker' || role === 'target') {{
            ctx.shadowColor = color;
            ctx.shadowBlur = 16;
          }}
          ctx.beginPath();
          ctx.arc(nx, ny, hovered && hovered.id === n.id ? radius + 2.5 : radius, 0, Math.PI * 2);
          ctx.fillStyle = color;
          ctx.fill();
          ctx.lineWidth = 2.2;
          ctx.strokeStyle = '#F8FAFC';
          ctx.stroke();
          ctx.restore();

          if (role === 'attacker' || role === 'target') {{
            ctx.font = '700 11px system-ui, sans-serif';
            ctx.textAlign = 'center';
            ctx.fillStyle = '#FFFFFF';
            ctx.fillText(role === 'attacker' ? '!' : '✓', nx, ny + 4);
          }}

          const isSpecial = (role === 'attacker' || role === 'target');
          ctx.font = isSpecial ? '700 11px system-ui, sans-serif' : '500 10px system-ui, sans-serif';
          ctx.textAlign = 'center';
          ctx.fillStyle = role === 'attacker' ? '#FCA5A5'
                        : role === 'target' ? '#6EE7B7'
                        : role === 'compromised' ? '#FCD34D'
                        : '#93C5FD';
          const tag = role === 'attacker' ? `ATTACKER: ${{n.label}}`
                    : role === 'target' ? `TARGET: ${{n.label}}`
                    : n.label;
          ctx.fillText(tag, nx, ny + (isSpecial ? 25 : 21));
        }});

        requestAnimationFrame(frame);
      }}
      requestAnimationFrame(frame);
    </script>
    </body>
    </html>
    """
    components.html(html, height=height)


@st.cache_data(show_spinner="Running solvers on selected topology...")
def run_benchmark_cached(graph_key, edges_tuple, exact_timeout, run_nonce=0):
    """Run all solvers on a fixed topology and cache results for instant UI updates."""
    del graph_key, run_nonce
    E = set(edges_tuple)
    rows = []
    covers = {}

    def _time_solver(fn):
        t0 = time.perf_counter()
        res = fn(E)
        return res, time.perf_counter() - t0

    ilp_cover, t_ilp = _time_solver(ilp)
    assert is_cover(E, ilp_cover)
    opt_size = len(ilp_cover)
    covers["ILP (Optimal)"] = sorted(ilp_cover)
    rows.append({
        "Algorithm": "ILP (Optimal)",
        "Sensors": opt_size,
        "Ratio to OPT": 1.0,
        "Runtime (ms)": t_ilp * 1000.0,
        "Theoretical Bound": "Exact optimal (Branch-and-Cut)",
        "Status": "Optimal",
    })

    t0 = time.perf_counter()
    ex_cover, ex_done = exact_branch_and_bound(E, time_limit=exact_timeout)
    t_ex = time.perf_counter() - t0
    assert is_cover(E, ex_cover)
    covers["Exact Branch-and-Bound"] = sorted(ex_cover)
    rows.append({
        "Algorithm": "Exact Branch-and-Bound",
        "Sensors": len(ex_cover),
        "Ratio to OPT": len(ex_cover) / opt_size if opt_size else 1.0,
        "Runtime (ms)": t_ex * 1000.0,
        "Theoretical Bound": "Exact optimal if finished",
        "Status": "Proven Optimal" if ex_done else "Timeout (Incumbent)",
    })

    gr_cover, t_gr = _time_solver(greedy_degree)
    assert is_cover(E, gr_cover)
    covers["Greedy Degree"] = sorted(gr_cover)
    rows.append({
        "Algorithm": "Greedy Degree",
        "Sensors": len(gr_cover),
        "Ratio to OPT": len(gr_cover) / opt_size if opt_size else 1.0,
        "Runtime (ms)": t_gr * 1000.0,
        "Theoretical Bound": "O(log n) worst-case factor",
        "Status": "Valid Cover",
    })

    ap_cover, t_ap = _time_solver(approx_matching)
    assert is_cover(E, ap_cover)
    covers["2-Approximation"] = sorted(ap_cover)
    rows.append({
        "Algorithm": "2-Approximation",
        "Sensors": len(ap_cover),
        "Ratio to OPT": len(ap_cover) / opt_size if opt_size else 1.0,
        "Runtime (ms)": t_ap * 1000.0,
        "Theoretical Bound": "≤ 2.00x OPT guaranteed",
        "Status": "Valid Cover",
    })

    ls_cover, t_ls = _time_solver(local_search)
    assert is_cover(E, ls_cover)
    covers["Local Search"] = sorted(ls_cover)
    rows.append({
        "Algorithm": "Local Search",
        "Sensors": len(ls_cover),
        "Ratio to OPT": len(ls_cover) / opt_size if opt_size else 1.0,
        "Runtime (ms)": t_ls * 1000.0,
        "Theoretical Bound": "≤ Greedy cover size",
        "Status": "Valid Cover",
    })

    return rows, covers, opt_size, ex_done


def make_comparison_charts(rows, opt_size):
    """Build clean side-by-side matplotlib charts for sensor count and runtime."""
    df_plot = pd.DataFrame(rows)
    algos = df_plot["Algorithm"].tolist()[::-1]
    sensors = df_plot["Sensors"].tolist()[::-1]
    runtimes = df_plot["Runtime (ms)"].tolist()[::-1]

    colors = []
    for a in algos:
        if "ILP" in a or "Exact" in a:
            colors.append("#2563EB")
        elif "2-Approximation" in a:
            colors.append("#EF4444")
        else:
            colors.append("#10B981")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.2))
    fig.patch.set_facecolor("white")

    bars1 = ax1.barh(algos, sensors, color=colors, edgecolor="#1E293B", linewidth=0.7, height=0.58)
    ax1.axvline(opt_size, color="#1D4ED8", linestyle="--", linewidth=1.6, label=f"OPT = {opt_size}")
    ax1.axvline(2 * opt_size, color="#DC2626", linestyle=":", linewidth=1.6, label=f"2×OPT = {2 * opt_size}")
    ax1.set_title("Sensors Placed (Lower is Better)", fontsize=12, fontweight="bold", color="#0F172A")
    ax1.set_xlabel("Number of Sensors", fontsize=10, color="#334155")
    ax1.set_xlim(0, max(max(sensors), 2 * opt_size) * 1.18)
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    ax1.legend(loc="lower right", fontsize=9, frameon=True)
    for bar, s in zip(bars1, sensors):
        ratio = s / opt_size if opt_size else 1.0
        ax1.text(
            bar.get_width() + max(sensors) * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{s} ({ratio:.2f}x)",
            va="center",
            fontsize=9,
            fontweight="bold",
            color="#0F172A",
        )

    bars2 = ax2.barh(algos, runtimes, color=colors, edgecolor="#1E293B", linewidth=0.7, height=0.58)
    ax2.set_title("Execution Runtime (ms)", fontsize=12, fontweight="bold", color="#0F172A")
    ax2.set_xlabel("Time (milliseconds)", fontsize=10, color="#334155")
    max_rt = max(runtimes) if max(runtimes) > 0 else 1.0
    ax2.set_xlim(0, max_rt * 1.25)
    ax2.grid(axis="x", linestyle="--", alpha=0.35)
    for bar, rt in zip(bars2, runtimes):
        ax2.text(
            bar.get_width() + max_rt * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{rt:.2f} ms",
            va="center",
            fontsize=9,
            fontweight="bold",
            color="#0F172A",
        )

    for ax in (ax1, ax2):
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.tick_params(colors="#1E293B")

    fig.tight_layout(pad=1.5)
    return fig


# --- Header ---
st.markdown(
    """
    <div class="header-wrap">
      <div class="main-title">🛡️ Optimal Security Sensor Placement & Attacker Isolation</div>
      <div class="sub-title">
        Design and Analysis of Algorithms (DAA) Course Project
        &nbsp; <span class="live-pill"><span class="live-dot"></span>Live Interactive Solvers</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📍 1. Sensor Placement (Campus)",
    "✂️ 2. Attacker Isolation (Min-Cut)",
    "⚡ 3. Compare Solvers",
    "📊 4. Research Results & Findings",
    "🧠 5. Pruning, Costs & Graph Duality",
])

# ==============================================================================
# TAB 1: SENSOR PLACEMENT (CAMPUS NETWORK)
# ==============================================================================
with tab1:
    edges, name_to_id, capacities = build_campus_network()
    id_to_name = {v: k for k, v in name_to_id.items()}

    col1, col2 = st.columns([1, 2], gap="large")

    with col1:
        st.subheader("Configuration")
        solver_name = st.selectbox(
            "Select Placement Solver:",
            [
                "2-Approximation (Maximal Matching)",
                "Greedy Degree Heuristic",
                "Exact Branch-and-Bound",
                "Integer Linear Programming (ILP)",
                "Local Search (Greedy + 2-for-1 Swaps)",
            ],
            index=0,
            help="Choose the algorithm to compute the sensor placement.",
        )

        constraint_mode = st.radio(
            "Sensor Placement Policy:",
            [
                "Realistic (Internet forbidden: Gateway cannot host sensors)",
                "Unrestricted (Sensors permitted on any machine including Internet)",
            ],
            index=0,
            help="In real networks, external nodes outside enterprise control cannot be instrumented.",
        )

        is_forbidden = "Realistic" in constraint_mode
        forbidden_set = {name_to_id[name] for name in FORBIDDEN_SENSORS} if is_forbidden else set()

        solver_fn_map = {
            "2-Approximation (Maximal Matching)": approx_matching,
            "Greedy Degree Heuristic": greedy_degree,
            "Exact Branch-and-Bound": lambda links: exact_branch_and_bound(links, time_limit=15.0)[0],
            "Integer Linear Programming (ILP)": ilp,
            "Local Search (Greedy + 2-for-1 Swaps)": local_search,
        }
        chosen_solver = solver_fn_map[solver_name]

        t0 = time.perf_counter()
        cover = cover_without(edges, forbidden_set, chosen_solver)
        elapsed = time.perf_counter() - t0
        opt_cover = cover_without(edges, forbidden_set, ilp)
        opt_size = len(opt_cover)
        cover_size = len(cover)
        approx_ratio = cover_size / opt_size if opt_size > 0 else 1.0

        forced_nodes = set()
        if is_forbidden:
            forced_nodes, _ = force_neighbours(edges, forbidden_set)

        st.markdown("---")
        st.subheader("Placement Metrics")
        mcol1, mcol2, mcol3 = st.columns(3)
        mcol1.metric("Sensors Placed", cover_size)
        mcol2.metric("Optimal Sensors (OPT)", opt_size)
        mcol3.metric("Ratio (|C| / OPT)", f"{approx_ratio:.2f}x")

        st.caption(f"Solver computed solution in **{elapsed * 1000:.2f} ms**.")

        st.markdown("---")
        st.markdown("<b>Instrumented Machines:</b>", unsafe_allow_html=True)
        badges_html = []
        for v in sorted(cover):
            name = id_to_name[v]
            if v in forced_nodes:
                badges_html.append(f'<span class="badge badge-forced">🔒 {name} (forced)</span>')
            else:
                badges_html.append(f'<span class="badge badge-sensor">🛡️ {name}</span>')
        st.markdown("".join(badges_html), unsafe_allow_html=True)

        if is_forbidden:
            st.markdown(
                '<div style="margin-top: 0.6rem; font-size: 0.85rem; opacity: 0.82;">'
                '<span class="badge badge-forbidden">internet</span> is external and forbidden from hosting internal sensors. '
                'Its links force firewalls into the cover.'
                '</div>',
                unsafe_allow_html=True,
            )

        with st.expander("📋 Compare All 5 Solvers on Campus Network"):
            campus_rows = []
            for s_label, s_fn in solver_fn_map.items():
                c_s = cover_without(edges, forbidden_set, s_fn)
                campus_rows.append({
                    "Solver": s_label,
                    "Sensors": len(c_s),
                    "Ratio": f"{len(c_s) / opt_size:.2f}x",
                })
            st.dataframe(pd.DataFrame(campus_rows), width="stretch", hide_index=True)

    with col2:
        vis_head, vis_toggle = st.columns([2, 1])
        with vis_head:
            st.subheader("Campus Network Topology & Sensor Visualization")
        with vis_toggle:
            tab1_style = st.radio(
                "View Style:",
                ["Animated Live", "Static Figure"],
                index=0,
                horizontal=True,
                key="tab1_vis_style",
            )

        if tab1_style == "Animated Live":
            render_sensor_canvas(
                edges=edges,
                sensors=cover,
                forced=forced_nodes,
                forbidden=forbidden_set,
                labels=id_to_name,
                title=f"Campus Sensor Placement — {solver_name} ({cover_size} / {opt_size} OPT)",
            )
            st.caption("Hover over any machine to inspect its sensor role and link count. Expanding red/amber rings show active sensor coverage.")
        else:
            fig = draw(
                edges,
                sensors=cover,
                labels=id_to_name,
                path=None,
                return_fig=True,
                title=f"Campus Sensor Placement — {solver_name} ({cover_size} sensors)",
                show_legend=True,
            )
            st.pyplot(fig, width="stretch")
            plt.close(fig)
            st.caption("Red nodes represent instrumented machines hosting sensors; blue nodes are monitored endpoints.")

# ==============================================================================
# TAB 2: ATTACKER ISOLATION (MIN-CUT)
# ==============================================================================
with tab2:
    edges, name_to_id, capacities = build_campus_network()
    id_to_name = {v: k for k, v in name_to_id.items()}

    col1, col2 = st.columns([1, 2.1], gap="large")

    with col1:
        st.subheader("Incident Response Scenario")
        available_nodes = sorted(name_to_id.keys())

        compromised_name = st.selectbox(
            "Compromised Machine (Attacker Origin):",
            available_nodes,
            index=available_nodes.index("workstation-01") if "workstation-01" in available_nodes else 0,
            help="Select the infected machine where malicious traffic originates.",
        )

        target_candidates = ["database", "app-server", "file-server"]
        target_name = st.selectbox(
            "Critical Asset to Protect (Target):",
            target_candidates,
            index=0,
            help="Select the crown-jewel server that must remain safe from the attacker.",
        )

        if compromised_name == target_name:
            st.error("Compromised machine and protected asset cannot be the same machine!")
        else:
            source_id = name_to_id[compromised_name]
            target_id = name_to_id[target_name]

            trace = []
            flow_value, cut = min_cut(edges, source_id, target_id, capacities, trace=trace)
            cut_cost = sum(capacities.get(edge, capacities.get((edge[1], edge[0]), 0)) for edge in cut)

            unit_capacities = {edge: 1 for edge in edges}
            disjoint_paths, _ = min_cut(edges, source_id, target_id, unit_capacities)

            remaining_graph = nx.Graph()
            remaining_graph.add_nodes_from(name_to_id.values())
            cut_frozensets = {frozenset((u, v)) for u, v in cut}
            remaining_graph.add_edges_from(
                e for e in edges if frozenset(e) not in cut_frozensets
            )
            attacker_zone = nx.node_connected_component(remaining_graph, source_id)
            safe_zone = set(name_to_id.values()) - attacker_zone

            st.markdown("---")
            st.subheader("Containment Metrics")
            mcol1, mcol2, mcol3 = st.columns(3)
            mcol1.metric("Min Cut Cost", f"{cut_cost}")
            mcol2.metric("Links to Sever", len(cut))
            mcol3.metric("Disjoint Attack Paths", disjoint_paths)

            st.markdown("---")
            st.markdown("<b>Network Partition (Attacker vs. Normal):</b>", unsafe_allow_html=True)
            zone_html = (
                f'<span class="badge badge-attacker">💀 Attacker: {compromised_name}</span>'
                f'<span class="badge badge-compromised">⚠️ Compromised Reach: {len(attacker_zone) - 1} other node(s)</span><br>'
                f'<span class="badge badge-target">🛡️ Protected Target: {target_name}</span>'
                f'<span class="badge badge-safe">🔵 Safe / Normal Zone: {len(safe_zone)} node(s)</span>'
            )
            st.markdown(zone_html, unsafe_allow_html=True)

            st.markdown("---")
            st.markdown(f"<b>Optimal Severing Plan ({len(cut)} links to cut):</b>", unsafe_allow_html=True)

            if cut:
                cut_data = []
                for u, v in cut:
                    c = capacities.get((u, v), capacities.get((v, u), 1))
                    cut_data.append({
                        "Link Endpoint A": id_to_name[u],
                        "Link Endpoint B": id_to_name[v],
                        "Severance Cost": c,
                    })
                st.dataframe(pd.DataFrame(cut_data), width="stretch", hide_index=True)
            else:
                st.info("Source and target are already disconnected.")

    with col2:
        vis_head2, vis_toggle2 = st.columns([2, 1])
        with vis_head2:
            st.subheader("Attacker Isolation Cut Visualization")
        with vis_toggle2:
            tab2_style = st.radio(
                "View Style:",
                ["Animated Live", "Static Figure"],
                index=0,
                horizontal=True,
                key="tab2_vis_style",
            )

        if compromised_name != target_name:
            if tab2_style == "Animated Live":
                render_isolation_canvas(
                    edges=edges,
                    capacities=capacities,
                    cut=cut,
                    trace=trace,
                    source_id=source_id,
                    target_id=target_id,
                    attacker_zone=attacker_zone,
                    labels=id_to_name,
                    cut_cost=cut_cost,
                )
                st.caption(
                    "Use the canvas buttons to toggle between live attack flow (Edmonds-Karp augmenting paths) "
                    "and post-cut isolation showing Attacker (red), Compromised reach (amber), Safe/Normal machines (blue), and Target (green)."
                )
            else:
                fig = draw(
                    edges,
                    cut=cut,
                    labels=id_to_name,
                    path=None,
                    return_fig=True,
                    title=f"Attacker Isolation: {compromised_name} ➔ {target_name} (Cut Cost = {cut_cost})",
                    show_legend=True,
                )
                st.pyplot(fig, width="stretch")
                plt.close(fig)
                st.caption("Dashed red links represent the minimum cut: severing these cheapest links guarantees zero reachability to the target.")

            if trace:
                with st.expander(f"🔍 Edmonds-Karp Attack Routes Discovered ({len(trace)} augmenting path(s))"):
                    trace_rows = [
                        {
                            "Step": idx + 1,
                            "Attack Path": " ➔ ".join(id_to_name[v] for v in step["path"]),
                            "Bottleneck Capacity": step["bottleneck"],
                            "Cumulative Flow": step["flow"],
                        }
                        for idx, step in enumerate(trace)
                    ]
                    st.dataframe(pd.DataFrame(trace_rows), width="stretch", hide_index=True)

# ==============================================================================
# TAB 3: COMPARE SOLVERS
# ==============================================================================
with tab3:
    if "tab3_run_nonce" not in st.session_state:
        st.session_state.tab3_run_nonce = 0

    col_ctrl, col_main = st.columns([1, 2.3], gap="large")

    with col_ctrl:
        st.subheader("1. Select Topology")
        graph_type = st.radio(
            "Topology Source:",
            ["Synthetic Network Model", "Real Network Topology (Internet Topology Zoo)"],
            index=0,
        )

        if graph_type == "Synthetic Network Model":
            family = st.selectbox(
                "Graph Family:",
                [
                    "Hub-Heavy (Preferential Attachment)",
                    "Random (Erdős-Rényi, avg degree ~8)",
                    "2D Grid Mesh",
                ],
                index=0,
            )
            node_size = st.select_slider(
                "Network Size (Vertices):",
                options=[16, 20, 36, 40, 64, 80, 100, 120, 144, 160],
                value=40,
            )
            seed = st.number_input(
                "Random Seed:",
                min_value=1,
                max_value=999,
                value=42,
                step=1,
                disabled=("2D Grid" in family),
            )
        else:
            topo_choice = st.selectbox(
                "Real Network (from TopoHub):",
                TOPOHUB_KEYS,
                index=1,
                format_func=lambda k: f"{k.split('/')[-1]} ({k})",
            )

        exact_timeout = st.slider(
            "Exact Search Timeout (seconds):",
            min_value=1.0,
            max_value=30.0,
            value=10.0,
            step=1.0,
            help="Branch-and-bound search stops if it exceeds this time limit.",
        )

        if st.button("🔄 Re-run & Refresh Timings", type="primary", width="stretch"):
            st.session_state.tab3_run_nonce += 1

    if graph_type == "Synthetic Network Model":
        if "Hub-Heavy" in family:
            E = preferential_attachment(node_size, seed=int(seed))
            graph_name = f"Hub-Heavy (n={node_size}, m=2, seed={seed})"
            graph_key = ("hub", node_size, int(seed))
        elif "Random" in family:
            E = erdos_renyi(node_size, 8.0 / node_size, seed=int(seed))
            graph_name = f"Erdős-Rényi Random (n={node_size}, avg deg ~8, seed={seed})"
            graph_key = ("random", node_size, int(seed))
        else:
            side = int(node_size ** 0.5)
            E = grid(side, side)
            graph_name = f"2D Grid ({side}×{side} = {side * side} nodes)"
            graph_key = ("grid", side)
    else:
        E = load_topohub(topo_choice)
        graph_name = f"Real Network: {topo_choice.split('/')[-1]}"
        graph_key = ("real", topo_choice)

    nodes_in_graph = sorted({v for e in E for v in e})
    total_vertices = len(nodes_in_graph)
    total_edges = len(E)

    rows, cover_dict, opt_size, ex_done = run_benchmark_cached(
        graph_key,
        tuple(sorted(E)),
        float(exact_timeout),
        st.session_state.tab3_run_nonce,
    )

    row_by_name = {r["Algorithm"]: r for r in rows}

    with col_main:
        st.subheader("2. Benchmark Metrics & Comparison")
        st.info(
            f"**Topology:** {graph_name}  |  **Active Nodes:** {total_vertices}  |  "
            f"**Links:** {total_edges}  |  **Avg Degree:** {(2 * total_edges / total_vertices) if total_vertices else 0:.2f}"
        )

        k1, k2, k3, k4 = st.columns(4)
        k1.metric(
            "Optimal (ILP)",
            f"{opt_size} sensors",
            f"{(opt_size / total_vertices * 100) if total_vertices else 0:.0f}% of nodes",
            delta_color="off",
        )
        gr_row = row_by_name["Greedy Degree"]
        k2.metric(
            "Greedy Degree",
            f"{gr_row['Sensors']} sensors",
            f"{gr_row['Ratio to OPT']:.2f}x OPT (+{gr_row['Sensors'] - opt_size})",
            delta_color="inverse" if gr_row["Sensors"] > opt_size else "off",
        )
        ap_row = row_by_name["2-Approximation"]
        k3.metric(
            "2-Approximation",
            f"{ap_row['Sensors']} sensors",
            f"{ap_row['Ratio to OPT']:.2f}x OPT (+{ap_row['Sensors'] - opt_size})",
            delta_color="inverse" if ap_row["Sensors"] > opt_size else "off",
        )
        ex_row = row_by_name["Exact Branch-and-Bound"]
        k4.metric(
            "Exact Search",
            f"{ex_row['Sensors']} sensors",
            "Proven Optimal" if ex_done else "Timed Out",
            delta_color="off" if ex_done else "inverse",
        )

        df_display = pd.DataFrame([
            {
                "Algorithm": r["Algorithm"],
                "Sensors": r["Sensors"],
                "Extra vs OPT": f"+{r['Sensors'] - opt_size}" if r["Sensors"] > opt_size else "0 (OPT)",
                "Ratio to OPT": f"{r['Ratio to OPT']:.2f}x",
                "Runtime (ms)": f"{r['Runtime (ms)']:.2f}",
                "Theoretical Bound": r["Theoretical Bound"],
                "Status": r["Status"],
            }
            for r in rows
        ])
        st.dataframe(df_display, width="stretch", hide_index=True)

        chart_fig = make_comparison_charts(rows, opt_size)
        st.pyplot(chart_fig, width="stretch")
        plt.close(chart_fig)

    st.markdown("---")
    st.subheader("3. Visual Sensor Placement Comparison on the Network")

    ctrl_a, ctrl_b, ctrl_c = st.columns([1.3, 1.35, 1.35])
    with ctrl_a:
        view_mode = st.radio(
            "Display Mode:",
            ["Animated Side-by-Side (Diff Highlight)", "Static Side-by-Side", "Single Solver View"],
            index=0,
        )
    solver_names = list(cover_dict.keys())
    with ctrl_b:
        left_solver = st.selectbox(
            "Left Graph (Reference):" if "Side-by-Side" in view_mode else "Solver to Visualize:",
            solver_names,
            index=0,
        )
    with ctrl_c:
        if "Side-by-Side" in view_mode:
            right_solver = st.selectbox(
                "Right Graph (Compare Against):",
                solver_names,
                index=solver_names.index("2-Approximation") if "2-Approximation" in solver_names else 2,
            )

    labels_map = {v: str(v) for v in nodes_in_graph}

    if "Side-by-Side" in view_mode:
        left_cover = set(cover_dict[left_solver])
        right_cover = set(cover_dict[right_solver])
        only_left = sorted(left_cover - right_cover)
        only_right = sorted(right_cover - left_cover)
        shared = sorted(left_cover & right_cover)

        gcol1, gcol2 = st.columns(2, gap="medium")
        if "Animated" in view_mode:
            with gcol1:
                render_sensor_canvas(
                    edges=E,
                    sensors=left_cover,
                    forced=set(),
                    forbidden=set(),
                    labels=labels_map,
                    title=f"{left_solver}: {len(left_cover)} / {total_vertices} sensors ({len(left_cover)/opt_size:.2f}x OPT)",
                    height=470,
                )
            with gcol2:
                render_sensor_canvas(
                    edges=E,
                    sensors=right_cover,
                    forced=set(),
                    forbidden=set(),
                    labels=labels_map,
                    title=f"{right_solver}: {len(right_cover)} / {total_vertices} sensors ({len(right_cover)/opt_size:.2f}x OPT)",
                    extra_sensors=set(only_right),
                    height=470,
                    show_diff_legend=True,
                )
        else:
            with gcol1:
                fig_l = draw(
                    E,
                    sensors=left_cover,
                    labels=labels_map,
                    path=None,
                    return_fig=True,
                    title=f"{left_solver}: {len(left_cover)} / {total_vertices} sensors ({len(left_cover)/opt_size:.2f}x OPT)",
                    show_legend=True,
                )
                st.pyplot(fig_l, width="stretch")
                plt.close(fig_l)

            with gcol2:
                fig_r = draw(
                    E,
                    sensors=right_cover,
                    labels=labels_map,
                    path=None,
                    return_fig=True,
                    title=f"{right_solver}: {len(right_cover)} / {total_vertices} sensors ({len(right_cover)/opt_size:.2f}x OPT)",
                    show_legend=True,
                )
                st.pyplot(fig_r, width="stretch")
                plt.close(fig_r)

        if left_cover == right_cover:
            st.markdown(
                f'<div class="diff-callout"><b>Identical Placements:</b> Both <b>{left_solver}</b> and '
                f'<b>{right_solver}</b> placed the exact same <b>{len(left_cover)}</b> sensors on this topology. '
                f'Compare against <b>2-Approximation</b> (or switch to a Random/Grid topology) to see diverging sensor placements.</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div class="diff-callout">'
                f'<b>Placement Difference Summary:</b> Both solvers share <b>{len(shared)}</b> sensor nodes. '
                f'<b>{left_solver}</b> uniquely picks <b>{len(only_left)}</b> node(s) <code>{only_left}</code>, while '
                f'<b>{right_solver}</b> uniquely picks <b>{len(only_right)}</b> amber-highlighted node(s) <code>{only_right}</code> '
                f'(net difference: <b>{len(right_cover) - len(left_cover):+d} sensors</b>).'
                f'</div>',
                unsafe_allow_html=True,
            )
    else:
        chosen_cover = set(cover_dict[left_solver])
        render_sensor_canvas(
            edges=E,
            sensors=chosen_cover,
            forced=set(),
            forbidden=set(),
            labels=labels_map,
            title=f"{graph_name} — {left_solver} ({len(chosen_cover)} / {total_vertices} sensors)",
            height=520,
        )
        st.caption(f"Selected sensor node IDs ({len(chosen_cover)} total): {sorted(chosen_cover)}")

# ==============================================================================
# TAB 4: RESEARCH RESULTS & FINDINGS
# ==============================================================================
with tab4:
    figures_dir = REPO_ROOT / "figures"

    result_items = [
        {
            "filename": "approx_ratio.png",
            "title": "Empirical Approximation Ratios across Network Families",
            "caption": "Empirical approximation ratios of Greedy and 2-Approximation across network topologies, demonstrating that Greedy consistently outperforms the 2-approximation guarantee.",
        },
        {
            "filename": "greedy_counterexample.png",
            "title": "Greedy Degree Counterexample Graph",
            "caption": "The smallest counterexample graph (a 7-node tree) proving that the greedy degree heuristic can fail to find the optimal vertex cover regardless of tie-breaking.",
        },
        {
            "filename": "exact_search_wall.png",
            "title": "Computational Scaling Wall for Exact Branch-and-Bound",
            "caption": "Runtime scaling showing how exact branch-and-bound hits an exponential wall at 160 nodes on dense random graphs while scaling easily on hub-heavy networks.",
        },
        {
            "filename": "pruning_ablation.png",
            "title": "Branch-and-Bound Pruning Ablation Study",
            "caption": "Ablation study showing how the degree-1 reduction rule and lower-bound pruning reduce search tree nodes by multiple orders of magnitude.",
        },
        {
            "filename": "ilp_runtime.png",
            "title": "ILP (PuLP/CBC) Solver Runtime Across Topologies",
            "caption": "Integer Linear Programming runtime across network families, highlighting rapid solves on structured topologies and exponential growth on dense random graphs.",
        },
        {
            "filename": "weighted.png",
            "title": "Weighted Cost Optimization vs. Minimum Size",
            "caption": "Cost reduction achieved by direct price-weighted ILP optimization compared to finding the cheapest cover among minimum-cardinality covers.",
        },
        {
            "filename": "campus_sensor_placement.png",
            "title": "Realistic Campus Sensor Placement",
            "caption": "Optimal sensor placement on the 24-machine campus network under the realistic constraint of a forbidden untrusted external Internet gateway.",
        },
        {
            "filename": "campus_min_cut.png",
            "title": "Campus Attacker Isolation Min-Cut",
            "caption": "Attacker isolation min-cut on the campus network illustrating the minimum-cost links to sever to protect the crown-jewel database.",
        },
    ]

    for i in range(0, len(result_items), 2):
        col_a, col_b = st.columns(2, gap="large")

        item_a = result_items[i]
        with col_a:
            img_path = figures_dir / item_a["filename"]
            st.markdown(f"#### {item_a['title']}")
            if img_path.exists():
                st.image(str(img_path), width="stretch")
            else:
                st.warning(f"Figure file {item_a['filename']} not found in figures directory.")
            st.caption(f"**Caption:** {item_a['caption']}")
            st.markdown("---")

        if i + 1 < len(result_items):
            item_b = result_items[i + 1]
            with col_b:
                img_path = figures_dir / item_b["filename"]
                st.markdown(f"#### {item_b['title']}")
                if img_path.exists():
                    st.image(str(img_path), width="stretch")
                else:
                    st.warning(f"Figure file {item_b['filename']} not found in figures directory.")
                st.caption(f"**Caption:** {item_b['caption']}")
                st.markdown("---")

    with st.expander("📋 Inspect Saved Benchmark Datasets (results.csv & weighted_results.csv)"):
        results_csv = REPO_ROOT / "results.csv"
        weighted_csv = REPO_ROOT / "weighted_results.csv"
        if results_csv.exists():
            st.markdown("**Main Benchmark (`results.csv`):**")
            st.dataframe(pd.read_csv(results_csv), width="stretch", hide_index=True)
        if weighted_csv.exists():
            st.markdown("**Weighted Sensor Cost Benchmark (`weighted_results.csv`):**")
            st.dataframe(pd.read_csv(weighted_csv), width="stretch", hide_index=True)

# ==============================================================================
# TAB 5: PRUNING, WEIGHTED COSTS & GRAPH DUALITY
# ==============================================================================
with tab5:
    t5_col1, t5_col2 = st.columns(2, gap="large")

    # 1. Exact Search Pruning Ablation & Search Tree
    with t5_col1:
        st.subheader("🌳 1. Exact Search Pruning (Branch-and-Bound)")
        p_deg1 = st.checkbox("Enable Degree-1 Reduction Rule", value=True)
        p_bound = st.checkbox("Enable Lower-Bound Pruning", value=True)

        stats_on, trace_on = {}, []
        exact_branch_and_bound(
            TREE_DEMO_EDGES,
            use_degree1=p_deg1,
            use_bound=p_bound,
            stats=stats_on,
            trace=trace_on,
        )
        stats_off = {}
        exact_branch_and_bound(
            TREE_DEMO_EDGES,
            use_degree1=False,
            use_bound=False,
            stats=stats_off,
        )

        sc1, sc2, sc3 = st.columns(3)
        sc1.metric("Search Nodes", stats_on["nodes"], f"vs {stats_off['nodes']} unpruned", delta_color="off")
        sc2.metric("Degree-1 Reductions", stats_on["degree1_reductions"])
        sc3.metric("Bound Prunes", stats_on["bound_prunes"])

        with st.expander("View Generated Search Tree Trace", expanded=True):
            st.code(tree_text(trace_on), language="text")

    # 2. Weighted Sensor Costs
    with t5_col2:
        st.subheader("💰 2. Weighted Sensor Costs")
        w_fam = st.radio("Network Family:", ["Hub-Heavy", "Random (avg deg ~8)"], horizontal=True, key="w_fam")
        w_n = st.select_slider("Graph Size:", options=[20, 30, 40, 60], value=30, key="w_n")
        w_seed = st.number_input("Seed:", min_value=1, max_value=100, value=1, step=1, key="w_seed")

        E_w = preferential_attachment(w_n, seed=int(w_seed)) if w_fam == "Hub-Heavy" else erdos_renyi(w_n, 8.0 / w_n, seed=int(w_seed))
        cost_map = make_costs(E_w)
        c_smallest = cheapest_smallest_cover(E_w, cost_map)
        c_weighted = ilp(E_w, cost_map)
        c_wgreedy = weighted_greedy(E_w, cost_map)

        cost_a = total_cost(c_smallest, cost_map)
        cost_b = total_cost(c_weighted, cost_map)
        cost_c = total_cost(c_wgreedy, cost_map)
        saving_pct = ((cost_a - cost_b) / cost_a * 100.0) if cost_a else 0.0

        wc1, wc2, wc3 = st.columns(3)
        wc1.metric("Cheapest Smallest", f"{cost_a} cost", f"{len(c_smallest)} sensors", delta_color="off")
        wc2.metric("Weighted ILP (OPT)", f"{cost_b} cost", f"-{saving_pct:.1f}% saved ({len(c_weighted)} sensors)")
        wc3.metric("Weighted Greedy", f"{cost_c} cost", f"{len(c_wgreedy)} sensors", delta_color="off")

        w_df = pd.DataFrame([
            {"Strategy": "Cheapest Smallest Cover (ignores price first)", "Sensors": len(c_smallest), "Total Cost": cost_a},
            {"Strategy": "Weighted ILP (direct price optimum)", "Sensors": len(c_weighted), "Total Cost": cost_b},
            {"Strategy": "Weighted Greedy (links / cost ratio)", "Sensors": len(c_wgreedy), "Total Cost": cost_c},
        ])
        st.dataframe(w_df, width="stretch", hide_index=True)

    # 3. Vertex Cover, Independent Set & Clique Duality
    st.markdown("---")
    st.subheader("🔗 3. Vertex Cover, Independent Set & Clique Duality")

    np_col1, np_col2 = st.columns([1, 2], gap="large")
    with np_col1:
        np_n = st.slider("Test Graph Vertices (n):", min_value=6, max_value=24, value=12, step=2)
        np_p = st.slider("Edge Probability (p):", min_value=0.2, max_value=0.8, value=0.45, step=0.05)
        np_seed = st.number_input("Seed:", min_value=1, max_value=100, value=7, step=1, key="np_seed")

        E_np = erdos_renyi(np_n, np_p, seed=int(np_seed))
        nodes_np = list(range(np_n))
        vc_set = min_vertex_cover(E_np, nodes_np)
        is_set = max_independent_set(E_np, nodes_np)
        clq_set = max_clique(E_np, nodes_np)

    with np_col2:
        nc1, nc2, nc3, nc4 = st.columns(4)
        nc1.metric("Vertices |V|", np_n)
        nc2.metric("Min Vertex Cover", len(vc_set))
        nc3.metric("Max Independent Set", len(is_set))
        nc4.metric("Max Clique", len(clq_set))

        st.success(
            f"|Min Vertex Cover| ({len(vc_set)}) + |Max Independent Set| ({len(is_set)}) = "
            f"**{len(vc_set) + len(is_set)}** == |V| (**{np_n}**)"
        )
        st.markdown(
            f"- **Min Vertex Cover:** `{sorted(vc_set)}`  \n"
            f"- **Max Independent Set:** `{sorted(is_set)}`  \n"
            f"- **Max Clique:** `{sorted(clq_set)}`"
        )
