"""Exporta los resultados del notebook a dashboard/data.js (window.ECMC_DATA = {...}).

Uso:  python -m src.export      (lee data/processed/resultados.pkl generado por el notebook)
"""
from __future__ import annotations

import json
import math
import pickle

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


def construir(R: dict) -> dict:
    ids = R["ids"]
    f = R["features"].set_index("ID docente")
    info = R["docentes"].set_index("ID docente")
    nodos = []
    S1 = R["sim"]["G1"]
    # Centralidades recalculadas sobre el SUBGRAFO INDUCIDO de cada departamento. En el dashboard,
    # al filtrar por departamento solo se dibujan las aristas internas a ese departamento; usar estas
    # centralidades para el tamaño del nodo hace que el tamaño refleje las aristas visibles (un docente
    # cuyos coautores son de otro departamento aparece sin aristas y, coherentemente, pequeño).
    from .graphs import centralidades as _centralidades
    _dep_of = info["Departamento"].to_dict()
    cent_dep = {g: {} for g in R["grafos"]}
    for g, G in R["grafos"].items():
        for d in set(_dep_of.values()):
            sub = G.subgraph([u for u in G.nodes() if _dep_of.get(u) == d])
            if sub.number_of_nodes() <= 1:
                for u in sub.nodes():
                    cent_dep[g][u] = {m: 0.0 for m in
                                      ("degree", "betweenness", "closeness",
                                       "eigenvector", "pagerank", "clustering")}
                continue
            # prefijo sin "_" para poder recortarlo igual que arriba (g="G_real" sí tiene "_")
            dfc = _centralidades(sub, "m").set_index("ID docente")
            for u in sub.nodes():
                cent_dep[g][u] = {c.split("_", 1)[1]: dfc.loc[u, c] for c in dfc.columns}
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
            "cent_dep": {g: cent_dep[g].get(did, {}) for g in R["grafos"]},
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
