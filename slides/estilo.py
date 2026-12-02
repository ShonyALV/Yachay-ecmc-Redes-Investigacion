"""Estilo compartido de las presentaciones: colores, tipografías y funciones de maquetación (python-pptx)."""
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
SW, SH = 13.333, 7.5


def nueva_presentacion():
    """Presentación 16:9 vacía y su diseño en blanco."""
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(SW), Inches(SH)
    return prs, prs.slide_layouts[6]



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
