"""Genera slides/presentacion_ecmc_publico.pptx: la misma historia que la presentación técnica,
contada para un público no técnico (lenguaje llano, gráficos simplificados y una línea
"En términos técnicos" en cada diapositiva para mantener la correspondencia con la rúbrica).

Uso:  python slides/build_slides_publico.py
Crea también los gráficos simplificados figures/publico_*.png a partir de data/processed/resultados.pkl.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from estilo import *  # noqa: E402,F401,F403  (colores y funciones de maquetación)

OUT = ROOT / "slides" / "presentacion_ecmc_publico.pptx"
prs, BLANK = nueva_presentacion()

HEX = {"blue": "#257DE0", "orange": "#F47230", "aqua": "#00B894", "navy": "#14233C", "muted": "#5F6670", "grid": "#E6E8EC"}
plt.rcParams.update({"font.size": 13, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#C9CDD3",
                     "axes.titleweight": "bold", "axes.titlesize": 14, "axes.titlelocation": "left"})
coma = lambda d=2: FuncFormatter(lambda v, _: f"{v:.{d}f}".replace(".", ","))
pct = FuncFormatter(lambda v, _: f"{v * 100:.0f} %")


def guardar(fig, nombre):
    path = FIG / nombre
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


# ---------------------------------------------------------------- gráficos simplificados
EXP = R["experimentos"]
km = EXP[EXP["Algoritmo"] == "KMeans"].set_index("Exp")
estab = EXP.groupby("Exp")["Estabilidad (ARI)"].mean()
recetas = [("Solo\nindicadores", "E1", "E2"), ("Solo\nconexiones", "E3", "E4"), ("Indicadores +\nconexiones", "E5", "E6")]

fig, axs = plt.subplots(1, 2, figsize=(10, 4.3))
x = range(len(recetas)); w = 0.38
for ax, col, tit, fmt in [(axs[0], "Silhouette esp. Domain", "¿Forman perfiles distintos?", coma()),
                          (axs[1], None, "¿Se mantienen al repetir la prueba?", pct)]:
    for k, (lab, color) in enumerate([("Sin resumir", HEX["muted"]), ("Resumido (PCA)", HEX["blue"])]):
        vals = [(km.loc[r[1 + k], col] if col else estab[r[1 + k]]) for r in recetas]
        bars = ax.bar([i + (k - 0.5) * w for i in x], vals, w, color=color, label=lab)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, max(v, 0) + (0.004 if col else 0.015), fmt(v, None),
                    ha="center", va="bottom", fontsize=11, color=HEX["navy"])
    ax.set_xticks(list(x)); ax.set_xticklabels([r[0] for r in recetas], fontsize=11.5)
    ax.yaxis.set_major_formatter(fmt); ax.set_title(tit); ax.axhline(0, color="#C9CDD3", lw=1)
    ax.grid(axis="y", color=HEX["grid"]); ax.set_axisbelow(True)
axs[0].set_ylim(-0.06, 0.24); axs[1].set_ylim(0, 1)
axs[0].set_ylabel("nitidez de los grupos (más alto = mejor)", fontsize=11, color=HEX["muted"])
axs[1].set_ylabel("estabilidad (más alto = mejor)", fontsize=11, color=HEX["muted"])
axs[1].legend(frameon=False, loc="upper right", fontsize=11)
fig.tight_layout()
F_CLUST = guardar(fig, "publico_clustering.png")

N = R["nmi"]["Departamento"]
items = [("Comunidades del mapa de temas", N["G1 Louvain"], HEX["blue"]),
         ("Comunidades del mapa de revistas", N["G2 Louvain"], HEX["blue"]),
         ("Comunidades de coautoría real", N["G_real Louvain"], HEX["blue"]),
         ("Perfiles por indicadores", N["Clúster E2 Domain+PCA"], HEX["muted"]),
         ("Perfiles solo por conexiones", N["Clúster E3 Graph"], HEX["muted"])][::-1]
fig, ax = plt.subplots(figsize=(7.6, 4.2))
bars = ax.barh([i[0] for i in items], [i[1] for i in items], color=[i[2] for i in items], height=0.6)
for b, (_, v, _) in zip(bars, items):
    ax.text(v + 0.012, b.get_y() + b.get_height() / 2, coma()(v, None), va="center", fontsize=12, color=HEX["navy"], fontweight="bold")
ax.set_xlim(0, 0.7); ax.xaxis.set_major_formatter(coma(1)); ax.grid(axis="x", color=HEX["grid"]); ax.set_axisbelow(True)
ax.set_title("¿Cuánto coinciden con los departamentos?")
ax.set_xlabel("coincidencia (0 = nada, 1 = idénticos)", fontsize=11, color=HEX["muted"])
ax.tick_params(axis="y", length=0, labelsize=12)
fig.tight_layout()
F_COM = guardar(fig, "publico_comunidades.png")

C = R["curvas"]; C = C[C["grafo"] == "G1"]
fig, ax = plt.subplots(figsize=(7.6, 4.4))
ale = C[C["estrategia"] == "aleatorio"].groupby("frac_eliminada")[["gcc", "gcc_sd"]].mean().reset_index()
ax.fill_between(ale["frac_eliminada"], ale["gcc"] - ale["gcc_sd"], ale["gcc"] + ale["gcc_sd"], color=HEX["muted"], alpha=0.18, lw=0)
for est_, lab, color, lw in [("aleatorio", "Se van docentes al azar", HEX["muted"], 2.2),
                             ("grado", "Se van los más conectados", HEX["orange"], 2.2),
                             ("betweenness", "Se van los docentes puente", HEX["blue"], 3)]:
    d = C[C["estrategia"] == est_].groupby("frac_eliminada")["gcc"].mean()
    ax.plot(d.index, d.values, color=color, lw=lw, label=lab)
pb = C[C["estrategia"] == "betweenness"].groupby("frac_eliminada")["gcc"].mean()
x3, y3 = pb.index[3], pb.values[3]
ax.annotate(f"3 docentes fuera:\nla red principal cae al {y3 * 100:.0f} %", (x3, y3), xytext=(0.24, 0.9),
            fontsize=11.5, color=HEX["navy"], arrowprops=dict(arrowstyle="->", color=HEX["navy"]))
ax.scatter([x3], [y3], color=HEX["blue"], zorder=5, s=40)
ax.xaxis.set_major_formatter(pct); ax.yaxis.set_major_formatter(pct)
ax.set_xlim(0, 0.5); ax.set_ylim(0, 1.05); ax.grid(color=HEX["grid"]); ax.set_axisbelow(True)
ax.set_xlabel("docentes que salen de la red", fontsize=11, color=HEX["muted"])
ax.set_ylabel("docentes aún conectados entre sí", fontsize=11, color=HEX["muted"])
ax.set_title("Mapa de temas: ¿cuánto resiste?")
ax.legend(frameon=False, loc="lower left", fontsize=11)
fig.tight_layout()
F_ROB = guardar(fig, "publico_robustez.png")


# ---------------------------------------------------------------- diapositivas
def tecnico(slide, txt, dark=False):
    """Línea discreta con los términos técnicos que corresponden a la rúbrica."""
    text(slide, 0.6, 6.55, 12.1, 0.4, [("En términos técnicos: ", {"bold": True}), ], size=11, color=ICE if dark else MUTED)
    text(slide, 2.15, 6.55, 10.6, 0.45, txt, size=11, color=ICE if dark else MUTED, spacing=0)


def lista(slide, x, y, w, items, size=14, gap=0.62, d=0.2):
    """Viñetas de color: [(texto en negrita, detalle, color)]."""
    for i, (h, b, c) in enumerate(items):
        cy = y + i * gap
        dot(slide, x, cy + 0.06, c, d)
        text(slide, x + 0.38, cy, w - 0.38, gap, [(h + "  ", {"bold": True, "size": size}), ], size=size)
        if b:
            text(slide, x + 0.38, cy + 0.3, w - 0.38, gap - 0.3, b, size=size - 2.5, color=MUTED, spacing=0)


auc = R["auc"]
nombre = R["features"].set_index("ID docente")["Nombre de presentación"]
puentes = [corto(nombre[u]) for u in R["ordenes"][("G1", "betweenness")][:3]]
n = 0

# 1 — Portada --------------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, NAVY); n += 1
text(s, 0.8, 1.5, 11.5, 0.5, "APRENDIZAJE DE MÁQUINA · PROYECTO FINAL", size=14, color=ICE, bold=True)
text(s, 0.8, 2.1, 11.8, 1.9, "¿Quién mantiene unida la investigación de nuestra Escuela?", size=44, color=WHITE, font=HEAD, bold=True)
text(s, 0.8, 3.95, 11.5, 0.9, "Lo que revelan 847 publicaciones de 43 docentes cuando las miramos como una red de conexiones",
     size=20, color=ICE)
text(s, 0.8, 5.6, 11, 0.4, "Jhony Peñaherrera · Alejandro Ortiz", size=18, color=WHITE, bold=True)
text(s, 0.8, 6.05, 11, 0.4, "Escuela de Ciencias Matemáticas y Computacionales — Universidad Yachay Tech", size=14, color=ICE)
for i, c in enumerate([BLUE, ORANGE, AQUA]):
    dot(s, 11.2 + i * 0.42, 6.1, c, 0.3)
notas(s, "Jhony", "Buenos días. Queremos contarles qué descubrimos al mirar la investigación de nuestra Escuela como una red: "
      "qué tipos de investigador hay, quién mantiene unida esa red y quién corre el riesgo de quedarse aislado. (≈15 s)")

# 2 — Pregunta y datos ---------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Qué queríamos saber y con qué datos",
      "El registro de publicaciones de la Escuela, completado con OpenAlex, una base de datos abierta de publicaciones científicas")
card(s, 0.6, 1.75, 6.1, 1.5)
text(s, 0.85, 1.88, 5.7, 1.3, [
    ("1 · ¿Mirar las conexiones entre docentes ayuda a reconocer tipos de investigador?", {"size": 15, "bold": True, "color": NAVY}),
    ("2 · ¿Quién mantiene unida la red y quién podría quedarse aislado?", {"size": 15, "bold": True, "color": NAVY}),
], spacing=10)
image(s, FIG / "01_produccion_tipos.png", 0.5, 3.4, 6.3, 2.2)
num(s, 0.6, 5.7, 2.0, "847", "publicaciones (2014–2026)")
num(s, 2.65, 5.7, 2.0, "43", "docentes de 3 departamentos", color=ORANGE)
num(s, 4.7, 5.7, 2.0, "91 %", "completadas con OpenAlex", color=AQUA)
text(s, 7.1, 1.75, 5.7, 0.4, "Describimos a cada docente con 15 indicadores", size=16, bold=True, color=INK)
dims = [("Cuánto publica", "total y por año"), ("Desde cuándo", "años de actividad, obra reciente"),
        ("Cuánto lo citan", "citas por obra, índice h"), ("Dónde publica", "calidad de las revistas"),
        ("Qué publica", "artículos, capítulos, congresos"), ("Con quién", "coautores, colegas de otros países"),
        ("Con qué institución firma", "% como Yachay Tech"), ("Variedad de temas", "qué tan diversos son")]
cols = [BLUE, ORANGE, AQUA, BLUE, ORANGE, AQUA, BLUE, ORANGE]
for i, (d, f) in enumerate(dims):
    cx, cy = 7.1 + (i % 2) * 2.9, 2.25 + (i // 2) * 1.0
    card(s, cx, cy, 2.75, 0.88)
    dot(s, cx + 0.18, cy + 0.17, cols[i], 0.18)
    text(s, cx + 0.48, cy + 0.1, 2.2, 0.35, d, size=13, bold=True, color=INK)
    text(s, cx + 0.48, cy + 0.44, 2.2, 0.4, f, size=11, color=MUTED)
tecnico(s, "análisis exploratorio y domain feature engineering · 15 features en 8 dimensiones (sin RFM) · imputación por "
           "mediana, log1p y estandarización · ningún par con |r| > 0,9")
footer(s, n)
notas(s, "Jhony", "Partimos de dos preguntas: si mirar las conexiones entre docentes ayuda a reconocer tipos de investigador, y quién "
      "mantiene unida la red. Usamos el registro de publicaciones de la Escuela y lo completamos con OpenAlex, que nos dio las "
      "citas, los temas y las instituciones de cada publicación. La producción crece hasta 2022–2023. Luego describimos a cada "
      "docente con 15 indicadores: cuánto publica, cuánto lo citan, dónde, con quién y sobre qué temas. (≈65 s)")

# 3 — Mapas de parecidos ---------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Cuatro mapas de parecidos entre docentes",
      "En cada mapa, cada docente es un punto unido a sus 5 colegas más parecidos según un criterio distinto")
image(s, FIG / "05_grafos_departamento.png", 0.4, 1.6, 5.9, 4.85)
text(s, 6.6, 1.65, 6.2, 0.4, "Cuatro criterios de parecido", size=15, bold=True)
lista(s, 6.6, 2.1, 3.2, [("Qué investigan", "temas de sus publicaciones", BLUE), ("Dónde publican", "revistas en común", ORANGE),
                         ("Con quién colaboran fuera", "instituciones en común", AQUA), ("Con quién publican", "coautorías reales", NAVY)],
      size=13.5, gap=0.7, d=0.18)
text(s, 9.95, 1.65, 2.9, 0.4, "Medimos la posición", size=15, bold=True)
for i, t in enumerate(["cuántos vecinos tiene", "si hace de puente", "qué tan cerca está de todos",
                       "si está junto a los más conectados", "si sus vecinos se conocen"]):
    card(s, 9.95, 2.1 + i * 0.55, 2.9, 0.46)
    text(s, 10.1, 2.17 + i * 0.55, 2.7, 0.35, t, size=12)
card(s, 6.6, 5.25, 6.25, 1.05, fill=RGBColor(0xFD, 0xEE, 0xE6))
text(s, 6.8, 5.37, 5.9, 0.9, [
    ("El mapa de temas separa claramente Matemáticas de Computación", {"bold": True, "size": 13.5}),
    ("12 de los 43 docentes no han publicado nunca con un colega de la Escuela", {"bold": True, "size": 13.5}),
], spacing=8)
tecnico(s, "4 grafos kNN simétricos (k = 5) con similitud coseno (TF-IDF) y Jaccard · análisis estructural: densidad, "
           "eficiencia, assortatividad · graph features: grado, betweenness, closeness, eigenvector y clustering local")
footer(s, n)
notas(s, "Alejandro", "Con esos datos dibujamos cuatro mapas. En cada uno, cada docente se conecta con los cinco colegas más "
      "parecidos: por los temas que investiga, por las revistas donde publica, por las instituciones con las que colabora, y un "
      "cuarto mapa con las coautorías reales como referencia. En cada mapa medimos la posición de cada docente: cuántos vecinos "
      "tiene, si hace de puente entre grupos o qué tan cerca está de todos. Dos datos: el mapa de temas separa claramente los "
      "departamentos, y 12 docentes nunca han publicado con un colega de la Escuela. (≈75 s)")

# 4 — ¿Ayudan las conexiones a encontrar perfiles? -------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "¿Ayudan las conexiones a encontrar perfiles?",
      "Pedimos al computador que agrupe a los docentes parecidos: 3 recetas de datos × con y sin resumir × 3 métodos = 18 pruebas")
image(s, F_CLUST, 0.4, 1.7, 7.7, 4.7)
lista(s, 8.4, 1.8, 4.5, [
    ("Solo indicadores: los perfiles más claros", "los grupos más nítidos; y estables al resumir", BLUE),
    ("Solo conexiones: no forman perfiles", "estables, pero solo separan conectados de aislados", ORANGE),
    ("Mezclar ambos: no mejora", "no más nítido y menos estable que resumir los indicadores", AQUA)], size=14, gap=0.95)
card(s, 8.4, 4.75, 4.45, 1.3)
text(s, 8.6, 4.85, 4.1, 1.2, [
    ("Resumir ayuda", {"bold": True, "size": 14}),
    (f"Pasar de 15 a 8 indicadores sin perder el 90 % de la información hace los grupos más estables: "
     f"{estab['E1'] * 100:.0f} % → {estab['E2'] * 100:.0f} %", {"size": 12.5, "color": MUTED}),
], spacing=4)
tecnico(s, "6 experimentos E1–E6 (Domain, Graph, Hybrid; con y sin PCA al 90 % de varianza) × K-Means, Ward y GMM · "
           "nitidez = silhouette medida en el espacio Domain (K-Means) · estabilidad = ARI medio en 50 bootstraps")
footer(s, n)
notas(s, "Jhony", "Aquí está la primera pregunta. Pedimos al computador que agrupara a los docentes parecidos usando tres "
      "recetas: solo los indicadores, solo la posición en los mapas, o ambas cosas. Cada receta la probamos con y sin resumir los "
      "datos, y con tres métodos de agrupación: 18 pruebas en total. Los indicadores solos dan los grupos más nítidos. La posición "
      "en el mapa, sola, no forma perfiles: solo separa a los muy conectados de los aislados. Y mezclar ambas cosas no mejora. "
      "Lo que sí ayuda es resumir los datos: los grupos se vuelven mucho más estables. (≈75 s)")

# 5 — Tres perfiles ------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Tres tipos de investigador en la Escuela", "El agrupamiento más claro y estable encontró tres perfiles")
for i, (cnt, nm, facts, c) in enumerate([
        ("18", "Productores consolidados", ["45 publicaciones en promedio", "Muy citados (índice h medio 9,5)", "Los temas más variados", "Sobre todo de Computación"], BLUE),
        ("19", "Especialistas en revista", ["84 % de su obra son artículos", "Revistas de mejor calidad", "65 % con colegas de otros países", "Casi todos de Matemáticas"], ORANGE),
        ("6", "Incorporaciones recientes", ["98 % de su obra desde 2023", "Muy citados por publicación (9,2 de media)", "Aún poca colaboración internacional", "La mitad, de Desarrollo Humano"], AQUA)]):
    cx = 0.6 + i * 4.15
    card(s, cx, 1.75, 3.95, 4.6)
    text(s, cx + 0.3, 1.95, 3.4, 0.9, cnt, size=48, bold=True, color=c, font=HEAD)
    text(s, cx + 0.3, 2.95, 3.4, 0.3, "docentes", size=12, color=MUTED)
    text(s, cx + 0.3, 3.35, 3.4, 0.5, nm, size=19, bold=True, color=INK)
    text(s, cx + 0.3, 4.0, 3.45, 2.3, [("• " + f, {"size": 14}) for f in facts], spacing=6)
tecnico(s, "configuración E2 (Domain + PCA, K-Means, k = 3) · silhouette 0,20 · estabilidad bootstrap 0,75 · "
           "la misma partición que sin PCA")
footer(s, n)
notas(s, "Jhony", "El agrupamiento más claro encontró tres tipos de investigador. Los productores consolidados publican mucho, "
      "son muy citados y tocan temas variados; son sobre todo de Computación. Los especialistas en revista publican menos, pero "
      "casi todo en revistas de buena calidad y con colegas de otros países; son casi todos matemáticos. Y las incorporaciones "
      "recientes: poca obra, casi toda desde 2023, pero muy citada. (≈45 s)")

# 6 — Comunidades ------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Las conexiones sí revelan otra cosa: comunidades",
      "Buscamos los grupos de docentes muy conectados entre sí en cada mapa y los comparamos con los perfiles")
image(s, F_COM, 0.4, 1.7, 7.4, 4.75)
num(s, 8.2, 1.8, 4.6, "3 de 3", "métodos distintos encuentran casi las mismas comunidades (95 % de coincidencia)", size=30)
num(s, 8.2, 3.05, 4.6, "0,71", "de coincidencia entre las comunidades por temas y por revistas: quien investiga lo mismo publica en los mismos sitios",
    color=ORANGE, size=30)
card(s, 8.2, 4.6, 4.65, 1.75)
text(s, 8.4, 4.7, 4.3, 1.6, [
    ("Dos miradas complementarias", {"bold": True, "size": 14}),
    ("Los perfiles dicen cómo trabaja cada docente; las comunidades, con quién se relaciona. Las comunidades se parecen "
     "mucho más a los departamentos.", {"size": 12.5, "color": MUTED}),
], spacing=4)
tecnico(s, "detección de comunidades con Louvain, Leiden y Greedy Modularity (modularidad 0,58) · comparación con clústeres y "
           "departamentos mediante NMI")
footer(s, n)
notas(s, "Alejandro", "Aunque la posición en el mapa no sirve para definir perfiles, las conexiones sí revelan otra cosa: "
      "comunidades, es decir, grupos de docentes muy conectados entre sí. Tres métodos distintos encuentran prácticamente las "
      "mismas comunidades, y estas se parecen mucho más a los departamentos que los perfiles. Además, quien investiga lo mismo "
      "publica en las mismas revistas. Los perfiles y las comunidades son dos miradas complementarias. (≈55 s)")

# 7 — Robustez ------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "¿Qué pasa si algunos docentes se van?",
      "Simulamos salidas de docentes, una por una, y medimos cuántos siguen conectados en la red principal")
image(s, F_ROB, 0.4, 1.7, 7.4, 4.75)
num(s, 8.2, 1.8, 4.6, "3 docentes", f"bastan para partir en dos el mapa de temas: los puentes entre Matemáticas y Computación "
                                   f"({', '.join(puentes)})", size=30)
lista(s, 8.2, 3.25, 4.65, [
    ("Las salidas al azar casi no dañan", "la red aguanta bien los imprevistos", AQUA),
    ("La red de coautorías es la más frágil", "es la que menos conexiones tiene", ORANGE)], size=13.5, gap=0.72, d=0.18)
card(s, 8.2, 4.95, 4.65, 1.3, fill=RGBColor(0xFD, 0xEE, 0xE6))
text(s, 8.4, 5.05, 4.3, 1.2, [
    ("¿Quién queda aislado primero?", {"bold": True, "size": 14}),
    ("Las incorporaciones recientes y Desarrollo Humano. Los productores consolidados son los que sostienen la red.",
     {"size": 12.5}),
], spacing=4)
tecnico(s, f"robustez de G1, G2 y coautoría: ataques por grado y betweenness con recálculo y fallo aleatorio (100 ejecuciones) · "
           f"índice R de Schneider en coautoría: {dc(R['R'].set_index(['Grafo', 'Estrategia']).loc[('G_real', 'betweenness'), 'R'])} "
           f"(ataque) vs. {dc(R['R'].set_index(['Grafo', 'Estrategia']).loc[('G_real', 'aleatorio'), 'R'])} (azar)")
footer(s, n)
notas(s, "Alejandro", "La segunda pregunta: ¿quién mantiene unida la red? Simulamos que los docentes se van uno a uno. Si se van al "
      "azar, la red casi no lo nota. Pero si se van los docentes puente, basta con que salgan tres para partir en dos el mapa de "
      "temas, porque son quienes conectan Matemáticas con Computación. La red de coautorías reales es la más frágil. Y al cruzarlo "
      "con los perfiles, los primeros en quedar aislados son las incorporaciones recientes y Desarrollo Humano, mientras que los "
      "productores consolidados sostienen la red. (≈80 s)")

# 8 — Experimento adicional ----------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, WHITE); n += 1
title(s, "Experimento extra: colaboraciones posibles",
      "Si los que ya publican juntos investigan temas parecidos, los parecidos que nunca han colaborado son oportunidades")
card(s, 0.6, 1.75, 3.9, 4.6)
text(s, 0.85, 1.95, 3.5, 1.0, f"{auc['coseno'] * 100:.0f} de 100", size=40, bold=True, color=BLUE, font=HEAD)
text(s, 0.85, 3.0, 3.45, 3.2, [
    ("veces el parecido temático distingue correctamente a una pareja que ya colabora de una que no.", {"size": 14}),
    ("Es decir: el parecido de temas anticipa bien quién publicará con quién.", {"size": 14, "color": MUTED}),
], spacing=10)
tp = R["top_pares"].head(6)
rows = [("Docente", "Docente", "Parecido", "Otro dpto.")]
rows += [(corto(r["Docente A"]), corto(r["Docente B"]), dc(r["coseno"]), r["Interdepartamental"]) for _, r in tp.iterrows()]
text(s, 4.8, 1.75, 4.5, 0.4, "Parejas más parecidas que nunca han publicado juntas", size=13.5, bold=True)
tabla(s, rows, 4.8, 2.2, 4.5, 3.2, size=12, col_w=[1.45, 1.45, 0.75, 0.85])
text(s, 4.8, 5.6, 4.5, 0.7, "15 parejas en total; 2 unen departamentos distintos (Castillo–Infante y Peluffo–Tirado)",
     size=11.5, color=MUTED)
image(s, FIG / "dash_red.png", 9.55, 1.75, 3.3, 2.2)
text(s, 9.55, 4.05, 3.3, 2.3, [
    ("Explóralo tú mismo", {"bold": True, "size": 14}),
    ("Dashboard interactivo: filtra por departamento, abre la ficha de cada docente y mira cómo se degrada la red.",
     {"size": 12, "color": MUTED}),
], spacing=4)
tecnico(s, f"experimento adicional de predicción de coautoría: ROC-AUC {dc(auc['coseno'])} con similitud coseno "
           f"(Adamic-Adar {dc(auc['adamic_adar'])}) · dashboard D3.js en dashboard/index.html")
footer(s, n)
notas(s, "Jhony", "Como experimento extra comprobamos que el parecido temático anticipa muy bien quién publica con quién: acierta "
      "en 92 de cada 100 comparaciones. Así que buscamos las parejas más parecidas que nunca han publicado juntas: son "
      "colaboraciones que podrían ocurrir, y dos de ellas unirían departamentos distintos. Todo se puede explorar en un "
      "dashboard interactivo. (≈50 s)")

# 9 — Conclusiones ------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); bg(s, NAVY); n += 1
title(s, "Qué aprendimos", dark=True)
items = [("1", "Las conexiones no definen perfiles", "Dicen quién está en el centro o en la periferia, no cómo investiga cada docente. Resumir los datos sí hace los grupos más estables."),
         ("2", "Pero revelan lo que los números no ven", "Las comunidades de la red coinciden con los departamentos y el parecido temático anticipa colaboraciones."),
         ("3", "Pocos docentes sostienen la red", "Si se van 3 docentes puente, el mapa de temas se parte. Los recién llegados y Desarrollo Humano son los más expuestos."),
         ("4", "Qué proponemos", "Cuidar a los docentes puente, acompañar a los nuevos con mentorías y promover las 15 colaboraciones sugeridas.")]
for i, (k, h, b) in enumerate(items):
    cx, cy = 0.6 + (i % 2) * 6.2, 1.55 + (i // 2) * 2.45
    card(s, cx, cy, 5.95, 2.2, fill=RGBColor(0x1F, 0x33, 0x55))
    text(s, cx + 0.3, cy + 0.25, 0.6, 0.7, k, size=32, bold=True, color=[BLUE, ORANGE, AQUA, ICE][i], font=HEAD)
    text(s, cx + 1.0, cy + 0.3, 4.75, 0.5, h, size=18, bold=True, color=WHITE)
    text(s, cx + 1.0, cy + 0.85, 4.75, 1.3, b, size=14, color=ICE)
tecnico(s, "las graph features no mejoran el clustering frente a Domain; PCA mejora la estabilidad; comunidades y robustez "
           "sí aportan · limitaciones: N = 43, cobertura de OpenAlex del 91 %, 2026 parcial", dark=True)
notas(s, "Jhony y Alejandro", "Jhony: respondiendo a la primera pregunta, las conexiones no sirven para definir perfiles de "
      "investigador; resumir los datos sí ayuda. Alejandro: pero las conexiones revelan comunidades y permiten anticipar "
      "colaboraciones. Y muestran que pocos docentes sostienen la red. Proponemos cuidar a esos docentes puente, acompañar a los "
      "nuevos con mentorías y promover las colaboraciones sugeridas. Gracias. (≈60 s)")

prs.save(OUT)
print(f"{OUT.name}: {n} diapositivas")
