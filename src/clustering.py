"""PCA + clustering (FASE 5): 6 espacios × 3 algoritmos = 18 configuraciones."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import (adjusted_rand_score, calinski_harabasz_score, davies_bouldin_score,
                             normalized_mutual_info_score, silhouette_score)
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

from .data import SEED

K_RANGE = range(2, 7)
MIN_TAM = 3  # tamaño mínimo aceptable de clúster con N=43
ALGORITMOS = ["KMeans", "Ward", "GMM"]


def ajustar(alg: str, X: np.ndarray, k: int, seed: int = SEED) -> np.ndarray:
    if alg == "KMeans":
        return KMeans(n_clusters=k, n_init=20, random_state=seed).fit_predict(X)
    if alg == "Ward":
        return AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(X)
    if alg == "GMM":
        return GaussianMixture(n_components=k, covariance_type="diag", n_init=5,
                               random_state=seed, reg_covar=1e-3).fit_predict(X)
    raise ValueError(alg)


def aplicar_pca(X: pd.DataFrame, var: float = 0.90):
    pca = PCA(n_components=var, svd_solver="full", random_state=SEED)
    Z = pca.fit_transform(X.values)
    cols = [f"PC{i + 1}" for i in range(Z.shape[1])]
    loadings = pd.DataFrame(pca.components_.T, index=X.columns, columns=cols)
    return pd.DataFrame(Z, index=X.index, columns=cols), pca, loadings


def preparar_espacios(X_domain: pd.DataFrame, X_graph: pd.DataFrame) -> dict:
    """Devuelve E1–E6: Domain/Graph/Hybrid × sin/con PCA (todo escalado)."""
    Xg = pd.DataFrame(StandardScaler().fit_transform(X_graph), index=X_graph.index, columns=X_graph.columns)
    Xh = pd.concat([X_domain, Xg], axis=1)
    espacios, pcas = {}, {}
    for nombre, X in [("Domain", X_domain), ("Graph", Xg), ("Hybrid", Xh)]:
        espacios[nombre] = X
        Z, pca, load = aplicar_pca(X)
        espacios[f"{nombre}+PCA"] = Z
        pcas[nombre] = dict(pca=pca, loadings=load, Z=Z)
    orden = ["Domain", "Domain+PCA", "Graph", "Graph+PCA", "Hybrid", "Hybrid+PCA"]
    ids = {e: f"E{i + 1}" for i, e in enumerate(orden)}
    return dict(espacios={e: espacios[e] for e in orden}, pcas=pcas, ids=ids)


def curva_k(X: np.ndarray, alg: str) -> pd.DataFrame:
    rows = []
    for k in K_RANGE:
        lab = ajustar(alg, X, k)
        tam = np.bincount(lab, minlength=k)
        sil = silhouette_score(X, lab) if len(set(lab)) > 1 else np.nan
        rows.append({"k": k, "silhouette": sil, "min_tam": int(tam[tam > 0].min()),
                     "n_efectivo": int((tam > 0).sum())})
    return pd.DataFrame(rows)


def elegir_k(curva: pd.DataFrame) -> tuple[int, bool]:
    """k con mayor silhouette entre los que no generan clústeres de <3 nodos."""
    validos = curva[(curva["min_tam"] >= MIN_TAM) & (curva["n_efectivo"] == curva["k"])]
    if len(validos):
        return int(validos.loc[validos["silhouette"].idxmax(), "k"]), False
    return int(curva.loc[curva["silhouette"].idxmax(), "k"]), True


def estabilidad(X: np.ndarray, alg: str, k: int, labels_full: np.ndarray, n_boot: int = 50,
                frac: float = 0.8, seed: int = SEED) -> tuple[float, float]:
    """ARI medio entre la partición completa y la obtenida en submuestras del 80 %."""
    rng = np.random.default_rng(seed)
    n = X.shape[0]
    aris = []
    for b in range(n_boot):
        idx = rng.choice(n, size=int(frac * n), replace=False)
        lab = ajustar(alg, X[idx], k, seed=seed + b)
        aris.append(adjusted_rand_score(labels_full[idx], lab))
    return float(np.mean(aris)), float(np.std(aris))


def correr_experimentos(esp: dict, X_domain: pd.DataFrame, departamento: pd.Series) -> dict:
    filas, labels, curvas = [], {}, {}
    Xd = X_domain.values
    dep = departamento.loc[X_domain.index].values
    for e, X in esp["espacios"].items():
        Xv = X.values
        for alg in ALGORITMOS:
            cfg = f"{esp['ids'][e]} {e} | {alg}"
            cur = curva_k(Xv, alg)
            k, aviso = elegir_k(cur)
            lab = ajustar(alg, Xv, k)
            tam = np.bincount(lab)
            st_m, st_s = estabilidad(Xv, alg, k, lab)
            filas.append({
                "Config": cfg, "Exp": esp["ids"][e], "Espacio": e, "Algoritmo": alg, "k": k,
                "Dimensiones": Xv.shape[1], "Tamaños": "-".join(map(str, sorted(tam, reverse=True))),
                "Clúster pequeño (<3)": aviso,
                "Silhouette": silhouette_score(Xv, lab),
                "Davies-Bouldin": davies_bouldin_score(Xv, lab),
                "Calinski-Harabasz": calinski_harabasz_score(Xv, lab),
                "ARI dpto.": adjusted_rand_score(dep, lab),
                "NMI dpto.": normalized_mutual_info_score(dep, lab),
                "Estabilidad (ARI)": st_m, "Estabilidad sd": st_s,
                "Silhouette esp. Domain": silhouette_score(Xd, lab),
            })
            labels[cfg] = pd.Series(lab, index=X.index)
            curvas[cfg] = cur.assign(Config=cfg)
    res = pd.DataFrame(filas)
    return dict(resultados=res, labels=labels, curvas=pd.concat(curvas.values(), ignore_index=True))


def puntuar(res: pd.DataFrame) -> pd.Series:
    """Ranking compuesto: silhouette en espacio común + estabilidad + silhouette propio (rangos)."""
    r = (res["Silhouette esp. Domain"].rank(ascending=False) +
         res["Estabilidad (ARI)"].rank(ascending=False) +
         res["Silhouette"].rank(ascending=False))
    return r


def perfiles(f: pd.DataFrame, labels: pd.Series, cols: list[str]) -> pd.DataFrame:
    x = f.set_index("ID docente").loc[labels.index, cols].copy()
    x["cluster"] = labels.values
    return x.groupby("cluster").mean()


def ablacion_graph_features(X_domain: pd.DataFrame, X_graph: pd.DataFrame, alg: str, k: int,
                            n_boot: int = 30) -> pd.DataFrame:
    """Δ silhouette (espacio Hybrid) y Δ estabilidad al quitar cada graph feature."""
    Xg = pd.DataFrame(StandardScaler().fit_transform(X_graph), index=X_graph.index, columns=X_graph.columns)
    Xh = pd.concat([X_domain, Xg], axis=1)

    def evaluar(X):
        lab = ajustar(alg, X.values, k)
        return silhouette_score(X.values, lab), estabilidad(X.values, alg, k, lab, n_boot=n_boot)[0]

    s0, e0 = evaluar(Xh)
    rows = []
    for c in X_graph.columns:
        s, e = evaluar(Xh.drop(columns=c))
        rows.append({"feature": c, "Δ silhouette": s - s0, "Δ estabilidad": e - e0})
    return pd.DataFrame(rows).sort_values("Δ silhouette").reset_index(drop=True), (s0, e0)
