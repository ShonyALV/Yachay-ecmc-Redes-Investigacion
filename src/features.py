"""Domain Feature Engineering a nivel docente (FASE 2).

Cada fila es un docente con producción en el universo (43). Las features
describen productividad, trayectoria, impacto, calidad editorial, perfil de
publicación, colaboración, afiliación y diversidad temática. No se usa RFM.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from .data import ANIO_PARCIAL, PROCESSED

# Fracción del año 2026 observada (corte 26/11/2026 ≈ 0.9 del año)
FRACCION_2026 = 330 / 365

DOMAIN_COLS = [
    "n_obras", "obras_por_anio_activo", "anios_activo", "prop_2023_2026",
    "citas_por_obra", "h_index", "prop_Q1Q2", "sjr_medio",
    "prop_articulos", "prop_capitulos", "prop_actas",
    "autores_medios_por_obra", "prop_obras_internacionales",
    "prop_afiliacion_yachay", "entropia_sublineas",
]


def h_index_local(citas: list[int]) -> int:
    c = sorted([int(x) for x in citas if pd.notna(x)], reverse=True)
    return sum(1 for i, x in enumerate(c, 1) if x >= i)


def entropia(conteos: pd.Series) -> float:
    p = conteos / conteos.sum()
    p = p[p > 0]
    return float(-(p * np.log2(p)).sum())


def cargar_openalex() -> dict[str, pd.DataFrame]:
    return dict(
        obras=pd.read_csv(PROCESSED / "obras_openalex.csv"),
        inst=pd.read_csv(PROCESSED / "obra_institucion.csv"),
        topic=pd.read_csv(PROCESSED / "obra_topic.csv"),
        kw=pd.read_csv(PROCESSED / "obra_keyword.csv"),
        citas=pd.read_csv(PROCESSED / "citas_internas.csv"),
        docentes=pd.read_csv(PROCESSED / "docentes_openalex.csv"),
    )


def tabla_obras(d: dict, oa: dict) -> pd.DataFrame:
    """Tabla a nivel obra con atributos del Excel + OpenAlex."""
    pubs = d["pubs"][["ID obra", "Año de análisis", "Tipo de contribución", "Revista o fuente",
                      "N.º autores en lista disponible", "Cuartil SJR o referencia",
                      "Yachay propia documentada (1/0)"]].copy()
    sjr = d["sjr"][["ID obra", "SJR de la fuente (año usado)"]].rename(
        columns={"SJR de la fuente (año usado)": "sjr"})
    o = oa["obras"][["ID obra", "cited_by_count", "internacional", "n_inst_externas", "source_name"]]
    t = pubs.merge(sjr, on="ID obra", how="left").merge(o, on="ID obra", how="left")
    t["sjr"] = pd.to_numeric(t["sjr"], errors="coerce")
    return t


def construir_domain_features(d: dict, oa: dict) -> pd.DataFrame:
    obras = tabla_obras(d, oa)
    dp = d["dp"][["ID docente", "ID obra", "Yachay documentada (1/0)"]]
    x = dp.merge(obras, on="ID obra", how="left")
    ols = d["ols"][["ID obra", "ID sublínea"]].dropna()

    filas = []
    for did, g in x.groupby("ID docente"):
        n = len(g)
        primer = g["Año de análisis"].min()
        # años activos con 2026 contado como fracción observada
        anios = (ANIO_PARCIAL - primer) + FRACCION_2026
        tipo = g["Tipo de contribución"]
        q = g["Cuartil SJR o referencia"]
        g_oa = g[g["cited_by_count"].notna()]
        sub = ols[ols["ID obra"].isin(g["ID obra"])]["ID sublínea"].value_counts()
        filas.append({
            "ID docente": did,
            "n_obras": n,
            "obras_por_anio_activo": n / anios,
            "anios_activo": anios,
            "prop_2023_2026": (g["Año de análisis"] >= 2023).mean(),
            "citas_por_obra": g_oa["cited_by_count"].median() if len(g_oa) else np.nan,
            "h_local": h_index_local(g_oa["cited_by_count"].tolist()),
            "prop_Q1Q2": q.isin(["Q1", "Q2"]).mean(),
            "sjr_medio": g["sjr"].mean(),
            "prop_articulos": tipo.isin(["Artículo", "Artículo de revisión"]).mean(),
            "prop_capitulos": tipo.isin(["Capítulo", "Libro"]).mean(),
            "prop_actas": (tipo == "Acta de congreso").mean(),
            "autores_medios_por_obra": g["N.º autores en lista disponible"].mean(),
            "prop_obras_internacionales": g_oa["internacional"].mean() if len(g_oa) else np.nan,
            "prop_afiliacion_yachay": g["Yachay documentada (1/0)"].mean(),
            "entropia_sublineas": entropia(sub) if len(sub) else 0.0,
            "cobertura_oa": len(g_oa) / n,
        })
    f = pd.DataFrame(filas)
    h = oa["docentes"][["ID docente", "h_index"]]
    f = f.merge(h, on="ID docente", how="left")
    f["h_index_imputado"] = f["h_index"].isna().astype(int)
    f["h_index"] = f["h_index"].fillna(f["h_local"])
    return f


def tratar_y_escalar(f: pd.DataFrame, cols: list[str], umbral_skew: float = 1.0,
                     umbral_corr: float = 0.9, verbose: bool = True):
    """Imputa nulos (mediana), aplica log1p a colas largas, elimina redundancias y escala.

    Devuelve (X_escalado DataFrame, info dict).
    """
    X = f[cols].copy()
    nulos = X.isna().sum()
    nulos = nulos[nulos > 0].to_dict()
    X = X.fillna(X.median())
    skew = X.skew()
    # log1p solo para conteos/tasas no acotadas (las proporciones ya viven en [0, 1])
    log_cols = [c for c in cols if skew[c] > umbral_skew and (X[c] >= 0).all() and not c.startswith("prop_")]
    for c in log_cols:
        X[c] = np.log1p(X[c])
    corr = X.corr()
    eliminar = []
    for i, a in enumerate(cols):
        for b in cols[i + 1:]:
            if a in eliminar or b in eliminar:
                continue
            if abs(corr.loc[a, b]) > umbral_corr:
                eliminar.append(b)
    X = X.drop(columns=eliminar)
    Xs = pd.DataFrame(StandardScaler().fit_transform(X), columns=X.columns, index=f["ID docente"])
    info = dict(nulos=nulos, skew=skew.round(2).to_dict(), log1p=log_cols,
                eliminadas=eliminar, corr=corr)
    if verbose:
        print("Nulos imputados (mediana):", nulos)
        print("log1p aplicado a:", log_cols)
        print(f"Eliminadas por |r|>{umbral_corr}:", eliminar)
        print("Features finales:", list(X.columns))
    return Xs, info


def eliminar_redundantes(X: pd.DataFrame, umbral: float = 0.9) -> tuple[pd.DataFrame, list[tuple]]:
    """Elimina la segunda columna de cada par con |r| > umbral (en orden de aparición)."""
    corr = X.corr().abs()
    cols = list(X.columns)
    eliminadas = []
    for i, a in enumerate(cols):
        for b in cols[i + 1:]:
            if a in [e[0] for e in eliminadas] or b in [e[0] for e in eliminadas]:
                continue
            if corr.loc[a, b] > umbral:
                eliminadas.append((b, a, round(float(corr.loc[a, b]), 3)))
    return X.drop(columns=[e[0] for e in eliminadas]), eliminadas
