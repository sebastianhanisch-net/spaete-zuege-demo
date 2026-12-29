"""Diagramm: Knoten bis zu fester Tiefe mit und ohne Kürzung (Achsen gesperrt)."""

from __future__ import annotations

import plotly.graph_objects as go

MIT = "#1f6fb2"
OHNE = "#c0392b"


def knoten_je_tiefe(zeilen: list[dict]) -> go.Figure:
    """Zusammengezählte Knoten über die Teststellungen, logarithmisch: je Tiefe ohne und mit Kürzung."""
    tiefen = [z["tiefe"] for z in zeilen]
    fig = go.Figure()
    for name, feld, farbe, strich in (("ohne Kürzung", "ohne", OHNE, "solid"), ("mit Kürzung", "mit", MIT, "dash")):
        fig.add_trace(go.Scatter(x=tiefen, y=[z[feld] for z in zeilen], mode="lines+markers", name=name, line=dict(color=farbe, dash=strich),
                                 marker=dict(size=9), hovertemplate="Tiefe %{x}: %{y:,.0f} Knoten<extra>" + name + "</extra>"))
    fig.update_layout(height=300, margin=dict(l=8, r=8, t=8, b=8), separators=",.", legend=dict(orientation="h", y=1.18))
    fig.update_xaxes(title="Suchtiefe (Halbzüge)", fixedrange=True, dtick=1)
    fig.update_yaxes(title="Knoten (logarithmisch)", type="log", fixedrange=True, dtick=1)
    return fig
