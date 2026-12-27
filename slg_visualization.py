"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import slg_constants as C

SIDE = 10                 # 100 Regale als Raster 10 x 10


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.2), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def article_list(articles: list, limit: int = 6) -> str:
    shown = ", ".join(str(a + 1) for a in articles[:limit])
    return shown + (f" und {len(articles) - limit} weitere" if len(articles) > limit else "")


def build_grid(n_racks: int, positions: dict):
    """Raster aller Regale; `positions`: {Regal: (erfüllte Positionen, Artikel)} für die Regale, die fahren."""
    xs = [r % SIDE for r in range(n_racks)]
    ys = [r // SIDE for r in range(n_racks)]
    colors, texts, hovers = [], [], []
    for r in range(n_racks):
        if r in positions:
            count, articles = positions[r]
            colors.append(C.COLOR_CHOSEN)
            texts.append(str(count))
            hovers.append(f"Regal {r + 1} fährt: {count} Position{'en' if count != 1 else ''}<br>Artikel {article_list(articles)}")
        else:
            colors.append(C.COLOR_IDLE)
            texts.append("")
            hovers.append(f"Regal {r + 1} bleibt stehen")
    fig = go.Figure(go.Scatter(x=xs, y=ys, mode="markers+text", text=texts, textfont=dict(color="#ffffff", size=12),
                               marker=dict(symbol="square", size=19, color=colors), customdata=hovers,
                               hovertemplate="%{customdata}<extra></extra>"))
    fig.update_xaxes(visible=False, range=[-0.7, SIDE - 0.3])
    fig.update_yaxes(visible=False, range=[(n_racks - 1) // SIDE + 0.7, -0.7])
    return _base(fig, height=330)


def build_bars(labels: list, values: list, colors: list, ytitle: str):
    fig = go.Figure(go.Bar(x=labels, y=values, marker_color=colors, text=[f"{v:.1f}".replace(".", ",") for v in values],
                           textposition="outside", cliponaxis=False, hovertemplate="%{x}: %{y:.2f}<extra></extra>"))
    fig.update_yaxes(title_text=ytitle, range=[0, max(values) * 1.18])
    return _base(fig)


def build_load(visits: dict, rounds: int):
    """Je Einräumart: wie oft jedes Regal gebraucht wird, vom gefragtesten zum seltensten."""
    colors = {"zufall": C.COLOR_BASE, "bestseller": C.COLOR_WARN, "verlauf": C.COLOR_CHOSEN}
    fig = go.Figure()
    for kind, counts in visits.items():
        shares = [100 * v / rounds for v in sorted(counts, reverse=True)]
        fig.add_trace(go.Scatter(x=list(range(1, len(shares) + 1)), y=shares, mode="lines", name=C.LAYOUT_NAMES[kind],
                                 line=dict(color=colors[kind], width=3), hovertemplate="Rang %{x}: %{y:.0f} %<extra></extra>"))
    fig.update_xaxes(title_text="Regale, vom gefragtesten zum seltensten")
    fig.update_yaxes(title_text="in so viel % der Durchgänge gebraucht", range=[0, 105])
    return _base(fig)


def build_sweep(rows: list):
    xs = [str(r["b"]) for r in rows]
    fig = go.Figure()
    for key, name, color, dash in (("einzeln", "ein Regal je Artikel", C.COLOR_BASE, "dot"),
                                   ("basis", "ein Platz je Artikel, zufällig", C.COLOR_ALT, "solid"),
                                   ("wahl", "Ihre Einstellung", C.COLOR_CHOSEN, "solid")):
        fig.add_trace(go.Scatter(x=xs, y=[r[key] for r in rows], mode="lines+markers", name=name, line=dict(color=color, width=3, dash=dash),
                                 hovertemplate="%{x} Bestellungen: %{y:.1f}<extra></extra>"))
    fig.update_xaxes(title_text="Gleichzeitig wartende Bestellungen", type="category")
    fig.update_yaxes(title_text="Regalfahrten", rangemode="tozero")
    return _base(fig, height=380)
