"""Detección de comunidades (FASE 6): Louvain, Leiden y Greedy Modularity."""
from __future__ import annotations

import community as community_louvain
import igraph as ig
import leidenalg
import networkx as nx
import numpy as np
import pandas as pd
from networkx.algorithms.community import greedy_modularity_communities, modularity
from sklearn.metrics import adjusted_mutual_info_score, adjusted_rand_score, normalized_mutual_info_score

from .data import SEED


def _a_particion(G: nx.Graph, comms) -> dict:
    lab = {}
    for i, c in enumerate(sorted(comms, key=len, reverse=True)):
        for u in c:
            lab[u] = i
    return lab


def louvain(G: nx.Graph) -> dict:
    p = community_louvain.best_partition(G, weight="weight", random_state=SEED)
    comms = {}
    for u, c in p.items():
        comms.setdefault(c, set()).add(u)
    return _a_particion(G, comms.values())


def leiden(G: nx.Graph) -> dict:
    nodos = list(G.nodes())
    idx = {u: i for i, u in enumerate(nodos)}
    g = ig.Graph(n=len(nodos), edges=[(idx[a], idx[b]) for a, b in G.edges()])
    w = [G[a][b].get("weight", 1.0) for a, b in G.edges()]
    part = leidenalg.find_partition(g, leidenalg.ModularityVertexPartition, weights=w, seed=SEED)
    return _a_particion(G, [{nodos[i] for i in c} for c in part])


def greedy(G: nx.Graph) -> dict:
    return _a_particion(G, greedy_modularity_communities(G, weight="weight"))


METODOS = {"Louvain": louvain, "Leiden": leiden, "Greedy": greedy}


def detectar(grafos: dict[str, nx.Graph]) -> tuple[pd.DataFrame, dict]:
    filas, parts = [], {}
    for gname, G in grafos.items():
        for mname, fn in METODOS.items():
            p = fn(G)
            comms = {}
            for u, c in p.items():
                comms.setdefault(c, set()).add(u)
            no_triv = [c for c in comms.values() if len(c) > 1]
            filas.append({"Grafo": gname, "Método": mname,
                          "Comunidades": len(comms), "No triviales (>1)": len(no_triv),
                          "Mayor": max(len(c) for c in comms.values()),
                          "Modularidad": modularity(G, comms.values(), weight="weight")})
            parts[f"{gname}-{mname}"] = pd.Series(p)
    return pd.DataFrame(filas), parts


def matriz_similitud_particiones(particiones: dict[str, pd.Series], metrica: str = "NMI") -> pd.DataFrame:
    f = {"NMI": normalized_mutual_info_score, "ARI": adjusted_rand_score, "AMI": adjusted_mutual_info_score}[metrica]
    nombres = list(particiones)
    idx = particiones[nombres[0]].index
    M = np.zeros((len(nombres), len(nombres)))
    for i, a in enumerate(nombres):
        for j, b in enumerate(nombres):
            M[i, j] = f(particiones[a].loc[idx].values, particiones[b].loc[idx].values)
    return pd.DataFrame(M, index=nombres, columns=nombres)


def comparar(particiones: dict[str, pd.Series], referencias: dict[str, pd.Series]) -> pd.DataFrame:
    """ARI/NMI/AMI de cada partición contra cada referencia."""
    rows = []
    for a, pa in particiones.items():
        for b, pb in referencias.items():
            idx = pa.index
            rows.append({"Partición": a, "Referencia": b,
                         "ARI": adjusted_rand_score(pb.loc[idx], pa.loc[idx]),
                         "NMI": normalized_mutual_info_score(pb.loc[idx], pa.loc[idx]),
                         "AMI": adjusted_mutual_info_score(pb.loc[idx], pa.loc[idx])})
    return pd.DataFrame(rows)
