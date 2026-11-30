"""Carga del Excel consolidado de la ECMC y definición del universo de análisis.

Universo: obras con ``Formal (1/0) == 1`` y ``Año de análisis >= 2014``
(año de creación de Yachay Tech). La atribución docente–obra proviene
SIEMPRE del Excel.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "ECMC_Consolidado_Historico_Corregido.xlsx"
PROCESSED = ROOT / "data" / "processed"
OPENALEX_DIR = ROOT / "data" / "openalex"
FIGURES = ROOT / "figures"

ANIO_MIN = 2014
ANIO_PARCIAL = 2026  # corte 26/11/2026
SEED = 42


def normalizar_doi(doi) -> str | None:
    if doi is None or (isinstance(doi, float) and pd.isna(doi)):
        return None
    d = str(doi).strip().lower()
    for p in ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "http://dx.doi.org/", "doi:"):
        if d.startswith(p):
            d = d[len(p):]
    d = d.strip()
    return d or None


def _leer(hoja: str) -> pd.DataFrame:
    return pd.read_excel(RAW, sheet_name=hoja)


def cargar_datos(verbose: bool = True) -> dict[str, pd.DataFrame]:
    """Devuelve un diccionario con las tablas filtradas al universo."""
    docentes = _leer("Docentes")
    pubs = _leer("Publicaciones")
    dp = _leer("Docente_Publicacion")
    sjr = _leer("Cuartiles_SJR")
    ols = _leer("Obra_Linea_Sublinea")
    coaut = _leer("Coautorias_Escuela")
    lineas = _leer("Lineas_y_Sublineas")

    pubs = pubs[(pubs["Formal (1/0)"] == 1) & (pubs["Año de análisis"] >= ANIO_MIN)].copy()
    pubs["Año de análisis"] = pubs["Año de análisis"].astype(int)
    pubs["doi_norm"] = pubs["DOI de la obra"].map(normalizar_doi)
    obras = set(pubs["ID obra"])

    dp = dp[(dp["Formal (1/0)"] == 1) & (dp["ID obra"].isin(obras))].copy()
    dp["Año de análisis"] = dp["Año de análisis"].astype(int)
    dp = dp.drop_duplicates(["ID docente", "ID obra"])

    sjr = sjr[sjr["ID obra"].isin(obras)].copy()
    ols = ols[ols["ID obra"].isin(obras)].copy()

    activos = set(dp["ID docente"])
    docentes = docentes.copy()
    docentes["con_produccion"] = docentes["ID docente"].isin(activos)

    if verbose:
        print(f"Universo: {len(pubs)} obras formales ({ANIO_MIN}–{ANIO_PARCIAL}), "
              f"{len(activos)} docentes con producción, {len(dp)} pares docente–obra, "
              f"{pubs['doi_norm'].notna().sum()} obras con DOI.")
    return dict(docentes=docentes, pubs=pubs, dp=dp, sjr=sjr, ols=ols,
                coaut=coaut, lineas=lineas)


def coautoria_universo(dp: pd.DataFrame) -> pd.DataFrame:
    """Coautorías internas reconstruidas sobre el universo (obras formales >= 2014).

    La hoja ``Coautorias_Escuela`` incluye obras anteriores a 2014; por coherencia
    se recalculan los pesos (publicaciones compartidas) usando solo el universo.
    """
    rows = []
    for obra, g in dp.groupby("ID obra"):
        ids = sorted(g["ID docente"].unique())
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                rows.append((ids[i], ids[j], obra))
    e = pd.DataFrame(rows, columns=["a", "b", "obra"])
    return (e.groupby(["a", "b"]).agg(peso=("obra", "nunique"),
                                      obras=("obra", lambda s: ";".join(sorted(s))))
            .reset_index())
