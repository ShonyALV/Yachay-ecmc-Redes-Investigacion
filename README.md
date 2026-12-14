# Red de investigación de la ECMC — Yachay Tech

**Aprendizaje no supervisado + Graph Feature Engineering + Robustez de redes**

Integrantes: **Jhony Peñaherrera** y **Alejandro Ortiz** · Asignatura: Aprendizaje de Máquina

## Pregunta de investigación

¿Las características estructurales de grafos de similitud entre docentes aportan valor al *clustering* no supervisado frente a usar solo características del dominio (productividad, impacto, calidad, colaboración)? ¿Qué docentes y perfiles sostienen la conectividad de la red y cuáles son vulnerables?

## Datos

- `data/raw/ECMC_Consolidado_Historico_Corregido.xlsx`: Excel consolidado de la Escuela (hojas `Docentes`, `Publicaciones`, `Docente_Publicacion`, `Cuartiles_SJR`, `Obra_Linea_Sublinea`, `Coautorias_Escuela`).
- **Universo:** obras con `Formal (1/0) == 1` y `Año de análisis ≥ 2014`, es decir, **847 obras** de **43 docentes** (984 pares docente–obra). 2026 es un año parcial (corte 26/11/2026).
- **Enriquecimiento OpenAlex:** citas, *keywords*, *topics*, instituciones coautoras y h-index (vía ORCID). Cobertura: 771/847 obras (91,0 %), es decir, el 98,8 % de las obras con DOI. La atribución docente–obra viene siempre del Excel.
- Los nombres de los docentes se usan con su consentimiento.

## Resultados principales

| | |
|---|---|
| Perfiles (E2 Domain+PCA · K-Means, k = 3, estabilidad 0,75) | Productores consolidados y diversificados (18) · Especialistas en revista con proyección internacional (19) · Incorporaciones recientes de alto impacto por obra (6) |
| ¿Aportan valor las graph features al clustering? | No como sustituto (silhouette ≈ 0 en el espacio común: separan conectores de periféricos) ni como complemento (Hybrid ≈ Domain y menos estable). Sí aportan como análisis de red: las comunidades recuperan el departamento (NMI 0,57 frente a ≤ 0,30 del clustering) |
| Robustez | El ataque por *betweenness* es el más dañino (índice R en G1: 0,17 frente a 0,34 al azar); quitar 3 docentes parte la red temática. La coautoría real es la red más frágil |
| Colaboraciones potenciales | La similitud temática predice la coautoría (ROC-AUC 0,92); top 15 de pares recomendados (2 interdepartamentales) |

## Cómo reproducir

```bash
# 1. Entorno (Python 3.12)
python -m venv .venv
.venv\Scripts\activate            # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
python -m ipykernel install --user --name ecmc --display-name "Python (ecmc)"

# 2. Clave de OpenAlex (https://openalex.org/settings/api)
copy .env.example .env            # y edita OPENALEX_API_KEY

# 3. Enriquecimiento (usa la caché de data/openalex/ si existe)
python scripts/01_openalex_enrich.py

# 4. Notebook completo (genera figures/, data/processed/ y dashboard/data.js)
jupyter nbconvert --to notebook --execute --inplace notebooks/proyecto_ecmc.ipynb

# 5. (Opcional) Regenerar solo el dashboard desde los resultados guardados
python -m src.export

# 6. Diapositivas (versión técnica y versión para público no técnico)
python slides/build_slides.py
python slides/build_slides_publico.py
```

**Dashboard:** abre `dashboard/index.html` con doble clic (no necesita servidor; carga D3 v7.9.0 desde cdnjs). Admite enlaces directos como `index.html#rob:10:light` (vista, % eliminado y tema) o `index.html#red:D07` (ficha de un docente).

Pestañas con filtros en vivo (cuartil SJR, afiliación Yachay, área), calculados en el navegador por `dashboard/analisis.js` (reproduce exactamente los grafos y el ataque de `src/graphs.py` y `src/robustness.py`):

- **Red interactiva → «Filtrar por producción»**: reconstruye la red temática o de coautoría solo con las obras del filtro (cuartil, afiliación, rango de años); el tamaño del nodo es el n.º de obras y el botón ▶ anima la red año a año (producción acumulada).
- **Producción por año** (`#prod`): obras por año apiladas por cuartil o por afiliación, indicadores, detalle por año y docentes con más obras.
- **Robustez → ¿Quién sostiene la red de un área?**: reconstruye la red temática (G1) o de coautoría con los docentes del área y las obras filtradas, y elimina paso a paso al de mayor betweenness (botón ▶ Reproducir).
- **Colaboraciones potenciales**: filtro por áreas; muestra solo pares dentro de las áreas elegidas o pares de esas áreas con cualquier otra (nunca dos docentes de áreas no seleccionadas).

> En Windows conviene definir `PYTHONUTF8=1` si la consola muestra errores de codificación.

## Estructura del repositorio

```
data/raw/            Excel original
data/openalex/       caché JSON crudo de OpenAlex (ignorada por git)
data/processed/      CSV limpios: obras_openalex, obra_institucion, obra_keyword, obra_topic,
                     citas_internas, docentes_openalex, dataset_hibrido, experimentos_clustering,
                     colaboraciones_potenciales y resultados.pkl
scripts/01_openalex_enrich.py   Fase 1: enriquecimiento con OpenAlex
src/
  data.py            carga del Excel y definición del universo
  features.py        domain features, tratamiento y redundancia
  graphs.py          similitudes, grafos kNN, métricas estructurales, centralidades, predicción de coautoría
  clustering.py      PCA, 18 configuraciones, estabilidad bootstrap, perfiles y ablación
  communities.py     Louvain, Leiden, Greedy y comparación ARI/NMI/AMI
  robustness.py      ataques (grado y betweenness recalculados), fallos aleatorios, índice R, vulnerabilidad
  plots.py           figuras reutilizables
  export.py          exportación a dashboard/data.js
notebooks/proyecto_ecmc.ipynb   análisis completo, ejecutado y comentado (secciones 1–8)
figures/             PNG para las diapositivas (incluye capturas del dashboard)
dashboard/           index.html + data.js (D3.js) + analisis.js (filtros, grafos y ataques en el navegador)
slides/              estilo.py (estilo común), build_slides.py → presentacion_ecmc.pptx/.pdf (técnica),
                     build_slides_publico.py → presentacion_ecmc_publico.pptx/.pdf (público no técnico)
```

## Decisiones metodológicas clave

- **Sin RFM:** 15 features en 8 dimensiones (productividad, trayectoria, impacto, calidad editorial, perfil de publicación, colaboración, afiliación y diversidad temática).
- **Grafos con información distinta a las features:** G1 temático (coseno TF-IDF de sublíneas y *topics*), G2 editorial (Jaccard de fuentes) y G3 de colaboración externa (Jaccard de instituciones). La coautoría interna G_real sirve como referencia y se reconstruye sobre el universo.
- **Aristas:** kNN simétrico con k = 5 y un umbral mínimo de similitud; se comparan k ∈ {3, 5, 7}.
- **Evaluación justa entre espacios:** además de las métricas internas, se mide la silhouette de todas las particiones en el espacio Domain escalado, y la estabilidad con 50 bootstraps del 80 %.
- Semilla fija: **42**.

## Limitaciones

N = 43; cobertura de OpenAlex del 91 % (las obras sin DOI no aportan citas, *topics* ni instituciones); 2026 parcial; sublíneas sugeridas a partir del título; el h-index de OpenAlex abarca toda la carrera.
