"""Funciones de visualización reutilizables (matplotlib/seaborn)."""
from __future__ import annotations

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
import seaborn as sns

from .data import FIGURES, SEED

PALETA = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
GRIS = "#b0b0b0"
COLOR_DEP = {"Matemáticas": PALETA[0], "Computación": PALETA[1], "Desarrollo Humano": PALETA[2]}
COLOR_EST = {"grado": PALETA[7], "betweenness": PALETA[6], "betweenness_pond": PALETA[3], "aleatorio": "#666666"}
ETIQ_EST = {"aleatorio": "Aleatorio", "grado": "Grado", "betweenness": "Betweenness",
            "betweenness_pond": "Betweenness ponderada"}
SEQ = "Blues"


def estilo():
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 160, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.grid.axis": "y", "grid.color": "#e6e6e6",
                         "axes.titleweight": "bold", "font.size": 10})


def guardar(fig, nombre: str):
    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / f"{nombre}.png", bbox_inches="tight", facecolor="white")


def colores_grupo(valores: pd.Series, max_colores: int = 8) -> dict:
    """Asigna colores en orden fijo por tamaño de grupo; grupos de tamaño 1 o más allá del 8.º → gris."""
    tam = valores.value_counts()
    cmap = {}
    i = 0
    for g, n in tam.items():
        if n > 1 and i < max_colores:
            cmap[g] = PALETA[i]; i += 1
        else:
            cmap[g] = GRIS
    return cmap


def layout(G: nx.Graph):
    """Spring layout de la parte conectada; los nodos aislados se alinean en una fila inferior."""
    aislados = sorted(n for n in G.nodes() if G.degree(n) == 0)
    H = G.subgraph([n for n in G.nodes() if n not in aislados])
    pos = nx.spring_layout(H, weight="weight", seed=SEED, k=1.6 / np.sqrt(max(H.number_of_nodes(), 1)), iterations=300)
    if aislados:
        xs = np.linspace(-0.9, 0.9, len(aislados)) if len(aislados) > 1 else [0.0]
        for x, n in zip(xs, aislados):
            pos[n] = np.array([x, -1.25])
    return pos


def dibujar_red(G: nx.Graph, ax, color_por: pd.Series, cmap: dict, tam: pd.Series | None = None,
                titulo: str = "", pos=None, etiquetas: dict | None = None):
    pos = pos or layout(G)
    nodos = list(G.nodes())
    w = np.array([G[u][v].get("weight", 1) for u, v in G.edges()]) if G.number_of_edges() else np.array([])
    if len(w):
        w = 0.4 + 2.2 * (w - w.min()) / (np.ptp(w) + 1e-9)
    nx.draw_networkx_edges(G, pos, ax=ax, width=w if len(w) else 1, edge_color="#9a9a9a", alpha=0.45)
    sizes = 60 if tam is None else (40 + 600 * (tam.loc[nodos] - tam.min()) / (tam.max() - tam.min() + 1e-9)).values
    nx.draw_networkx_nodes(G, pos, nodelist=nodos, ax=ax, node_size=sizes,
                           node_color=[cmap.get(color_por.get(u), GRIS) for u in nodos],
                           edgecolors="white", linewidths=1.5)
    if etiquetas:
        nx.draw_networkx_labels(G, pos, labels=etiquetas, ax=ax, font_size=7)
    xy = np.array([pos[u] for u in nodos])
    pad = 0.12 * max(np.ptp(xy[:, 0]), np.ptp(xy[:, 1]), 1e-3)
    ax.set_xlim(xy[:, 0].min() - pad, xy[:, 0].max() + pad); ax.set_ylim(xy[:, 1].min() - pad, xy[:, 1].max() + pad)
    ax.set_title(titulo); ax.axis("off")
    return pos


def leyenda(ax, cmap: dict, titulo: str = "", loc="lower left"):
    from matplotlib.lines import Line2D
    h = [Line2D([0], [0], marker="o", color="w", markerfacecolor=c, markersize=9, label=str(k))
         for k, c in cmap.items() if c != GRIS]
    if any(c == GRIS for c in cmap.values()):
        h.append(Line2D([0], [0], marker="o", color="w", markerfacecolor=GRIS, markersize=9, label="Otras / aislados"))
    ax.legend(handles=h, title=titulo, loc=loc, frameon=False, fontsize=8, title_fontsize=8)


def curvas_robustez(curvas: pd.DataFrame, metrica: str, grafos: list[str], titulo: str):
    fig, axes = plt.subplots(1, len(grafos), figsize=(4.2 * len(grafos), 3.6), sharey=True)
    for ax, g in zip(np.atleast_1d(axes), grafos):
        for est in ["aleatorio", "grado", "betweenness", "betweenness_pond"]:
            c = curvas[(curvas.grafo == g) & (curvas.estrategia == est)]
            if c.empty:
                continue
            ax.plot(c.frac_eliminada * 100, c[metrica], color=COLOR_EST[est], lw=2, label=ETIQ_EST[est],
                    ls="--" if est == "betweenness_pond" else "-")
            if est == "aleatorio" and f"{metrica}_sd" in c:
                ax.fill_between(c.frac_eliminada * 100, c[metrica] - c[f"{metrica}_sd"],
                                c[metrica] + c[f"{metrica}_sd"], color=COLOR_EST[est], alpha=0.18, lw=0)
        ax.set_title(g); ax.set_xlabel("% de nodos eliminados")
    np.atleast_1d(axes)[0].set_ylabel(titulo)
    np.atleast_1d(axes)[0].legend(frameon=False)
    fig.tight_layout()
    return fig
