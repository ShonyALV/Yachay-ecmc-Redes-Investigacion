"""FASE 1 — Enriquecimiento de las obras del universo con OpenAlex.

Uso:  python scripts/01_openalex_enrich.py

- Lee OPENALEX_API_KEY de .env (obligatoria).
- Consulta /works?filter=doi:a|b|... en lotes de <=100 DOI y /authors/orcid:<ORCID>.
- Cachea el JSON crudo en data/openalex/ (si existe la caché no vuelve a consultar).
- Genera en data/processed/: obras_openalex.csv, obra_institucion.csv, obra_keyword.csv,
  obra_topic.csv, citas_internas.csv, docentes_openalex.csv.

La atribución docente–obra viene SIEMPRE del Excel; OpenAlex solo agrega atributos.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data import OPENALEX_DIR, PROCESSED, ROOT, cargar_datos, normalizar_doi  # noqa: E402

BASE = "https://api.openalex.org"
LOTE = 100


def es_yachay(nombre: str | None) -> bool:
    return bool(nombre) and "yachay" in nombre.lower()


def get_json(url: str, params: dict, max_reintentos: int = 6) -> dict | None:
    espera = 2.0
    for intento in range(max_reintentos):
        try:
            r = requests.get(url, params=params, timeout=60)
        except requests.RequestException as e:
            print(f"  error de red ({e}); reintento en {espera:.0f}s")
            time.sleep(espera); espera *= 2
            continue
        if r.status_code == 200:
            return r.json()
        if r.status_code == 404:
            return None
        if r.status_code in (429, 500, 502, 503, 504):
            print(f"  HTTP {r.status_code}; backoff {espera:.0f}s")
            time.sleep(espera); espera *= 2
            continue
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
    raise RuntimeError(f"Fallo tras {max_reintentos} reintentos: {url}")


def descargar_works(dois: list[str], params_base: dict) -> list[dict]:
    cache = OPENALEX_DIR / "works"
    cache.mkdir(parents=True, exist_ok=True)
    works = []
    for i in range(0, len(dois), LOTE):
        f = cache / f"lote_{i // LOTE:03d}.json"
        if f.exists():
            data = json.loads(f.read_text(encoding="utf-8"))
        else:
            lote = dois[i:i + LOTE]
            params = dict(params_base, filter="doi:" + "|".join(lote), per_page=100)
            data = get_json(f"{BASE}/works", params)
            f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            print(f"  lote {i // LOTE}: {len(data.get('results', []))} resultados")
            time.sleep(0.2)
        works.extend(data.get("results", []))
    return works


def descargar_autores(orcids: dict[str, str], params_base: dict) -> dict[str, dict | None]:
    cache = OPENALEX_DIR / "authors"
    cache.mkdir(parents=True, exist_ok=True)
    out = {}
    for did, orcid in orcids.items():
        f = cache / f"{did}.json"
        if f.exists():
            out[did] = json.loads(f.read_text(encoding="utf-8"))
            continue
        data = get_json(f"{BASE}/authors/orcid:{orcid}", params_base)
        f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        out[did] = data
        time.sleep(0.1)
    return out


def main() -> None:
    load_dotenv(ROOT / ".env")
    key = os.getenv("OPENALEX_API_KEY", "").strip()
    if not key or key == "tu_clave_aqui":
        sys.exit("Falta OPENALEX_API_KEY en .env (créala en https://openalex.org/settings/api).")
    params_base = {"api_key": key}
    if os.getenv("OPENALEX_MAILTO"):
        params_base["mailto"] = os.getenv("OPENALEX_MAILTO")

    d = cargar_datos()
    pubs, docentes = d["pubs"], d["docentes"]
    PROCESSED.mkdir(parents=True, exist_ok=True)

    # ---------- obras ----------
    dois = sorted(pubs["doi_norm"].dropna().unique())
    works = descargar_works(dois, params_base)
    doi2obra = pubs.dropna(subset=["doi_norm"]).groupby("doi_norm")["ID obra"].apply(list).to_dict()

    filas, inst_rows, kw_rows, topic_rows, refs = [], [], [], [], {}
    vistos = set()
    for w in works:
        doi = normalizar_doi(w.get("doi"))
        for obra in doi2obra.get(doi, []):
            if obra in vistos:
                continue
            vistos.add(obra)
            pt = w.get("primary_topic") or {}
            src = ((w.get("primary_location") or {}).get("source") or {})
            insts = {}
            for a in w.get("authorships", []):
                for ins in a.get("institutions", []):
                    if ins.get("id"):
                        insts[ins["id"]] = ins
            externas = {k: v for k, v in insts.items() if not es_yachay(v.get("display_name"))}
            paises = {v.get("country_code") for v in insts.values() if v.get("country_code")}
            filas.append({
                "ID obra": obra, "doi": doi, "openalex_id": w.get("id"),
                "cited_by_count": w.get("cited_by_count", 0),
                "publication_year_oa": w.get("publication_year"),
                "type_oa": w.get("type"),
                "source_id": src.get("id"), "source_name": src.get("display_name"),
                "primary_topic": pt.get("display_name"),
                "primary_subfield": (pt.get("subfield") or {}).get("display_name"),
                "primary_field": (pt.get("field") or {}).get("display_name"),
                "primary_domain": (pt.get("domain") or {}).get("display_name"),
                "n_autores_oa": len(w.get("authorships", [])),
                "n_instituciones": len(insts), "n_inst_externas": len(externas),
                "paises": ";".join(sorted(paises)),
                "internacional": int(any(p != "EC" for p in paises)),
                "n_referencias": len(w.get("referenced_works", [])),
            })
            for iid, ins in insts.items():
                inst_rows.append({"ID obra": obra, "institution_id": iid,
                                  "institution_name": ins.get("display_name"),
                                  "country_code": ins.get("country_code"),
                                  "es_yachay": int(es_yachay(ins.get("display_name")))})
            for k in w.get("keywords", []) or []:
                kw_rows.append({"ID obra": obra, "keyword": k.get("display_name"), "score": k.get("score")})
            for t in w.get("topics", []) or []:
                topic_rows.append({"ID obra": obra, "topic_id": t.get("id"), "topic": t.get("display_name"),
                                   "score": t.get("score"),
                                   "subfield": (t.get("subfield") or {}).get("display_name"),
                                   "field": (t.get("field") or {}).get("display_name")})
            refs[obra] = (w.get("id"), w.get("referenced_works", []))

    obras_oa = pd.DataFrame(filas)
    obras_oa.to_csv(PROCESSED / "obras_openalex.csv", index=False)
    pd.DataFrame(inst_rows).to_csv(PROCESSED / "obra_institucion.csv", index=False)
    pd.DataFrame(kw_rows).to_csv(PROCESSED / "obra_keyword.csv", index=False)
    pd.DataFrame(topic_rows).to_csv(PROCESSED / "obra_topic.csv", index=False)

    oa2obra = {v[0]: k for k, v in refs.items()}
    citas = [{"obra_citante": o, "obra_citada": oa2obra[r]}
             for o, (_, rr) in refs.items() for r in rr if r in oa2obra and oa2obra[r] != o]
    pd.DataFrame(citas, columns=["obra_citante", "obra_citada"]).to_csv(PROCESSED / "citas_internas.csv", index=False)

    # ---------- docentes ----------
    act = docentes[docentes["con_produccion"] & docentes["ORCID identificado"].notna()]
    orcids = dict(zip(act["ID docente"], act["ORCID identificado"].str.strip()))
    autores = descargar_autores(orcids, params_base)
    drows = []
    for did, a in autores.items():
        ss = (a or {}).get("summary_stats") or {}
        drows.append({"ID docente": did, "orcid": orcids[did],
                      "openalex_author_id": (a or {}).get("id"),
                      "h_index": ss.get("h_index"), "i10_index": ss.get("i10_index"),
                      "works_count": (a or {}).get("works_count"),
                      "cited_by_count_autor": (a or {}).get("cited_by_count")})
    pd.DataFrame(drows).to_csv(PROCESSED / "docentes_openalex.csv", index=False)

    n = len(pubs); m = len(obras_oa)
    print(f"Cobertura OpenAlex: {m}/{n} obras ({m / n:.1%}); "
          f"{m}/{len(dois)} DOI con match ({m / max(len(dois), 1):.1%}).")
    print(f"Instituciones: {len(inst_rows)} filas; keywords: {len(kw_rows)}; topics: {len(topic_rows)}; "
          f"citas internas: {len(citas)}")
    print(f"Docentes con perfil OpenAlex: {sum(r['openalex_author_id'] is not None for r in drows)}/{len(drows)}")


if __name__ == "__main__":
    main()
