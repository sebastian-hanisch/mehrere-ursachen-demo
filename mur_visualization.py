"""Plotly-Abbildungen (alle Achsen gesperrt) und die Wirkungsgraphen als DOT für st.graphviz_chart."""

import plotly.graph_objects as go

import mur_causality as CA
import mur_constants as C
import mur_evaluation as ev

BAR_LABELS = {"butfor": "But-for (0/1)", "grad": "Verantwortungsgrad", "shapley": "Shapley", "banzhaf": "Banzhaf (roh)"}


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=340):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.22), plot_bgcolor="rgba(0,0,0,0)", separators=",.",
                      barmode="group")
    return lock_axes(fig)


def build_measures(cm, values, mark: int):
    """Vier Maße je Ursache nebeneinander; die markierte Ursache ist hinterlegt."""
    names = list(cm.names)
    fig = go.Figure()
    for key, label in BAR_LABELS.items():
        ys = [float(v) for v in values[key]]
        texts = [ev.frac(v) for v in values[key]]
        fig.add_trace(go.Bar(x=names, y=ys, name=label, marker_color=C.COLORS[key], customdata=texts,
                             hovertemplate="%{x}: " + label + " = %{customdata}<extra></extra>"))
    if 0 <= mark < len(names):
        fig.add_vrect(x0=mark - 0.5, x1=mark + 0.5, fillcolor="rgba(128,128,128,0.15)", line_width=0, layer="below")
    fig.update_xaxes(type="category", title_text="Ursache (grau hinterlegt: markierte)")
    fig.update_yaxes(range=[0, 1.05], title_text="Wert")
    return _base(fig)


def build_population(view):
    """Je Ursache: Fall-Shapley im Fall „alle da“, gemittelt und einzeln entfernt."""
    names = ["A", "B", "C"][:view.n]
    series = [("Fall-Shapley, Fall ‚alle da‘", view.all_case, "#9c755f"), ("gemittelt, alle Fälle mit Y", view.result.averaged, "#4c78a8"),
              ("einzeln entfernt, alle Fälle mit Y", view.result.single, "#e08a2c")]
    fig = go.Figure()
    for label, vals, color in series:
        texts = [ev.pct(v) for v in vals]
        fig.add_trace(go.Bar(x=names, y=[float(100 * v) for v in vals], name=label, marker_color=color, text=texts, textposition="outside",
                             hovertemplate="%{x}: " + label + " = %{text}<extra></extra>"))
    top = max(float(100 * v) for _, vals, _ in series for v in vals)
    fig.update_xaxes(type="category", title_text="Ursache")
    fig.update_yaxes(range=[0, top * 1.18 + 1], title_text="Anteil in %")
    return _base(fig, 380)


def dot_graph(story: str, form: str, labels: dict, throws: dict, dark: bool = False) -> str:
    """Wirkungsgraph als DOT; hemmende Kanten gestrichelt und mit „nicht“ beschriftet. `throws`: Werfer -> 0/1."""
    ink = "#dddddd" if dark else "#222222"
    lines = ["digraph G {", 'rankdir=LR; bgcolor="transparent";',
             f'node [shape=box, style="rounded", fontname="Helvetica", fontsize=11, color="{ink}", fontcolor="{ink}"];',
             f'edge [color="{ink}", fontcolor="{ink}", fontname="Helvetica", fontsize=10];']
    used = []
    for a, b in CA.EDGES[(story, form == "fein")]:
        for node in (a, b):
            if node not in used:
                used.append(node)
    for node in used:
        label = labels[node]
        if node in throws:
            label += " (ja)" if throws[node] else " (nein)"
        lines.append(f'"{node}" [label="{label}"];')
    for a, b in CA.EDGES[(story, form == "fein")]:
        extra = ' [style=dashed, label="nicht"]' if (a, b) in CA.INHIBITING else ""
        lines.append(f'"{a}" -> "{b}"{extra};')
    lines.append("}")
    return "\n".join(lines)
