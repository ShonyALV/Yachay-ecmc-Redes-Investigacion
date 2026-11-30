"""Construcción y análisis de grafos de similitud entre docentes (FASES 3 y 4).

Los grafos usan información distinta a las domain features:
- G1 Temático: coseno sobre TF-IDF (sublíneas de la Escuela + topics de OpenAlex).
- G2 Editorial: Jaccard entre conjuntos de revistas/fuentes.
- G3 Colaboración externa: Jaccard entre conjuntos de instituciones externas coautoras.
- G_real: coautoría interna (referencia).
"""
from __future__ import annotations

import networkx as nx
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.metrics.pairwise import cosine_similarity

from .data import coautoria_universo


# ---------------------------------------------------------------- similitudes
def matriz_tfidf_tematica(d: dict, oa: dict, ids: list[str]) -> tuple[pd.DataFrame, np.ndarray]:
    """Vector docente × término (sublíneas ECMC + topics OpenAlex) ponderado TF-IDF."""
    dp = d["dp"][["ID docente", "ID obra"]]
    sub = d["ols"][["ID obra", "ID sublínea"]].dropna().rename(columns={"ID sublínea": "term"})
    sub["term"] = "sub:" + sub["term"]
    top = oa["topic"][["ID obra", "topic"]].dropna().rename(columns={"topic": "term"})
    top["term"] = "topic:" + top["term"]
    terms = pd.concat([sub, top]).merge(dp, on="ID obra")
    cnt = pd.crosstab(terms["ID docente"], terms["term"]).reindex(ids, fill_value=0)
    tfidf = TfidfTransformer(sublinear_tf=True).fit_transform(cnt.values)
    S = cosine_similarity(tfidf)
    np.fill_diagonal(S, 0)
    return cnt, S


def jaccard_conjuntos(conj: dict[str, set], ids: list[str]) -> np.ndarray:
    n = len(ids)
    S = np.zeros((n, n))
    for i in range(n):
        a = conj.get(ids[i], set())
        for j in range(i + 1, n):
            b = conj.get(ids[j], set())
            u = len(a | b)
            S[i, j] = S[j, i] = len(a & b) / u if u else 0.0
    return S


def conjuntos_fuentes(d: dict) -> dict[str, set]:
    x = d["dp"][["ID docente", "ID obra"]].merge(d["pubs"][["ID obra", "Revista o fuente"]], on="ID obra")
    x["fuente"] = x["Revista o fuente"].astype(str).str.strip().str.lower()
    x = x[x["Revista o fuente"].notna()]
    return x.groupby("ID docente")["fuente"].apply(set).to_dict()


def conjuntos_instituciones(d: dict, oa: dict) -> dict[str, set]:
    inst = oa["inst"][oa["inst"]["es_yachay"] == 0][["ID obra", "institution_id"]]
    x = d["dp"][["ID docente", "ID obra"]].merge(inst, on="ID obra")
    return x.groupby("ID docente")["institution_id"].apply(set).to_dict()


def similitudes(d: dict, oa: dict, ids: list[str]) -> dict[str, np.ndarray]:
    _, S1 = matriz_tfidf_tematica(d, oa, ids)
    S2 = jaccard_conjuntos(conjuntos_fuentes(d), ids)
    S3 = jaccard_conjuntos(conjuntos_instituciones(d, oa), ids)
    return {"G1": S1, "G2": S2, "G3": S3}


# ---------------------------------------------------------------- grafos
def grafo_knn(S: np.ndarray, ids: list[str], k: int = 5, umbral: float = 0.05,
              atributos: pd.DataFrame | None = None) -> nx.Graph:
    """kNN simétrico (arista si j∈kNN(i) o i∈kNN(j)) ∩ similitud ≥ umbral.

    Todos los docentes se conservan como nodos; los que no tienen similitud
    positiva con nadie quedan aislados.
    """
    n = len(ids)
    G = nx.Graph()
    G.add_nodes_from(ids)
    for i in range(n):
        orden = np.argsort(-S[i])
        vecinos = [j for j in orden if j != i][:k]
        for j in vecinos:
            if S[i, j] >= umbral and S[i, j] > 0:
                G.add_edge(ids[i], ids[j], weight=float(S[i, j]), distance=float(1 - S[i, j] + 1e-6))
    if atributos is not None:
        nx.set_node_attributes(G, atributos.set_index("ID docente").to_dict("index"))
    return G


def grafo_coautoria(d: dict, ids: list[str], atributos: pd.DataFrame | None = None) -> nx.Graph:
    e = coautoria_universo(d["dp"])
    G = nx.Graph()
    G.add_nodes_from(ids)
    for _, r in e.iterrows():
        if r["a"] in ids and r["b"] in ids:
            G.add_edge(r["a"], r["b"], weight=float(r["peso"]), distance=1.0 / float(r["peso"]))
    if atributos is not None:
        nx.set_node_attributes(G, atributos.set_index("ID docente").to_dict("index"))
    return G


# ---------------------------------------------------------------- análisis
def resumen_estructural(G: nx.Graph, nombre: str, attr: str = "Departamento") -> dict:
    n, m = G.number_of_nodes(), G.number_of_edges()
    comps = list(nx.connected_components(G))
    gcc = G.subgraph(max(comps, key=len)).copy()
    no_aislados = [c for c in comps if len(c) > 1]
    try:
        assort = nx.attribute_assortativity_coefficient(G, attr)
    except Exception:
        assort = np.nan
    return {
        "Grafo": nombre, "Nodos": n, "Aristas": m,
        "Densidad": nx.density(G), "Grado medio": 2 * m / n,
        "Aislados": sum(1 for c in comps if len(c) == 1),
        "Componentes": len(comps), "Comp. no triviales": len(no_aislados),
        "Tamaño CG": gcc.number_of_nodes(),
        "Diámetro CG": nx.diameter(gcc) if gcc.number_of_nodes() > 1 else 0,
        "Camino medio CG": nx.average_shortest_path_length(gcc) if gcc.number_of_nodes() > 1 else 0,
        "Eficiencia global": nx.global_efficiency(G),
        "Clustering medio": nx.average_clustering(G, weight="weight"),
        "Assortatividad dpto.": assort,
    }


def comparar_k(S: np.ndarray, ids: list[str], ks=(3, 5, 7), umbral: float = 0.05) -> pd.DataFrame:
    rows = []
    for k in ks:
        G = grafo_knn(S, ids, k, umbral)
        comps = list(nx.connected_components(G))
        rows.append({"k": k, "Aristas": G.number_of_edges(), "Densidad": nx.density(G),
                     "Componentes": len(comps), "Aislados": sum(len(c) == 1 for c in comps),
                     "Tamaño CG": max(len(c) for c in comps),
                     "Clustering": nx.average_clustering(G)})
    return pd.DataFrame(rows)


def centralidades(G: nx.Graph, prefijo: str) -> pd.DataFrame:
    """Centralidades por nodo (ponderadas donde aplica; distancia = 1 − similitud)."""
    # grado ponderado (strength) normalizado por n-1
    deg = {u: v / (G.number_of_nodes() - 1) for u, v in G.degree(weight="weight")}
    btw = nx.betweenness_centrality(G, weight="distance", normalized=True)
    clo = nx.closeness_centrality(G, distance="distance")
    try:
        eig = nx.eigenvector_centrality(G, weight="weight", max_iter=5000, tol=1e-8)
    except (nx.PowerIterationFailedConvergence, nx.NetworkXException):
        try:
            eig = nx.eigenvector_centrality_numpy(G, weight="weight")
        except Exception:
            eig = nx.pagerank(G, weight="weight")  # último recurso
    pr = nx.pagerank(G, weight="weight", alpha=0.85)
    cl = nx.clustering(G, weight="weight")
    df = pd.DataFrame({"degree": deg, "betweenness": btw, "closeness": clo,
                       "eigenvector": eig, "pagerank": pr, "clustering": cl})
    df = df.add_prefix(f"{prefijo}_")
    df.index.name = "ID docente"
    return df.reset_index()


# ---------------------------------------------------------------- experimento adicional
def prediccion_coautoria(S: np.ndarray, G_sim: nx.Graph, G_real: nx.Graph, ids: list[str]) -> pd.DataFrame:
    """Para cada par de docentes: coseno temático, Adamic-Adar y Jaccard de vecinos en G1, y si son coautores."""
    idx = {u: i for i, u in enumerate(ids)}
    pares = [(a, b) for i, a in enumerate(ids) for b in ids[i + 1:]]
    aa = {(u, v): p for u, v, p in nx.adamic_adar_index(G_sim, pares)}
    jc = {(u, v): p for u, v, p in nx.jaccard_coefficient(G_sim, pares)}
    filas = [{"a": a, "b": b, "coseno": S[idx[a], idx[b]], "adamic_adar": aa[(a, b)],
              "jaccard_vecinos": jc[(a, b)], "coautores": int(G_real.has_edge(a, b))} for a, b in pares]
    return pd.DataFrame(filas)
