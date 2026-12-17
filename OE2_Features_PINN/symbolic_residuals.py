"""
Fase 2 (OE-2): Derivación Simbólica Formal de los Residuos Físicos (SymPy)
Deriva simbólicamente las ecuaciones adimensionales de residuo físico, sus derivadas
parciales formales (gradientes respecto a estados y parámetros) y exporta el documento
FORMULACION_PERDIDA_FISICA.md con bloques LaTeX listos para el manuscrito de tesis.
"""

import os
import sympy as sp

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_MD = os.path.join(BASE_DIR, "FORMULACION_PERDIDA_FISICA.md")


def derive_symbolic_residuals() -> dict:
    t = sp.Symbol("t", real=True, positive=True)

    # 1. Residuo Rotodinámico 2D Anisotrópico (Jeffcott Micro — PINN)
    m, F_ref = sp.symbols("m F_ref", positive=True, real=True)
    k_x0, k_y0, c_x0, c_y0 = sp.symbols("k_{x0} k_{y0} c_{x0} c_{y0}", positive=True, real=True)
    mu_0, beta, T_0 = sp.symbols("mu_0 beta T_0", positive=True, real=True)
    T, W = sp.symbols("T W", real=True)
    F_x, F_y = sp.Function("F_x")(t), sp.Function("F_y")(t)
    x, y = sp.Function("x")(t), sp.Function("y")(t)

    mu_ratio = sp.exp(-beta * (T - T_0))
    k_x = (k_x0 / (1 + sp.Rational(3, 2) * W)) * (mu_ratio ** sp.Rational(3, 5))
    k_y = (k_y0 / (1 + sp.Rational(3, 2) * W)) * (mu_ratio ** sp.Rational(3, 5))
    c_x = c_x0 * (mu_ratio ** sp.Rational(4, 5))
    c_y = c_y0 * (mu_ratio ** sp.Rational(4, 5))

    R_x = (m * sp.diff(x, t, 2) + c_x * sp.diff(x, t) + k_x * x - F_x) / F_ref
    R_y = (m * sp.diff(y, t, 2) + c_y * sp.diff(y, t) + k_y * y - F_y) / F_ref

    # Derivada parcial formal respecto a temperatura (acoplamiento termo-mecánico)
    dRx_dT = sp.simplify(sp.diff(R_x, T))

    # 2. Residuo de Conservación Térmica LPTN (Macro — LTC-AE)
    dT_ref = sp.Symbol("dT_ref", positive=True, real=True)
    a_spd, Omega, Omega_0 = sp.symbols("a_speed Omega Omega_0", positive=True, real=True)
    eps, eps_0 = sp.symbols("varepsilon varepsilon_0", positive=True, real=True)
    k_oil_on = sp.Symbol("k_{oil\\,on}", positive=True, real=True)
    P_lub = sp.Symbol("P_{lub}", positive=True, real=True)
    P_lub0 = sp.Symbol("P_{lub\\,0}", positive=True, real=True)
    k_amb = sp.Symbol("k_{amb}", positive=True, real=True)
    T_oil = sp.Symbol("T_{oil\\,in}", real=True)
    T_amb = sp.Symbol("T_{amb}", real=True)
    q_mis = sp.Symbol("q_{mis}", real=True)
    T_t = sp.Function("T")(t)

    mu_r_t = sp.exp(-beta * (T_t - T_0))
    orb_fac = sp.sqrt(1 - eps_0 ** 2) / sp.sqrt(1 - eps ** 2)
    q_fric = a_spd * (Omega / Omega_0) ** 2 * sp.sqrt(mu_r_t) * orb_fac + q_mis
    k_oil_eff = k_oil_on * sp.sqrt(P_lub / P_lub0)

    R_therm = (sp.diff(T_t, t) - q_fric + k_oil_eff * (T_t - T_oil) + k_amb * (T_t - T_amb)) / dT_ref
    dRtherm_dPlub = sp.simplify(sp.diff(R_therm, P_lub))
    dRtherm_deps = sp.simplify(sp.diff(R_therm, eps))

    # 3. Residuo de Consistencia Hidráulica y Potencia al Eje
    P_ref, P_shaft, Q, Q_bep = sp.symbols("P_ref P_shaft Q Q_BEP", positive=True, real=True)
    c0, c1 = sp.symbols("c_0 c_1", positive=True, real=True)
    rpm, N_0 = sp.symbols("N N_0", positive=True, real=True)
    omega_s = rpm * 2 * sp.pi / 60
    q_eq = Q * (N_0 / rpm)
    tau_model = (rpm / 60) ** 2 * (c0 + c1 * (q_eq / Q_bep))
    R_hydro = (P_shaft - (tau_model * omega_s) / 1000) / P_ref

    return {
        "R_x": sp.latex(R_x),
        "R_y": sp.latex(R_y),
        "dRx_dT": sp.latex(dRx_dT),
        "R_therm": sp.latex(R_therm),
        "dRtherm_dPlub": sp.latex(dRtherm_dPlub),
        "dRtherm_deps": sp.latex(dRtherm_deps),
        "R_hydro": sp.latex(R_hydro),
    }


def main():
    eqs = derive_symbolic_residuals()

    md = f"""# Formulación Matemática Explícita de la Función de Pérdida Híbrida (Entregable Fase 2 — OE-2)

**Derivación Simbólica Formal:** Generada mediante `SymPy` ([symbolic_residuals.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE2_Features_PINN/symbolic_residuals.py)) e implementada en PyTorch diferenciable ([physics_loss.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE2_Features_PINN/physics_loss.py)).

---

## 1. Función de Pérdida Híbrida Total

Para garantizar que tanto la **PINN** (micro-escala vibracional) como el **Autoencoder Líquido de Constante de Tiempo (`LTC-AE`)** (macro-escala termo-mecánica) respeten las leyes de conservación de la bomba Sulzer Bingham MSD (MB9), la función objetivo combina error empírico y tres residuos físicos **adimensionales**:

$$\\mathcal{{L}}_{{\\text{{total}}}} = \\mathcal{{L}}_{{\\text{{data}}}} + \\lambda_{{\\text{{mech}}}}\\,\\mathcal{{L}}_{{\\text{{Jeffcott}}}} + \\lambda_{{\\text{{therm}}}}\\,\\mathcal{{L}}_{{\\text{{LPTN}}}} + \\lambda_{{\\text{{hydro}}}}\\,\\mathcal{{L}}_{{\\text{{hydro}}}}$$

donde la adimensionalización por escalas características ($F_{{\\text{{ref}}}} = m c_{{\\text{{clear}}}} \\Omega_0^2 \\approx 2{{,}}59\\text{{ kN}}$, $\\dot{{T}}_{{\\text{{ref}}}} = 0{{,}}05\\text{{ K/s}}$, $P_{{\\text{{ref}}}} = 2.600\\text{{ kW}}$) asegura que todos los términos operen en orden $\\mathcal{{O}}(1)$, evitando explosión o desvanecimiento de gradientes al retropropagar con `torch.autograd.grad`.

---

## 2. Residuo Rotodinámico 2D Anisotrópico ($\\mathcal{{R}}_{{\\text{{mech}}}}$ — Micro PINN)

A partir de las ecuaciones acopladas de Jeffcott con viscosidad de Reynolds $\\mu(T)/\\mu_0 = e^{{-\\beta(T - T_0)}}$, rigidez anisotrópica ($k_y / k_x = 0.945$) y degradación por desgaste $W$:

$$\\mathcal{{R}}_x(t) = {eqs['R_x']}$$

$$\\mathcal{{R}}_y(t) = {eqs['R_y']}$$

$$\\mathcal{{L}}_{{\\text{{Jeffcott}}}} = \\frac{{1}}{{N}} \\sum_{{i=1}}^{{N}} \\left( \\mathcal{{R}}_x(t_i)^2 + \\mathcal{{R}}_y(t_i)^2 \\right)$$

### Derivada Parcial Formal de Acoplamiento Termo-Mecánico ($\\partial \\mathcal{{R}}_x / \\partial T$):
$$\\frac{{\\partial \\mathcal{{R}}_x}}{{\\partial T}} = {eqs['dRx_dT']}$$
Esta derivada demuestra analíticamente cómo un incremento en la temperatura del cojinete $T$ reduce la viscosidad del aceite ISO VG 46 y debilita simultáneamente el amortiguamiento ($\\propto e^{{-0.8\\beta\\Delta T}}$) y la rigidez ($\\propto e^{{-0.6\\beta\\Delta T}}$), acoplando ambos dominios físicos en el grafo computacional de la PINN.

---

## 3. Residuo de Conservación Térmica LPTN ($\\mathcal{{R}}_{{\\text{{therm}}}}$ — Macro LTC-AE)

Sobre el balance energético normalizado por capacidad térmica calibrado en MB9 ($R^2 > 0.96$):

$$\\mathcal{{R}}_T(t) = {eqs['R_therm']}$$

$$\\mathcal{{L}}_{{\\text{{LPTN}}}} = \\frac{{1}}{{M}} \\sum_{{j=1}}^{{M}} \\mathbf{{1}}_{{\\text{{on}},j}}\\, \\mathcal{{R}}_T(t_j)^2$$

### Sensibilidades Formales para Control Prescriptivo (Fase 5 — $\\Delta\\text{{RUL}}$):
- **Respecto a la presión de lubricación ($P_{{\\text{{lub}}}}$):**
  $$\\frac{{\\partial \\mathcal{{R}}_T}}{{\\partial P_{{\\text{{lub}}}}}} = {eqs['dRtherm_dPlub']}$$
- **Respecto a la excentricidad orbital total ($\\varepsilon$):**
  $$\\frac{{\\partial \\mathcal{{R}}_T}}{{\\partial \\varepsilon}} = {eqs['dRtherm_deps']}$$

---

## 4. Residuo de Consistencia Hidráulica y Potencia ($\\mathcal{{R}}_{{\\text{{hydro}}}}$)

Garantiza coherencia energética entre caudal $Q$, velocidad $N$ (RPM) y potencia al eje $P_{{\\text{{shaft}}}}$ (kW) transmitida por el tren CAT + caja 4:1:

$$\\mathcal{{R}}_P(t) = {eqs['R_hydro']}$$

$$\\mathcal{{L}}_{{\\text{{hydro}}}} = \\frac{{1}}{{M}} \\sum_{{j=1}}^{{M}} \\mathbf{{1}}_{{\\text{{on}},j}}\\, \\mathcal{{R}}_P(t_j)^2$$

---

## 5. Escalado e Ingeniería de Características (Resumen)
- **Ventana Hann + seguimiento síncrono de órdenes** (`1X`, `2X`, `6X BPF`, banda de cavitación `400-1050 Hz` excluyendo BPF) sobre canales AC detrendados.
- **Residuo 2X normalizado por torque** (ajustado exclusivamente en *train sano*): neutraliza la colisión espectral de la frecuencia de disparo del motor CAT 16 cil. ($8\\cdot f_{{\\text{{eng}}}} = 2\\cdot f_{{\\text{{pump}}}}$).
- **Alineación estrictamente causal** (`merge_asof(..., direction='backward')`) y `RobustScaler` ajustado únicamente sobre `train` (`processed_data/scaler_stats.json`).
"""

    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"Derivación simbólica completada y exportada a: {OUT_MD}")


if __name__ == "__main__":
    main()
