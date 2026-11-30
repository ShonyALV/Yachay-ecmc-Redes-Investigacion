"""FASE 11 — Genera slides/presentacion_ecmc.pptx con python-pptx.

Uso:  python slides/build_slides.py
Requiere las figuras de figures/ (las genera el notebook) y las capturas del dashboard.
"""
from __future__ import annotations

import pickle
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
OUT = ROOT / "slides" / "presentacion_ecmc.pptx"

NAVY = RGBColor(0x14, 0x23, 0x3C)
INK = RGBColor(0x1F, 0x24, 0x2B)
MUTED = RGBColor(0x5F, 0x66, 0x70)
TINT = RGBColor(0xEE, 0xF3, 0xFA)
BLUE = RGBColor(0x25, 0x7D, 0xE0)
ORANGE = RGBColor(0xF4, 0x72, 0x30)
AQUA = RGBColor(0x00, 0xB8, 0x94)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ICE = RGBColor(0xCA, 0xDC, 0xFC)
HEAD, BODY = "Cambria", "Calibri"

R = pickle.load(open(ROOT / "data" / "processed" / "resultados.pkl", "rb"))

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
SW, SH = 13.333, 7.5


def bg(slide, color):
    f = slide.background.fill
    f.solid(); f.fore_color.rgb = color


def text(slide, x, y, w, h, runs, size=16, color=INK, font=BODY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=6):
    """runs: str o lista de párrafos; cada párrafo str o (str, dict opciones)."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    paras = runs if isinstance(runs, list) else [runs]
    for i, p in enumerate(paras):
        t, o = (p, {}) if isinstance(p, str) else p
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align; para.space_after = Pt(spacing)
        r = para.add_run(); r.text = t
        r.font.size = Pt(o.get("size", size)); r.font.bold = o.get("bold", bold)
        r.font.color.rgb = o.get("color", color); r.font.name = o.get("font", font)
        r.font.italic = o.get("italic", False)
    return tb


def title(slide, t, sub=None, dark=False):
    text(slide, 0.6, 0.38, 12.1, 0.8, t, size=34, color=WHITE if dark else NAVY, font=HEAD, bold=True)
    if sub:
        text(slide, 0.6, 1.12, 12.1, 0.45, sub, size=16, color=ICE if dark else MUTED)


def image(slide, path, x, y, w, h, align="center"):
    """Inserta la imagen ajustada a la caja (x, y, w, h) conservando su proporción."""
    iw, ih = Image.open(path).size
    s = min(w / iw, h / ih)
    pw, ph = iw * s, ih * s
    px = x + (w - pw) / 2 if align == "center" else x
    py = y + (h - ph) / 2
    return slide.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(pw), Inches(ph))


def card(slide, x, y, w, h, fill=TINT):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.08
    s.fill.solid(); s.fill.fore_color.rgb = fill; s.line.fill.background(); s.shadow.inherit = False
    return s


def stat(slide, x, y, w, num, label, color=BLUE, dark=False, numsize=40):
    text(slide, x, y, w, 0.75, num, size=numsize, color=color, font=HEAD, bold=True)
    text(slide, x, y + 0.78, w, 0.7, label, size=13, color=ICE if dark else MUTED)


def dot(slide, x, y, color, d=0.22):
    s = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    s.fill.solid(); s.fill.fore_color.rgb = color; s.line.fill.background()


def corto(nombre: str) -> str:
    """Nombre + primer apellido (formato hispano: Nombre1 Nombre2 Apellido1 Apellido2)."""
    w = nombre.split()
    return nombre if len(w) <= 2 else f"{w[0]} {w[2] if len(w) >= 4 else w[1]}"


def notas(slide, quien, guion):
    slide.notes_slide.notes_text_frame.text = f"Presenta: {quien}\n\n{guion}"


def footer(slide, n, dark=False):
    text(slide, 0.6, 7.0, 8, 0.3, "Red de investigación ECMC · Yachay Tech", size=10, color=ICE if dark else MUTED)
    text(slide, 11.7, 7.0, 1.0, 0.3, str(n), size=10, color=ICE if dark else MUTED, align=PP_ALIGN.RIGHT)


est = R["estructura"].set_index("Grafo")
Ridx = R["R"].pivot(index="Grafo", columns="Estrategia", values="R")
auc = R["auc"]
n = 0

# 1 — Portada --------------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, NAVY); n += 1
text(s, 0.8, 1.5, 11.5, 0.5, "APRENDIZAJE DE MÁQUINA · PROYECTO FINAL", size=14, color=ICE, bold=True)
text(s, 0.8, 2.1, 11.8, 1.9, "¿Quién sostiene la red de investigación de la ECMC?", size=44, color=WHITE, font=HEAD, bold=True)
text(s, 0.8, 3.95, 11.5, 0.9, "Aprendizaje no supervisado, graph feature engineering y robustez de redes sobre 847 obras de 43 docentes",
     size=20, color=ICE)
text(s, 0.8, 5.6, 11, 0.4, "Jhony Peñaherrera · Alejandro Ortiz", size=18, color=WHITE, bold=True)
text(s, 0.8, 6.05, 11, 0.4, "Escuela de Ciencias Matemáticas y Computacionales — Universidad Yachay Tech", size=14, color=ICE)
for i, c in enumerate([BLUE, ORANGE, AQUA]):
    dot(s, 11.2 + i * 0.42, 6.1, c, 0.3)
notas(s, "Jhony", "Buenos días. Presentamos un análisis de la red de investigación de nuestra Escuela: "
      "qué perfiles de docentes existen, si la estructura de red ayuda a descubrirlos y quién sostiene la conectividad. (≈20 s)")

# 2 — Problema y pregunta ---------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Problema y pregunta de investigación")
card(s, 0.6, 1.75, 7.2, 4.9)
text(s, 0.95, 2.05, 6.5, 4.4, [
    ("Pregunta 1", {"bold": True, "color": BLUE, "size": 15}),
    ("¿Las características estructurales de grafos de similitud entre docentes aportan valor al clustering frente a usar solo features del dominio?", {"size": 19, "color": INK}),
    ("", {"size": 8}),
    ("Pregunta 2", {"bold": True, "color": ORANGE, "size": 15}),
    ("¿Qué docentes y perfiles sostienen la conectividad de la red y cuáles son vulnerables?", {"size": 19, "color": INK}),
], spacing=8)
stat(s, 8.4, 1.9, 4.3, "847", "obras formales 2014–2026")
stat(s, 8.4, 3.55, 4.3, "43", "docentes con producción en 3 departamentos", color=ORANGE)
stat(s, 8.4, 5.2, 4.3, "4", "grafos: temático, editorial, colaboración externa y coautoría real", color=AQUA)
footer(s, n)
notas(s, "Jhony", "Partimos de dos preguntas. La primera es metodológica: si añadir información de red mejora el clustering de docentes. "
      "La segunda es institucional: quién sostiene la red y quién es vulnerable. El universo son 847 obras formales desde 2014, "
      "año de creación de Yachay, de 43 docentes de Matemáticas, Computación y Desarrollo Humano. (≈40 s)")

# 3 — Dataset y enriquecimiento ---------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Dataset: Excel de la Escuela + OpenAlex", "La atribución docente–obra viene del Excel; OpenAlex añade citas, topics, instituciones y h-index")
image(s, FIG / "01_produccion_tipos.png", 0.5, 1.75, 8.6, 4.9)
stat(s, 9.5, 1.85, 3.3, "91 %", "de las obras con match en OpenAlex (98,8 % de los DOI)")
stat(s, 9.5, 3.45, 3.3, "64 %", "de las obras con coautor de otro país", color=ORANGE)
stat(s, 9.5, 5.05, 3.3, "26 %", "de las obras pertenecen a un solo docente", color=AQUA)
footer(s, n)
notas(s, "Jhony", "Consolidamos las hojas del Excel y las enriquecimos con la API de OpenAlex: citas, topics, instituciones coautoras y "
      "h-index vía ORCID. El 91 % de las obras tiene match. La producción crece hasta 104 obras en 2022–2023 (2026 es parcial). "
      "Computación produce casi el doble que Matemáticas con la mitad de docentes, y la producción está muy concentrada. (≈45 s)")

# 4 — Domain features --------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "15 domain features en 8 dimensiones (sin RFM)")
dims = [("Productividad", "obras, obras/año activo"), ("Trayectoria", "años activo, % 2023–2026"),
        ("Impacto", "citas/obra (mediana), h-index"), ("Calidad editorial", "% Q1–Q2, SJR medio"),
        ("Perfil de publicación", "% artículos, capítulos, actas"), ("Colaboración", "autores/obra, % internacional"),
        ("Afiliación", "% afiliación Yachay"), ("Diversidad temática", "entropía de sublíneas")]
cols = [BLUE, ORANGE, AQUA, BLUE, ORANGE, AQUA, BLUE, ORANGE]
for i, (d, f) in enumerate(dims):
    cx, cy = 0.6 + (i % 2) * 3.35, 1.7 + (i // 2) * 1.25
    card(s, cx, cy, 3.15, 1.05)
    dot(s, cx + 0.22, cy + 0.22, cols[i])
    text(s, cx + 0.6, cy + 0.14, 2.45, 0.4, d, size=15, bold=True, color=INK)
    text(s, cx + 0.6, cy + 0.5, 2.45, 0.5, f, size=12, color=MUTED)
image(s, FIG / "04_correlaciones_domain.png", 7.4, 1.55, 5.5, 5.3)
footer(s, n)
notas(s, "Jhony", "Construimos 15 features por docente en ocho dimensiones, evitando RFM. Imputamos con la mediana, aplicamos log1p a "
      "conteos con cola larga y escalamos. Ningún par supera |r| = 0,9 (el máximo es obras–h-index, 0,88), así que conservamos todas. (≈40 s)")

# 5 — Grafos ------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Cuatro grafos, cuatro tipos de vínculo", "Construidos con información distinta a las features: qué investigan, dónde publican, con quién colaboran")
image(s, FIG / "05_grafos_departamento.png", 0.4, 1.6, 7.4, 5.35)
rows = [("Métrica", "G1", "G2", "G3", "Real"), ("Aislados", *[str(int(est.loc[g, "Aislados"])) for g in ["G1", "G2", "G3", "G_real"]]),
        ("Eficiencia", *[f"{est.loc[g, 'Eficiencia global']:.2f}" for g in ["G1", "G2", "G3", "G_real"]]),
        ("Assort. dpto.", *[f"{est.loc[g, 'Assortatividad dpto.']:.2f}" for g in ["G1", "G2", "G3", "G_real"]])]
tbl = s.shapes.add_table(4, 5, Inches(8.1), Inches(1.85), Inches(4.7), Inches(1.7)).table
for i, r in enumerate(rows):
    for j, v in enumerate(r):
        c = tbl.cell(i, j); c.text = v
        p = c.text_frame.paragraphs[0]; p.runs[0].font.size = Pt(13); p.runs[0].font.name = BODY
        p.runs[0].font.bold = i == 0 or j == 0
        p.runs[0].font.color.rgb = WHITE if i == 0 else INK
        p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
        c.fill.solid(); c.fill.fore_color.rgb = NAVY if i == 0 else (TINT if i % 2 else WHITE)
text(s, 8.1, 3.85, 4.7, 3.0, [
    ("kNN simétrico, k = 5, con umbral mínimo de similitud", {"bold": True, "size": 15}),
    ("G1 temático: conexo y dividido en dos bloques (Matemáticas vs. Computación + DH)", {"size": 14}),
    ("Coautoría real: 28 % de los docentes sin coautores internos", {"size": 14}),
], spacing=10)
footer(s, n)
notas(s, "Alejandro", "Construimos cuatro grafos: temático (coseno TF-IDF sobre sublíneas y topics), editorial (Jaccard de revistas), "
      "colaboración externa (Jaccard de instituciones) y la coautoría real como referencia. Usamos kNN simétrico con k = 5, que "
      "deja G1 conexo sin densificar demasiado. G1 separa claramente los departamentos (assortatividad 0,58). La red real es mucho "
      "más pobre: 12 docentes no tienen ningún coautor interno. (≈50 s)")

# 6 — Graph features ----------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Graph features: información nueva, no redundante", "Grado ponderado, betweenness, closeness, eigenvector y clustering en G1 y G2 (PageRank eliminado: r > 0,95 con el grado)")
image(s, FIG / "06_corr_domain_graph.png", 0.4, 1.75, 8.4, 5.1)
stat(s, 9.3, 2.0, 3.5, "0,21", "|r| medio entre domain y graph features", color=BLUE, numsize=48)
stat(s, 9.3, 3.9, 3.5, "10", "graph features tras eliminar redundancias", color=ORANGE, numsize=48)
text(s, 9.3, 5.55, 3.5, 1.2, "Tres conjuntos: Domain, Graph e Hybrid (Domain + Graph), cada uno con y sin PCA", size=14, color=INK)
footer(s, n)
notas(s, "Alejandro", "Calculamos seis centralidades por docente en G1 y G2, usando distancia = 1 − similitud. PageRank era casi idéntico al "
      "grado y lo eliminamos. La correlación media con las domain features es solo 0,21: los grafos aportan información nueva, "
      "condición necesaria para que la pregunta tenga sentido. (≈35 s)")

# 7 — Experimentos ------------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "18 configuraciones: 6 espacios × K-Means, Ward y GMM")
image(s, FIG / "10_heatmap_experimentos.png", 0.4, 1.3, 7.0, 5.65)
for i, (h, b, c) in enumerate([
        ("Graph: cohesión aparente", "Silhouette 0,31 y estabilidad 0,85 en su espacio, pero ≈ 0 en el espacio Domain: separa conectores de periféricos", ORANGE),
        ("Domain: los mejores perfiles", "Mejor silhouette en el espacio común (0,18–0,19) y mayor acuerdo con el departamento", BLUE),
        ("Hybrid: no mejora", "Silhouette común similar a Domain (0,15–0,18) y menor estabilidad", AQUA)]):
    cy = 1.5 + i * 1.75
    card(s, 7.8, cy, 5.0, 1.55)
    dot(s, 8.05, cy + 0.25, c)
    text(s, 8.45, cy + 0.15, 4.2, 0.4, h, size=16, bold=True)
    text(s, 8.45, cy + 0.55, 4.2, 0.95, b, size=13, color=MUTED)
footer(s, n)
notas(s, "Jhony", "Corrimos 18 configuraciones con k de 2 a 6 elegido por silhouette, evitando clústeres de menos de 3 docentes, y medimos "
      "la estabilidad con 50 bootstraps del 80 %. Ojo: la silhouette no es comparable entre espacios, así que medimos todas las "
      "particiones en el espacio Domain. Ahí las graph features solas no separan perfiles, e Hybrid no mejora a Domain. (≈55 s)")

# 8 — Perfiles ----------------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Tres perfiles de docentes (E2 Domain + PCA · K-Means)", "Estabilidad bootstrap 0,75 · la misma partición sin PCA")
image(s, FIG / "11_perfiles_clusters.png", 0.4, 1.65, 12.5, 3.4)
for i, (nm, d, c) in enumerate([
        ("Productores consolidados (18)", "45 obras, h = 9,5, la mayor diversidad temática · 11 de Computación", BLUE),
        ("Especialistas en revista (19)", "84 % artículos, SJR 0,54, 65 % internacional · 17 de Matemáticas", ORANGE),
        ("Incorporaciones recientes (6)", "98 % de la obra en 2023–2026, 9,2 citas/obra, baja colaboración internacional", AQUA)]):
    cx = 0.6 + i * 4.15
    card(s, cx, 5.25, 3.95, 1.55)
    dot(s, cx + 0.22, 5.48, c)
    text(s, cx + 0.6, 5.38, 3.2, 0.4, nm, size=15, bold=True)
    text(s, cx + 0.6, 5.8, 3.2, 0.95, d, size=12.5, color=MUTED)
footer(s, n)
notas(s, "Jhony", "La configuración interpretada da tres perfiles claros. Productores consolidados: mucho volumen, h-index alto y temas "
      "diversos, sobre todo de Computación. Especialistas en revista: pocos trabajos pero en revista, con más SJR e internacionalización, "
      "casi todos matemáticos. Incorporaciones recientes: poca obra, muy reciente y con alto impacto por obra. (≈45 s)")

# 9 — Comunidades -------------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Comunidades: la red recupera lo que el clustering no ve", "Louvain, Leiden y Greedy coinciden (NMI ≥ 0,95 en G1; modularidad 0,58)")
image(s, FIG / "13_nmi_particiones.png", 0.4, 1.6, 6.4, 5.35)
image(s, FIG / "15_comunidades_G1_G2.png", 6.9, 1.7, 6.0, 2.9)
for i, (num, lab, c) in enumerate([("0,57", "NMI comunidades G1 vs. departamento (clustering ≤ 0,30)", BLUE),
                                   ("0,71", "NMI comunidades G1 vs. G2: tema y revista van juntos", ORANGE),
                                   ("0,40", "NMI máximo clúster Domain vs. comunidad (G2)", AQUA)]):
    stat(s, 7.0 + i * 2.0, 4.9, 1.9, num, lab, color=c, numsize=30)
footer(s, n)
notas(s, "Alejandro", "Los tres algoritmos de comunidades coinciden casi por completo. Las comunidades temáticas recuperan el departamento "
      "mucho mejor que cualquier clustering (NMI 0,57 frente a 0,30). Las comunidades de G1 y G2 se parecen mucho entre sí y a la "
      "coautoría real: se colabora con quien investiga lo mismo y publica en los mismos sitios. Clústeres y comunidades son vistas "
      "complementarias: cómo produce cada docente frente a con quién se relaciona. (≈50 s)")

# 10 — Robustez ---------------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Robustez: aguanta el azar, no los ataques", "Eliminación nodo a nodo hasta el 50 %, recalculando la centralidad; aleatorio = 100 ejecuciones")
image(s, FIG / "16_robustez_gcc.png", 0.4, 1.7, 12.5, 3.6)
for i, (g, lab) in enumerate([("G1", "Temático"), ("G2", "Editorial"), ("G_real", "Coautoría real")]):
    cx = 0.8 + i * 4.15
    text(s, cx, 5.45, 3.8, 0.4, f"Índice R · {lab}", size=13, color=MUTED, bold=True)
    text(s, cx, 5.85, 3.8, 0.6, [(f"{Ridx.loc[g, 'betweenness']:.2f}  vs  {Ridx.loc[g, 'aleatorio']:.2f}", {"size": 28, "bold": True, "color": NAVY, "font": HEAD})])
    text(s, cx, 6.45, 3.8, 0.4, "ataque por betweenness vs. aleatorio", size=12, color=MUTED)
footer(s, n)
notas(s, "Alejandro", "Simulamos la salida de docentes. Los fallos aleatorios casi no dañan las redes de similitud, pero el ataque por "
      "betweenness es devastador: en G1 basta con quitar 3 docentes (7 %) para que la componente gigante caiga del 100 % al 56 %, "
      "porque son los puentes entre los dos bloques. La coautoría real es la más frágil: índice R de 0,11 frente a 0,24 al azar. (≈50 s)")

# 11 — Críticos y vulnerables --------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "¿Quién sostiene la red y quién queda aislado?")
image(s, FIG / "19_degradacion_G1.png", 0.4, 1.3, 12.5, 3.3)
nombre = R["features"].set_index("ID docente")["Nombre de presentación"]
for i, (g, lab, c) in enumerate([("G1", "Temático (G1)", BLUE), ("G2", "Editorial (G2)", ORANGE), ("G_real", "Coautoría real", AQUA)]):
    cx = 0.6 + i * 3.25
    card(s, cx, 4.75, 3.05, 2.1)
    text(s, cx + 0.2, 4.85, 2.7, 0.35, f"5 más críticos · {lab}", size=13, bold=True, color=c)
    text(s, cx + 0.2, 5.25, 2.8, 1.6, [(f"{k + 1}. {corto(nombre[u])}", {"size": 12.5})
                                    for k, u in enumerate(R["ordenes"][(g, "betweenness")][:5])], spacing=1)
text(s, 10.5, 4.8, 2.4, 2.1, [("Perfiles", {"bold": True, "size": 14}),
                             ("Productores consolidados: 56–72 % eliminados en los ataques", {"size": 12.5}),
                             ("Incorporaciones recientes y DH: los primeros en quedar aislados", {"size": 12.5})], spacing=6)
footer(s, n)
notas(s, "Alejandro", "Los docentes críticos cambian según el tipo de vínculo: en G1 son puentes entre Matemáticas y Computación, en G2 "
      "matemáticos que comparten revistas, y en la coautoría real, docentes de Computación. Los productores consolidados sostienen la "
      "red; las incorporaciones recientes y Desarrollo Humano son los primeros en quedar desconectados. (≈45 s)")

# 12 — Experimento extra -------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Colaboraciones potenciales no realizadas", "Pares muy similares temáticamente que nunca han publicado juntos")
image(s, FIG / "20_roc_coautoria.png", 0.5, 1.7, 4.8, 4.6)
stat(s, 0.8, 6.0, 4.5, f"AUC {auc['coseno']:.2f}", "", color=BLUE, numsize=24)
tp = R["top_pares"].head(8)
tbl = s.shapes.add_table(len(tp) + 1, 4, Inches(5.7), Inches(1.75), Inches(7.1), Inches(4.6)).table
hdr = ["Docente A", "Docente B", "Coseno", "Interdpto."]
for j, h in enumerate(hdr):
    c = tbl.cell(0, j); c.text = h
for i, (_, r) in enumerate(tp.iterrows(), 1):
    vals = [corto(r["Docente A"]), corto(r["Docente B"]),
            f"{r['coseno']:.2f}", r["Interdepartamental"]]
    for j, v in enumerate(vals):
        tbl.cell(i, j).text = v
for i in range(len(tp) + 1):
    for j in range(4):
        c = tbl.cell(i, j); p = c.text_frame.paragraphs[0]
        p.runs[0].font.size = Pt(13); p.runs[0].font.name = BODY; p.runs[0].font.bold = i == 0
        p.runs[0].font.color.rgb = WHITE if i == 0 else INK
        c.fill.solid(); c.fill.fore_color.rgb = NAVY if i == 0 else (TINT if i % 2 else WHITE)
text(s, 5.7, 6.5, 7.1, 0.4, "Top 15 completo en el dashboard · 2 pares interdepartamentales (Castillo–Infante, Peluffo–Tirado)", size=12, color=MUTED)
footer(s, n)
notas(s, "Jhony", f"¿Sirve la similitud temática para recomendar colaboraciones? Primero lo validamos: el coseno temático predice la "
      f"coautoría real con un ROC-AUC de {auc['coseno']:.2f}. Luego listamos los pares más similares que nunca han publicado juntos. "
      "La mayoría son de Matemáticas, y hay dos pares interdepartamentales que ayudarían a reforzar los puentes frágiles. (≈40 s)")

# 13 — Dashboard ---------------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Dashboard interactivo (D3.js)", "Abre dashboard/index.html con doble clic: red, ficha del docente, PCA, experimentos, NMI, robustez y colaboraciones")
image(s, FIG / "dash_red.png", 0.4, 1.65, 7.9, 5.25)
image(s, FIG / "dash_rob.png", 8.5, 1.65, 4.45, 2.55)
image(s, FIG / "dash_exp.png", 8.5, 4.35, 4.45, 2.55)
footer(s, n)
notas(s, "Alejandro", "Todo el análisis se puede explorar en un dashboard D3 que funciona sin servidor. Se puede cambiar de grafo, colorear "
      "por departamento, clúster o comunidad, abrir la ficha de cada docente con sus cinco más similares, y en robustez mover un "
      "control para ver cómo se degrada la red. (≈35 s, demo opcional)")

# 14 — Conclusiones -------------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, NAVY); n += 1
title(s, "Conclusiones", dark=True)
items = [("1", "Las graph features no mejoran el clustering", "Capturan posición (conectores/periféricos), no desempeño; Hybrid ≈ Domain y menos estable. PCA estabiliza (0,42 → 0,69)."),
         ("2", "Pero la red sí aporta valor", "Las comunidades recuperan el departamento (NMI 0,57) y la similitud temática predice la coautoría (AUC 0,92)."),
         ("3", "La ECMC depende de pocos puentes", "3 docentes parten la red temática; la coautoría real es la más frágil. Los recién llegados y DH se aíslan primero."),
         ("4", "Acciones", "Retener a los docentes puente, mentoría para nuevas incorporaciones e impulsar las 15 colaboraciones potenciales.")]
for i, (k, h, b) in enumerate(items):
    cx, cy = 0.6 + (i % 2) * 6.2, 1.55 + (i // 2) * 2.55
    card(s, cx, cy, 5.95, 2.3, fill=RGBColor(0x1F, 0x33, 0x55))
    text(s, cx + 0.3, cy + 0.25, 0.6, 0.7, k, size=32, bold=True, color=[BLUE, ORANGE, AQUA, ICE][i], font=HEAD)
    text(s, cx + 1.0, cy + 0.3, 4.75, 0.5, h, size=18, bold=True, color=WHITE)
    text(s, cx + 1.0, cy + 0.85, 4.75, 1.4, b, size=14, color=ICE)
text(s, 0.6, 6.75, 12, 0.4, "Limitaciones: N = 43 · cobertura de OpenAlex del 91 % · 2026 parcial · sublíneas inferidas del título", size=12, color=ICE)
notas(s, "Jhony y Alejandro", "Jhony: respondiendo a la primera pregunta, las graph features no mejoran el clustering de perfiles: miden "
      "otra cosa. Alejandro: pero la red sí aporta, con comunidades, predicción de coautoría y robustez. La Escuela depende de pocos "
      "docentes puente y los recién llegados son vulnerables. Proponemos retener a esos puentes, crear mentorías e impulsar las "
      "colaboraciones potenciales. Gracias. (≈50 s)")

prs.save(OUT)
print(f"{OUT.name}: {n} diapositivas")
