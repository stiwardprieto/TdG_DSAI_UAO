"""
Generador de Informe Técnico Autocontenido en HTML (Fases 1, 2 y 3 — OE-1 y OE-2)
Incrusta todas las figuras en Base64 para compartir como un único archivo HTML offline
con el Prof. Paniagua (incluye soporte de impresión limpia a PDF).
Salida: C:/Users/ASUS/Documents/Anteproyecto/Informe_Avance_Tesis_Fases_1_a_3.html
"""

import base64
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_HTML = os.path.join(BASE_DIR, "Informe_Avance_Tesis_Fases_1_a_3.html")


def img_to_data_uri(rel_path: str) -> str:
    full = os.path.join(BASE_DIR, rel_path)
    with open(full, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def build():
    img_sim2real = img_to_data_uri(os.path.join("OE1_Sim", "validacion_sim_to_real_mb9.png"))
    img_orbits = img_to_data_uri(os.path.join("OE1_Sim", "orbitas_2d_micro.png"))
    img_coherence = img_to_data_uri(os.path.join("OE1_Sim", "validacion_coherencia_sulzer.png"))
    img_spectral = img_to_data_uri(os.path.join("OE2_Features_PINN", "eda_spectral_validation.png"))

    html = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Informe Técnico de Avance — Tesis PINN + LNN (OCENSA Miraflores MB9)</title>
<script>
window.MathJax = {
  tex: {
    inlineMath: [['\\(', '\\)']],
    displayMath: [['$$', '$$']]
  },
  options: { skipHtmlTags: ['script', 'noscript', 'style', 'textarea', 'pre', 'code'] }
};
</script>
<script id="MathJax-script" async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>
<style>
  :root {{
    --navy: #0f2537;
    --teal: #1b6b93;
    --teal-light: #e0f2fe;
    --amber: #d97706;
    --amber-bg: #fffbeb;
    --green: #15803d;
    --green-bg: #f0fdf4;
    --bg: #f8fafc;
    --card: #ffffff;
    --border: #cbd5e1;
    --text: #1e293b;
    --muted: #64748b;
  }}
  * {{ box-sizing: border-box; }}
  html {{ scroll-behavior: smooth; }}
  body {{
    margin: 0;
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif;
    color: var(--text);
    background: var(--bg);
    line-height: 1.62;
    display: flex;
  }}

  /* Sidebar de navegación */
  nav.sidebar {{
    position: fixed;
    top: 0; left: 0;
    width: 270px;
    height: 100vh;
    background: var(--navy);
    color: #e2e8f0;
    padding: 24px 18px;
    overflow-y: auto;
    border-right: 4px solid var(--teal);
  }}
  nav.sidebar h2 {{
    font-size: 13px;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: #7dd3fc;
    margin: 0 0 6px 0;
  }}
  nav.sidebar .brand {{
    font-size: 15px;
    font-weight: 700;
    color: #ffffff;
    margin-bottom: 18px;
    padding-bottom: 14px;
    border-bottom: 1px solid rgba(255,255,255,0.14);
  }}
  nav.sidebar a {{
    display: block;
    color: #cbd5e1;
    text-decoration: none;
    font-size: 13px;
    padding: 7px 10px;
    border-radius: 6px;
    margin-bottom: 3px;
    transition: background 0.15s, color 0.15s;
  }}
  nav.sidebar a:hover {{
    background: rgba(27, 107, 147, 0.35);
    color: #ffffff;
  }}
  nav.sidebar a.sub {{
    padding-left: 22px;
    font-size: 12.2px;
    color: #94a3b8;
  }}
  nav.sidebar .meta-box {{
    margin-top: 22px;
    padding-top: 14px;
    border-top: 1px solid rgba(255,255,255,0.14);
    font-size: 11.5px;
    color: #94a3b8;
  }}

  /* Contenido principal */
  main {{
    margin-left: 270px;
    width: calc(100% - 270px);
    max-width: 1120px;
    padding: 36px 46px 80px 46px;
  }}

  /* Portada / Hero */
  header.hero {{
    background: linear-gradient(135deg, var(--navy) 0%, #163a54 65%, var(--teal) 100%);
    color: #ffffff;
    padding: 38px 40px;
    border-radius: 14px;
    margin-bottom: 32px;
    box-shadow: 0 10px 26px rgba(15, 37, 55, 0.16);
  }}
  header.hero .eyebrow {{
    font-size: 12px;
    letter-spacing: 1.2px;
    text-transform: uppercase;
    color: #7dd3fc;
    font-weight: 700;
  }}
  header.hero h1 {{
    margin: 10px 0 12px 0;
    font-size: 28px;
    line-height: 1.25;
  }}
  header.hero .subtitle {{
    font-size: 15px;
    color: #e2e8f0;
    margin-bottom: 18px;
  }}
  header.hero .meta-grid {{
    display: flex;
    flex-wrap: wrap;
    gap: 18px;
    font-size: 13px;
    color: #fde047;
    font-weight: 600;
  }}

  /* Secciones y títulos */
  section {{
    margin-bottom: 42px;
  }}
  h2.sec-title {{
    font-size: 22px;
    color: var(--navy);
    border-bottom: 3px solid var(--teal);
    padding-bottom: 6px;
    margin: 0 0 18px 0;
  }}
  h3 {{
    font-size: 16.5px;
    color: var(--teal);
    margin: 22px 0 10px 0;
  }}

  /* KPI cards */
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 14px;
    margin: 18px 0 24px 0;
  }}
  .kpi {{
    background: var(--card);
    border: 1px solid var(--border);
    border-left: 5px solid var(--teal);
    border-radius: 10px;
    padding: 14px 16px;
    box-shadow: 0 2px 6px rgba(15, 37, 55, 0.04);
  }}
  .kpi.green {{ border-left-color: var(--green); }}
  .kpi.amber {{ border-left-color: var(--amber); }}
  .kpi.navy {{ border-left-color: var(--navy); }}
  .kpi .val {{
    font-size: 24px;
    font-weight: 800;
    color: var(--navy);
    line-height: 1.15;
  }}
  .kpi.green .val {{ color: var(--green); }}
  .kpi.amber .val {{ color: var(--amber); }}
  .kpi .lbl {{
    font-size: 12px;
    color: var(--muted);
    margin-top: 5px;
  }}

  /* Cards & Grids */
  .card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 20px 24px;
    margin-bottom: 18px;
    box-shadow: 0 2px 6px rgba(15, 37, 55, 0.04);
  }}
  .two-col {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 18px;
  }}
  .four-col {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 14px;
  }}

  /* Pipeline diagram */
  .pipeline {{
    display: flex;
    align-items: stretch;
    gap: 10px;
    margin: 18px 0;
    flex-wrap: nowrap;
  }}
  .pipe-step {{
    flex: 1;
    background: var(--navy);
    color: #ffffff;
    border-radius: 10px;
    padding: 14px 12px;
    text-align: center;
    font-size: 12.2px;
  }}
  .pipe-step.teal {{ background: var(--teal); }}
  .pipe-step.green {{ background: var(--green); }}
  .pipe-step.amber {{ background: var(--amber); }}
  .pipe-step strong {{
    display: block;
    font-size: 13px;
    margin-bottom: 6px;
  }}
  .pipe-arrow {{
    display: flex;
    align-items: center;
    font-size: 20px;
    font-weight: 800;
    color: var(--muted);
  }}

  /* Callouts y Guías de lectura */
  .guide {{
    background: #eff6ff;
    border-left: 4px solid var(--teal);
    border-radius: 0 8px 8px 0;
    padding: 11px 16px;
    font-size: 13px;
    margin: 10px 0 18px 0;
  }}
  .guide strong {{ color: var(--teal); }}
  .callout {{
    background: var(--green-bg);
    border-left: 4px solid var(--green);
    border-radius: 0 8px 8px 0;
    padding: 12px 16px;
    font-size: 13.5px;
    margin: 14px 0;
  }}
  .callout.amber {{
    background: var(--amber-bg);
    border-left-color: var(--amber);
  }}

  /* Ecuaciones */
  .eq-block {{
    background: #0f2537;
    color: #f8fafc;
    font-family: "Consolas", "Courier New", monospace;
    font-size: 13.5px;
    padding: 14px 18px;
    border-radius: 8px;
    margin: 12px 0;
    overflow-x: auto;
    line-height: 1.55;
  }}
  .math-card {{
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-left: 5px solid var(--teal);
    border-radius: 8px;
    padding: 16px 22px;
    margin: 14px 0;
    box-shadow: 0 2px 6px rgba(15, 37, 55, 0.04);
    overflow-x: auto;
  }}
  .math-card h4 {{
    margin: 0 0 8px 0;
    font-size: 14.5px;
    color: var(--navy);
  }}
  .math-card .origin {{
    font-size: 13px;
    color: #334155;
    margin: 0 0 10px 0;
  }}
  .math-card .math-eq {{
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    padding: 10px 14px;
    margin: 8px 0;
    overflow-x: auto;
  }}

  /* Tablas */
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 12px 0 14px 0;
    font-size: 13px;
    background: var(--card);
    border-radius: 8px;
    overflow: hidden;
    box-shadow: 0 1px 4px rgba(15, 37, 55, 0.05);
  }}
  th {{
    background: var(--navy);
    color: #ffffff;
    font-weight: 600;
    padding: 10px 11px;
    text-align: left;
  }}
  td {{
    padding: 9px 11px;
    border-bottom: 1px solid #e2e8f0;
    vertical-align: top;
  }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  tr.hl td {{
    background: var(--teal-light) !important;
    font-weight: 600;
    color: var(--navy);
  }}
  td.num, th.num {{ text-align: center; }}

  /* Figuras */
  figure {{
    margin: 16px 0 8px 0;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px;
    text-align: center;
  }}
  figure img {{
    max-width: 100%;
    height: auto;
    border-radius: 6px;
  }}
  figcaption {{
    font-size: 12.2px;
    color: var(--muted);
    margin-top: 8px;
  }}

  /* Desplegables de detalle técnico */
  details {{
    background: #f1f5f9;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px 16px;
    margin: 12px 0;
  }}
  summary {{
    cursor: pointer;
    font-weight: 700;
    color: var(--navy);
    font-size: 13.5px;
  }}
  details p, details ul {{
    font-size: 13px;
    margin-top: 8px;
  }}
  details.glossary {{
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-left: 4px solid var(--navy);
    margin-top: 16px;
  }}
  details.glossary summary {{
    color: var(--navy);
    font-size: 13px;
  }}
  .gloss-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px 22px;
    margin: 12px 0 4px 0;
  }}
  .gloss-item {{
    font-size: 12.5px;
    line-height: 1.5;
    padding-bottom: 6px;
    border-bottom: 1px dashed #e2e8f0;
  }}
  .gloss-item strong {{
    color: var(--teal);
  }}
  @media print {{
    details.glossary {{ display: block; }}
  }}

  /* Badges */
  .badge {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 700;
  }}
  .badge.done {{ background: #dcfce7; color: var(--green); }}
  .badge.next {{ background: #fef3c7; color: var(--amber); }}
  .badge.pend {{ background: #e2e8f0; color: var(--muted); }}

  /* Impresión a PDF */
  @media print {{
    nav.sidebar {{ display: none; }}
    main {{ margin-left: 0; width: 100%; max-width: 100%; padding: 12px; }}
    section {{ page-break-inside: avoid; }}
    header.hero {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
  }}
  @media (max-width: 960px) {{
    nav.sidebar {{ display: none; }}
    main {{ margin-left: 0; width: 100%; padding: 20px; }}
    .kpi-grid, .two-col, .four-col {{ grid-template-columns: 1fr; }}
    .pipeline {{ flex-direction: column; }}
    .pipe-arrow {{ justify-content: center; transform: rotate(90deg); }}
  }}
</style>
</head>
<body>

<nav class="sidebar">
  <h2>Proyecto de Grado · UAO</h2>
  <div class="brand">PINN + LNN para Equipos Rotodinámicos (MB9)</div>
  <a href="#resumen">1. Resumen Ejecutivo</a>
  <a href="#arquitectura" class="sub">Arquitectura End-to-End</a>
  <a href="#fase1">2. Fase 1 · Simulador (OE-1)</a>
  <a href="#concepcion" class="sub">Concepción y Evolución</a>
  <a href="#dominios" class="sub">5 Dominios Multifísicos</a>
  <a href="#calibracion" class="sub">Calibración Real MB9</a>
  <a href="#sim2real-f1" class="sub">Validación Lazo Abierto</a>
  <a href="#calidad" class="sub">Verificación y Dataset</a>
  <a href="#fase2">3. Fase 2 · Características y PINN</a>
  <a href="#espectral" class="sub">Ingeniería Espectral Hann</a>
  <a href="#perdida" class="sub">HybridPhysicsLoss (SymPy)</a>
  <a href="#decisiones-f12" class="sub">Decisiones Clave (F1–F2)</a>
  <a href="#fase3">4. Fase 3 · Resultados GPU</a>
  <a href="#track-a" class="sub">Track A · Micro-PINN</a>
  <a href="#track-b" class="sub">Track B · Macro LTC-AE</a>
  <a href="#interpretabilidad" class="sub">Interpretabilidad Caja Gris</a>
  <a href="#sim2real-f3" class="sub">Transferencia MB9 Real</a>
  <a href="#decisiones-f3" class="sub">Decisiones de Modelado</a>
  <a href="#hoja-ruta">5. Fases 4–5 y Alineación</a>
  <div class="meta-box">
    <strong>Dirigido a:</strong> Prof. Paniagua<br>
    <strong>Autores:</strong> Rommel Prieto &amp; Jacobo Unzueta<br>
    <strong>Activo:</strong> Sulzer Bingham 8x10x13B MSD · OCENSA Miraflores MB9<br>
    <strong>Fecha:</strong> Diciembre 2026
  </div>
</nav>

<main>
  <header class="hero">
    <div class="eyebrow">Maestría en Inteligencia Artificial y Ciencia de Datos · Universidad Autónoma de Occidente</div>
    <h1>Informe Técnico de Avance Metodológico y Experimental (Fases 1, 2 y 3)</h1>
    <div class="subtitle">
      Marco metodológico para la prescripción de anomalías en dispositivos rotodinámicos basado en
      <strong>Physics-Informed Neural Networks (PINNs)</strong> y <strong>Liquid Neural Networks (LNNs)</strong>,
      calibrado sobre la bomba multietapa <strong>Sulzer Bingham 8x10x13B MSD (Unidad MB9, Estación Miraflores — OCENSA)</strong>.
    </div>
    <div class="meta-grid">
      <span>Para: Prof. Paniagua</span>
      <span>Autores: Rommel Stiward Prieto &amp; Jacobo Unzueta</span>
      <span>Cobertura: OE-1 y OE-2 Completados</span>
    </div>
  </header>

  <!-- ===================================================================== -->
  <!-- SECCIÓN 1: RESUMEN EJECUTIVO -->
  <!-- ===================================================================== -->
  <section id="resumen">
    <h2 class="sec-title">1. Resumen Ejecutivo y Estado del Proyecto</h2>
    <p>
      Este informe documenta el camino metodológico seguido desde la concepción física del simulador hasta la validación experimental
      de los modelos predictivos de caja gris (PINN y <em>Liquid Time-Constant Autoencoder</em>, <code>LTC-AE</code>) en GPU,
      culminando con una prueba de transferencia <em>Sim-to-Real</em> sobre telemetría real no vista de la estación Miraflores de OCENSA.
      Cada fase fue sometida a ciclos iterativos de verificación numérica, física y estadística antes de avanzar a la siguiente etapa.
    </p>

    <div class="kpi-grid">
      <div class="kpi">
        <div class="val">R² &gt; 0.96</div>
        <div class="lbl">Validación térmica LPTN en lazo abierto (60 días reales MB9; Holdout 0.974 / 0.977)</div>
      </div>
      <div class="kpi green">
        <div class="val">L<sub>phys</sub> = 0.0000</div>
        <div class="lbl">Micro-PINN RFF (&lambda;=0.05) en 288 corridas GPU (+3.99 dB en bajo SNR)</div>
      </div>
      <div class="kpi navy">
        <div class="val">11.8&times; menor</div>
        <div class="lbl">Violación térmica L<sub>LPTN</sub> de LTC-AE físico vs. TCN (OOD F1 = 0.909)</div>
      </div>
      <div class="kpi amber">
        <div class="val">0.69% FAR</div>
        <div class="lbl">Falsas alarmas en MB9 real (Días 48–60) con pesos congelados y umbral en planta</div>
      </div>
    </div>

    <table>
      <thead>
        <tr>
          <th style="width:10%">Fase</th>
          <th class="num" style="width:8%">OE</th>
          <th class="num" style="width:16%">Estado</th>
          <th>Entregables Verificados y Evidencia Principal</th>
        </tr>
      </thead>
      <tbody>
        <tr class="hl">
          <td>Fase 1</td>
          <td class="num">OE-1</td>
          <td class="num"><span class="badge done">Completada (v2.1)</span></td>
          <td>Gemelo digital multifísico calibrado con 60 días reales de Miraflores MB9 (CAT 16 cil. + caja 4:1), 5 dominios acoplados y dataset cronológico disjunto de 12 corridas.</td>
        </tr>
        <tr class="hl">
          <td>Fase 2</td>
          <td class="num">OE-2</td>
          <td class="num"><span class="badge done">Completada (v2.2)</span></td>
          <td>Alineación causal multiescala, extracción espectral Hann (1X, 2X-CAT, 6X BPF, cavitación), derivación simbólica en <code>SymPy</code> y <code>HybridPhysicsLoss</code> adimensional verificada en PyTorch.</td>
        </tr>
        <tr class="hl">
          <td>Fase 3</td>
          <td class="num">OE-2</td>
          <td class="num"><span class="badge done">Completada (GPU)</span></td>
          <td>288 corridas Track A (Micro-PINN: Tanh/SIREN/RFF + prueba bajo SNR) + 18 corridas Track B (LTC-AE físico vs. MLP/LSTM/TCN) + estudio <em>Sim-to-Real</em> en MB9 real.</td>
        </tr>
        <tr>
          <td>Fase 4</td>
          <td class="num">OE-3</td>
          <td class="num"><span class="badge next">Próximo paso</span></td>
          <td>Clasificador adaptativo probabilístico (LNN) acoplado a los latentes y residuos físicos del <code>LTC-AE</code>, validado bajo muestreo irregular y ruido de sensores.</td>
        </tr>
        <tr>
          <td>Fase 5</td>
          <td class="num">OE-4</td>
          <td class="num"><span class="badge pend">Pendiente</span></td>
          <td>Módulo prescriptivo de optimización contrafactual (&Delta;RUL mediante SQP/PSO/GA) sobre la API <code>reset()/step()</code> y la curva acoplada del oleoducto <em>H<sub>sys</sub>(Q)</em>.</td>
        </tr>
      </tbody>
    </table>

    <h3 id="arquitectura">Arquitectura Metodológica End-to-End</h3>
    <div class="pipeline">
      <div class="pipe-step"><strong>1. Datos &amp; Curvas</strong>OCENSA MB9 (60 d, 1 min)<br>+ Sulzer No. 57060<br><em>(Datos crudos privados)</em></div>
      <div class="pipe-arrow">&rarr;</div>
      <div class="pipe-step teal"><strong>2. Gemelo v2.1</strong>Hidráulica + CAT 4:1<br>Jeffcott 2D (2560 Hz)<br>LPTN DE/NDE + Archard</div>
      <div class="pipe-arrow">&rarr;</div>
      <div class="pipe-step teal"><strong>3. Fase 2 (OE-2)</strong>Hann FFT (1X/2X/6X/Cav)<br>SymPy &rarr; Adimensional<br>HybridPhysicsLoss</div>
      <div class="pipe-arrow">&rarr;</div>
      <div class="pipe-step green"><strong>4. Fase 3 (GPU)</strong>Track A: RFF-PINN<br>Track B: LTC-AE Físico<br>Sim-to-Real MB9</div>
      <div class="pipe-arrow">&rarr;</div>
      <div class="pipe-step amber"><strong>5. Fases 4–5</strong>OE-3: Diagnóstico LNN<br>OE-4: Prescripción &Delta;RUL<br>(SQP / PSO / GA)</div>
    </div>

    <div class="callout">
      <strong>Protección de confidencialidad industrial:</strong> Los registros históricos crudos de OCENSA permanecen estrictamente locales y fuera del entrenamiento. Únicamente se transfieren parámetros físicos agregados y perfiles operativos perturbados/anonimizados, logrando validación empírica real sin comprometer información sensible de planta.
    </div>

    <details class="glossary">
      <summary>Glosario de Términos — Sección 1 (Resumen Ejecutivo)</summary>
      <div class="gloss-grid">
        <div class="gloss-item"><strong>PINN (Physics-Informed Neural Network):</strong> Red neuronal cuya función de pérdida penaliza violaciones a ecuaciones diferenciales físicas (leyes de Newton, conservación de energía).</div>
        <div class="gloss-item"><strong>LNN / LTC-AE (Liquid Time-Constant Autoencoder):</strong> Autoencoder basado en redes líquidas de tiempo continuo cuyas constantes de tiempo se adaptan dinámicamente a la señal de entrada.</div>
        <div class="gloss-item"><strong>Gemelo Digital de Caja Gris:</strong> Modelo híbrido que combina ecuaciones físicas de primeros principios con parámetros calibrados a partir de datos reales de operación.</div>
        <div class="gloss-item"><strong>Sim-to-Real:</strong> Transferencia y validación de modelos entrenados en simulación directamente sobre datos o equipos reales de planta.</div>
        <div class="gloss-item"><strong>OOD (Out-of-Distribution):</strong> Regímenes operativos o modos de falla nunca vistos durante el entrenamiento (p. ej., cavitación o fallas compuestas).</div>
        <div class="gloss-item"><strong>FAR (False Alarm Rate):</strong> Porcentaje de ventanas sanas clasificadas erróneamente como anomalía; en planta industrial se busca &lt; 2%.</div>
        <div class="gloss-item"><strong>&Delta;RUL (Ganancia de Vida Útil Remanente):</strong> Diferencia entre la vida útil remanente proyectada tras una intervención operativa óptima y la del escenario sin intervención.</div>
      </div>
    </details>
  </section>

  <!-- ===================================================================== -->
  <!-- SECCIÓN 2: FASE 1 — SIMULACIÓN MULTIFÍSICA Y CALIBRACIÓN MB9 -->
  <!-- ===================================================================== -->
  <section id="fase1">
    <h2 class="sec-title">2. Fase 1 (OE-1) · Concepción, Evolución y Calibración del Simulador Multifísico</h2>

    <h3 id="concepcion">2.1. Concepción Inicial y Evolución Iterativa (v1 &rarr; v2 &rarr; v2.1)</h3>
    <p>
      El desarrollo del entorno de simulación respondió a tres restricciones fundamentales de la literatura y de la industria de hidrocarburos:
      (1) los <em>benchmarks</em> académicos clásicos (CWRU, IMS) presentan fallas inducidas artificialmente por electroerosión y divisiones aleatorias que producen fuga de datos (<em>Matania et al., 2024</em>);
      (2) en estaciones reales de oleoducto, las bombas operan en estado sano más del 99% del tiempo, impidiendo recolectar trayectorias progresivas hasta falla para múltiples modos; y
      (3) la confidencialidad operativa impide exponer telemetría cruda de planta.
    </p>
    <p>
      En lugar de construir un generador puramente estadístico, se diseñó un <strong>Gemelo Digital Subrogado de Caja Gris</strong> que evolucionó en tres iteraciones controladas:
    </p>
    <ul>
      <li><strong>Versión v1 (Base OEM):</strong> Formulación acoplada a partir de la curva certificada de fábrica Sulzer No. 57060 y parámetros termomecánicos de literatura, asumiendo inicialmente un motor eléctrico de inducción de 4.160 V y perfiles operativos senoidales.</li>
      <li><strong>Versión v2 (Calibración con Telemetría Real MB9):</strong> Identificación de sistemas sobre <strong>60 días reales de la unidad MB9</strong> (87.280 muestras a 1 minuto, ~56 ciclos reales de arranque y parada). Este paso corrigió el tren de potencia real (motor Caterpillar de 16 cilindros + caja multiplicadora 4:1), las temperaturas reales de cojinetes y las constantes de tiempo térmicas.</li>
      <li><strong>Versión v2.1 (Refinamiento Físico y de Control):</strong> Revisión técnica integral desde dinámica de control, instrumentación API 670 y aprendizaje informado por física, corrigiendo sobreimpulsos térmicos en frío, anisotropía X/Y, cinemática exacta de cavitación, eliminación de atajos en desgaste y separación cronológica estricta de splits.</li>
    </ul>

    <h3 id="dominios">2.2. Los Cinco Dominios Físicos Acoplados (Co-Simulación Macro + Micro)</h3>
    <p>
      El simulador resuelve simultáneamente dos escalas temporales: una <strong>escala macro de 10 minutos</strong> (hidráulica, potencia, termodinámica y desgaste) acoplada en lazo cerrado con una <strong>escala micro de 2.560 Hz</strong> (ráfagas horarias de 1,0 s = 2.560 muestras para la PINN).
    </p>

    <div class="two-col">
      <div class="card">
        <h3>Dominio 1 · Hidráulica (Sulzer No. 57060 + Gülich)</h3>
        <p>Modela crudo blend (GE = 0,903, &mu; = 33,3 cP) mediante leyes de afinidad sobre la curva certificada de fábrica escalada (s<sub>H</sub> = 1,012) para preservar validez hasta cierre (Q = 0):</p>
        <div class="eq-block">H(Q,&Omega;) = 1.012·(&Omega;/&Omega;0)²·[4550 &minus; 0.0248·Q_eq &minus; 7.21e-5·Q_eq²]
&Delta;P = H·GE / 2.31 [psi],   P_d = P_s + &Delta;P
F_rad = K_r·|1 &minus; (Q_eq/Q_BEP)²|·&rho;·g·(H/6)·D2·b2</div>
        <p>Incluye <strong>cavitación dual</strong> por insuficiencia de NPSH<sub>a</sub> y por recirculación interna debajo del flujo mínimo continuo estable (MCSF = 1.425 GPM), además de la curva acoplada del oleoducto <em>H<sub>sys</sub>(Q) = 1850 + 3.46&times;10<sup>&minus;4</sup>Q&sup2;</em> para Fase 5.</p>
      </div>
      <div class="card">
        <h3>Dominio 2 · Tren de Potencia Real (CAT 16 cil. + Caja 4:1)</h3>
        <p>El análisis de instrumentación de MB9 reveló un motor Caterpillar a gas/diésel (~964 RPM) conectado vía caja multiplicadora <strong>4,0012 : 1</strong> al eje de la bomba (~3.856 RPM). La identidad mecánica <em>P = &tau;&middot;&omega;</em> se verifica con <strong>99,4%</strong> de acuerdo frente al sensor de potencia real (<code>JI_420901</code>):</p>
        <div class="eq-block">&tau;(Q,&Omega;) = (&Omega;/60)² · (0.3828 + 1.5579 · Q_eq / Q_BEP)  [N·m]
P_shaft = &tau; · &omega; / 1000  [kW]</div>
        <p><strong>Hallazgo espectral clave:</strong> la frecuencia de encendido del motor CAT de 16 cil. y 4 tiempos (<em>8&middot;f<sub>eng</sub> = 128,5 Hz</em>) coincide exactamente con <strong>2X de la bomba</strong>. Se incorporó un fondo 2X proporcional al torque para evitar falsos positivos de desalineación.</p>
      </div>
    </div>

    <div class="two-col">
      <div class="card">
        <h3>Dominio 3 · Rotodinámica 2D Anisotrópica de Jeffcott (2.560 Hz)</h3>
        <p>Resuelve analíticamente las ecuaciones transversales acopladas (2-DOF) con anisotropía real de cojinetes (<em>k<sub>y</sub> = 0,945&middot;k<sub>x</sub></em>) y viscosidad de Reynolds &mu;(T):</p>
        <div class="eq-block">m·x'' + c_x(T)·x' + k_x(T,W)·x = F_x(t)
m·y'' + c_y(T)·y' + k_y(T,W)·y = F_y(t)</div>
        <p>Integra 1X (desbalance), 2X (desalineación + combustión CAT), 6X BPF (~386 Hz) y <strong>12 modos de cavitación en banda 430–1.020 Hz</strong> resueltos vía función de transferencia de Jeffcott, garantizando residuo EDO &le; <strong>2,54&times;10<sup>&minus;10</sup> N</strong> incluso en cavitación severa. El ruido electrónico de sonda (~0,18 &mu;m RMS) se agrega en canales separados (<code>x_meas_m</code>) en todas las ráfagas.</p>
      </div>
      <div class="card">
        <h3>Dominios 4 y 5 · Red Térmica LPTN y Desgaste de Archard</h3>
        <p>La temperatura de los cojinetes DE (acople) y NDE (libre) evoluciona bajo balance energético normalizado integrado por <strong>sub-pasos exponenciales (&le; 60 s)</strong> (eliminando sobreimpulsos en arranques en frío):</p>
        <div class="eq-block">dT/dt = 1_on·[a_spd·(&Omega;/&Omega;0)²·&radic;(&mu;/&mu;0)·f(&epsilon;) + q_mis]
        &minus; k_oil(on, P_lub)·(T &minus; T_oil,in) &minus; k_amb·(T &minus; T_amb)</div>
        <p>El desgaste tribológico de <strong>Archard (1953)</strong> depende exclusivamente de estados físicos observables (temperatura sobre 88 &deg;C, excentricidad total &epsilon;<sub>tot</sub> y choques de cavitación) mediante bisagras suaves <code>softplus</code> compatibles con optimizadores basados en gradiente (SQP).</p>
      </div>
    </div>

    <h3 id="calibracion">2.3. Calibración con Data Real de Miraflores MB9 (Antes vs. Después)</h3>
    <p>
      A partir del diccionario de señales reales de MB9 (82 tags, convertidos rigurosamente a SI: caudal BPH &rarr; GPM, temperaturas &deg;F &rarr; &deg;C, vibración mils pk-pk &rarr; &mu;m pk-pk), se ejecutó identificación de sistemas (mínimos cuadrados + L-BFGS-B sobre la EDO térmica completa). La siguiente tabla resume el salto de realismo logrado entre v1 y v2.1:
    </p>

    <table>
      <thead>
        <tr>
          <th style="width:22%">Aspecto Físico</th>
          <th style="width:26%">Versión v1 (Hipotético)</th>
          <th style="width:34%">Versión v2.1 (Calibrado MB9)</th>
          <th style="width:18%">Tag Real MB9</th>
        </tr>
      </thead>
      <tbody>
        <tr class="hl">
          <td>Tren de Potencia</td>
          <td>Motor eléctrico 4.160 V / 4.000 HP</td>
          <td>Motor CAT 16 cil. (~964 RPM) + Caja 4,0012 : 1</td>
          <td><code>SI_420913 / 16</code></td>
        </tr>
        <tr>
          <td>Caudal Operativo</td>
          <td>3.226 GPM (senoide continua)</td>
          <td>2.570 GPM mediana (~3.670 BPH &times; 0,70)</td>
          <td><code>FI_420901</code></td>
        </tr>
        <tr>
          <td>Torque y Potencia</td>
          <td>Subestimado ~4&times; (1.650 N&middot;m)</td>
          <td>6.709 N&middot;m / 3.591 HP (MAPE 5,87% / 5,86%)</td>
          <td><code>MI / JI_420901</code></td>
        </tr>
        <tr class="hl">
          <td>Temp. Cojinetes (DE/NDE)</td>
          <td>46 – 54 &deg;C (estimación baja)</td>
          <td>81,1 &deg;C (DE) / 75,0 &deg;C (NDE) &middot; Aceite 37,3 &deg;C</td>
          <td><code>TI_420938/39/52</code></td>
        </tr>
        <tr class="hl">
          <td>Vibración y Anisotropía</td>
          <td>Isotrópica (~4,5 &mu;m pk-pk)</td>
          <td>Anisotrópica X=21,5 / Y=24,8 &mu;m (Y/X = 1,149)</td>
          <td><code>VI_420922A/B</code></td>
        </tr>
        <tr>
          <td>Dinámica y Sensores</td>
          <td>100% ON, RTD sin cuantizar</td>
          <td>~56 ciclos ON/OFF reales + RTD 1 &deg;F (0,556 &deg;C)</td>
          <td><code>encendido_mb9</code></td>
        </tr>
        <tr>
          <td>Umbral Térmico Archard</td>
          <td>65 &deg;C (activaba desgaste en sano)</td>
          <td>88 &deg;C (alineado con alarma API 670 ~90 &deg;C)</td>
          <td>API 670 + MB9</td>
        </tr>
      </tbody>
    </table>
    <div class="guide">
      <strong>Guía de lectura:</strong> Compare las dos columnas centrales. La calibración con datos reales corrigió tres desviaciones estructurales que habrían comprometido la validez industrial: el tipo de accionamiento, un sesgo térmico de ~30 &deg;C en los descansos radiales y el umbral de degradación térmica.
    </div>

    <h3 id="sim2real-f1">2.4. Validación Sim-to-Real en Lazo Abierto (60 Días Reales sin Reinicio)</h3>
    <p>
      El simulador calibrado se evaluó en <strong>lazo abierto durante los 60 días completos</strong> (8.729 pasos de 10 minutos, sin reiniciar temperaturas ni corregir estados) reportando además el desempeño sobre el tercio final cronológico (Holdout Días 41–60):
    </p>

    <table>
      <thead>
        <tr>
          <th>Variable Física</th>
          <th class="num">RMSE (60 d)</th>
          <th class="num">MAE (60 d)</th>
          <th class="num">MAPE (60 d)</th>
          <th class="num">R² (60 d)</th>
          <th class="num">Holdout Días 41–60</th>
        </tr>
      </thead>
      <tbody>
        <tr class="hl">
          <td>Presión de Descarga P<sub>d</sub> (ON)</td>
          <td class="num">67,95 psi</td>
          <td class="num">51,32 psi</td>
          <td class="num"><strong>2,78%</strong></td>
          <td class="num">0,566</td>
          <td class="num"><strong>MAPE 2,81% (R² 0,625)</strong></td>
        </tr>
        <tr>
          <td>Torque al Eje &tau; (ON)</td>
          <td class="num">449,8 N&middot;m</td>
          <td class="num">371,0 N&middot;m</td>
          <td class="num">5,87%</td>
          <td class="num">0,582</td>
          <td class="num">&mdash;</td>
        </tr>
        <tr>
          <td>Potencia al Eje P<sub>HP</sub> (ON)</td>
          <td class="num">245,0 HP</td>
          <td class="num">196,8 HP</td>
          <td class="num">5,86%</td>
          <td class="num">0,658</td>
          <td class="num">&mdash;</td>
        </tr>
        <tr class="hl">
          <td>Temp. Cojinete DE (ON+OFF)</td>
          <td class="num">5,16 &deg;C</td>
          <td class="num">3,06 &deg;C</td>
          <td class="num">7,43%</td>
          <td class="num"><strong>0,9561</strong></td>
          <td class="num"><strong>R² = 0,9735</strong></td>
        </tr>
        <tr class="hl">
          <td>Temp. Cojinete NDE (ON+OFF)</td>
          <td class="num">4,51 &deg;C</td>
          <td class="num">2,61 &deg;C</td>
          <td class="num">6,62%</td>
          <td class="num"><strong>0,9599</strong></td>
          <td class="num"><strong>R² = 0,9770</strong></td>
        </tr>
        <tr>
          <td>Relación Anisotropía Y/X (ON)</td>
          <td class="num" colspan="2">Real MB9: 24,76 / 21,46 = <strong>1,154</strong></td>
          <td class="num" colspan="2">Sim v2.1: <strong>1,149</strong></td>
          <td class="num">Zona A ISO 20816-3</td>
        </tr>
      </tbody>
    </table>

    <figure>
      <img src="{img_sim2real}" alt="Evolución del simulador v1 vs v2.1 frente a Miraflores MB9">
      <figcaption>Figura 1. Evolución comparativa sobre 14 días reales de Miraflores MB9: telemetría real (negro sólido), simulador v1 sin calibrar (rojo/gris punteado) y simulador v2.1 calibrado (líneas discontinuas en lazo abierto).</figcaption>
    </figure>
    <div class="guide">
      <strong>Guía de lectura (Figura 1):</strong> Compare las tres curvas en cada panel: la versión inicial <strong>v1</strong> (punteada roja) subestimaba la potencia al eje en ~4&times;, operaba ~30 &deg;C por debajo de la temperatura real del cojinete DE y arrojaba vibraciones isotrópicas de ~5 &mu;m. Tras calibrar con datos de MB9, <strong>v2.1</strong> (discontinua) calca las trayectorias reales de presión, potencia, enfriamiento/arranque térmico y anisotropía X/Y en lazo abierto.
    </div>

    <div class="two-col">
      <div>
        <figure>
          <img src="{img_orbits}" alt="Órbitas 2D de alta frecuencia">
          <figcaption>Figura 2. Órbitas 2D del rotor a 2.560 Hz: estado sano anisotrópico, desbalance 1X y desalineación 2X (lóbulo en «8»).</figcaption>
        </figure>
        <div class="guide">
          <strong>Guía de lectura (Figura 2):</strong> En estado sano el eje describe una elipse compacta (Y/X = 1,15); el desbalance 1X expande radialmente la órbita; la desalineación 2X genera el característico doble lóbulo en forma de «8».
        </div>
      </div>
      <div>
        <figure>
          <img src="{img_coherence}" alt="Coherencia multifísica en corrida de desbalance">
          <figcaption>Figura 3. Coherencia termo-mecánica en corrida de desbalance progresivo (36 días con perfiles reales perturbados de MB9).</figcaption>
        </figure>
        <div class="guide">
          <strong>Guía de lectura (Figura 3):</strong> Al iniciar la progresión de desbalance (día 13), la amplitud X/Y crece progresivamente, eleva el gradiente térmico DE/NDE por fricción viscosa y acelera la caída monotónica del RUL físico.
        </div>
      </div>
    </div>

    <h3 id="calidad">2.5. Sustento Normativo, Refinamientos de Calidad y Estructura del Dataset</h3>
    <p>
      La consistencia física del gemelo digital se sustenta en cuatro estándares industriales:
      <strong>ISO 20816-3 (Anexos B/C)</strong> (límite Zona A/B a 3.856 RPM = 77,3 &mu;m pk-pk, tope por holgura = 72 &mu;m; nuestra línea base de ~24 &mu;m opera limpiamente en Zona A),
      <strong>API 670</strong> (cojinetes Babbitt ISO VG 46: operación normal 65–80 &deg;C, alarma ~90 &deg;C, disparo 100 &deg;C),
      <strong>API 610 / Gülich</strong> (empuje radial mínimo en BEP y recirculación debajo de MCSF = 1.425 GPM), y
      <strong>Archard (1953)</strong> (desgaste tribológico monotónico).
    </p>

    <details>
      <summary>Ver detalle de los 6 refinamientos técnicos aplicados entre v2 y v2.1</summary>
      <ul>
        <li><strong>Estabilidad térmica en frío:</strong> Integración exponencial sub-pasada (&le; 60 s) eliminó picos numéricos artificiales en arranques desde 25 &deg;C.</li>
        <li><strong>Cinemática exacta en cavitación:</strong> Se reemplazó ruido blanco desacoplado por 12 modos en banda (430–1.020 Hz) resueltos vía Jeffcott (residuo &le; 2,54&times;10<sup>&minus;10</sup> N) y ruido de sonda en todas las ráfagas.</li>
        <li><strong>Anisotropía e independencia de canales X/Y:</strong> Se corrigió la colinealidad de ruido X/Y y se incorporó <em>K<sub>y</sub>/K<sub>x</sub> = 0,945</em> + 6X BPF + fondo 2X de combustión CAT.</li>
        <li><strong>Archard 100% físico y empuje radial H/6:</strong> Se eliminó el término exógeno de etiqueta en el desgaste y se corrigió la cabeza por etapa (H/6) acoplándola a &epsilon;<sub>tot</sub>.</li>
        <li><strong>Interfaz para control prescriptivo (Fase 5):</strong> Se añadió la curva acoplada <em>H<sub>sys</sub>(Q)</em> y la API stateful <code>reset() / step(u<sub>k</sub>)</code>.</li>
        <li><strong>Splits cronológicos estrictamente disjuntos:</strong> Train (MB9 Días 0–36), Val (Días 36–48, con control sano), Test OOD (Días 48–60, con control sano) y tabla Real MB9 Zero-Shot (Días 48–60), totalizando <strong>12 corridas independientes, 37.440 filas macro y 4.757 ráfagas PINN (12,2 millones de puntos)</strong>.</li>
      </ul>
    </details>

    <details class="glossary">
      <summary>Glosario de Términos — Sección 2 (Fase 1 · Simulación y Calibración MB9)</summary>
      <div class="gloss-grid">
        <div class="gloss-item"><strong>BEP (Best Efficiency Point):</strong> Caudal de diseño de máxima eficiencia hidráulica (3.226 GPM en Sulzer No. 57060), donde el empuje radial es mínimo.</div>
        <div class="gloss-item"><strong>MCSF (Minimum Continuous Stable Flow):</strong> Caudal mínimo continuo estable (1.425 GPM); operar por debajo induce recirculación interna y cavitación severa.</div>
        <div class="gloss-item"><strong>NPSH<sub>a</sub> / NPSH<sub>r</sub>:</strong> Altura Neta Positiva de Succión disponible vs. requerida; cuando NPSH<sub>a</sub> &lt; NPSH<sub>r</sub> se forman e implosionan burbujas de vapor (cavitación).</div>
        <div class="gloss-item"><strong>Modelo de Jeffcott (2-DOF):</strong> Modelo clásico rotodinámico de masa concentrada sobre eje flexible con rigidez <em>k</em> y amortiguamiento <em>c</em> en los ejes transversales (X, Y).</div>
        <div class="gloss-item"><strong>Anisotropía Y/X:</strong> Asimetría direccional de la rigidez de la película de aceite y soportes (<em>k<sub>y</sub> &ne; k<sub>x</sub></em>) que produce órbitas elípticas en lugar de circulares.</div>
        <div class="gloss-item"><strong>LPTN (Lumped-Parameter Thermal Network):</strong> Red térmica de parámetros concentrados que modela el balance de calor y temperatura de los cojinetes DE (acople) y NDE (libre).</div>
        <div class="gloss-item"><strong>Ley de Reynolds &mu;(T):</strong> Relación exponencial que describe cómo cae la viscosidad dinámica del lubricante ISO VG 46 al aumentar la temperatura.</div>
        <div class="gloss-item"><strong>Ley de Archard (1953):</strong> Ecuación tribológica que relaciona la tasa de desgaste acumulado <em>dW/dt</em> con carga, distancia de deslizamiento y severidad térmica/orbital.</div>
        <div class="gloss-item"><strong>BPF (Blade Pass Frequency):</strong> Frecuencia de paso de álabes (<em>6&times;RPM/60 &approx; 386 Hz</em> en un rodete de 6 álabes), asociada a pulsaciones hidráulicas.</div>
        <div class="gloss-item"><strong>BPH / GPM:</strong> Barriles por hora vs. galones por minuto (1 BPH = 0,70 GPM).</div>
        <div class="gloss-item"><strong>ISO 20816-3 / API 670 / API 610:</strong> Normas internacionales de severidad vibracional en ejes (Zona A/B/C/D), sistemas de protección/RTDs en cojinetes Babbitt y diseño de bombas centrífugas de hidrocarburos.</div>
        <div class="gloss-item"><strong>Lazo Abierto (Open-Loop) y Holdout:</strong> Simulación continua sin reiniciar ni corregir el estado interno con mediciones reales; <em>Holdout</em> evalúa el tramo cronológico final (Días 41–60).</div>
      </div>
    </details>
  </section>

  <!-- ===================================================================== -->
  <!-- SECCIÓN 3: FASE 2 — CARACTERÍSTICAS FÍSICAS Y FUNCIÓN DE PÉRDIDA -->
  <!-- ===================================================================== -->
  <section id="fase2">
    <h2 class="sec-title">3. Fase 2 (OE-2) · Ingeniería de Características Físicas y Función de Pérdida Híbrida</h2>

    <h3 id="espectral">3.1. Alineación Multiescala y Extracción Espectral (Ventana Hann)</h3>
    <p>
      Para fusionar vibración de alta frecuencia (2.560 Hz) con telemetría térmica lenta (10 min) sin introducir fuga de información futura,
      cada ráfaga ruidosa (<code>x_meas_m</code>, <code>y_meas_m</code>) pasa por detrending AC estricto, <strong>ventaneo Hann con corrección de amplitud coherente</strong>
      y seguimiento síncrono de órdenes alrededor de <em>f<sub>1X</sub> = N / 60</em>: <code>1X</code>, <code>2X</code>, <code>6X BPF</code> (~386 Hz) y banda de cavitación <code>400–1.050 Hz</code> (excluyendo &plusmn;12 Hz alrededor de 6X BPF).
    </p>
    <p>
      Las características micro se alinean sobre la serie macro mediante <code>merge_asof(..., by="on_seg_id", direction="backward")</code>,
      garantizando causalidad estricta y evitando el arrastre de espectros obsoletos a través de paradas <code>OFF &rarr; ON</code>.
      Finalmente, una regresión lineal ajustada <strong>exclusivamente en <em>train</em> sano</strong> descuenta el fondo 2X del motor CAT acoplado al torque
      (<code>spec_2x_base = 1.070 + 1.75&times;10<sup>&minus;4</sup>&middot;&tau;</code>), produciendo el rasgo discriminativo <code>spec_2x_residual_um</code>.
    </p>

    <figure>
      <img src="{img_spectral}" alt="Validación espectral Hann y separabilidad de fallas">
      <figcaption>Figura 4. Fila superior: espectros Hann FFT por régimen operativo (1X, 2X, 6X BPF y banda de cavitación). Fila inferior: separabilidad física entre estado sano y cada modo de falla.</figcaption>
    </figure>
    <div class="guide">
      <strong>Guía de lectura (Figura 4):</strong> En la fila superior se confirma la firma espectral esperada (1X en desbalance, 2X en desalineación, banda 400–1.050 Hz en cavitación). En la fila inferior se evidencia separabilidad sin solapamiento: el residuo 2X normalizado colapsa el sano (CAT) a <strong>0,000 &mu;m</strong> frente a <strong>37,39 &mu;m</strong> en desalineación, y la banda de cavitación separa <strong>0,222 &mu;m</strong> (sano) de <strong>0,326 &mu;m</strong> (cavitación OOD).
    </div>

    <h3 id="perdida">3.2. Derivación Simbólica Explícita (SymPy) y Origen Físico de <code>HybridPhysicsLoss</code></h3>
    <p>
      El objetivo de la función de pérdida híbrida es restringir tanto la <strong>Micro-PINN</strong> (2.560 Hz) como el <strong>Macro <code>LTC-AE</code></strong> (10 min)
      a trayectorias físicamente admisibles. Combinamos el error empírico de datos con tres residuos físicos <strong>estrictamente adimensionales</strong>:
    </p>

    <div class="math-card">
      <h4>Función Objetivo Híbrida Total</h4>
      <div class="math-eq">
        $$\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{data}} + \lambda_{\text{mech}}\,\mathcal{L}_{\text{Jeffcott}} + \lambda_{\text{therm}}\,\mathcal{L}_{\text{LPTN}} + \lambda_{\text{hydro}}\,\mathcal{L}_{\text{hydro}}$$
      </div>
      <p class="origin">
        <strong>¿Por qué adimensionalizar?</strong> En unidades SI, los desplazamientos del eje son del orden de \(10^{-5}\text{ m}\) mientras la rigidez de la película de aceite alcanza \(k \sim 10^{7}\text{ N/m}\). Escalar cada ley por su magnitud física característica (\(F_{\text{ref}} = m c_{\text{clear}} \Omega_0^2 \approx 2{,}59\text{ kN}\), \(\Delta T_{\text{scale}} = 5{,}0\,^\circ\text{C}\), \(P_{\text{ref}} = 2.600\text{ kW}\)) garantiza que todos los residuos y sus gradientes operen en orden \(\mathcal{O}(1)\).
      </p>
    </div>

    <div class="math-card">
      <h4>A. Residuo Rotodinámico 2D Anisotrópico (\(\mathcal{L}_{\text{Jeffcott}}\) — Micro-PINN)</h4>
      <p class="origin">
        <strong>Origen físico:</strong> Parte de la Segunda Ley de Newton en el plano orbital transversal \((x, y)\) para un rotor de Jeffcott de masa equivalente \(m = 180\text{ kg}\) soportado sobre cojinetes hidrodinámicos de aceite ISO VG 46. La temperatura del cojinete \(T\) reduce la viscosidad del lubricante según la <strong>Ley exponencial de Reynolds</strong> \(\mu(T)/\mu_0 = e^{-\beta(T - T_0)}\), lo cual modula la rigidez anisotrópica (\(k_y = 0{,}945\,k_x\)) y el amortiguamiento, mientras el desgaste acumulado \(W\) degrada la rigidez del apoyo:
      </p>
      <div class="math-eq">
        $$k_x(T, W) = \frac{k_{x0}}{1 + \frac{3}{2}W}\left(\frac{\mu(T)}{\mu_0}\right)^{3/5}, \qquad c_x(T) = c_{x0}\left(\frac{\mu(T)}{\mu_0}\right)^{4/5}$$
        $$m\frac{d^2 x}{dt^2} + c_x(T)\frac{dx}{dt} + k_x(T,W)\,x(t) = F_x(t) \qquad (\text{análogo en } y)$$
      </div>
      <p class="origin">
        <strong>Derivación en coordenadas adimensionales:</strong> Introduciendo el tiempo adimensional \(\tau = \Omega_0 t\) (por regla de la cadena \(\frac{d}{dt} = \Omega_0 \frac{d}{d\tau}\) y \(\frac{d^2}{dt^2} = \Omega_0^2 \frac{d^2}{d\tau^2}\)) y el desplazamiento normalizado por holgura radial \(\hat{x}(\tau) = x(t) / c_{\text{clear}}\), al dividir toda la ecuación por \(F_{\text{ref}} = m c_{\text{clear}} \Omega_0^2\) se obtiene la forma final evaluada por <code>torch.autograd.grad</code>:
      </p>
      <div class="math-eq">
        $$\mathcal{R}_x(\tau) = \frac{d^2 \hat{x}}{d\tau^2} + \underbrace{\frac{c_x(T)}{m\Omega_0}}_{\approx\,0{,}21}\frac{d\hat{x}}{d\tau} + \underbrace{\frac{k_x(T,W)}{m\Omega_0^2}}_{\approx\,1{,}39}\hat{x}(\tau) - \frac{F_x(\tau)}{F_{\text{ref}}} = 0, \qquad \mathcal{L}_{\text{Jeffcott}} = \frac{1}{N}\sum_{i=1}^{N}\left(\mathcal{R}_x(\tau_i)^2 + \mathcal{R}_y(\tau_i)^2\right)$$
      </div>
      <p class="origin">
        <strong>Derivada parcial formal de acoplamiento termo-mecánico (derivada simbólicamente en <code>SymPy</code>):</strong>
      </p>
      <div class="math-eq">
        $$\frac{\partial \mathcal{R}_x}{\partial T} = \frac{2\beta\left[-2 c_{x0}(3W + 2)\,\dot{x}(t) - 3 k_{x0}\,x(t)\,e^{\frac{\beta(T - T_0)}{5}}\right] e^{-\frac{4\beta(T - T_0)}{5}}}{5 F_{\text{ref}}(3W + 2)}$$
      </div>
      <p class="origin" style="margin-bottom:0">
        Esta expresión demuestra analíticamente cómo un aumento en \(T\) debilita simultáneamente el amortiguamiento (\(\propto e^{-0{,}8\beta\Delta T}\)) y la rigidez (\(\propto e^{-0{,}6\beta\Delta T}\)), cerrando el lazo físico entre vibración y temperatura.
      </p>
    </div>

    <div class="math-card">
      <h4>B. Residuo de Conservación Térmica LPTN (\(\mathcal{L}_{\text{LPTN}}\) — Macro <code>LTC-AE</code>)</h4>
      <p class="origin">
        <strong>Origen físico:</strong> Deriva de la Primera Ley de la Termodinámica (balance de energía en el volumen de control de cada chumacera DE y NDE): \(C_{\text{th}}\frac{dT}{dt} = \dot{Q}_{\text{fric}} - \dot{Q}_{\text{aceite}} - \dot{Q}_{\text{amb}}\). Dividiendo por la capacidad térmica \(C_{\text{th}}\), el calentamiento por cizalladura viscosa escala con \(\Omega^2 \sqrt{\mu(T)/\mu_0}\) y la amplificación orbital \(\sqrt{1-\varepsilon_0^2}/\sqrt{1-\varepsilon^2}\), mientras la extracción de calor por lubricación forzada escala con el caudal de tobera \(\sqrt{P_{\text{lub}}/P_{\text{lub},0}}\):
      </p>
      <div class="math-eq">
        $$\frac{dT}{dt} = \mathbf{1}_{\text{on}}\left[a_{\text{speed}}\left(\frac{\Omega}{\Omega_0}\right)^2 \sqrt{e^{-\beta(T - T_0)}}\frac{\sqrt{1 - \varepsilon_0^2}}{\sqrt{1 - \varepsilon^2}} + q_{\text{mis}}\right] - k_{\text{oil}}(\text{on}, P_{\text{lub}})\,(T - T_{\text{oil,in}}) - k_{\text{amb}}\,(T - T_{\text{amb}})$$
      </div>
      <p class="origin">
        <strong>Discretización exponencial exacta de 1 paso:</strong> Como el paso macro \(\Delta t = 600\text{ s}\) supera la constante de tiempo térmica \(\tau_{\text{on}} \approx 508\text{ s}\), una diferencia finita simple es rígida. Integrando exactamente la EDO de primer orden entre \(t\) y \(t+1\) (enmascarando saltos <code>ON &harr; OFF</code> mediante \(\mathbf{1}_{\text{same}}\)) se obtiene un residuo incondicionalmente estable:
      </p>
      <div class="math-eq">
        $$T_{\text{eq}} = \frac{q_{\text{fric}} + k_{\text{oil}}T_{\text{oil,in}} + k_{\text{amb}}T_{\text{amb}}}{k_{\text{oil}} + k_{\text{amb}}}, \qquad \hat{T}_{t+1}^{\text{phys}} = T_{\text{eq}} + (T_t - T_{\text{eq}})\,e^{-(k_{\text{oil}} + k_{\text{amb}})\Delta t}$$
        $$\mathcal{L}_{\text{LPTN}} = \frac{1}{\sum \mathbf{1}_{\text{same}}}\sum_{j}\mathbf{1}_{\text{same},j}\left(\frac{\hat{T}_{j+1} - \hat{T}_{j+1}^{\text{phys}}}{5{,}0\,^\circ\text{C}}\right)^2$$
      </div>
      <p class="origin">
        <strong>Sensibilidades analíticas derivadas en <code>SymPy</code> (guía para el control prescriptivo de Fase 5):</strong>
      </p>
      <div class="math-eq">
        $$\frac{\partial \mathcal{R}_T}{\partial P_{\text{lub}}} = \frac{k_{\text{oil,on}}\,(T(t) - T_{\text{oil,in}})}{2\sqrt{P_{\text{lub},0}\,P_{\text{lub}}}\,\dot{T}_{\text{ref}}}, \qquad \frac{\partial \mathcal{R}_T}{\partial \varepsilon} = -\frac{\Omega^2 a_{\text{speed}}\,\varepsilon\sqrt{1-\varepsilon_0^2}\,e^{-\frac{\beta}{2}(T - T_0)}}{\Omega_0^2\,\dot{T}_{\text{ref}}\,(1 - \varepsilon^2)^{3/2}}$$
      </div>
    </div>

    <div class="math-card">
      <h4>C. Residuo de Consistencia Hidráulica y Potencia al Eje (\(\mathcal{L}_{\text{hydro}}\))</h4>
      <p class="origin">
        <strong>Origen físico:</strong> Expresa la conservación de potencia mecánica transmitida desde el motor Caterpillar de 16 cilindros y la caja multiplicadora 4:1 hacia el eje de la bomba (\(P_{\text{shaft}} = \tau(Q, N)\cdot\omega / 1000\)), combinando el modelo de torque calibrado sobre el torquímetro real <code>MI_420901</code> y la velocidad angular \(\omega = 2\pi N / 60\):
      </p>
      <div class="math-eq">
        $$\tau(Q, N) = \left(\frac{N}{60}\right)^2\left(c_0 + c_1 \frac{N_0\,Q}{N\,Q_{\text{BEP}}}\right), \qquad \mathcal{R}_P(t) = \frac{P_{\text{shaft}}(t) - \frac{\pi N^3}{1{,}08\times 10^8}\left(c_0 + c_1\frac{N_0 Q}{N Q_{\text{BEP}}}\right)}{P_{\text{ref}}}$$
        $$\mathcal{L}_{\text{hydro}} = \frac{1}{\sum \mathbf{1}_{\text{on}}}\sum_{j}\mathbf{1}_{\text{on},j}\,\mathcal{R}_P(t_j)^2$$
      </div>
    </div>

    <table>
      <thead>
        <tr>
          <th>Verificación Automatizada (PyTorch)</th>
          <th class="num">Verdad Física v2.1</th>
          <th class="num">Trayectoria Violada</th>
          <th class="num">Razón / Resultado</th>
        </tr>
      </thead>
      <tbody>
        <tr class="hl">
          <td>Residuo Micro Jeffcott AC (<code>L_Jeffcott</code>)</td>
          <td class="num"><strong>5,94 &times; 10<sup>&minus;17</sup></strong></td>
          <td class="num">4,80 &times; 10<sup>&minus;2</sup></td>
          <td class="num"><strong>8,07 &times; 10<sup>14</sup>&times;</strong></td>
        </tr>
        <tr>
          <td>Autograd 2.º orden adimensional (red dummy)</td>
          <td class="num">L<sub>ag</sub> = 0,998</td>
          <td class="num">grad_norm = 15,38</td>
          <td class="num">Sin explosión (antes 1,48&times;10<sup>8</sup>)</td>
        </tr>
        <tr class="hl">
          <td>Residuo Térmico Exponencial (<code>L_LPTN</code>)</td>
          <td class="num"><strong>0,00591</strong></td>
          <td class="num">31,20 (+25 &deg;C)</td>
          <td class="num"><strong>5.282&times;</strong></td>
        </tr>
        <tr>
          <td>Residuo Hidráulico–Potencia (<code>L_hydro</code>)</td>
          <td class="num"><strong>4,69 &times; 10<sup>&minus;12</sup></strong></td>
          <td class="num">&mdash;</td>
          <td class="num">Consistencia exacta</td>
        </tr>
      </tbody>
    </table>

    <h3 id="decisiones-f12">3.3. Justificación de Decisiones Clave de Ingeniería (Fases 1–2)</h3>
    <table>
      <thead>
        <tr>
          <th style="width:24%">Decisión Tomada</th>
          <th style="width:22%">Alternativa Descartada</th>
          <th>Justificación Física y Evidencia Empírica</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td>Curva Sulzer certificada escalada (<em>s<sub>H</sub></em> = 1,012)</td>
          <td>Ajuste polinomial libre sobre MB9</td>
          <td>MB9 opera en una banda estrecha (2.214–2.915 GPM); el ajuste libre generó una parábola invertida no física en Q &rarr; 0. Escalar la curva de fábrica mantuvo 2,78% MAPE y validez hasta cierre.</td>
        </tr>
        <tr class="hl">
          <td>Adimensionalización (&tau;, x&#770;) en autograd PINN</td>
          <td>Diferenciar metros respecto a segundos</td>
          <td>Mezclar desplazamientos de 10<sup>&minus;5</sup> m con rigidez de 10<sup>7</sup> N/m disparaba gradientes a 1,48&times;10<sup>8</sup>. Adimensionalizar llevó todos los coeficientes a O(1) y estabilizó el entrenamiento.</td>
        </tr>
        <tr>
          <td>Residuo 2X normalizado por torque</td>
          <td>Amplitud 2X cruda</td>
          <td>Neutraliza la colisión <em>8&middot;f<sub>eng</sub> = 2&middot;f<sub>pump</sub></em> del motor CAT 16 cil., logrando separación limpia entre operación sana (0,000 &mu;m) y desalineación (37,39 &mu;m).</td>
        </tr>
        <tr class="hl">
          <td><code>log1p</code> + <code>RobustScaler</code> solo en ON</td>
          <td>Escalador global incluyendo paradas</td>
          <td>El escalador global causaba picos de &minus;188&sigma; en cada parada (<code>hydro_eff=0</code>) y +600&sigma; en cavitación OOD. El ajuste ON-only + <code>log1p</code> acota toda entrada en [&minus;10, 10].</td>
        </tr>
        <tr>
          <td>Residuo LPTN exponencial enmascarado</td>
          <td>Trapecio de 1 paso sobre bordes ON/OFF</td>
          <td>Dado que &Delta;t = 10 min &gt; &tau;<sub>on</sub> &approx; 8 min, el paso exponencial exacto enmascarando transiciones 0&harr;1 elevó la sensibilidad física de 321&times; a <strong>5.282&times;</strong>.</td>
        </tr>
      </tbody>
    </table>

    <details class="glossary">
      <summary>Glosario de Términos — Sección 3 (Fase 2 · Características y Función de Pérdida)</summary>
      <div class="gloss-grid">
        <div class="gloss-item"><strong>Ventana Hann (FFT):</strong> Función de ponderación suave aplicada antes de la Transformada de Fourier para reducir la fuga espectral (<em>spectral leakage</em>) cuando la ventana no contiene ciclos exactos.</div>
        <div class="gloss-item"><strong>Seguimiento Síncrono de Órdenes (1X, 2X, 6X):</strong> Extracción de amplitudes espectrales relativas a la velocidad instantánea del eje (<em>f<sub>1X</sub> = RPM/60</em>) en lugar de frecuencias fijas en Hz.</div>
        <div class="gloss-item"><strong>Detrending AC:</strong> Remoción de la componente continua (media estática o <em>offset</em> DC) antes del análisis espectral para aislar exclusivamente la vibración dinámica.</div>
        <div class="gloss-item"><strong>Residuo 2X Normalizado por Torque:</strong> Exceso de amplitud en 2X tras restar la línea base lineal asociada al torque del motor CAT 16 cil., aislando la desalineación pura.</div>
        <div class="gloss-item"><strong>Alineación Causal (<code>merge_asof backward</code>):</strong> Unión temporal que asigna a cada paso de 10 min únicamente la última ráfaga micro pasada dentro del mismo ciclo ON, impidiendo fuga de datos futuros.</div>
        <div class="gloss-item"><strong>Adimensionalización O(1):</strong> Reescalamiento de tiempo (&tau; = &Omega;<sub>0</sub>t) y desplazamiento (x&#770; = x/c<sub>clear</sub>) para que todos los términos de la EDO tengan orden de magnitud unitario.</div>
        <div class="gloss-item"><strong>Autograd de 2.º Orden:</strong> Diferenciación automática exacta en PyTorch (<code>torch.autograd.grad</code>) que calcula derivadas temporales <em>dx/d&tau;</em> y <em>d&sup2;x/d&tau;&sup2;</em> directamente sobre el grafo de la red.</div>
        <div class="gloss-item"><strong><code>RobustScaler</code> + <code>log1p</code>:</strong> Transformación logarítmica <em>ln(1+x)</em> seguida de escalado por mediana e IQR ajustado solo en <em>train</em> ON, resistente a valores atípicos extremos.</div>
        <div class="gloss-item"><strong>SymPy:</strong> Biblioteca de cálculo simbólico en Python utilizada para derivar formalmente ecuaciones de residuo y sus derivadas parciales analíticas.</div>
      </div>
    </details>
  </section>

  <!-- ===================================================================== -->
  <!-- SECCIÓN 4: FASE 3 — RESULTADOS EXPERIMENTALES EN GPU -->
  <!-- ===================================================================== -->
  <section id="fase3">
    <h2 class="sec-title">4. Fase 3 (OE-2) · Entrenamiento y Evaluación de Predictores en GPU</h2>

    <h3 id="track-a">4.1. Track A · Micro-PINN (2.560 Hz): Sesgo Espectral y Denoising en Bajo SNR</h3>
    <p>
      Se ejecutó una ablación exhaustiva de <strong>288 corridas en GPU T4</strong> comparando tres familias de redes coordinadas
      (<code>Tanh</code>, <code>SIREN</code> y <code>RFF</code> — <em>Random Fourier Features</em> con anclas armónicas {1X, 2X, 6X} y frecuencias multiescala &sigma; &isin; {2, 10})
      frente a cuatro pesos de regularización física &lambda;<sub>mech</sub> &isin; {0, 0,05, 0,25, 1,0} en regímenes Sano, Desalineación 2X y Cavitación OOD:
    </p>

    <table>
      <thead>
        <tr>
          <th>Arquitectura</th>
          <th class="num">&lambda;<sub>mech</sub></th>
          <th class="num">RMSE Medio (&mu;m)</th>
          <th class="num">Sano / Cav. OOD / Desalin. (&mu;m)</th>
          <th class="num">L<sub>Jeffcott</sub> &darr;</th>
          <th>Comportamiento Observado</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><code>Tanh</code> (MLP clásico)</td>
          <td class="num">0,00 – 1,00</td>
          <td class="num">22,77 – 23,12</td>
          <td class="num">11,5 / 16,6 / 40,2</td>
          <td class="num">0,66</td>
          <td>Colapso por sesgo espectral (predice línea plana en 0).</td>
        </tr>
        <tr>
          <td><code>SIREN</code></td>
          <td class="num">0,00</td>
          <td class="num">0,78</td>
          <td class="num">0,89 / 0,87 / 0,57</td>
          <td class="num">3,5 &times; 10<sup>10</sup></td>
          <td>Explosión extrema en 2.ª derivada (&omega;<sub>0</sub>&sup2;).</td>
        </tr>
        <tr>
          <td><code>SIREN</code></td>
          <td class="num">0,05 – 1,00</td>
          <td class="num">23,11 – 23,19</td>
          <td class="num">11,6 / 16,9 / 40,9</td>
          <td class="num">0,005 – 0,017</td>
          <td>Colapsa al atractor trivial bajo penalización EDO de 2.º orden.</td>
        </tr>
        <tr>
          <td><code>RFF</code> (Sin Física)</td>
          <td class="num">0,00</td>
          <td class="num">0,180 <em>(ruido)</em></td>
          <td class="num">0,178 / 0,181 / 0,182</td>
          <td class="num">143,16</td>
          <td>Memoriza cada muestra ruidosa; viola las leyes de Newton.</td>
        </tr>
        <tr class="hl">
          <td><code>RFF</code> (PINN Ganador)</td>
          <td class="num"><strong>0,05</strong></td>
          <td class="num"><strong>0,249</strong></td>
          <td class="num"><strong>0,190 / 0,212 / 0,346</strong></td>
          <td class="num"><strong>0,0000</strong></td>
          <td><strong>Punto óptimo:</strong> 91&times; menor RMSE que Tanh/SIREN y &gt;10<sup>6</sup>&times; mejor física.</td>
        </tr>
        <tr>
          <td><code>RFF</code> (Física alta)</td>
          <td class="num">0,25 / 1,00</td>
          <td class="num">0,448 / 1,041</td>
          <td class="num">0,28 / 0,33 / 0,73 (0,25)</td>
          <td class="num">0,0000</td>
          <td>Compromiso Pareto limpio al sobreponderar la EDO.</td>
        </tr>
      </tbody>
    </table>

    <div class="guide">
      <strong>Guía de lectura (Track A):</strong> Con ruido nominal de sonda (0,18 &mu;m, ~40 dB SNR), casi no existe ruido que limpiar; el aporte clave de <code>RFF (&lambda;=0,05)</code> es reducir el error físico de <code>143,16 &rarr; 0,0000</code>. Para evaluar su capacidad real de filtrado se ejecutó una prueba de estrés en <strong>bajo SNR (2,0 &mu;m de ruido industrial, ~15–20 dB SNR)</strong>:
    </div>

    <table>
      <thead>
        <tr>
          <th>Régimen (Ruido Severo 2,0 &mu;m)</th>
          <th class="num">Sensor Crudo</th>
          <th class="num">RFF (&lambda;=0,00)</th>
          <th class="num">RFF (&lambda;=0,05) PINN</th>
          <th class="num">Ganancia SNR</th>
          <th class="num">L<sub>Jeffcott</sub></th>
        </tr>
      </thead>
      <tbody>
        <tr class="hl">
          <td>Estado Sano</td>
          <td class="num">2,009 &mu;m</td>
          <td class="num">2,009 &mu;m (L=123,1)</td>
          <td class="num"><strong>1,351 &mu;m</strong></td>
          <td class="num"><strong>+3,45 dB</strong></td>
          <td class="num"><strong>0,00001</strong></td>
        </tr>
        <tr class="hl">
          <td>Cavitación OOD (no vista)</td>
          <td class="num">2,009 &mu;m</td>
          <td class="num">2,009 &mu;m (L=72,9)</td>
          <td class="num"><strong>1,269 &mu;m</strong></td>
          <td class="num"><strong>+3,99 dB</strong></td>
          <td class="num"><strong>0,00001</strong></td>
        </tr>
        <tr>
          <td>Desalineación 2X</td>
          <td class="num">2,009 &mu;m</td>
          <td class="num">2,009 &mu;m (L=205,1)</td>
          <td class="num"><strong>1,814 &mu;m</strong></td>
          <td class="num"><strong>+0,89 dB</strong></td>
          <td class="num"><strong>0,00001</strong></td>
        </tr>
      </tbody>
    </table>

    <details>
      <summary>Nota técnica sobre identificación inversa puntual de fuerzas (Track A2)</summary>
      <p>
        Al intentar recuperar fuerzas de falla por diferenciación doble directa (<em>F = m&middot;x'' + c&middot;x' + k&middot;x</em>) sobre una red ajustada sin regularización de curvatura, el ruido de alta frecuencia se amplifica proporcionalmente a <em>m&middot;&omega;&sup2;</em> (error L2 relativo = 19,60). Aplicar filtrado pasa-bajos (&le; 4X / 260 Hz) redujo el error casi 4&times; (a 5,32; correlación 0,44), confirmando de forma transparente una limitación conocida en la literatura: la inversión de fuerzas desde desplazamiento ruidoso requiere formulación débil (integral) o proyección sobre base armónica restringida, lo cual se documenta como línea de trabajo futuro.
      </p>
    </details>

    <h3 id="track-b">4.2. Track B · Macro <code>LTC-AE</code> Regularizado por Física vs. Baselines (18 Corridas)</h3>
    <p>
      Se compararon <strong>6 configuraciones &times; 3 semillas</strong> entrenadas <strong>estrictamente en operación sana</strong> (40 épocas, <em>warmup</em> de 5 épocas, pérdida enmascarada en <code>pump_on == 1</code>, umbral calibrado en el percentil 99 de <code>val_run00_healthy</code>):
    </p>

    <table>
      <thead>
        <tr>
          <th>Modelo</th>
          <th class="num">Params</th>
          <th class="num">OOD AUROC (Rec/Cmp)</th>
          <th class="num">OOD F1 (Recon)</th>
          <th class="num">OOD FAR (Rec)</th>
          <th class="num">L<sub>LPTN</sub> &darr;</th>
          <th class="num">L<sub>hydro</sub> &darr;</th>
          <th class="num">CPU (ms)</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><code>lstm_35f</code></td>
          <td class="num">63,5k</td>
          <td class="num">0,853 / 0,800</td>
          <td class="num">0,53 &plusmn; 0,088</td>
          <td class="num">13,4%</td>
          <td class="num">0,5701</td>
          <td class="num">0,0154</td>
          <td class="num">1,01</td>
        </tr>
        <tr>
          <td><code>mlp_35f</code></td>
          <td class="num">6,7k</td>
          <td class="num">0,963 / 0,968</td>
          <td class="num">0,90 &plusmn; 0,034</td>
          <td class="num">5,1%</td>
          <td class="num">0,7060</td>
          <td class="num"><strong>0,0003</strong></td>
          <td class="num">0,11</td>
        </tr>
        <tr>
          <td><code>tcn_35f</code></td>
          <td class="num">32,1k</td>
          <td class="num">0,958 / <strong>0,970</strong></td>
          <td class="num"><strong>0,92 &plusmn; 0,001</strong></td>
          <td class="num"><strong>0,2%</strong></td>
          <td class="num">1,2255 <em>(peor)</em></td>
          <td class="num">0,0006</td>
          <td class="num">0,58</td>
        </tr>
        <tr>
          <td><code>ltc_pure_35f</code></td>
          <td class="num">92,5k</td>
          <td class="num">0,955 / 0,959</td>
          <td class="num">0,87 &plusmn; 0,048</td>
          <td class="num">9,6%</td>
          <td class="num">0,6182</td>
          <td class="num">0,0026</td>
          <td class="num">18,28</td>
        </tr>
        <tr class="hl">
          <td><code>ltc_phys_35f</code> (Nuestro)</td>
          <td class="num">92,5k</td>
          <td class="num"><strong>0,961</strong> / 0,950</td>
          <td class="num"><strong>0,909 &plusmn; 0,001</strong></td>
          <td class="num"><strong>1,36% &plusmn; 0,00%</strong></td>
          <td class="num"><strong>0,1038 (mejor)</strong></td>
          <td class="num">0,0009</td>
          <td class="num"><strong>15,65</strong></td>
        </tr>
        <tr>
          <td><code>ltc_phys_25f</code> (Solo Macro)</td>
          <td class="num">90,6k</td>
          <td class="num">0,898 / 0,848</td>
          <td class="num">0,71 &plusmn; 0,051</td>
          <td class="num">13,8%</td>
          <td class="num"><strong>0,1278</strong></td>
          <td class="num"><strong>0,0003</strong></td>
          <td class="num">16,27</td>
        </tr>
      </tbody>
    </table>

    <div class="guide">
      <strong>Guía de lectura (Track B):</strong> <code>AUROC</code> y <code>F1</code> cuantifican la detección de fallas OOD no vistas (cavitación, falla compuesta y estrés extremo); <code>FAR</code> es el porcentaje de falsas alarmas en sano; <code>L<sub>LPTN</sub></code> y <code>L<sub>hydro</sub></code> miden la violación de las leyes de conservación térmica e hidráulica (más bajo = físicamente más confiable). Note que la regularización física en <code>ltc_phys_35f</code> reduce la violación térmica <strong>6&times; vs. <code>ltc_pure</code></strong> y <strong>11,8&times; vs. <code>tcn</code></strong>, reduce la varianza entre semillas en <strong>45&times;</strong> y opera en 15,65 ms en 1 hilo CPU. Asimismo, la brecha entre 35 y 25 variables (AUROC 0,961 &rarr; 0,898) demuestra el aporte directo de la fusión multiescala micro+macro.
    </div>

    <h3 id="interpretabilidad">4.3. Interpretabilidad Física: De «Caja Negra» a «Caja Gris» Auditable</h3>
    <p>
      A diferencia de un detector puramente estadístico que solo emite una probabilidad opaca, nuestra arquitectura expone
      <strong>cuatro canales físicos auditables</strong> (encapsulados en <code>extract_phase4_features()</code>) que permiten al ingeniero de confiabilidad comprender <em>qué</em> falla ocurre, <em>dónde</em> y <em>cómo</em> mitigarla:
    </p>

    <div class="four-col">
      <div class="card">
        <h3>1. Espectral &amp; Órbita</h3>
        <p style="font-size:12.5px"><code>1X &uarr;</code> señala desbalance; <code>2X_res &uarr;</code> (descontando CAT) + órbita en «8» señala desalineación; banda <code>400–1.050 Hz &uarr;</code> señala cavitación.</p>
      </div>
      <div class="card">
        <h3>2. Térmico (LPTN)</h3>
        <p style="font-size:12.5px"><code>R<sub>LPTN</sub></code> por cojinete (DE y NDE) cuantifica exceso de calor sobre el balance &radic;P<sub>lub</sub> y &mu;(T), aislando pérdida de lubricación o fricción localizada.</p>
      </div>
      <div class="card">
        <h3>3. Hidráulico</h3>
        <p style="font-size:12.5px"><code>R<sub>hydro</sub></code> mide desviaciones en <em>P<sub>shaft</sub> &minus; &tau;(Q,&Omega;)&omega;</em>, evidenciando pérdida de eficiencia o recirculación por debajo de MCSF.</p>
      </div>
      <div class="card">
        <h3>4. Sensibilidades SymPy</h3>
        <p style="font-size:12.5px">Los gradientes formales <em>&part;R<sub>T</sub>/&part;P<sub>lub</sub></em> y <em>&part;R<sub>T</sub>/&part;&epsilon;</em> indican qué variable operativa controla más rápido la degradación en Fase 5.</p>
      </div>
    </div>

    <table>
      <thead>
        <tr>
          <th>Modo de Falla</th>
          <th class="num">1X / Órbita</th>
          <th class="num">2X Residual (sin CAT)</th>
          <th class="num">Banda 400–1.050 Hz</th>
          <th class="num">R<sub>LPTN</sub> (DE/NDE)</th>
          <th>Acción Prescriptiva Esperada (Fase 5)</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td>Desbalance 1X</td>
          <td class="num"><strong>ALTO (circular)</strong></td>
          <td class="num">Bajo (~0 &mu;m)</td>
          <td class="num">Normal</td>
          <td class="num">Moderado (por &epsilon;)</td>
          <td>Reducir RPM / programar balanceo dinámico</td>
        </tr>
        <tr class="hl">
          <td>Desalineación 2X</td>
          <td class="num">Moderado</td>
          <td class="num"><strong>MUY ALTO (órbita «8»)</strong></td>
          <td class="num">Normal</td>
          <td class="num"><strong>ALTO en DE</strong></td>
          <td>Alineación de acople / reducir carga al eje</td>
        </tr>
        <tr class="hl">
          <td>Caída Presión Lub.</td>
          <td class="num">Moderado (k&darr;)</td>
          <td class="num">Bajo</td>
          <td class="num">Normal</td>
          <td class="num"><strong>MUY ALTO (DE+NDE)</strong></td>
          <td>Restaurar P<sub>lub</sub> / enfriar circuito de aceite</td>
        </tr>
        <tr>
          <td>Cavitación (OOD)</td>
          <td class="num">Moderado</td>
          <td class="num">Bajo</td>
          <td class="num"><strong>MUY ALTO</strong></td>
          <td class="num">Moderado</td>
          <td>Elevar presión de succión / asegurar Q &gt; MCSF</td>
        </tr>
      </tbody>
    </table>

    <h3 id="sim2real-f3">4.4. Transferencia Sim-to-Real sobre Planta Real (Miraflores MB9, Días 48–60)</h3>
    <p>
      Para evaluar el despliegue real sin fuga temporal, se probó el modelo macro-only (<code>ltc_phys_25f</code>, entrenado solo en el simulador)
      sobre <strong>12 días reales nunca vistos de MB9 (Días 48–60)</strong> bajo tres regímenes progresivos:
    </p>

    <table>
      <thead>
        <tr>
          <th>Régimen de Despliegue (<code>ltc_phys_25f</code>)</th>
          <th class="num">MB9 Real FAR (Recon)</th>
          <th class="num">MB9 Real FAR (Comp)</th>
          <th class="num">AUROC OOD Sintético</th>
          <th>Interpretación</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>A. Zero-Shot (umbral sintético)</strong></td>
          <td class="num">91,72%</td>
          <td class="num">100,00%</td>
          <td class="num">0,8653</td>
          <td>Umbral sintético (MSE 0,0038) más estrecho que el ruido real de crudo.</td>
        </tr>
        <tr class="hl">
          <td><strong>B. Pesos Congelados + Umbral Planta (Días 36–48)</strong></td>
          <td class="num"><strong>1,38%</strong></td>
          <td class="num"><strong>0,69%</strong></td>
          <td class="num"><strong>0,8653</strong></td>
          <td><strong>Óptimo:</strong> &lt;1% FAR real sin reentrenar y con cero olvido OOD.</td>
        </tr>
        <tr>
          <td><strong>C. Fine-Tuning 10 épocas (Días 0–36) + Umbral Planta</strong></td>
          <td class="num">2,76%</td>
          <td class="num">6,21%</td>
          <td class="num">0,8271</td>
          <td>Leve deriva y pérdida de sensibilidad OOD frente al modelo congelado.</td>
        </tr>
      </tbody>
    </table>

    <div class="callout amber">
      <strong>Hallazgo industrial clave:</strong> La representación aprendida en el gemelo digital <strong>sí transfiere directamente a planta real</strong>. La falsa alarma inicial del 100% no provenía de un fallo del modelo, sino de transferir un umbral calibrado en ruido sintético limpio. Calibrando únicamente el umbral Mediana/MAD sobre 12 días sanos reales —manteniendo congelados los pesos del gemelo digital—, las falsas alarmas caen a <strong>0,69%</strong> preservando intacto el desempeño OOD.
    </div>

    <h3 id="decisiones-f3">4.5. Decisiones Clave de Modelado (Fase 3)</h3>
    <div class="two-col">
      <div class="card">
        <h3>1. ¿Por qué <code>RFF (&lambda;=0,05)</code> y no <code>Tanh</code> o <code>SIREN</code>?</h3>
        <p style="font-size:13px"><code>Tanh</code> colapsa por sesgo espectral en 64–1.020 Hz (22,8 &mu;m) y <code>SIREN</code> resulta inestable bajo derivadas de 2.º orden (3,5&times;10<sup>10</sup>). <code>RFF</code> con anclas físicas {1X, 2X, 6X} logra <code>L<sub>phys</sub> = 0,0000</code> y gana hasta +3,99 dB en bajo SNR.</p>
      </div>
      <div class="card">
        <h3>2. ¿Por qué <code>LTC-AE físico</code> si <code>TCN</code> logró 0,92 F1?</h3>
        <p style="font-size:13px">En <code>recon_only</code>, <code>ltc_phys_35f</code> empata en práctica (0,909 F1, 1,36% FAR), pero viola la termodinámica <strong>11,8&times; menos que <code>TCN</code></strong> (0,104 vs. 1,226). En Fase 5 un optimizador explotaría la inconsistencia térmica de <code>TCN</code>.</p>
      </div>
      <div class="card">
        <h3>3. ¿Por qué entrenar <code>LTC-AE</code> solo en sano?</h3>
        <p style="font-size:13px">En operación sana el calor adicional de desalineación es cero (<em>q<sub>mis</sub> = 0</em>), haciendo exacto a <code>L<sub>LPTN</sub></code>. Así el espacio latente aprende la variedad física sana y cualquier falla (incluso OOD) dispara error y residuo.</p>
      </div>
      <div class="card">
        <h3>4. ¿Por qué congelar pesos en planta real?</h3>
        <p style="font-size:13px">El experimento controlado (Regímenes B vs. C) demostró empíricamente que congelar los pesos físicos y calibrar solo el umbral en planta reduce el FAR a 0,69% sin el olvido catastrófico observado tras 10 épocas de <em>fine-tuning</em>.</p>
      </div>
    </div>

    <details class="glossary">
      <summary>Glosario de Términos — Sección 4 (Fase 3 · Resultados GPU e Interpretabilidad)</summary>
      <div class="gloss-grid">
        <div class="gloss-item"><strong>Sesgo Espectral (Spectral Bias):</strong> Tendencia teórica y práctica de los MLPs estándar (p. ej. <code>Tanh</code>) a aprender únicamente componentes de baja frecuencia, colapsando en señales oscilatorias rápidas (64–1.020 Hz).</div>
        <div class="gloss-item"><strong>RFF (Random Fourier Features):</strong> Capa de mapeo sinusoidal <em>[sin(B&tau;), cos(B&tau;)]</em> que proyecta el tiempo a múltiples escalas frecuenciales, superando el sesgo espectral con derivadas estables.</div>
        <div class="gloss-item"><strong>SIREN:</strong> Red neuronal con activaciones sinusoidales en todas las capas; potente para ajuste puro de señales, pero sensible a explosión de 2.ª derivada bajo penalizaciones EDO rígidas.</div>
        <div class="gloss-item"><strong>SNR (Relación Señal-Ruido, dB):</strong> Cociente logarítmico <em>20&middot;log<sub>10</sub>(RMSE<sub>crudo</sub> / RMSE<sub>filtrado</sub>)</em> que mide la ganancia de limpieza frente al sensor ruidoso.</div>
        <div class="gloss-item"><strong>AUROC / F1:</strong> Área bajo la curva ROC (independiente del umbral) y media armónica entre precisión y sensibilidad (F1) en detección de anomalías.</div>
        <div class="gloss-item"><strong>TCN / LSTM / MLP-AE:</strong> Arquitecturas de referencia (red convolucional temporal 1D, memoria a corto/largo plazo y perceptrón multicapa) usadas como <em>baselines</em> de comparación.</div>
        <div class="gloss-item"><strong>Umbral Mediana/MAD:</strong> Normalización robusta basada en la Mediana y la Desviación Absoluta Mediana (MAD) calibrada al percentil 99 de operación sana.</div>
        <div class="gloss-item"><strong>Zero-Shot vs. Fine-Tuning / Olvido Catastrófico:</strong> Evaluar sin reentrenar (<em>zero-shot</em>) frente a reajustar pesos en el dominio destino (<em>fine-tuning</em>), lo cual puede erosionar el conocimiento previo sobre fallas (olvido catastrófico).</div>
        <div class="gloss-item"><strong>Caja Gris Auditable:</strong> Sistema cuya decisión se descompone en residuos físicos verificables (espectro, balance térmico DE/NDE, potencia hidráulica y gradientes).</div>
      </div>
    </details>
  </section>

  <!-- ===================================================================== -->
  <!-- SECCIÓN 5: HOJA DE RUTA Y PUNTOS DE ALINEACIÓN -->
  <!-- ===================================================================== -->
  <section id="hoja-ruta">
    <h2 class="sec-title">5. Hoja de Ruta (Fases 4–5) y Puntos de Alineación con el Director</h2>
    <div class="two-col">
      <div class="card">
        <h3>Fase 4 (OE-3) · Diagnóstico Adaptativo LNN</h3>
        <ul>
          <li>Acoplar el clasificador probabilístico de tiempo continuo directamente a la interfaz ya construida <code>extract_phase4_features()</code> del <code>ltc_phys_35f</code> (latentes <em>z<sub>t</sub></em> + error de reconstrucción + residuos físicos).</li>
          <li>Separar probabilísticamente: Sano, Desbalance 1X, Desalineación 2X, Caída de Lubricación, Cavitación y Falla Compuesta.</li>
          <li>Evaluar la ventaja diferencial de las LNNs frente a LSTM/TCN bajo <strong>muestreo irregular</strong> (pérdida de paquetes SCADA) y ruido de sensores.</li>
        </ul>
      </div>
      <div class="card">
        <h3>Fase 5 (OE-4) · Módulo Prescriptivo y &Delta;RUL</h3>
        <ul>
          <li>Ejecutar simulaciones contrafactuales usando la interfaz <code>reset() / step()</code> y la curva acoplada del oleoducto <em>H<sub>sys</sub>(Q)</em> ya implementadas en el simulador v2.1.</li>
          <li>Comparar algoritmos de optimización restringida (SQP, PSO, GA) para recomendar consignas óptimas (RPM, flujo, P<sub>lub</sub>) bajo restricciones de despacho de OCENSA (<em>Q &ge; Q<sub>req</sub></em>, <em>Q &ge; MCSF</em>).</li>
          <li>Cuantificar la métrica central de impacto: <strong>&Delta;RUL = RUL<sub>contrafactual</sub> &minus; RUL<sub>base</sub></strong> con bandas de incertidumbre.</li>
        </ul>
      </div>
    </div>

    <div class="callout">
      <strong>Puntos de alineación sugeridos para validar con el Prof. Paniagua:</strong>
      <ol style="margin:8px 0 0 18px; padding:0;">
        <li><strong>Actualización de <code>Plantilla.tex</code>:</strong> Aprobar la actualización oficial del tren de potencia al sistema real <strong>CAT 16 cil. + caja multiplicadora 4:1</strong> y la inclusión de la validación <em>Sim-to-Real</em> con Miraflores MB9 (manteniendo anonimización estricta).</li>
        <li><strong>Alcance experimental de Fase 4:</strong> Confirmar el énfasis en muestreo irregular y ruido de sensores como prueba central de la ventaja de tiempo continuo de las LNNs antes de iniciar la Fase 5.</li>
      </ol>
    </div>

    <details class="glossary">
      <summary>Glosario de Términos — Sección 5 (Hoja de Ruta · Fases 4 y 5)</summary>
      <div class="gloss-grid">
        <div class="gloss-item"><strong>Espacio Latente (<em>z<sub>t</sub></em>):</strong> Representación comprimida y continua producida por el codificador <code>LTC-AE</code> que fusiona vibración y temperatura en cada instante.</div>
        <div class="gloss-item"><strong>Muestreo Irregular:</strong> Escenario realista en SCADA donde existen intervalos variables o pérdida intermitente de datos, donde las LNNs de tiempo continuo superan a redes discretas fijas.</div>
        <div class="gloss-item"><strong>Simulación Contrafactual:</strong> Evaluación «¿qué pasaría si...?» proyectando el RUL futuro bajo acciones correctivas alternativas (p. ej., ajustar RPM o presión de lubricación) frente a no intervenir.</div>
        <div class="gloss-item"><strong>Curva del Sistema <em>H<sub>sys</sub>(Q)</em>:</strong> Resistencia hidráulica estática y por fricción del oleoducto que acopla físicamente el caudal resultante <em>Q</em> con la velocidad de giro &Omega;.</div>
        <div class="gloss-item"><strong>SQP / PSO / GA:</strong> Algoritmos de optimización matemática restringida: Programación Cuadrática Secuencial (local por gradientes), Optimización por Enjambre de Partículas y Algoritmos Genéticos (globales).</div>
        <div class="gloss-item"><strong>Restricciones de Despacho (<em>Q<sub>req</sub></em>):</strong> Límites operativos obligatorios del oleoducto (caudal mínimo comprometido, <em>Q &ge; MCSF</em>, presión de lubricación segura) que el optimizador prescriptivo no puede violar.</div>
      </div>
    </details>
  </section>
</main>

</body>
</html>
"""

    # Reemplazar llaves dobles heredadas SOLO dentro del bloque <style>...</style> (nunca en LaTeX)
    i0, i1 = html.index("<style>"), html.index("</style>")
    html = html[:i0] + html[i0:i1].replace("{{", "{").replace("}}", "}") + html[i1:]
    html = (
        html.replace("{img_sim2real}", img_sim2real)
        .replace("{img_orbits}", img_orbits)
        .replace("{img_coherence}", img_coherence)
        .replace("{img_spectral}", img_spectral)
    )
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Informe HTML autocontenido generado: {OUT_HTML} ({os.path.getsize(OUT_HTML)/1e6:.2f} MB)")


if __name__ == "__main__":
    build()
