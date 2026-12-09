"""Robustez de redes (FASE 7): ataques dirigidos y fallos aleatorios.

Estrategias de ataque:
- "grado": grado sin ponderar (n.º de vecinos).
- "betweenness": betweenness topológica (sin pesos; cada arista mide 1 salto).
- "betweenness_pond": betweenness ponderada con el atributo `distance` de la arista
  (1 − similitud en G1/G2/G3; 1 / n.º de coautorías en G_real), la misma que muestra la ficha.
"""
from __future__ import annotations

import networkx as nx
import numpy as np
import pandas as pd

from .data import SEED

ATAQUES = ["grado", "betweenness", "betweenness_pond"]


def _metricas(H: nx.Graph, n0: int, ef0: float) -> dict:
    if H.number_of_nodes() == 0:
        return {"gcc": 0.0, "componentes": 0, "eficiencia_rel": 0.0}
    comps = list(nx.connected_components(H))
    return {"gcc": max(len(c) for c in comps) / n0,
            "componentes": len(comps),
            "eficiencia_rel": nx.global_efficiency(H) / ef0 if ef0 > 0 else 0.0}


def _siguiente(H: nx.Graph, estrategia: str, rng: np.random.Generator):
    if estrategia == "grado":
        c = dict(H.degree())
    elif estrategia == "betweenness":
        c = nx.betweenness_centrality(H)
    elif estrategia == "betweenness_pond":
        c = nx.betweenness_centrality(H, weight="distance")
    else:
        nodos = list(H.nodes())
        return nodos[rng.integers(len(nodos))]
    # desempate determinista por id
    return max(sorted(c), key=lambda u: c[u])


def simular(G: nx.Graph, estrategia: str, frac: float = 0.5, seed: int = SEED) -> tuple[pd.DataFrame, list]:
    """Elimina nodos uno a uno hasta `frac`, recalculando la centralidad tras cada paso."""
    rng = np.random.default_rng(seed)
    H = G.copy()
    n0 = G.number_of_nodes()
    ef0 = nx.global_efficiency(G)
    pasos = int(np.floor(frac * n0))
    filas = [dict(paso=0, frac_eliminada=0.0, **_metricas(H, n0, ef0))]
    orden = []
    for p in range(1, pasos + 1):
        u = _siguiente(H, estrategia, rng)
        H.remove_node(u)
        orden.append(u)
        filas.append(dict(paso=p, frac_eliminada=p / n0, **_metricas(H, n0, ef0)))
    return pd.DataFrame(filas), orden


def indice_R(curva: pd.DataFrame, n0: int) -> float:
    """Índice R de Schneider: R = (1/N) Σ_{Q=1}^{N/2} s(Q), truncado al 50 % eliminado
    (máximo teórico ≈ 0.5·(1 − 1/4) ≈ 0.375 si la CG solo pierde el nodo eliminado)."""
    return float(curva["gcc"].iloc[1:].sum() / n0)


def robustez(grafos: dict[str, nx.Graph], n_random: int = 100, frac: float = 0.5):
    curvas, ordenes, Rs = [], {}, []
    for gname, G in grafos.items():
        for est in ATAQUES:
            c, o = simular(G, est, frac)
            curvas.append(c.assign(grafo=gname, estrategia=est, run=0))
            ordenes[(gname, est)] = o
            Rs.append({"Grafo": gname, "Estrategia": est, "R": indice_R(c, G.number_of_nodes()), "R_sd": 0.0})
        rr, rand_curvas = [], []
        for r in range(n_random):
            c, _ = simular(G, "aleatorio", frac, seed=SEED + r)
            rand_curvas.append(c.assign(run=r))
            rr.append(indice_R(c, G.number_of_nodes()))
        rc = pd.concat(rand_curvas)
        agg = rc.groupby(["paso", "frac_eliminada"]).agg(
            gcc=("gcc", "mean"), gcc_sd=("gcc", "std"),
            componentes=("componentes", "mean"), componentes_sd=("componentes", "std"),
            eficiencia_rel=("eficiencia_rel", "mean"), eficiencia_rel_sd=("eficiencia_rel", "std"),
        ).reset_index()
        curvas.append(agg.assign(grafo=gname, estrategia="aleatorio", run=-1))
        Rs.append({"Grafo": gname, "Estrategia": "aleatorio", "R": float(np.mean(rr)), "R_sd": float(np.std(rr))})
    return pd.concat(curvas, ignore_index=True), ordenes, pd.DataFrame(Rs)


def vulnerabilidad_por_grupo(orden: list, grupos: pd.Series, n0: int) -> pd.DataFrame:
    """Para cada grupo: % de sus miembros eliminados y paso medio de eliminación."""
    rows = []
    for gval, miembros in grupos.groupby(grupos):
        idx = set(miembros.index)
        pos = [i + 1 for i, u in enumerate(orden) if u in idx]
        rows.append({"grupo": gval, "tamaño": len(idx), "eliminados": len(pos),
                     "% eliminado": 100 * len(pos) / len(idx),
                     "primer paso": min(pos) if pos else np.nan,
                     "paso medio": float(np.mean(pos)) if pos else np.nan})
    return pd.DataFrame(rows)


def aislamiento_grupos(G: nx.Graph, orden: list, grupos: pd.Series) -> pd.DataFrame:
    """Paso en que cada grupo deja de tener miembros en la componente gigante."""
    H = G.copy()
    gcc0 = max(nx.connected_components(H), key=len)
    pres0 = set(grupos.loc[list(gcc0)].unique())
    rows = {g: (np.nan if g in pres0 else 0) for g in grupos.unique()}
    for p, u in enumerate(orden, 1):
        H.remove_node(u)
        if H.number_of_nodes() == 0:
            break
        gcc = max(nx.connected_components(H), key=len)
        presentes = set(grupos.loc[list(gcc)].unique())
        for g in rows:
            if np.isnan(rows[g]) and g not in presentes:
                rows[g] = p
    return pd.DataFrame({"grupo": list(rows), "paso fuera de CG": list(rows.values())})
