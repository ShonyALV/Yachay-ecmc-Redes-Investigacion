"""Exporta los resultados del notebook a dashboard/data.js (window.ECMC_DATA = {...}).

Uso:  python -m src.export      (lee data/processed/resultados.pkl generado por el notebook)
"""
from __future__ import annotations

import json
import math
import pickle

import networkx as nx
import numpy as np
import pandas as pd

from .data import PROCESSED, ROOT

DASH = ROOT / "dashboard"


def _limpio(x):
    if isinstance(x, dict):
        return {str(k): _limpio(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_limpio(v) for v in x]
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        v = float(x)
        return None if math.isnan(v) or math.isinf(v) else round(v, 4)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


def _records(df: pd.DataFrame) -> list[dict]:
    return _limpio(df.to_dict("records"))


def obras_dashboard() -> list[dict]:
    """Una entrada por obra del universo, para los filtros del dashboard (año, cuartil, afiliación).

    y: año de análisis · q: cuartil SJR (Q1–Q4 o "SC" = sin cuartil) · t: tipo de contribución
    d: [[ID docente, Yachay documentada (1/0)], ...] · k: términos temáticos (sublíneas ECMC + topics
    de OpenAlex, con repeticiones), los mismos que usa la matriz TF-IDF de G1.
    """
    from .data import cargar_datos

    d = cargar_datos(verbose=False)
    pubs = d["pubs"].set_index("ID obra")
    sub = d["ols"][["ID obra", "ID sublínea"]].dropna()
    top = pd.read_csv(PROCESSED / "obra_topic.csv")[["ID obra", "topic"]].dropna()
    terms: dict[str, list[str]] = {}
    for o, s in zip(sub["ID obra"], sub["ID sublínea"]):
        terms.setdefault(o, []).append("sub:" + str(s))
    for o, s in zip(top["ID obra"], top["topic"]):
        terms.setdefault(o, []).append("topic:" + str(s))
    dps: dict[str, list] = {}
    for o, did, y in zip(d["dp"]["ID obra"], d["dp"]["ID docente"], d["dp"]["Yachay documentada (1/0)"]):
        dps.setdefault(o, []).append([did, int(y)])
    out = []
    for o, r in pubs.iterrows():
        q = r["Cuartil SJR o referencia"]
        out.append({"id": o, "y": int(r["Año de análisis"]),
                    "q": q if q in ("Q1", "Q2", "Q3", "Q4") else "SC",
                    "t": r["Tipo de contribución"], "d": dps.get(o, []), "k": terms.get(o, [])})
    return out


def pares_potenciales(R: dict, umbral: float = 0.05) -> list[dict]:
    """Todos los pares de docentes que nunca fueron coautores con coseno temático ≥ umbral (G1)."""
    ids, S = R["ids"], R["sim"]["G1"]
    G1, Gr = R["grafos"]["G1"], R["grafos"]["G_real"]
    out = []
    for i, a in enumerate(ids):
        for j in range(i + 1, len(ids)):
            b = ids[j]
            if S[i, j] >= umbral and not Gr.has_edge(a, b):
                out.append({"a": a, "b": b, "coseno": S[i, j],
                            "vc": len(list(nx.common_neighbors(G1, a, b)))})
    return sorted(out, key=lambda p: -p["coseno"])


def construir(R: dict) -> dict:
    ids = R["ids"]
    f = R["features"].set_index("ID docente")
    info = R["docentes"].set_index("ID docente")
    nodos = []
    S1 = R["sim"]["G1"]
    for i, did in enumerate(ids):
        top = np.argsort(-S1[i])[:5]
        cent = {}
        for g, df in R["centralidades"].items():
            row = df.set_index("ID docente").loc[did]
            cent[g] = {c.split("_", 1)[1]: row[c] for c in df.columns if c != "ID docente"}
        nodos.append({
            "id": did, "nombre": info.loc[did, "Nombre de presentación"],
            "departamento": info.loc[did, "Departamento"],
            "cluster": int(R["cluster_best"].loc[did]),
            "cluster_nombre": R["cluster_nombres"][int(R["cluster_best"].loc[did])],
            "comunidades": {k: int(v.loc[did]) for k, v in R["particiones"].items()},
            "features": {c: f.loc[did, c] for c in R["domain_cols"]},
            "centralidades": cent,
            "similares": [{"id": ids[j], "nombre": info.loc[ids[j], "Nombre de presentación"],
                           "sim": S1[i, j]} for j in top],
        })
    aristas = {g: [{"s": u, "t": v, "w": d.get("weight", 1.0)} for u, v, d in G.edges(data=True)]
               for g, G in R["grafos"].items()}

    pca = {}
    for nombre, p in R["pcas"].items():
        Z = p["Z"]
        lab = R["labels"][R["pca_cluster_cfg"][nombre]]
        pca[nombre] = {"var": list(p["pca"].explained_variance_ratio_[:2]),
                       "config": R["pca_cluster_cfg"][nombre],
                       "puntos": [{"id": did, "x": Z.loc[did, "PC1"], "y": Z.loc[did, "PC2"],
                                   "c": int(lab.loc[did])} for did in ids]}

    rob = {}
    for (g, est), sub in R["curvas"].groupby(["grafo", "estrategia"]):
        cols = ["frac_eliminada", "gcc", "componentes", "eficiencia_rel"]
        if est == "aleatorio":
            cols += ["gcc_sd", "componentes_sd", "eficiencia_rel_sd"]
        rob.setdefault(g, {})[est] = _records(sub[cols])
    ordenes = {f"{g}|{e}": o for (g, e), o in R["ordenes"].items()}

    nmi = R["nmi"]
    data = {
        "meta": R["meta"],
        "nodos": nodos, "aristas": aristas,
        "cluster_nombres": {str(k): v for k, v in R["cluster_nombres"].items()},
        "particiones_nombres": list(R["particiones"].keys()),
        "pca": pca,
        "experimentos": _records(R["experimentos"]),
        "nmi": {"labels": list(nmi.index), "matriz": nmi.values.tolist()},
        "robustez": rob, "ordenes": ordenes, "R": _records(R["R"]),
        "colaboraciones": _records(R["top_pares"]),
        "pares": pares_potenciales(R),
        "obras": obras_dashboard(),
        "auc": R["auc"],
        "estructura": _records(R["estructura"]),
    }
    return _limpio(data)


def exportar(R: dict) -> None:
    DASH.mkdir(exist_ok=True)
    data = construir(R)
    js = "window.ECMC_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n"
    (DASH / "data.js").write_text(js, encoding="utf-8")
    print(f"dashboard/data.js escrito ({len(js) / 1024:.0f} KB)")


if __name__ == "__main__":
    with open(PROCESSED / "resultados.pkl", "rb") as fh:
        exportar(pickle.load(fh))
