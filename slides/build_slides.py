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



def tabla(slide, rows, x, y, w, h, size=12, first_col_left=True, col_w=None):
    """Tabla con cabecera azul marino y filas alternas."""
    t = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h)).table
    if col_w:
        for j, cw in enumerate(col_w):
            t.columns[j].width = Inches(cw)
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            c = t.cell(i, j); c.text = str(v)
            c.margin_left = c.margin_right = Inches(0.06); c.margin_top = c.margin_bottom = Inches(0.03)
            p = c.text_frame.paragraphs[0]; p.runs[0].font.size = Pt(size); p.runs[0].font.name = BODY
            p.runs[0].font.bold = i == 0
            p.runs[0].font.color.rgb = WHITE if i == 0 else INK
            p.alignment = PP_ALIGN.LEFT if (j == 0 and first_col_left) else PP_ALIGN.CENTER
            c.fill.solid(); c.fill.fore_color.rgb = NAVY if i == 0 else (TINT if i % 2 else WHITE)
    return t


def dc(x):
    """Número con 2 decimales y coma decimal (formato español)."""
    return f"{x:.2f}".replace(".", ",")


def num(slide, x, y, w, value, label, color=BLUE, size=26):
    """Cifra destacada compacta: número grande y etiqueta corta debajo."""
    text(slide, x, y, w, 0.5, value, size=size, color=color, font=HEAD, bold=True)
    text(slide, x, y + 0.52, w, 0.6, label, size=11.5, color=MUTED, spacing=0)


est = R["estructura"].set_index("Grafo")
Ridx = R["R"].pivot(index="Grafo", columns="Estrategia", values="R")
auc = R["auc"]
EXP = R["experimentos"]
estab = EXP.groupby("Exp")["Estabilidad (ARI)"].mean()
nombre = R["features"].set_index("ID docente")["Nombre de presentación"]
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
notas(s, "Jhony", "Buenos días. Analizamos la red de investigación de nuestra Escuela: qué perfiles de docentes existen, si la "
      "estructura de red ayuda a descubrirlos y quién sostiene la conectividad. (≈15 s)")

# 2 — Problema, datos y domain features (EDA + DFE) ---------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Problema, datos y domain features",
      "Excel de producción de la Escuela + API de OpenAlex · 847 obras formales (2014–2026) de 43 docentes en 3 departamentos")
card(s, 0.6, 1.75, 6.1, 1.5)
text(s, 0.85, 1.88, 5.7, 1.3, [
    ("P1 · ¿Las graph features aportan valor al clustering frente a usar solo features del dominio?", {"size": 15, "bold": True, "color": NAVY}),
    ("P2 · ¿Qué docentes y perfiles sostienen la red y cuáles son vulnerables?", {"size": 15, "bold": True, "color": NAVY}),
], spacing=10)
image(s, FIG / "01_produccion_tipos.png", 0.5, 3.4, 6.3, 2.4)
num(s, 0.6, 5.95, 2.0, "91 %", "obras con match en OpenAlex")
num(s, 2.65, 5.95, 2.0, "64 %", "obras con coautor de otro país", color=ORANGE)
num(s, 4.7, 5.95, 2.0, "0,88", "máx. |r| entre features: ninguna se descarta", color=AQUA)
text(s, 7.1, 1.75, 5.7, 0.4, "15 features propias en 8 dimensiones (sin RFM)", size=16, bold=True, color=INK)
dims = [("Productividad", "obras, obras/año activo"), ("Trayectoria", "años activo, % 2023–2026"),
        ("Impacto", "citas/obra (mediana), h-index"), ("Calidad editorial", "% Q1–Q2, SJR medio"),
        ("Tipo de publicación", "% artículos, capítulos, actas"), ("Colaboración", "autores/obra, % internacional"),
        ("Afiliación", "% afiliación Yachay"), ("Diversidad temática", "entropía de sublíneas")]
cols = [BLUE, ORANGE, AQUA, BLUE, ORANGE, AQUA, BLUE, ORANGE]
for i, (d, f) in enumerate(dims):
    cx, cy = 7.1 + (i % 2) * 2.9, 2.25 + (i // 2) * 1.02
    card(s, cx, cy, 2.75, 0.9)
    dot(s, cx + 0.18, cy + 0.17, cols[i], 0.18)
    text(s, cx + 0.48, cy + 0.1, 2.2, 0.35, d, size=13.5, bold=True, color=INK)
    text(s, cx + 0.48, cy + 0.44, 2.2, 0.4, f, size=11, color=MUTED)
text(s, 7.1, 6.4, 5.7, 0.5, "Preprocesamiento: imputación por mediana · log1p en conteos de cola larga · estandarización",
     size=11.5, color=MUTED)
footer(s, n)
notas(s, "Jhony", "Nos planteamos dos preguntas: si la información de red mejora el clustering de docentes, y quién sostiene la red. "
      "Consolidamos el Excel de la Escuela y lo enriquecimos con OpenAlex: citas, topics, instituciones y h-index. El 91 % de las "
      "obras tiene match. La producción crece hasta 2022–2023 y Computación produce casi el doble que Matemáticas. Diseñamos 15 "
      "features propias en ocho dimensiones, sin RFM. Ningún par supera |r| = 0,9, así que conservamos todas. (≈70 s)")

# 3 — Grafos, análisis estructural y graph features --------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Cuatro grafos y sus graph features",
      "Nodos = docentes · aristas = kNN simétrico (k = 5) con umbral mínimo, ponderadas por la similitud · distancia = 1 − similitud")
image(s, FIG / "05_grafos_departamento.png", 0.4, 1.6, 6.2, 5.3)
G4 = ["G1", "G2", "G3", "G_real"]
rows = [("Grafo", "Similitud", "Dens.", "Aisl.", "Efic.", "Assort.")]
for g, lab, med in [("G1", "G1 temático", "Coseno TF-IDF"), ("G2", "G2 editorial", "Jaccard revistas"),
                    ("G3", "G3 colab. ext.", "Jaccard instit."), ("G_real", "Coautoría", "Real (ref.)")]:
    rows.append((lab, med, f"{dc(est.loc[g, 'Densidad'])}", str(int(est.loc[g, "Aislados"])),
                 f"{dc(est.loc[g, 'Eficiencia global'])}", f"{dc(est.loc[g, 'Assortatividad dpto.'])}"))
tabla(s, rows, 6.85, 1.7, 6.0, 2.0, size=11.5, col_w=[1.35, 1.5, 0.75, 0.7, 0.75, 0.95])
text(s, 6.85, 3.8, 6.0, 0.4, "Assort. = assortatividad por departamento · G1 conexo (diámetro 7); coautoría con 12 aislados",
     size=11, color=MUTED)
num(s, 6.85, 4.35, 1.9, "10", "graph features: 5 métricas × (G1, G2)", size=30)
num(s, 8.9, 4.35, 1.9, "0,21", "|r| medio con las domain features", color=ORANGE, size=30)
num(s, 10.95, 4.35, 1.9, "r > 0,95", "PageRank vs. grado: se elimina", color=AQUA, size=30)
card(s, 6.85, 5.75, 6.0, 1.05)
text(s, 7.05, 5.85, 5.6, 0.9, [
    ("Tres conjuntos de features", {"bold": True, "size": 14}),
    ("Domain (15) · Graph (10: grado, betweenness, closeness, eigenvector, clustering) · Hybrid (25)", {"size": 12.5, "color": MUTED}),
], spacing=3)
footer(s, n)
notas(s, "Alejandro", "Construimos cuatro grafos con información distinta a las features: temático, por coseno TF-IDF de sublíneas y "
      "topics; editorial, por Jaccard de revistas; colaboración externa, por Jaccard de instituciones; y la coautoría real como "
      "referencia. Usamos kNN simétrico con k = 5, que deja G1 conexo sin densificarlo. G1 separa los departamentos "
      "(assortatividad 0,58), mientras que la coautoría real es pobre: 12 docentes sin coautor interno. De G1 y G2 extrajimos "
      "centralidades por nodo; PageRank era redundante con el grado. La correlación media con las domain features es 0,21: la red "
      "aporta información nueva. (≈75 s)")

# 4 — PCA y clustering ------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "18 configuraciones: 6 espacios × K-Means, Ward y GMM",
      "k ∈ [2, 6] por silhouette · estabilidad = ARI medio en 50 bootstraps del 80 % · todas medidas también en el espacio Domain")
image(s, FIG / "10_heatmap_experimentos.png", 0.4, 1.65, 6.6, 5.2)
for i, (h, b, c) in enumerate([
        ("Graph: cohesión aparente", "Silhouette 0,23–0,31 en su espacio, pero ≈ 0 en el espacio Domain: separa conectores de periféricos, no perfiles", ORANGE),
        ("Domain: los mejores perfiles", "Mejor silhouette en el espacio común (0,16–0,19) y mayor acuerdo con el departamento (ARI hasta 0,39)", BLUE),
        ("Hybrid: no mejora", "Silhouette común similar a Domain (0,15–0,18) y menor estabilidad", AQUA),
        ("PCA (90 % de varianza): estabiliza", f"15 → 8, 10 → 6 y 25 → 11 dimensiones · estabilidad media Domain {dc(estab['E1'])} → {dc(estab['E2'])}; evita la partición degenerada 41-2 de GMM", NAVY)]):
    cy = 1.65 + i * 1.3
    card(s, 7.3, cy, 5.55, 1.18)
    dot(s, 7.5, cy + 0.2, c, 0.2)
    text(s, 7.85, cy + 0.1, 4.85, 0.4, h, size=15, bold=True)
    text(s, 7.85, cy + 0.46, 4.85, 0.7, b, size=11.5, color=MUTED, spacing=0)
footer(s, n)
notas(s, "Jhony", "Evaluamos los seis escenarios con K-Means, Ward y GMM: 18 configuraciones. Elegimos k por silhouette, evitando "
      "clústeres de menos de tres docentes, y medimos la estabilidad con bootstrap. Como la silhouette no es comparable entre "
      "espacios, evaluamos todas las particiones en el espacio Domain. Ahí las graph features solas no separan perfiles e Hybrid no "
      "mejora a Domain. PCA, reteniendo el 90 % de la varianza, apenas cambia la silhouette pero sube la estabilidad media de 0,42 a "
      "0,69. (≈75 s)")

# 5 — Perfiles ----------------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Tres perfiles de docentes (E2 Domain + PCA · K-Means)",
      "Silhouette 0,20 · estabilidad bootstrap 0,75 · la misma partición que sin PCA")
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
notas(s, "Jhony", "La configuración interpretada da tres perfiles: productores consolidados, con mucho volumen, h-index alto y temas "
      "diversos; especialistas en revista, con menos obras pero más SJR e internacionalización, casi todos matemáticos; e "
      "incorporaciones recientes, con obra muy reciente y alto impacto por obra. (≈45 s)")

# 6 — Comunidades -------------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Comunidades: la red recupera lo que el clustering no ve",
      "Louvain, Leiden y Greedy Modularity coinciden (NMI ≥ 0,95 en G1; modularidad 0,58)")
image(s, FIG / "13_nmi_particiones.png", 0.4, 1.6, 6.4, 5.35)
image(s, FIG / "15_comunidades_G1_G2.png", 6.9, 1.7, 6.0, 2.9)
for i, (v, lab, c) in enumerate([("0,57", "NMI comunidades G1 vs. departamento (clustering ≤ 0,30)", BLUE),
                                 ("0,71", "NMI comunidades G1 vs. G2: tema y revista van juntos", ORANGE),
                                 ("0,40", "NMI máximo clúster Domain vs. comunidad (G2)", AQUA)]):
    stat(s, 7.0 + i * 2.0, 4.9, 1.9, v, lab, color=c, numsize=30)
footer(s, n)
notas(s, "Alejandro", "Los tres algoritmos de comunidades coinciden casi por completo. Las comunidades temáticas recuperan el "
      "departamento mucho mejor que cualquier clustering (NMI 0,57 frente a 0,30), y se parecen a las de G2: se colabora con quien "
      "investiga lo mismo y publica en los mismos sitios. Clústeres y comunidades son vistas complementarias: cómo produce cada "
      "docente frente a con quién se relaciona. (≈55 s)")

# 7 — Robustez y perfiles vulnerables ----------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Robustez: aguanta el azar, no los ataques dirigidos",
      "Eliminación nodo a nodo hasta el 50 %, recalculando la centralidad tras cada paso · aleatorio = media ± sd de 100 ejecuciones")
image(s, FIG / "16_robustez_gcc.png", 0.4, 1.6, 8.5, 2.45)
rows = [("Índice R", "Grado", "Betw.", "Azar")]
for g, lab in [("G1", "G1 temático"), ("G2", "G2 editorial"), ("G_real", "Coautoría")]:
    rows.append((lab, f"{dc(Ridx.loc[g, 'grado'])}", f"{dc(Ridx.loc[g, 'betweenness'])}", f"{dc(Ridx.loc[g, 'aleatorio'])}"))
tabla(s, rows, 9.1, 1.7, 3.75, 1.5, size=12, col_w=[1.35, 0.8, 0.8, 0.8])
text(s, 9.1, 3.3, 3.75, 0.8, "Menor R = más frágil. En G1 basta con quitar 3 docentes (7 %) para que la componente gigante caiga al 56 %.",
     size=11, color=MUTED, spacing=0)
for i, (g, lab, c) in enumerate([("G1", "Temático (G1)", BLUE), ("G2", "Editorial (G2)", ORANGE), ("G_real", "Coautoría real", AQUA)]):
    cx = 0.6 + i * 2.85
    card(s, cx, 4.3, 2.7, 2.15)
    text(s, cx + 0.2, 4.42, 2.4, 0.35, f"5 más críticos · {lab}", size=12.5, bold=True, color=c)
    text(s, cx + 0.2, 4.85, 2.4, 1.9, [(f"{k + 1}. {corto(nombre[u])}", {"size": 12.5})
                                     for k, u in enumerate(R["ordenes"][(g, "betweenness")][:5])], spacing=2)
card(s, 9.15, 4.3, 3.7, 2.15, fill=RGBColor(0xFD, 0xEE, 0xE6))
text(s, 9.35, 4.42, 3.35, 2.3, [
    ("Relación con los clústeres", {"bold": True, "size": 14}),
    ("Productores consolidados: 56–72 % de los eliminados en los ataques; sostienen la red", {"size": 12}),
    ("Incorporaciones recientes y Desarrollo Humano: los primeros en quedar aislados", {"size": 12}),
], spacing=6)
footer(s, n)
notas(s, "Alejandro", "Simulamos la salida de docentes en tres grafos. Los fallos aleatorios casi no dañan las redes de similitud, "
      "pero el ataque por betweenness es el más dañino: en G1 basta con quitar tres docentes para partir la red, porque son los "
      "puentes entre Matemáticas y Computación. La medida de similitud importa: la coautoría real es la más frágil, con R de 0,11 "
      "frente a 0,24 al azar. Los docentes críticos cambian según el tipo de vínculo. Cruzándolo con los clústeres, los productores "
      "consolidados sostienen la red y las incorporaciones recientes y Desarrollo Humano son los primeros en quedar aislados. (≈85 s)")

# 8 — Experimento adicional + dashboard ---------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Experimento adicional: colaboraciones potenciales",
      "¿La similitud temática predice la coautoría real? Si es así, los pares similares que nunca han publicado juntos son oportunidades")
image(s, FIG / "20_roc_coautoria.png", 0.4, 1.65, 3.9, 3.9)
num(s, 0.6, 5.7, 3.7, f"AUC {dc(auc['coseno'])}", f"coseno temático (Adamic-Adar {dc(auc['adamic_adar'])})", size=26)
tp = R["top_pares"].head(7)
rows = [("Docente A", "Docente B", "Coseno", "Interdpto.")]
rows += [(corto(r["Docente A"]), corto(r["Docente B"]), f"{dc(r['coseno'])}", r["Interdepartamental"]) for _, r in tp.iterrows()]
tabla(s, rows, 4.55, 1.75, 4.6, 3.6, size=11.5, col_w=[1.45, 1.45, 0.72, 0.98])
text(s, 4.55, 5.55, 4.6, 0.8, "Top 15 en el dashboard · 2 pares interdepartamentales (Castillo–Infante, Peluffo–Tirado)",
     size=11.5, color=MUTED)
image(s, FIG / "dash_red.png", 9.45, 1.75, 3.45, 2.3)
image(s, FIG / "dash_rob.png", 9.45, 4.15, 3.45, 1.96)
text(s, 9.45, 6.2, 3.45, 0.6, "Dashboard D3 interactivo: dashboard/index.html (red, ficha, PCA, robustez…)", size=11, color=MUTED)
footer(s, n)
notas(s, "Jhony", f"Como experimento adicional, validamos que el coseno temático predice la coautoría real con un ROC-AUC de "
      f"{dc(auc['coseno'])}, y listamos los pares más similares que nunca han publicado juntos. Dos son interdepartamentales y "
      "ayudarían a reforzar los puentes frágiles. Todo el análisis se puede explorar en un dashboard D3 que funciona sin servidor: "
      "filtrar por departamento, abrir la ficha de cada docente o ver cómo se degrada la red. (≈50 s)")

# 9 — Conclusiones -------------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, NAVY); n += 1
title(s, "Conclusiones", dark=True)
items = [("1", "Las graph features no mejoran el clustering", f"Capturan posición (conectores/periféricos), no desempeño; Hybrid ≈ Domain y menos estable. PCA estabiliza ({dc(estab['E1'])} → {dc(estab['E2'])})."),
         ("2", "Pero la red sí aporta valor", f"Las comunidades recuperan el departamento (NMI 0,57) y la similitud temática predice la coautoría (AUC {dc(auc['coseno'])})."),
         ("3", "La ECMC depende de pocos puentes", "El ataque por betweenness es el más dañino: 3 docentes parten la red temática. La coautoría real es la más frágil; recién llegados y DH se aíslan primero."),
         ("4", "Acciones", "Retener a los docentes puente, mentoría para nuevas incorporaciones e impulsar las 15 colaboraciones potenciales.")]
for i, (k, h, b) in enumerate(items):
    cx, cy = 0.6 + (i % 2) * 6.2, 1.55 + (i // 2) * 2.55
    card(s, cx, cy, 5.95, 2.3, fill=RGBColor(0x1F, 0x33, 0x55))
    text(s, cx + 0.3, cy + 0.25, 0.6, 0.7, k, size=32, bold=True, color=[BLUE, ORANGE, AQUA, ICE][i], font=HEAD)
    text(s, cx + 1.0, cy + 0.3, 4.75, 0.5, h, size=18, bold=True, color=WHITE)
    text(s, cx + 1.0, cy + 0.85, 4.75, 1.4, b, size=14, color=ICE)
text(s, 0.6, 6.75, 12, 0.4, "Limitaciones: N = 43 · cobertura de OpenAlex del 91 % · 2026 parcial · sublíneas inferidas del título", size=12, color=ICE)
notas(s, "Jhony y Alejandro", "Jhony: respondiendo a la primera pregunta, las graph features no mejoran el clustering de perfiles: "
      "miden otra cosa, y PCA sobre todo aporta estabilidad. Alejandro: pero la red sí aporta, con comunidades, predicción de "
      "coautoría y robustez. La Escuela depende de pocos docentes puente y los recién llegados son vulnerables. Proponemos retener "
      "a esos puentes, crear mentorías e impulsar las colaboraciones potenciales. Gracias. (≈60 s)")

prs.save(OUT)
print(f"{OUT.name}: {n} diapositivas")
