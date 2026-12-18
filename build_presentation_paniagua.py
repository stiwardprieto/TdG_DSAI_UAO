"""
Generador de Presentación Ejecutiva PowerPoint (.pptx) — Avance Fases 1-3 (OE-1 y OE-2)
Incluye slides dedicados de interpretabilidad física ("Caja Gris") y justificación de
decisiones clave de ingeniería y modelado para la reunión con el Prof. Paniagua (UAO).
Salida: C:/Users/ASUS/Documents/Anteproyecto/Presentacion_Avance_Prof_Paniagua.pptx
"""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_PPTX = os.path.join(BASE_DIR, "Presentacion_Avance_Prof_Paniagua_v3.pptx")

IMG_SIM2REAL = os.path.join(BASE_DIR, "OE1_Sim", "validacion_sim_to_real_mb9.png")
IMG_ORBITS = os.path.join(BASE_DIR, "OE1_Sim", "orbitas_2d_micro.png")
IMG_SPECTRAL = os.path.join(BASE_DIR, "OE2_Features_PINN", "eda_spectral_validation.png")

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
TOTAL_SLIDES = 13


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
    pf.text = "Maestría en IA y Ciencia de Datos (UAO) · Rommel Prieto & Jacobo Unzueta · OCENSA Miraflores MB9"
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


def add_kpi(slide, left, top, width, height, value: str, label: str, accent_color=TEAL):
    add_card(slide, left, top, width, height, border_color=BORDER)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(0.09), Inches(height))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent_color
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.10), Inches(width - 0.25), Inches(0.55))
    p = tb.text_frame.paragraphs[0]
    p.text = value
    p.font.name = FONT
    p.font.size = Pt(23)
    p.font.bold = True
    p.font.color.rgb = accent_color

    tb2 = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.62), Inches(width - 0.25), Inches(0.45))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    p2 = tf2.paragraphs[0]
    p2.text = label
    p2.font.name = FONT
    p2.font.size = Pt(10.2)
    p2.font.color.rgb = TEXT_DARK


def add_guide_box(slide, left, top, width, height, text: str, font_size=9.4):
    """Caja discreta de 'Guía de lectura' para gráficas y tablas de métricas."""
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


def add_bullets(slide, left, top, width, height, items, font_size=11.5, space_after=5):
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


def add_styled_table(slide, left, top, width, height, headers, rows, col_widths=None, highlight_rows=None, font_size=10.2, left_align_cols=None):
    highlight_rows = set(highlight_rows or [])
    left_align_cols = set(left_align_cols if left_align_cols is not None else {0})
    n_rows = len(rows) + 1
    n_cols = len(headers)
    tbl_shape = slide.shapes.add_table(n_rows, n_cols, Inches(left), Inches(top), Inches(width), Inches(height))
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
    p.text = "MAESTRÍA EN INTELIGENCIA ARTIFICIAL Y CIENCIA DE DATOS · UAO"
    p.font.name = FONT
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = RGBColor(125, 211, 252)

    tb_title = s1.shapes.add_textbox(Inches(1.0), Inches(1.75), Inches(11.3), Inches(2.0))
    tf = tb_title.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "Marco Metodológico PINN + LNN para la Prescripción de Anomalías en Equipos Rotodinámicos"
    p.font.name = FONT
    p.font.size = Pt(34)
    p.font.bold = True
    p.font.color.rgb = WHITE

    tb_sub = s1.shapes.add_textbox(Inches(1.0), Inches(4.20), Inches(11.0), Inches(0.9))
    tf = tb_sub.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "Avance de Resultados, Interpretabilidad y Decisiones Clave — Fases 1, 2 y 3 (OE-1 y OE-2)\nCaso de Estudio: Bomba Multietapa Sulzer Bingham 8x10x13B MSD · OCENSA Miraflores (MB9)"
    p.font.name = FONT
    p.font.size = Pt(15.5)
    p.font.color.rgb = RGBColor(226, 232, 240)

    tb_meta = s1.shapes.add_textbox(Inches(1.0), Inches(5.85), Inches(11.0), Inches(0.9))
    tf = tb_meta.text_frame
    p = tf.paragraphs[0]
    p.text = "Presentado a: Prof. Paniagua   |   Autores: Rommel Stiward Prieto & Jacobo Unzueta"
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
    # SLIDE 2: ESTADO GLOBAL Y KPIs
    # ==========================================================================
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "Estado Global del Proyecto (Fases 1–3 Completadas)", "Avance consolidado frente a los objetivos específicos OE-1 a OE-4", 2)

    add_kpi(s2, 0.55, 1.25, 2.9, 1.15, "R² > 0.96", "Validación térmica LPTN 60 días en lazo abierto vs. MB9 real", TEAL)
    add_kpi(s2, 3.65, 1.25, 2.9, 1.15, "L_phys = 0.0000", "Micro-PINN RFF (λ=0.05) en 288 corridas GPU (+3.99 dB bajo SNR)", GREEN)
    add_kpi(s2, 6.75, 1.25, 2.9, 1.15, "11.8× menor", "Violación térmica L_LPTN de LTC-AE físico vs. TCN (OOD F1=0.909)", NAVY)
    add_kpi(s2, 9.85, 1.25, 2.93, 1.15, "0.69% FAR", "Falsas alarmas en MB9 real (Días 48–60) tras calibración en planta", AMBER)

    add_styled_table(
        s2, 0.55, 2.65, 12.23, 3.85,
        headers=["Fase", "OE", "Estado", "Hito Principal y Evidencia Verificada"],
        rows=[
            ["Fase 1", "OE-1", "Completada (v2.1)", "Gemelo digital multifísico calibrado con 60 días reales de MB9 (CAT + caja 4:1) + auditoría de Control y E&I."],
            ["Fase 2", "OE-2", "Completada (v2.2)", "Extracción espectral Hann (1X, 2X-CAT, 6X BPF, cavitación), derivación simbólica SymPy y HybridPhysicsLoss PyTorch."],
            ["Fase 3", "OE-2", "Completada (GPU)", "288 corridas Track A (Micro-PINN) + 18 corridas Track B (LTC-AE vs MLP/LSTM/TCN) + Sim-to-Real MB9."],
            ["Fase 4", "OE-3", "Próximo paso", "Clasificador adaptativo LNN acoplado a latentes + residuos físicos del LTC-AE bajo muestreo irregular y ruido."],
            ["Fase 5", "OE-4", "Pendiente", "Motor prescriptivo de optimización contrafactual (ΔRUL vía PSO/GA/SQP) usando API reset()/step() y H_sys(Q)."],
        ],
        col_widths=[1.1, 0.85, 2.0, 8.28],
        highlight_rows={0, 1, 2},
        font_size=10.8,
        left_align_cols={0, 3},
    )

    # ==========================================================================
    # SLIDE 3: ARQUITECTURA END-TO-END
    # ==========================================================================
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "Arquitectura Metodológica End-to-End", "Flujo integrado desde telemetría industrial real hasta prescripción contrafactual", 3)

    boxes = [
        ("1. Datos & Curvas", "OCENSA MB9 (60 d, 1 min)\n+ Curva Sulzer No. 57060\n(Datos crudos privados)", NAVY),
        ("2. Gemelo v2.1", "Hidráulica + CAT 4:1\nJeffcott 2D (2560 Hz)\nLPTN DE/NDE + Archard", TEAL),
        ("3. Fase 2 (OE-2)", "Hann FFT (1X/2X/6X/Cav)\nSymPy -> Adimensional\nHybridPhysicsLoss", TEAL),
        ("4. Fase 3 (Colab)", "Track A: RFF-PINN\nTrack B: LTC-AE Físico\nSim-to-Real MB9", GREEN),
        ("5. Fases 4–5", "OE-3: Diagnóstico LNN\nOE-4: Prescripción ΔRUL\n(SQP / PSO / GA)", AMBER),
    ]
    x0 = 0.45
    bw, bh, gap = 2.25, 2.35, 0.28
    for idx, (btitle, bbody, col) in enumerate(boxes):
        bx = x0 + idx * (bw + gap)
        sh = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(bx), Inches(1.55), Inches(bw), Inches(bh))
        sh.adjustments[0] = 0.08
        sh.fill.solid()
        sh.fill.fore_color.rgb = col
        sh.line.fill.background()

        tb = s3.shapes.add_textbox(Inches(bx + 0.12), Inches(1.70), Inches(bw - 0.24), Inches(0.45))
        p = tb.text_frame.paragraphs[0]
        p.text = btitle
        p.alignment = PP_ALIGN.CENTER
        p.font.name = FONT
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = WHITE

        tb2 = s3.shapes.add_textbox(Inches(bx + 0.12), Inches(2.22), Inches(bw - 0.24), Inches(1.55))
        tf2 = tb2.text_frame
        tf2.word_wrap = True
        p2 = tf2.paragraphs[0]
        p2.text = bbody
        p2.alignment = PP_ALIGN.CENTER
        p2.font.name = FONT
        p2.font.size = Pt(10.5)
        p2.font.color.rgb = RGBColor(241, 245, 249)

        if idx < len(boxes) - 1:
            arr = s3.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(bx + bw + 0.04), Inches(2.55), Inches(0.20), Inches(0.32))
            arr.fill.solid()
            arr.fill.fore_color.rgb = TEXT_MUTED
            arr.line.fill.background()

    add_card(s3, 0.55, 4.30, 5.95, 2.45, title="Rigor de Validación Multidisciplinaria (Auditorías Internas)", title_color=NAVY)
    add_bullets(s3, 0.72, 4.78, 5.6, 1.85, [
        ("Control y Sistemas Dinámicos:", "Se eliminó el atajo exógeno en Archard, se acopló empuje radial H/6 y se creó API reset()/step() + curva H_sys(Q)."),
        ("Eléctrica e Instrumentación:", "Se incorporó colisión 2X del motor CAT 16 cil., armónico 6X BPF, anisotropía Y/X y cuantización RTD de 1 °F."),
        ("Ciencia de Datos PIML y Física:", "Coordenadas adimensionales O(1) para PINN, escalado log1p/ON-only y estudio Sim-to-Real en MB9."),
    ], font_size=10.6, space_after=5)

    add_card(s3, 6.80, 4.30, 5.95, 2.45, title="Confidencialidad Industrial y Cero Fuga de Datos", title_color=GREEN)
    add_bullets(s3, 6.97, 4.78, 5.6, 1.85, [
        ("Privacidad OCENSA intacta:", "Los archivos crudos de planta nunca entran al repositorio ni al entrenamiento; solo se usan parámetros agregados."),
        ("División cronológica estricta:", "Ventanas contiguas disjuntas (Train Días 0–36, Val Días 36–48, Test OOD Días 48–60) sin solapamiento circular."),
        ("Transferencia Sim-to-Real real:", "Los modelos entrenados en el gemelo digital se validan directamente sobre MB9 real (Días 48–60)."),
    ], font_size=10.6, space_after=5)

    # ==========================================================================
    # SLIDE 4: FASE 1 — CALIBRACIÓN MB9 Y SIM-TO-REAL
    # ==========================================================================
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "Fase 1 (OE-1): Calibración con Miraflores MB9 y Validación Sim-to-Real", "Ajuste sobre 87.280 minutos reales (~56 ciclos arranque/parada) y validación en lazo abierto", 4)

    add_card(s4, 0.45, 1.20, 5.05, 5.70, title="Hallazgos Clave sobre la Bomba Real MB9", title_color=NAVY)
    add_bullets(s4, 0.60, 1.68, 4.75, 3.40, [
        ("Tren real CAT 16 cil. + Caja 4:1:", "Reemplazó el motor eléctrico supuesto; relación 4.0012 y 99.4% consistencia potencia vs. torquímetro."),
        ("Colisión espectral 8·f_eng = 2·f_pump:", "El encendido del motor CAT (128.5 Hz) cae sobre 2X de la bomba; se modeló explícitamente acoplado al torque."),
        ("Régimen térmico API 670 real:", "Cojinetes radiales sanos operan a 75–81 °C (umbral Archard ajustado a 88 °C, alarma ~90 °C)."),
        ("Anisotropía real Bently Nevada:", "Relación Y/X simulada = 1.149 vs. 1.154 real en Zona A de ISO 20816-3."),
    ], font_size=10.6, space_after=6)

    add_styled_table(
        s4, 0.60, 5.05, 4.75, 1.70,
        headers=["Variable (60 d lazo abierto)", "Métrica MB9"],
        rows=[
            ["Presión Descarga Pd (ON)", "MAPE 2.78% (Holdout 2.81%)"],
            ["Torque / Potencia al Eje", "MAPE 5.87% / 5.86%"],
            ["Temp. DE / NDE (Holdout)", "R² = 0.9735 / 0.9770"],
        ],
        col_widths=[2.45, 2.30],
        highlight_rows={2},
        font_size=9.5,
    )

    add_card(s4, 5.70, 1.20, 7.18, 5.70)
    s4.shapes.add_picture(IMG_SIM2REAL, Inches(6.02), Inches(1.26), height=Inches(4.75))
    add_guide_box(
        s4, 5.84, 6.08, 6.90, 0.72,
        "Líneas sólidas = 14 días reales de MB9 (con paradas en frío); punteadas = simulador en lazo abierto sin reinicio de estado. Note el ajuste térmico en arranques/paradas y la anisotropía X/Y.",
        font_size=9.2,
    )

    # ==========================================================================
    # SLIDE 5: FASE 1 — ÓRBITAS 2D Y DATASET DISJUNTO
    # ==========================================================================
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "Fase 1 (OE-1): Micro-Dinámica 2D (2.560 Hz) y Dataset Cero-Fuga", "Residuo analítico de Jeffcott <= 2.5e-10 N incluso bajo cavitación severa", 5)

    add_card(s5, 0.55, 1.18, 12.23, 3.60)
    s5.shapes.add_picture(IMG_ORBITS, Inches(2.15), Inches(1.24), height=Inches(2.85))
    add_guide_box(
        s5, 0.72, 4.14, 11.88, 0.54,
        "Trayectoria (X, Y) del rotor a 2.560 Hz: Sano = elipse compacta anisotrópica (Y/X = 1.15); Desbalance 1X = órbita expandida por fuerza centrífuga; Desalineación 2X = doble lóbulo en '8'.",
        font_size=9.4,
    )

    add_card(s5, 0.55, 4.92, 3.90, 1.98, title="Train (Días MB9 0–36 + Param.)", border_color=TEAL, title_color=TEAL)
    add_bullets(s5, 0.70, 5.36, 3.60, 1.45, [
        "5 corridas independientes (24.192 filas).",
        "Sano (MB9 + continuo), Desbalance 1X, Desalineación 2X, Caída Lubricación.",
    ], font_size=10.5, space_after=4)

    add_card(s5, 4.72, 4.92, 3.90, 1.98, title="Validation (Días MB9 36–48)", border_color=NAVY, title_color=NAVY)
    add_bullets(s5, 4.87, 5.36, 3.60, 1.45, [
        "3 corridas independientes (5.184 filas).",
        "Control sano (val_run00_healthy), Caída Lubricación, Desbalance 1X.",
    ], font_size=10.5, space_after=4)

    add_card(s5, 8.88, 4.92, 3.90, 1.98, title="Test OOD + Real (Días 48–60)", border_color=AMBER, title_color=AMBER)
    add_bullets(s5, 9.03, 5.36, 3.60, 1.45, [
        "4 corridas (8.064 filas): Control sano, Cavitación, Compuesta y Estrés OOD.",
        "+ 1.728 filas reales MB9 (Zero-Shot).",
    ], font_size=10.5, space_after=4)

    # ==========================================================================
    # SLIDE 6 (NUEVO): DECISIONES CLAVE DE INGENIERÍA (FASES 1 Y 2)
    # ==========================================================================
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "Decisiones Clave de Ingeniería (Fases 1–2): ¿Por Qué Así?", "Justificación física y metodológica de las 5 decisiones críticas de diseño", 6)

    add_styled_table(
        s6, 0.55, 1.25, 12.23, 5.55,
        headers=["Decisión Tomada", "Alternativa Descartada", "Justificación Física y Evidencia Empírica"],
        rows=[
            [
                "1. Curva Sulzer certificada\nescalada (s_H = 1.012)",
                "Ajuste polinomial libre\nsobre datos de MB9",
                "MB9 opera en banda estrecha (2214–2915 GPM); un ajuste libre produjo una parábola invertida no física en Q → 0. Escalar la curva de fábrica mantiene 2.78% MAPE y validez física hasta cierre y cavitación.",
            ],
            [
                "2. Coordenadas adimensionales\nτ = Ω₀·t, x̂ = x / c_clear",
                "Autograd directo en\nmetros y segundos (SI)",
                "Diferenciar metros (~10⁻⁵) frente a rigidez k (~10⁷ N/m) provocaba explosión de gradientes (grad_norm = 1.48×10⁸). La adimensionalización llevó todos los coeficientes a O(1) y grad_norm = 15.4.",
            ],
            [
                "3. Residuo 2X normalizado\npor torque (train sano)",
                "Usar amplitud 2X cruda\ncomo rasgo de desalineación",
                "El motor CAT de 16 cil. tiene frecuencia de disparo 8·f_eng = 128.5 Hz = 2·f_pump. Descontar la línea base acoplada al torque redujo Sano a 0.000 μm frente a 37.39 μm en desalineación.",
            ],
            [
                "4. Archard 100% físico\n(sin término anom_stress)",
                "Inyectar severidad de falla\ndirectamente en dW/dt",
                "El término exógeno dominaba 7×–12× sobre T y vibración, creando fuga de etiquetas y bloqueando la controlabilidad de ΔRUL. Ahora todo desgaste emerge de (T, ε_tot, choques de cavitación, Ω).",
            ],
            [
                "5. Splits cronológicos disjuntos\n+ log1p / RobustScaler ON-only",
                "Shuffle split + RobustScaler\nglobal (incluyendo OFF)",
                "El escalador global generaba picos de −188σ en cada parada (hydro_eff=0) y +600σ en cavitación OOD. El esquema ON-only + log1p acota toda entrada a [-10, 10] sin fugas temporales.",
            ],
        ],
        col_widths=[2.75, 2.45, 7.03],
        highlight_rows={1, 3},
        font_size=10.2,
        left_align_cols={0, 1, 2},
    )

    # ==========================================================================
    # SLIDE 7: FASE 2 — ESPECTRAL Y FUNCIÓN DE PÉRDIDA HÍBRIDA
    # ==========================================================================
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "Fase 2 (OE-2): Ingeniería Espectral y Función de Pérdida Híbrida", "Alineación causal multiescala, derivación simbólica (SymPy) y verificación PyTorch", 7)

    add_card(s7, 0.45, 1.20, 7.25, 5.70)
    s7.shapes.add_picture(IMG_SPECTRAL, Inches(0.65), Inches(1.28), width=Inches(6.85))
    add_guide_box(
        s7, 0.60, 5.95, 6.95, 0.85,
        "Fila superior: espectros Hann FFT (picos 1X en desbalance, 2X en desalineación, banda 400–1050 Hz en cavitación). Fila inferior: distribuciones separadas sin solapamiento entre estado sano y cada modo de falla.",
        font_size=9.2,
    )

    add_card(s7, 7.90, 1.20, 4.98, 5.70, title="HybridPhysicsLoss Verificada", title_color=NAVY)
    add_bullets(s7, 8.06, 1.68, 4.66, 3.25, [
        ("Separación 2X CAT vs. Desalineación:", "Residuo 2X normalizado por torque: Sano 0.000 μm vs. Desalineación 37.39 μm."),
        ("Adimensionalización O(1):", "τ = Ω₀·t y x̂ = x / c_clear redujeron grad_norm de 1.48e8 a 15.38."),
        ("Residuo Jeffcott 2D AC:", "5.94e-17 en verdad física vs. 4.80e-2 en violación (8×10¹⁴× separación)."),
        ("Residuo LPTN Exponencial:", "Enmascara saltos ON↔OFF; 0.0059 sano vs. 31.20 (+25 °C) = 5.282×."),
        ("Alineación causal estricta:", "merge_asof(..., by='on_seg_id', direction='backward') sin arrastre entre arranques."),
    ], font_size=10.4, space_after=6)

    eq_box = s7.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.08), Inches(5.80), Inches(4.62), Inches(0.88))
    eq_box.fill.solid()
    eq_box.fill.fore_color.rgb = NAVY
    eq_box.line.fill.background()
    peq = eq_box.text_frame.paragraphs[0]
    peq.text = "L_total = L_data + λ_mech·L_Jeffcott\n             + λ_therm·L_LPTN + λ_hydro·L_hydro"
    peq.alignment = PP_ALIGN.CENTER
    peq.font.name = "Consolas"
    peq.font.size = Pt(10.5)
    peq.font.bold = True
    peq.font.color.rgb = WHITE

    # ==========================================================================
    # SLIDE 8: FASE 3 TRACK A — MICRO-PINN
    # ==========================================================================
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "Fase 3 — Track A (Colab GPU): Micro-PINN y Sesgo Espectral", "288 corridas (3 arquitecturas × 4 λ × 3 regímenes × 2 semillas) + prueba en bajo SNR (2.0 μm)", 8)

    add_styled_table(
        s8, 0.55, 1.18, 12.23, 2.55,
        headers=["Arquitectura", "λ_mech", "RMSE Medio (μm)", "Sano / Cav. OOD / Desalin. (μm)", "L_Jeffcott ↓", "Diagnóstico"],
        rows=[
            ["Tanh (MLP clásico)", "0.00 – 1.00", "22.77 – 23.12", "11.5 / 16.6 / 40.2", "0.66", "Colapso por sesgo espectral"],
            ["SIREN", "0.00", "0.78", "0.89 / 0.87 / 0.57", "3.5 × 10¹⁰", "Explosión en 2.ª derivada"],
            ["SIREN", "0.05 – 1.00", "23.11 – 23.19", "11.6 / 16.9 / 40.9", "0.005 – 0.017", "Colapsa bajo EDO de 2.º orden"],
            ["RFF (Sin Física)", "0.00", "0.180 (ruido)", "0.178 / 0.181 / 0.182", "143.16", "Memoriza ruido; viola Newton"],
            ["RFF (PINN Ganador)", "0.05", "0.249", "0.190 / 0.212 / 0.346", "0.0000", "91× mejor RMSE y >10⁶× física"],
            ["RFF (Alta Física)", "0.25 / 1.00", "0.448 / 1.041", "0.28 / 0.33 / 0.73 (0.25)", "0.0000", "Trade-off Pareto limpio"],
        ],
        col_widths=[2.25, 1.35, 1.65, 2.75, 1.45, 2.78],
        highlight_rows={4},
        font_size=9.8,
    )

    add_guide_box(
        s8, 0.55, 3.82, 12.23, 0.58,
        "RMSE mide el error de reconstrucción frente a la órbita limpia (menor = mejor); L_Jeffcott mide la violación de la EDO de Newton (0 = consistente). RFF sin física memoriza el ruido (L=143); RFF con λ=0.05 logra L=0.0000 y limpia hasta +3.99 dB en bajo SNR.",
        font_size=9.3,
    )

    add_card(s8, 0.55, 4.48, 12.23, 2.42, title="Prueba Complementaria en Bajo SNR (Ruido Industrial Severo = 2.0 μm RMS, ~15–20 dB SNR)", title_color=GREEN)
    add_styled_table(
        s8, 0.75, 4.96, 11.83, 1.78,
        headers=["Régimen Operativo", "Sensor Crudo", "RFF (λ=0.00)", "RFF (λ=0.05) PINN", "Ganancia SNR", "L_Jeffcott"],
        rows=[
            ["Estado Sano", "2.009 μm", "2.009 μm (L=123.1)", "1.351 μm", "+3.45 dB", "0.00001"],
            ["Cavitación OOD (no vista)", "2.009 μm", "2.009 μm (L=72.9)", "1.269 μm", "+3.99 dB", "0.00001"],
            ["Desalineación 2X", "2.009 μm", "2.009 μm (L=205.1)", "1.814 μm", "+0.89 dB", "0.00001"],
        ],
        col_widths=[2.50, 1.55, 2.30, 2.05, 1.68, 1.75],
        highlight_rows={0, 1},
        font_size=10.2,
    )

    # ==========================================================================
    # SLIDE 9: FASE 3 TRACK B — MACRO LTC-AE VS BASELINES
    # ==========================================================================
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "Fase 3 — Track B (Colab GPU): Macro LTC-AE Físico vs. Baselines", "18 corridas (6 modelos × 3 semillas, entrenados estrictamente en sano, evaluados en Test OOD)", 9)

    add_styled_table(
        s9, 0.55, 1.20, 12.23, 3.05,
        headers=["Modelo", "Params", "OOD AUROC (Rec/Cmp)", "OOD F1 (Recon)", "OOD FAR (Rec)", "L_LPTN ↓", "L_hydro ↓", "CPU (ms)"],
        rows=[
            ["lstm_35f", "63.5k", "0.853 / 0.800", "0.53 ± 0.088", "13.4%", "0.5701", "0.0154", "1.01"],
            ["mlp_35f", "6.7k", "0.963 / 0.968", "0.90 ± 0.034", "5.1%", "0.7060", "0.0003", "0.11"],
            ["tcn_35f", "32.1k", "0.958 / 0.970", "0.92 ± 0.001", "0.2%", "1.2255", "0.0006", "0.58"],
            ["ltc_pure_35f", "92.5k", "0.955 / 0.959", "0.87 ± 0.048", "9.6%", "0.6182", "0.0026", "18.28"],
            ["ltc_phys_35f (Nuestro)", "92.5k", "0.961 / 0.950", "0.909 ± 0.001", "1.36%", "0.1038", "0.0009", "15.65"],
            ["ltc_phys_25f (Macro)", "90.6k", "0.898 / 0.848", "0.71 ± 0.051", "13.8%", "0.1278", "0.0003", "16.27"],
        ],
        col_widths=[2.45, 0.95, 2.05, 1.75, 1.35, 1.25, 1.23, 1.20],
        highlight_rows={4},
        font_size=10.1,
    )

    add_guide_box(
        s9, 0.55, 4.35, 12.23, 0.54,
        "AUROC y F1 miden detección de fallas OOD no vistas (más alto = mejor); FAR es % de falsas alarmas en sano; L_LPTN y L_hydro miden violación de conservación térmica e hidráulica (más bajo = mejor).",
        font_size=9.3,
    )

    add_card(s9, 0.55, 4.98, 12.23, 1.92, title="¿Por qué LTC-AE Regularizado por Física es Superior para Fases 4 y 5?", title_color=NAVY)
    add_bullets(s9, 0.72, 5.42, 11.85, 1.38, [
        ("Consistencia termodinámica 6×–11.8× superior:", "L_LPTN = 0.1038 (vs. 1.2255 en TCN y 0.7060 en MLP); indispensable para evitar alucinaciones térmicas al optimizar ΔRUL en Fase 5."),
        ("Estabilidad extrema y fusión multiescala:", "45× menor varianza de F1 entre semillas que ltc_pure; la brecha 35f → 25f (AUROC 0.961 → 0.898) valida el aporte de las características espectrales micro."),
        ("Despliegue industrial en tiempo real:", "15.65 ms en 1 hilo CPU frente a un ciclo SCADA de 10 minutos (38.000× más rápido que tiempo real)."),
    ], font_size=10.4, space_after=4)

    # ==========================================================================
    # SLIDE 10 (NUEVO): INTERPRETABILIDAD FÍSICA ("CAJA GRIS")
    # ==========================================================================
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "Interpretabilidad Física: De 'Caja Negra' a 'Caja Gris' Auditable", "Cada alarma se descompone en canales con significado físico directo para el ingeniero de planta", 10)

    # 4 tarjetas superiores de canales interpretables
    ch_cards = [
        ("1. Canal Espectral & Órbita", "RFF-PINN + Hann FFT\n• 1X ↑ → Desbalance\n• 2X_res ↑ + órbita '8' → Desalin.\n• 400–1050 Hz ↑ → Cavitación", TEAL),
        ("2. Canal Térmico (LPTN)", "Residuo R_LPTN (DE y NDE)\n• Mide exceso de calor sobre\n  ley √P_lub y μ(T).\n• Aísla falla por cojinete.", AMBER),
        ("3. Canal Hidráulico", "Residuo R_hydro\n• P_shaft − τ(Q,Ω)·ω.\n• Detecta pérdida de eficiencia\n  o recirculación Q < MCSF.", NAVY),
        ("4. Sensibilidades SymPy", "Gradientes Analíticos\n• ∂R_x/∂T (termo-mecánico)\n• ∂R_T/∂P_lub y ∂R_T/∂ε\n• Guían mitigación en Fase 5.", PURPLE),
    ]
    cw = 2.92
    for idx, (ct, cb, col) in enumerate(ch_cards):
        cx = 0.55 + idx * (cw + 0.18)
        add_card(s10, cx, 1.22, cw, 2.22, title=ct, border_color=col, title_color=col)
        tb = s10.shapes.add_textbox(Inches(cx + 0.15), Inches(1.66), Inches(cw - 0.30), Inches(1.68))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = cb
        p.font.name = FONT
        p.font.size = Pt(10.2)
        p.font.color.rgb = TEXT_DARK

    # Matriz de Firma Física por Modo de Falla
    add_card(s10, 0.55, 3.65, 12.23, 3.25, title="Matriz de Interpretabilidad: Firma Física Observable por Modo de Falla", title_color=NAVY)
    add_styled_table(
        s10, 0.72, 4.12, 11.88, 2.60,
        headers=["Modo de Falla", "1X / Órbita", "2X Residual (sin CAT)", "Banda 400–1050 Hz", "R_LPTN (DE/NDE)", "Acción Prescriptiva (Fase 5)"],
        rows=[
            ["Desbalance 1X", "ALTO (circular)", "Bajo (~0 μm)", "Normal", "Moderado (por ε)", "Reducir RPM / balanceo programado"],
            ["Desalineación 2X", "Moderado", "MUY ALTO (órbita '8')", "Normal", "ALTO en DE (q_mis)", "Alineación acople / reducir carga"],
            ["Caída Presión Lub.", "Moderado (k↓)", "Bajo", "Normal", "MUY ALTO (DE+NDE)", "Restaurar P_lub / enfriar aceite"],
            ["Cavitación (OOD)", "Moderado", "Bajo", "MUY ALTO", "Moderado", "Subir P_succión / asegurar Q > MCSF"],
        ],
        col_widths=[1.85, 1.65, 2.05, 1.65, 1.88, 2.80],
        highlight_rows={1, 2},
        font_size=9.8,
        left_align_cols={0, 5},
    )

    # ==========================================================================
    # SLIDE 11 (NUEVO): DECISIONES CLAVE DE MODELADO (FASE 3)
    # ==========================================================================
    s11 = prs.slides.add_slide(blank)
    add_header(s11, "Decisiones Clave de Modelado (Fase 3): Respuestas al Jurado", "Por qué elegimos RFF-PINN, LTC-AE físico, entrenamiento en sano y umbral en planta", 11)

    q_cards = [
        (
            "1. ¿Por qué RFF (λ=0.05) y no Tanh o SIREN?",
            "• Tanh colapsa por sesgo espectral en 64–1.020 Hz (22.8 μm).\n• SIREN explota en 2.ª derivada (3.5×10¹⁰) o colapsa bajo EDO.\n• RFF con anclas {1X, 2X, 6X} + σ∈{2,10} logra L_phys=0.0000 y +3.99 dB de ganancia SNR en ruido industrial severo.",
            TEAL,
        ),
        (
            "2. ¿Por qué LTC-AE físico si TCN tuvo 0.92 F1?",
            "• En detección pura (`recon_only`), LTC-AE físico empata a TCN (0.909 F1, 1.36% FAR, 45× menor varianza que LTC puro).\n• Pero TCN viola la termodinámica 11.8× peor (L_LPTN = 1.23 vs 0.104): en Fase 5 un optimizador explotaría esas violaciones para alucinar enfriamientos imposibles.",
            NAVY,
        ),
        (
            "3. ¿Por qué entrenar LTC-AE solo en sano?",
            "• En operación sana el calor de desalineación q_mis = 0, haciendo que el residuo L_LPTN sea físicamente exacto.\n• Así no se sesga la red con etiquetas sintéticas y cualquier desviación térmica real (incluso fallas OOD no vistas) dispara R_LPTN > 0.",
            GREEN,
        ),
        (
            "4. ¿Por qué congelar pesos en planta real?",
            "• En MB9 real (Días 48–60), congelar los pesos del gemelo digital y calibrar solo el umbral Mediana/MAD en 12 días sanos logró 0.69% FAR y 0.865 AUROC.\n• Reentrenar 10 épocas degradó tanto FAR (6.21%) como AUROC OOD (0.827) por olvido parcial.",
            AMBER,
        ),
    ]
    positions = [(0.55, 1.25), (6.80, 1.25), (0.55, 4.18), (6.80, 4.18)]
    for (qt, qb, col), (qx, qy) in zip(q_cards, positions):
        add_card(s11, qx, qy, 5.95, 2.70, title=qt, border_color=col, title_color=col)
        tb = s11.shapes.add_textbox(Inches(qx + 0.18), Inches(qy + 0.56), Inches(5.60), Inches(2.00))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = qb
        p.font.name = FONT
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_DARK

    # ==========================================================================
    # SLIDE 12: TRANSFERENCIA SIM-TO-REAL EN MB9 REAL
    # ==========================================================================
    s12 = prs.slides.add_slide(blank)
    add_header(s12, "Validación Sim-to-Real en Planta Real (Miraflores MB9 Días 48–60)", "Cómo cerrar la brecha de dominio de 100% FAR a 0.69% FAR sin reentrenamiento", 12)

    add_kpi(s12, 0.55, 1.28, 3.85, 1.30, "100.0% → 0.69%", "Reducción de Falsas Alarmas (FAR) en MB9 real no visto (Días 48–60)", GREEN)
    add_kpi(s12, 4.72, 1.28, 3.85, 1.30, "0 épocas", "Pesos del gemelo digital 100% congelados (solo calibración de umbral en planta)", TEAL)
    add_kpi(s12, 8.88, 1.28, 3.90, 1.30, "0.8653 AUROC", "Cero olvido catastrófico sobre fallas OOD sintéticas (mejor que fine-tuning)", NAVY)

    add_styled_table(
        s12, 0.55, 2.88, 12.23, 2.35,
        headers=["Régimen de Despliegue (ltc_phys_25f)", "MB9 Real FAR (Recon)", "MB9 Real FAR (Comp)", "AUROC OOD Sintético", "Veredicto"],
        rows=[
            ["A. Zero-Shot (umbral sintético)", "91.72%", "100.00%", "0.8653", "Umbral sintético demasiado estrecho"],
            ["B. Modelo Congelado + Umbral Planta (Días 36–48)", "1.38%", "0.69%", "0.8653", "ÓPTIMO: <1% FAR y cero olvido"],
            ["C. Fine-Tuning 10 épocas (Días 0–36) + Umbral Planta", "2.76%", "6.21%", "0.8271", "Leve deriva y pérdida de AUROC OOD"],
        ],
        col_widths=[4.45, 1.85, 1.85, 1.85, 2.23],
        highlight_rows={1},
        font_size=10.5,
    )

    add_guide_box(
        s12, 0.55, 5.32, 12.23, 0.56,
        "FAR en MB9 Real mide el % de falsas alarmas sobre 12 días sanos reales no vistos (objetivo industrial <2%); AUROC OOD verifica que la calibración en planta no degrade la detección de fallas.",
        font_size=9.4,
    )

    add_card(s12, 0.55, 5.96, 12.23, 0.98, title="Lección de Ingeniería para Despliegue en OCENSA", title_color=AMBER)
    add_bullets(s12, 0.72, 6.38, 11.85, 0.52, [
        ("Transferencia práctica:", "La representación del gemelo digital transfiere sin reentrenar; solo se calibra el umbral Mediana/MAD en ~12 días sanos reales."),
    ], font_size=10.4, space_after=2)

    # ==========================================================================
    # SLIDE 13: PRÓXIMOS PASOS Y DECISIONES
    # ==========================================================================
    s13 = prs.slides.add_slide(blank)
    add_header(s13, "Hoja de Ruta (Fases 4–5) y Puntos de Alineación", "Cierre del proyecto de grado hacia OE-3 y OE-4", 13)

    add_card(s13, 0.55, 1.25, 5.95, 3.25, title="Fase 4 (OE-3) — Diagnóstico Adaptativo LNN", border_color=TEAL, title_color=TEAL)
    add_bullets(s13, 0.72, 1.75, 5.60, 2.55, [
        ("Acoplamiento directo listo:", "Usar la interfaz extract_phase4_features() de ltc_phys_35f: espacio latente z_t + error de reconstrucción + residuos (R_LPTN_DE, R_LPTN_NDE, R_hydro)."),
        ("Clasificación probabilística:", "Separar Sano, Desbalance 1X, Desalineación 2X, Caída Lubricación, Cavitación y Falla Compuesta."),
        ("Prueba de ventaja LNN:", "Evaluar robustez ante muestreo irregular (pérdida de paquetes SCADA) y ruido de sensores frente a LSTM/TCN."),
    ], font_size=11, space_after=6)

    add_card(s13, 6.80, 1.25, 5.95, 3.25, title="Fase 5 (OE-4) — Módulo Prescriptivo y ΔRUL", border_color=AMBER, title_color=AMBER)
    add_bullets(s13, 6.97, 1.75, 5.60, 2.55, [
        ("Simulación contrafactual lista:", "El simulador v2.1 ya expone reset()/step(), la curva acoplada H_sys(Q) y Archard 100% físico con bisagras softplus."),
        ("Optimización restringida:", "Evaluar SQP, PSO y GA buscando consignas óptimas (RPM, flujo, P_lub) bajo restricciones operativas reales de OCENSA."),
        ("Métrica de impacto:", "Cuantificar ganancia de vida útil ΔRUL = RUL_contrafactual − RUL_base con bandas de incertidumbre."),
    ], font_size=11, space_after=6)

    add_card(s13, 0.55, 4.78, 12.23, 2.08, title="Puntos de Alineación para Validar con el Prof. Paniagua", border_color=NAVY, fill_color=HIGHLIGHT_ROW, title_color=NAVY)
    add_bullets(s13, 0.72, 5.25, 11.85, 1.45, [
        ("1. Actualización del documento de tesis (Plantilla.tex):", "Aprobar la actualización oficial del tren de potencia a Motor CAT 16 cil. + Caja 4:1 e incorporar la validación Sim-to-Real con Miraflores MB9 (manteniendo anonimización estricta)."),
        ("2. Validación del alcance de Fase 4:", "Confirmar el énfasis en muestreo irregular y ruido de sensores para demostrar experimentalmente la ventaja de tiempo continuo de las LNNs antes de pasar a Fase 5."),
    ], font_size=11.2, space_after=8)

    prs.save(OUT_PPTX)
    print(f"Presentación actualizada exitosamente: {OUT_PPTX} ({os.path.getsize(OUT_PPTX)/1e6:.2f} MB, {TOTAL_SLIDES} slides)")


if __name__ == "__main__":
    build()
