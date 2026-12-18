"""
Generador de Presentación Ejecutiva PowerPoint (.pptx) — Proceso de Simulación (OE-1)
Explica el recorrido completo desde la concepción física inicial (v1) hasta la calibración
con telemetría real de OCENSA Miraflores MB9 (v2) y los parches de auditoría (v2.1).
Salida: C:/Users/ASUS/Documents/Anteproyecto/Presentacion_Proceso_Simulacion_MB9.pptx
"""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_PPTX = os.path.join(BASE_DIR, "Presentacion_Proceso_Simulacion_MB9.pptx")

IMG_SIM2REAL = os.path.join(BASE_DIR, "OE1_Sim", "validacion_sim_to_real_mb9.png")
IMG_ORBITS = os.path.join(BASE_DIR, "OE1_Sim", "orbitas_2d_micro.png")
IMG_COHERENCE = os.path.join(BASE_DIR, "OE1_Sim", "validacion_coherencia_sulzer.png")

# Paleta ejecutiva de ingeniería
NAVY = RGBColor(15, 37, 55)
TEAL = RGBColor(27, 107, 147)
AMBER = RGBColor(217, 119, 6)
GREEN = RGBColor(21, 128, 61)
PURPLE = RGBColor(109, 40, 217)
BG_LIGHT = RGBColor(248, 250, 252)
CARD_BG = RGBColor(255, 255, 255)
BORDER = RGBColor(203, 213, 225)
TEXT_DARK = RGBColor(30, 41, 59)
TEXT_MUTED = RGBColor(100, 116, 139)
WHITE = RGBColor(255, 255, 255)
HIGHLIGHT_ROW = RGBColor(224, 242, 254)
ALT_ROW = RGBColor(241, 245, 249)

FONT = "Segoe UI"
TOTAL_SLIDES = 10


def set_bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, subtitle: str, page_num: int):
    set_bg(slide, BG_LIGHT)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.95))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0.95), Inches(13.333), Inches(0.05))
    accent.fill.solid()
    accent.fill.fore_color.rgb = TEAL
    accent.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.10), Inches(11.8), Inches(0.5))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = FONT
    p.font.size = Pt(21.5)
    p.font.bold = True
    p.font.color.rgb = WHITE

    tb2 = slide.shapes.add_textbox(Inches(0.55), Inches(0.54), Inches(11.8), Inches(0.35))
    p2 = tb2.text_frame.paragraphs[0]
    p2.text = subtitle
    p2.font.name = FONT
    p2.font.size = Pt(11.5)
    p2.font.color.rgb = RGBColor(186, 230, 253)

    ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(10.5), Inches(0.3))
    pf = ft.text_frame.paragraphs[0]
    pf.text = "Gemelo Digital Multifísico (OE-1) · Sulzer Bingham 8x10x13B MSD · OCENSA Miraflores MB9"
    pf.font.name = FONT
    pf.font.size = Pt(9)
    pf.font.color.rgb = TEXT_MUTED

    pn = slide.shapes.add_textbox(Inches(12.1), Inches(7.12), Inches(0.8), Inches(0.3))
    ppn = pn.text_frame.paragraphs[0]
    ppn.text = f"{page_num} / {TOTAL_SLIDES}"
    ppn.alignment = PP_ALIGN.RIGHT
    ppn.font.name = FONT
    ppn.font.size = Pt(9.5)
    ppn.font.bold = True
    ppn.font.color.rgb = TEAL


def add_card(slide, left, top, width, height, title=None, border_color=BORDER, fill_color=CARD_BG, title_color=NAVY):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    sh.adjustments[0] = 0.04
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_color
    sh.line.color.rgb = border_color
    sh.line.width = Pt(1.0)
    if title:
        tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.11), Inches(width - 0.36), Inches(0.35))
        p = tb.text_frame.paragraphs[0]
        p.text = title
        p.font.name = FONT
        p.font.size = Pt(12.5)
        p.font.bold = True
        p.font.color.rgb = title_color
    return sh


def add_guide_box(slide, left, top, width, height, text: str, font_size=9.3):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    sh.adjustments[0] = 0.08
    sh.fill.solid()
    sh.fill.fore_color.rgb = RGBColor(239, 246, 255)
    sh.line.color.rgb = TEAL
    sh.line.width = Pt(0.8)
    tb = slide.shapes.add_textbox(Inches(left + 0.12), Inches(top + 0.05), Inches(width - 0.24), Inches(height - 0.08))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r1 = p.add_run()
    r1.text = "Guía de lectura: "
    r1.font.name = FONT
    r1.font.size = Pt(font_size)
    r1.font.bold = True
    r1.font.color.rgb = TEAL
    r2 = p.add_run()
    r2.text = text
    r2.font.name = FONT
    r2.font.size = Pt(font_size)
    r2.font.color.rgb = TEXT_DARK
    return sh


def add_bullets(slide, left, top, width, height, items, font_size=11.0, space_after=5):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        if isinstance(item, tuple):
            lead, body = item
            r1 = p.add_run()
            r1.text = "• " + lead + " "
            r1.font.name = FONT
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = NAVY
            r2 = p.add_run()
            r2.text = body
            r2.font.name = FONT
            r2.font.size = Pt(font_size)
            r2.font.color.rgb = TEXT_DARK
        else:
            p.text = "• " + item
            p.font.name = FONT
            p.font.size = Pt(font_size)
            p.font.color.rgb = TEXT_DARK


def add_styled_table(slide, left, top, width, height, headers, rows, col_widths=None, highlight_rows=None, font_size=10.0, left_align_cols=None):
    highlight_rows = set(highlight_rows or [])
    left_align_cols = set(left_align_cols if left_align_cols is not None else {0})
    tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = tbl_shape.table
    if col_widths:
        for i, w in enumerate(col_widths):
            tbl.columns[i].width = Inches(w)

    for c, h in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.name = FONT
        p.font.size = Pt(font_size)
        p.font.bold = True
        p.font.color.rgb = WHITE
        p.alignment = PP_ALIGN.LEFT if c in left_align_cols else PP_ALIGN.CENTER

    for r_idx, row in enumerate(rows):
        is_hl = r_idx in highlight_rows
        bg = HIGHLIGHT_ROW if is_hl else (ALT_ROW if r_idx % 2 == 1 else WHITE)
        for c, val in enumerate(row):
            cell = tbl.cell(r_idx + 1, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = str(val)
            p.font.name = FONT
            p.font.size = Pt(font_size)
            p.font.bold = is_hl or (c == 0)
            p.font.color.rgb = NAVY if is_hl else TEXT_DARK
            p.alignment = PP_ALIGN.LEFT if c in left_align_cols else PP_ALIGN.CENTER
    return tbl


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ==========================================================================
    # SLIDE 1: PORTADA
    # ==========================================================================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, NAVY)
    stripe = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.35), Inches(7.5))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = TEAL
    stripe.line.fill.background()

    accent_line = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1.0), Inches(3.95), Inches(4.5), Inches(0.06))
    accent_line.fill.solid()
    accent_line.fill.fore_color.rgb = AMBER
    accent_line.line.fill.background()

    tb_tag = s1.shapes.add_textbox(Inches(1.0), Inches(1.15), Inches(11.0), Inches(0.45))
    p = tb_tag.text_frame.paragraphs[0]
    p.text = "OBJETIVO ESPECÍFICO 1 (OE-1) · GEMELO DIGITAL MULTIFÍSICO"
    p.font.name = FONT
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = RGBColor(125, 211, 252)

    tb_title = s1.shapes.add_textbox(Inches(1.0), Inches(1.75), Inches(11.3), Inches(2.0))
    tf = tb_title.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "Proceso de Simulación Multifísica: De la Concepción Física a la Calibración con Datos Reales"
    p.font.name = FONT
    p.font.size = Pt(34)
    p.font.bold = True
    p.font.color.rgb = WHITE

    tb_sub = s1.shapes.add_textbox(Inches(1.0), Inches(4.20), Inches(11.0), Inches(0.9))
    tf = tb_sub.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "Bomba Centrífuga Multietapa Sulzer Bingham 8x10x13B MSD (6 etapas)\nEstación de Bombeo Miraflores (OCENSA) · Unidad MB9"
    p.font.name = FONT
    p.font.size = Pt(16)
    p.font.color.rgb = RGBColor(226, 232, 240)

    tb_meta = s1.shapes.add_textbox(Inches(1.0), Inches(5.85), Inches(11.0), Inches(0.9))
    tf = tb_meta.text_frame
    p = tf.paragraphs[0]
    p.text = "Maestría en Inteligencia Artificial y Ciencia de Datos (UAO) · Rommel Prieto & Jacobo Unzueta"
    p.font.name = FONT
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = RGBColor(253, 224, 71)
    p2 = tf.add_paragraph()
    p2.text = "Diciembre 2026"
    p2.font.name = FONT
    p2.font.size = Pt(12)
    p2.font.color.rgb = RGBColor(148, 163, 184)

    # ==========================================================================
    # SLIDE 2: CONCEPCIÓN — ¿POR QUÉ UN GEMELO DIGITAL DE CAJA GRIS?
    # ==========================================================================
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "1. Concepción: ¿Por Qué Construir un Gemelo Digital de Caja Gris?", "Superando los sesgos de benchmarks académicos y las restricciones de confidencialidad industrial", 2)

    add_card(s2, 0.55, 1.25, 5.95, 2.75, title="El Problema con los Benchmarks Tradicionales", border_color=AMBER, title_color=AMBER)
    add_bullets(s2, 0.72, 1.72, 5.60, 2.15, [
        ("Sesgos de laboratorio (Matania et al., 2024):", "Conjuntos como CWRU e IMS usan fallas inducidas por electroerosión y divisiones aleatorias que generan data leakage."),
        ("Escasez de fallas reales en planta:", "En oleoductos críticos (OCENSA), las bombas operan sanas >99% del tiempo; no existen cientos de fallas catastróficas etiquetadas."),
        ("Confidencialidad industrial:", "No es viable publicar ni entrenar modelos externos directamente sobre registros crudos de SCADA/PI Historian."),
    ], font_size=10.6, space_after=5)

    add_card(s2, 6.80, 1.25, 5.95, 2.75, title="Nuestra Estrategia: Evolución Iterativa (v1 → v2 → v2.1)", border_color=TEAL, title_color=TEAL)
    add_bullets(s2, 6.97, 1.72, 5.60, 2.15, [
        ("v1 (Concepción OEM):", "Ecuaciones acopladas basadas en hojas técnicas y curva de fábrica Sulzer No. 57060 (motor eléctrico hipotético, parámetros estimados)."),
        ("v2 (Calibración Real MB9):", "Identificación de sistemas sobre 60 días reales de Miraflores MB9 (87.280 min, 56 arranques/paradas) → tren real CAT + caja 4:1."),
        ("v2.1 (Auditado Control + E&I):", "Cavitación exacta, anisotropía X/Y real, colisión 2X CAT, Archard 100% físico y splits cronológicos disjuntos."),
    ], font_size=10.6, space_after=5)

    # Línea de tiempo visual abajo
    stages = [
        ("v1 · Base OEM", "Curva Sulzer 57060\nParámetros de literatura\nMotor 4160 V supuesto", NAVY),
        ("v2 · Calibrado MB9", "87.280 min reales MB9\nCAT 16 cil. + Caja 4:1\nLPTN R² > 0.96", TEAL),
        ("v2.1 · Auditado", "Control + E&I + PIML\nResiduo EDO < 2.5e-10\nArchard 100% físico", GREEN),
        ("v2.2 · Listo ML", "12 corridas disjuntas\n35 features + 0 NaNs\nZero-Shot MB9", AMBER),
    ]
    sw, sh, gap = 2.85, 2.20, 0.28
    for idx, (st_t, st_b, col) in enumerate(stages):
        sx = 0.55 + idx * (sw + gap)
        box = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(sx), Inches(4.35), Inches(sw), Inches(sh))
        box.adjustments[0] = 0.08
        box.fill.solid()
        box.fill.fore_color.rgb = col
        box.line.fill.background()
        tb = s2.shapes.add_textbox(Inches(sx + 0.14), Inches(4.52), Inches(sw - 0.28), Inches(0.45))
        p = tb.text_frame.paragraphs[0]
        p.text = st_t
        p.alignment = PP_ALIGN.CENTER
        p.font.name = FONT
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = WHITE
        tb2 = s2.shapes.add_textbox(Inches(sx + 0.14), Inches(5.05), Inches(sw - 0.28), Inches(1.30))
        tf2 = tb2.text_frame
        tf2.word_wrap = True
        p2 = tf2.paragraphs[0]
        p2.text = st_b
        p2.alignment = PP_ALIGN.CENTER
        p2.font.name = FONT
        p2.font.size = Pt(10.8)
        p2.font.color.rgb = RGBColor(241, 245, 249)
        if idx < len(stages) - 1:
            arr = s2.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(sx + sw + 0.04), Inches(5.28), Inches(0.20), Inches(0.32))
            arr.fill.solid()
            arr.fill.fore_color.rgb = TEXT_MUTED
            arr.line.fill.background()

    # ==========================================================================
    # SLIDE 3: ARQUITECTURA MULTIFÍSICA DE 5 DOMINIOS (CO-SIMULACIÓN)
    # ==========================================================================
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "2. Arquitectura Multifísica: Co-Simulación en Dos Escalas Temporales", "Acoplamiento cerrado entre telemetría macro (10 min) y dinámica vibracional micro (2.560 Hz)", 3)

    doms = [
        ("Frontera Operativa", "ON/OFF, Q(t), Ω(t)\nPs(t), Toil_in(t)\n(MB9 perturbado\no curva H_sys)", NAVY),
        ("1. Hidráulica", "Sulzer No. 57060\nLeyes de afinidad\nEmpuje radial H/6\nCavitación MCSF", TEAL),
        ("2. Tren Potencia", "Motor CAT 16 cil.\nCaja 4.0012 : 1\nτ(Q,Ω), P_shaft\nFondo 2X CAT", TEAL),
        ("3. Jeffcott 2D", "Micro 2.560 Hz\nAnisotrópico Y/X\n1X, 2X, 6X BPF\n+12 modos cav.", PURPLE),
        ("4. LPTN + 5. RUL", "T_DE, T_NDE (°C)\nReynolds μ(T)\nSub-paso <= 60 s\nArchard -> RUL", GREEN),
    ]
    bw, bh, gap = 2.25, 2.55, 0.28
    for idx, (dt, db, col) in enumerate(doms):
        bx = 0.45 + idx * (bw + gap)
        sh_b = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(bx), Inches(1.35), Inches(bw), Inches(bh))
        sh_b.adjustments[0] = 0.08
        sh_b.fill.solid()
        sh_b.fill.fore_color.rgb = col
        sh_b.line.fill.background()
        tb = s3.shapes.add_textbox(Inches(bx + 0.10), Inches(1.50), Inches(bw - 0.20), Inches(0.45))
        p = tb.text_frame.paragraphs[0]
        p.text = dt
        p.alignment = PP_ALIGN.CENTER
        p.font.name = FONT
        p.font.size = Pt(12.5)
        p.font.bold = True
        p.font.color.rgb = WHITE
        tb2 = s3.shapes.add_textbox(Inches(bx + 0.10), Inches(2.02), Inches(bw - 0.20), Inches(1.75))
        tf2 = tb2.text_frame
        tf2.word_wrap = True
        p2 = tf2.paragraphs[0]
        p2.text = db
        p2.alignment = PP_ALIGN.CENTER
        p2.font.name = FONT
        p2.font.size = Pt(10.5)
        p2.font.color.rgb = RGBColor(241, 245, 249)
        if idx < len(doms) - 1:
            arr = s3.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(bx + bw + 0.04), Inches(2.45), Inches(0.20), Inches(0.32))
            arr.fill.solid()
            arr.fill.fore_color.rgb = TEXT_MUTED
            arr.line.fill.background()

    add_card(s3, 0.55, 4.22, 12.23, 2.65, title="El Lazo Cerrado Termo-Mecánico (Corazón Físico del Simulador)", title_color=NAVY)
    add_bullets(s3, 0.72, 4.70, 11.88, 1.40, [
        ("Acoplamiento bidireccional:", "La temperatura T(t) determina la viscosidad del aceite ISO VG 46 (μ(T) = μ₀·exp(−βΔT)), que modula rigidez k(T,W) y amortiguamiento c(T) en Jeffcott 2D."),
        ("Retroalimentación por órbita:", "La excentricidad total ε_tot (estática por empuje radial + dinámica 2D) incrementa el calentamiento viscoso en la EDO térmica LPTN."),
        ("Co-simulación eficiente:", "Cada paso macro (10 min) actualiza la térmica con sub-pasos <= 60 s y genera cada hora una ráfaga exacta de 1.0 s a 2.560 Hz (2.560 pts) para la PINN."),
    ], font_size=10.8, space_after=5)
    add_guide_box(
        s3, 0.72, 6.20, 11.88, 0.52,
        "Más vibración → mayor excentricidad ε → más fricción y calor → menor viscosidad μ(T) → menor rigidez k(T) → mayor vibración y desgaste acelerado de Archard.",
        font_size=9.5,
    )

    # ==========================================================================
    # SLIDE 4: DOMINIOS 1 Y 2 — HIDRÁULICA Y TREN DE POTENCIA REAL
    # ==========================================================================
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "3. Dominios 1 y 2: Hidráulica Sulzer y Tren de Potencia Real CAT", "Calibración de cabeza, presión diferencial, cavitación por recirculación y potencia al eje", 4)

    add_card(s4, 0.55, 1.25, 5.95, 4.75, title="Módulo Hidráulico (Curva Sulzer No. 57060 + Gülich)", border_color=TEAL, title_color=TEAL)
    add_bullets(s4, 0.72, 1.72, 5.60, 4.15, [
        ("Cabeza y leyes de afinidad:", "H(Q,Ω) = 1.012 · (Ω/Ω₀)² · [4550 − 0.0248·Q_eq − 7.21e-5·Q_eq²]. Conserva la forma certificada de fábrica hasta cierre (Q=0) evitando parábolas invertidas."),
        ("Presión diferencial y descarga:", "ΔP = H · GE / 2.31 (crudo GE=0.903, μ=33.3 cP); P_d = P_s + ΔP. Error validado en MB9: MAPE = 2.78%."),
        ("Empuje hidráulico radial (Gülich):", "F_rad = K_r · |1 − (Q_eq/Q_BEP)²| · ρ·g·(H/6)·D₂·b₂. Corregido por etapa (H/6) y acoplado a excentricidad estática ε_stat."),
        ("Cavitación dual (NPSHa + MCSF):", "Activa tanto por caída de presión en succión (NPSHa < NPSHr) como por recirculación interna debajo de MCSF (1.425 GPM)."),
        ("Curva del sistema H_sys(Q):", "H_sys = 1850 + 3.46e-4·Q² acopla caudal y velocidad para optimización contrafactual en Fase 5."),
    ], font_size=10.4, space_after=6)

    add_card(s4, 6.80, 1.25, 5.95, 4.75, title="Módulo Tren de Potencia (Motor CAT 16 cil. + Caja 4:1)", border_color=NAVY, title_color=NAVY)
    add_bullets(s4, 6.97, 1.72, 5.60, 4.15, [
        ("Reemplazo del motor eléctrico v1:", "El análisis de tags de MB9 reveló un motor Caterpillar a gas/diésel de 16 cilindros (~964 RPM) acoplado mediante caja multiplicadora 4.0012 : 1 (~3.856 RPM bomba)."),
        ("Consistencia energética real:", "En MB9, la potencia medida (JI_420901 = 3.591 HP) coincide en 99.4% con τ·ω del torquímetro (MI_420901 × SI_420916)."),
        ("Modelo de torque calibrado:", "τ(Q,Ω) = (Ω/60)² · (0.3828 + 1.5579 · Q_eq/Q_BEP), logrando MAPE = 5.87% en torque y 5.86% en potencia sobre 55.738 min reales."),
        ("Hallazgo espectral clave:", "La frecuencia de encendido del CAT 16 cil. (8·f_eng = 128.5 Hz) cae exactamente sobre 2X de la bomba → se añadió un fondo 2X proporcional al torque."),
    ], font_size=10.4, space_after=6)

    add_guide_box(
        s4, 0.55, 6.18, 12.23, 0.72,
        "Conservar la curva de fábrica Sulzer escalada apenas un 1.2% garantiza fidelidad en el rango real de MB9 (2.200–2.900 GPM) sin perder consistencia física cuando se simulan fallas extremas (cavitación o cierre).",
        font_size=9.5,
    )

    # ==========================================================================
    # SLIDE 5: DOMINIO 3 — ROTODINÁMICA 2D ANISOTRÓPICA (JEFFCOTT)
    # ==========================================================================
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "4. Dominio 3: Rotodinámica 2D Anisotrópica de Jeffcott (2.560 Hz)", "Solución analítica exacta para habilitar residuos PINN < 1e-10 N en todos los regímenes", 5)

    add_card(s5, 0.55, 1.20, 12.23, 3.30)
    s5.shapes.add_picture(IMG_ORBITS, Inches(2.20), Inches(1.26), height=Inches(2.60))
    add_guide_box(
        s5, 0.72, 3.92, 11.88, 0.50,
        "Órbitas (X, Y) a 2.560 Hz: Sano = elipse anisotrópica (Y/X = 1.15); Desbalance 1X = círculo expandido (∝ m·e·Ω²); Desalineación 2X = doble lóbulo en '8' (1X + 2X + fondo CAT + 6X BPF).",
        font_size=9.3,
    )

    add_card(s5, 0.55, 4.68, 5.95, 2.25, title="Formulación 2-DOF Anisotrópica y Espectro Completo", title_color=NAVY)
    add_bullets(s5, 0.72, 5.12, 5.60, 1.70, [
        ("Ecuación de movimiento:", "m·ẍ + c_x(T)·ẋ + k_x(T,W)·x = F_x(t)  (análogo en Y con k_y = 0.945·k_x)."),
        ("Componentes armónicos:", "1X (desbalance), 2X (desalineación + combustión CAT), 6X BPF (~386 Hz) y 12 modos de cavitación en banda 430–1.020 Hz (< Nyquist 1.280 Hz)."),
    ], font_size=10.2, space_after=4)

    add_card(s5, 6.80, 4.68, 5.95, 2.25, title="Por Qué Solución Analítica Exacta + Ruido Separado", title_color=GREEN)
    add_bullets(s5, 6.97, 5.12, 5.60, 1.70, [
        ("Cinemática exacta en cavitación:", "Cada modo se resuelve vía función de transferencia de Jeffcott → v = dx/dt, a = dv/dt y residuo EDO <= 2.54e-10 N."),
        ("Realismo de sondas Bently Nevada:", "Se añade ruido electrónico realista (~0.18 μm RMS) en canales `x_meas_m/y_meas_m` para todas las ráfagas (cero atajos de SNR infinito)."),
    ], font_size=10.2, space_after=4)

    # ==========================================================================
    # SLIDE 6: DOMINIOS 4 Y 5 — TÉRMICA LPTN Y DESGASTE DE ARCHARD
    # ==========================================================================
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "5. Dominios 4 y 5: Red Térmica LPTN y Desgaste Dinámico de Archard", "Integración exponencial sub-pasada (<= 60 s) y degradación tribológica 100% física", 6)

    add_card(s6, 0.55, 1.25, 5.95, 4.75, title="Red Térmica LPTN Calibrada (Cojinetes DE y NDE)", border_color=TEAL, title_color=TEAL)
    add_bullets(s6, 0.72, 1.72, 5.60, 4.15, [
        ("Balance energético normalizado:", "dT/dt = 1_on·[a_spd·(Ω/Ω₀)²·√(μ/μ₀)·f(ε) + q_mis] − k_oil(on, P_lub)·(T − T_oil,in) − k_amb·(T − T_amb)."),
        ("Constantes de tiempo reales (MB9):", "Calentamiento τ_on = 8.5 min (DE) y 7.7 min (NDE); enfriamiento en parada τ_off = 74.1 min (DE) y 69.1 min (NDE)."),
        ("Integración exponencial sub-pasada:", "Al usar Δt_macro = 10 min > τ_on, un solo paso generaba sobreimpulsos en arranques en frío (μ alta a 25 °C). Sub-pasar a <= 60 s los eliminó por completo."),
        ("Acoplamiento de caída de lubricación:", "El enfriamiento por aceite escala con √(P_lub / 41.3 psi), disparando el gradiente térmico al perder presión."),
    ], font_size=10.3, space_after=6)

    add_card(s6, 6.80, 1.25, 5.95, 4.75, title="Ley de Desgaste de Archard (1953) y RUL", border_color=AMBER, title_color=AMBER)
    add_bullets(s6, 6.97, 1.72, 5.60, 4.15, [
        ("Formulación 100% física (sin atajos):", "dW/dt = 1_on·[K_base + K_temp·softplus(T_max − 88 °C) + K_vib·softplus(ε_tot − ε₀) + K_cav·σ_a,cav]·(Ω/Ω₀)."),
        ("Umbral térmico API 670 (88 °C):", "Ajustado 7 °C sobre el régimen sano real de MB9 (81 °C) y justo antes de la alarma industrial (~90 °C) y el ablandamiento del Babbitt (>110 °C)."),
        ("Bisagras suaves softplus:", "Reemplazan max(0, x) discontinuo para garantizar gradientes suaves compatibles con optimizadores SQP en Fase 5."),
        ("Prognosis contrafactual:", "RUL(t) = 100·(1 − W(t)/W_limit) permite cuantificar ΔRUL = RUL_contrafactual − RUL_base ante mitigaciones operativas."),
    ], font_size=10.3, space_after=6)

    add_guide_box(
        s6, 0.55, 6.18, 12.23, 0.72,
        "Eliminar el término exógeno de etiqueta (`anom_stress`) en v2.1 garantiza que las fallas solo aceleran el desgaste a través de temperatura, órbita y choques de cavitación — exactamente como en una bomba real.",
        font_size=9.5,
    )

    # ==========================================================================
    # SLIDE 7: IDENTIFICACIÓN DE SISTEMAS CON DATA REAL (ANTES VS DESPUÉS)
    # ==========================================================================
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "6. Calibración con Data Real: Miraflores MB9 (Antes vs. Después)", "Identificación de sistemas (L-BFGS-B + mínimos cuadrados) sobre 60 días reales de historiador", 7)

    add_styled_table(
        s7, 0.55, 1.22, 12.23, 4.55,
        headers=["Aspecto del Simulador", "Versión v1 (Hipotético / Literatura)", "Versión v2.1 (Calibrado con MB9 Real)", "Fuente Real en MB9"],
        rows=[
            ["Accionamiento (Prime Mover)", "Motor eléctrico 4.160 V / 4.000 HP", "Motor CAT 16 cil. (~964 RPM) + Caja 4.0012 : 1", "SI_420913, SI_420916"],
            ["Caudal operativo típico", "3.226 GPM (senoide artificial)", "2.570 GPM mediana (~3.670 BPH × 0.70)", "FI_420901 (en BPH)"],
            ["Torque y potencia al eje", "Subestimado ~4× (1.650 N·m)", "6.709 N·m / 3.591 HP (MAPE 5.87% / 5.86%)", "MI_420901, JI_420901"],
            ["Temp. cojinetes sanos (DE/NDE)", "46 – 54 °C (estimación baja)", "81.1 °C (DE) / 75.0 °C (NDE) · Aceite 37.3 °C", "TI_420938/39/52 (°F→°C)"],
            ["Vibración sana y anisotropía", "Isotrópica (~4.5 μm pk-pk)", "Anisotrópica X=21.5 / Y=24.8 μm (Y/X = 1.15)", "VI_420922A/B (mils→μm)"],
            ["Perfiles operativos y sensores", "Continuo 100% ON, RTD sin cuantizar", "56 arranques/paradas reales + RTD 1 °F (0.556 °C)", "encendido_mb9 + RTDs"],
            ["Umbral desgaste térmico", "65 °C (disparaba desgaste en sano)", "88 °C (coherente con alarma API 670 ~90 °C)", "Régimen real + API 670"],
        ],
        col_widths=[2.55, 3.05, 4.15, 2.48],
        highlight_rows={0, 3, 4},
        font_size=9.8,
        left_align_cols={0, 1, 2, 3},
    )

    add_guide_box(
        s7, 0.55, 5.95, 12.23, 0.92,
        "Compare las columnas centrales: calibrar con el diccionario de tags de MB9 corrigió tres desviaciones críticas que habrían invalidado la transferencia a planta (el motor eléctrico inexistente, la subestimación de 30 °C en cojinetes y el umbral de desgaste de 65 °C).",
        font_size=9.6,
    )

    # ==========================================================================
    # SLIDE 8: VALIDACIÓN SIM-TO-REAL EN LAZO ABIERTO (60 DÍAS)
    # ==========================================================================
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "7. Validación Sim-to-Real en Lazo Abierto (60 Días Reales de MB9)", "Evaluación sin corrección ni reinicio de estado sobre 8.729 pasos de 10 min + Holdout Días 41–60", 8)

    add_card(s8, 0.45, 1.20, 7.25, 5.70)
    s8.shapes.add_picture(IMG_SIM2REAL, Inches(0.75), Inches(1.26), height=Inches(4.78))
    add_guide_box(
        s8, 0.60, 6.10, 6.95, 0.72,
        "Zoom de 14 días reales (líneas sólidas) vs. simulador en lazo abierto (punteadas). Observe la precisión en los enfriamientos en parada, el retorno rápido en arranque y la separación X/Y.",
        font_size=9.2,
    )

    add_card(s8, 7.90, 1.20, 4.98, 5.70, title="Métricas Cuantitativas Sim-to-Real", title_color=NAVY)
    add_styled_table(
        s8, 8.05, 1.68, 4.68, 3.25,
        headers=["Variable Física", "60 Días", "Holdout (D41–60)"],
        rows=[
            ["P_descarga (ON)", "MAPE 2.78%", "MAPE 2.81%"],
            ["ΔP Hidráulica (ON)", "MAPE 3.30%", "—"],
            ["Torque al Eje (ON)", "MAPE 5.87%", "—"],
            ["Potencia Eje (ON)", "MAPE 5.86%", "—"],
            ["Temp. DE (ON+OFF)", "R² = 0.9561", "R² = 0.9735"],
            ["Temp. NDE (ON+OFF)", "R² = 0.9599", "R² = 0.9770"],
            ["Anisotropía Y/X", "Sim: 1.149", "Real: 1.154"],
        ],
        col_widths=[1.88, 1.38, 1.42],
        highlight_rows={0, 4, 5, 6},
        font_size=9.4,
    )
    add_guide_box(
        s8, 8.05, 5.10, 4.68, 1.65,
        "En la columna Holdout (Días 41–60, último tercio cronológico), el R² térmico supera 0.97 y el error de presión de descarga es 2.81%. La verificación de EDO micro arrojó residuo <= 2.54e-10 N en sano, desalineación y cavitación.",
        font_size=9.2,
    )

    # ==========================================================================
    # SLIDE 9: AUDITORÍAS INTERNAS Y PARCHES v2.1
    # ==========================================================================
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "8. Control de Calidad: Auditorías de Control, Eléctrica y PIML", "6 hallazgos críticos detectados y resueltos antes de congelar el dataset v2.1", 9)

    add_styled_table(
        s9, 0.55, 1.22, 12.23, 4.65,
        headers=["Auditoría", "Hallazgo Detectado en v2", "Parche Implementado en v2.1", "Evidencia de Cierre"],
        rows=[
            ["Control", "Sobreimpulso térmico a ~95 °C en arranques en frío (Δt=10 min > τ_on).", "Integración exponencial sub-pasada (<= 60 s) en _step_thermal_lptn.", "R² DE 0.974 / NDE 0.977 sin picos artificiales."],
            ["Control + E&I", "Ruido blanco en cavitación rompía v=dx/dt y residuo PINN; SNR infinito en sano.", "12 modos de cavitación resueltos por Jeffcott + ruido de sonda en todas las ráfagas.", "Residuo EDO <= 2.54e-10 N en cavitación severa."],
            ["Eléctrica", "Mismo escalar de ruido sumado a X y Y (100% colinealidad) + órbita isotrópica.", "Ruido independiente X/Y + anisotropía K_y/K_x = 0.945 + 6X BPF + 2X CAT.", "Y/X = 1.149 vs 1.154 real; separación 2X perfecta."],
            ["Control", "Atajo `anom_stress` en Archard (7×–12× > física) + F_rad con cabeza de 6 etapas.", "Archard 100% físico con softplus + F_rad por etapa (H/6) acoplado a ε_tot.", "Controlabilidad real de ΔRUL restaurada para Fase 5."],
            ["Control", "Q y Ω desacoplados (sin curva de oleoducto) + falta API stateful para MPC.", "Curva H_sys(Q) analítica + interfaz reset()/step(u_k) lista para SQP/PSO/GA.", "Listo para rollouts contrafactuales sin exploits."],
            ["PIML DS", "Wrap circular entre splits + 0 corridas sanas en Val/Test + bordes ON/OFF.", "Ventanas cronológicas disjuntas + val/test_run00_healthy + mediana 10 min.", "Cero fuga de datos; AUROC y FAR 100% válidos."],
        ],
        col_widths=[1.35, 3.60, 4.18, 3.10],
        highlight_rows={1, 3, 5},
        font_size=9.5,
        left_align_cols={0, 1, 2, 3},
    )

    add_guide_box(
        s9, 0.55, 6.02, 12.23, 0.85,
        "Someter el simulador a revisión independiente desde Control, Instrumentación Eléctrica y Ciencia de Datos PIML eliminó los defectos típicos de los simuladores sintéticos antes de entrenar las redes neuronales.",
        font_size=9.5,
    )

    # ==========================================================================
    # SLIDE 10: CONSISTENCIA NORMATIVA Y DATASET FINAL v2.1
    # ==========================================================================
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "9. Consistencia Normativa y Dataset Multifísico Final (v2.1)", "Sustento en API 610, API 670, ISO 20816-3 y trayectoria completa lista para PINN y LNN", 10)

    add_card(s10, 0.45, 1.20, 7.25, 5.70)
    s10.shapes.add_picture(IMG_COHERENCE, Inches(0.75), Inches(1.26), height=Inches(4.78))
    add_guide_box(
        s10, 0.60, 6.10, 6.95, 0.72,
        "Corrida de progresión de desbalance (36 días, perfiles MB9): al crecer la vibración X/Y desde el día 13, aumenta el calentamiento diferencial DE/NDE y decae progresivamente el RUL físico.",
        font_size=9.2,
    )

    add_card(s10, 7.90, 1.20, 4.98, 2.90, title="Sustento Normativo y Bibliográfico", border_color=TEAL, title_color=TEAL)
    add_bullets(s10, 8.05, 1.65, 4.68, 2.35, [
        ("ISO 20816-3 (Anexo B/C):", "Límite Zona A/B a 3.856 RPM = 77.3 μm pk-pk (tope 72 μm); nuestra línea base (24.4 μm) opera en Zona A."),
        ("API 670 (Cojinetes Babbitt):", "Operación normal 65–80 °C, alarma ~90 °C, disparo 100 °C → alineado con MB9 (75–81 °C) y umbral 88 °C."),
        ("API 610 / Gülich / Archard:", "Empuje radial fuera de BEP, recirculación < MCSF y desgaste tribológico monotónico."),
    ], font_size=9.8, space_after=4)

    add_card(s10, 7.90, 4.25, 4.98, 2.65, title="Resumen del Dataset Final v2.1 (12 Corridas)", border_color=NAVY, title_color=NAVY)
    add_styled_table(
        s10, 8.05, 4.70, 4.68, 1.55,
        headers=["Split", "Corridas", "Filas 10m", "Ráfagas PINN"],
        rows=[
            ["Train (D0–36)", "5", "24.192", "3.335"],
            ["Val (D36–48)", "3", "5.184", "513"],
            ["Test OOD (D48–60)", "4", "8.064", "909"],
        ],
        col_widths=[1.75, 0.85, 1.00, 1.08],
        highlight_rows={2},
        font_size=9.3,
    )
    add_guide_box(
        s10, 8.05, 6.32, 4.68, 0.48,
        "Total: 37.440 filas macro + 4.757 ráfagas (12.2M pts) sin fuga de datos.",
        font_size=8.8,
    )

    prs.save(OUT_PPTX)
    print(f"Presentación de simulación generada: {OUT_PPTX} ({os.path.getsize(OUT_PPTX)/1e6:.2f} MB, {TOTAL_SLIDES} slides)")


if __name__ == "__main__":
    build()
