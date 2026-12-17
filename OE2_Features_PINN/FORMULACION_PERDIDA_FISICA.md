# Formulación Matemática Explícita de la Función de Pérdida Híbrida (Entregable Fase 2 — OE-2)

**Derivación Simbólica Formal:** Generada mediante `SymPy` ([symbolic_residuals.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE2_Features_PINN/symbolic_residuals.py)) e implementada en PyTorch diferenciable ([physics_loss.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE2_Features_PINN/physics_loss.py)).

---

## 1. Función de Pérdida Híbrida Total

Para garantizar que tanto la **PINN** (micro-escala vibracional) como el **Autoencoder Líquido de Constante de Tiempo (`LTC-AE`)** (macro-escala termo-mecánica) respeten las leyes de conservación de la bomba Sulzer Bingham MSD (MB9), la función objetivo combina error empírico y tres residuos físicos **adimensionales**:

$$\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{data}} + \lambda_{\text{mech}}\,\mathcal{L}_{\text{Jeffcott}} + \lambda_{\text{therm}}\,\mathcal{L}_{\text{LPTN}} + \lambda_{\text{hydro}}\,\mathcal{L}_{\text{hydro}}$$

donde la adimensionalización por escalas características ($F_{\text{ref}} = m c_{\text{clear}} \Omega_0^2 \approx 2{,}59\text{ kN}$, $\dot{T}_{\text{ref}} = 0{,}05\text{ K/s}$, $P_{\text{ref}} = 2.600\text{ kW}$) asegura que todos los términos operen en orden $\mathcal{O}(1)$, evitando explosión o desvanecimiento de gradientes al retropropagar con `torch.autograd.grad`.

---

## 2. Residuo Rotodinámico 2D Anisotrópico ($\mathcal{R}_{\text{mech}}$ — Micro PINN)

A partir de las ecuaciones acopladas de Jeffcott con viscosidad de Reynolds $\mu(T)/\mu_0 = e^{-\beta(T - T_0)}$, rigidez anisotrópica ($k_y / k_x = 0.945$) y degradación por desgaste $W$:

$$\mathcal{R}_x(t) = \frac{c_{x0} e^{- \frac{4 \beta \left(T - T_{0}\right)}{5}} \frac{d}{d t} x{\left(t \right)} + \frac{k_{x0} x{\left(t \right)} e^{- \frac{3 \beta \left(T - T_{0}\right)}{5}}}{\frac{3 W}{2} + 1} + m \frac{d^{2}}{d t^{2}} x{\left(t \right)} - F_{x}{\left(t \right)}}{F_{ref}}$$

$$\mathcal{R}_y(t) = \frac{c_{y0} e^{- \frac{4 \beta \left(T - T_{0}\right)}{5}} \frac{d}{d t} y{\left(t \right)} + \frac{k_{y0} y{\left(t \right)} e^{- \frac{3 \beta \left(T - T_{0}\right)}{5}}}{\frac{3 W}{2} + 1} + m \frac{d^{2}}{d t^{2}} y{\left(t \right)} - F_{y}{\left(t \right)}}{F_{ref}}$$

$$\mathcal{L}_{\text{Jeffcott}} = \frac{1}{N} \sum_{i=1}^{N} \left( \mathcal{R}_x(t_i)^2 + \mathcal{R}_y(t_i)^2 \right)$$

### Derivada Parcial Formal de Acoplamiento Termo-Mecánico ($\partial \mathcal{R}_x / \partial T$):
$$\frac{\partial \mathcal{R}_x}{\partial T} = \frac{2 \beta \left(- 2 c_{x0} \left(3 W + 2\right) \frac{d}{d t} x{\left(t \right)} - 3 k_{x0} x{\left(t \right)} e^{\frac{\beta \left(T - T_{0}\right)}{5}}\right) e^{- \frac{4 \beta \left(T - T_{0}\right)}{5}}}{5 F_{ref} \left(3 W + 2\right)}$$
Esta derivada demuestra analíticamente cómo un incremento en la temperatura del cojinete $T$ reduce la viscosidad del aceite ISO VG 46 y debilita simultáneamente el amortiguamiento ($\propto e^{-0.8\beta\Delta T}$) y la rigidez ($\propto e^{-0.6\beta\Delta T}$), acoplando ambos dominios físicos en el grafo computacional de la PINN.

---

## 3. Residuo de Conservación Térmica LPTN ($\mathcal{R}_{\text{therm}}$ — Macro LTC-AE)

Sobre el balance energético normalizado por capacidad térmica calibrado en MB9 ($R^2 > 0.96$):

$$\mathcal{R}_T(t) = \frac{- \frac{\Omega^{2} a_{speed} \sqrt{1 - \varepsilon_{0}^{2}} \sqrt{e^{- \beta \left(- T_{0} + T{\left(t \right)}\right)}}}{\Omega_{0}^{2} \sqrt{1 - \varepsilon^{2}}} + k_{amb} \left(- T_{amb} + T{\left(t \right)}\right) - q_{mis} + \frac{d}{d t} T{\left(t \right)} + \frac{\sqrt{P_{lub}} k_{oil\,on} \left(- T_{oil\,in} + T{\left(t \right)}\right)}{\sqrt{P_{lub\,0}}}}{dT_{ref}}$$

$$\mathcal{L}_{\text{LPTN}} = \frac{1}{M} \sum_{j=1}^{M} \mathbf{1}_{\text{on},j}\, \mathcal{R}_T(t_j)^2$$

### Sensibilidades Formales para Control Prescriptivo (Fase 5 — $\Delta\text{RUL}$):
- **Respecto a la presión de lubricación ($P_{\text{lub}}$):**
  $$\frac{\partial \mathcal{R}_T}{\partial P_{\text{lub}}} = \frac{k_{oil\,on} \left(- T_{oil\,in} + T{\left(t \right)}\right)}{2 \sqrt{P_{lub\,0}} \sqrt{P_{lub}} dT_{ref}}$$
- **Respecto a la excentricidad orbital total ($\varepsilon$):**
  $$\frac{\partial \mathcal{R}_T}{\partial \varepsilon} = - \frac{\Omega^{2} a_{speed} \varepsilon \sqrt{1 - \varepsilon_{0}^{2}} \sqrt{e^{\beta \left(T_{0} - T{\left(t \right)}\right)}}}{\Omega_{0}^{2} dT_{ref} \left(1 - \varepsilon^{2}\right)^{\frac{3}{2}}}$$

---

## 4. Residuo de Consistencia Hidráulica y Potencia ($\mathcal{R}_{\text{hydro}}$)

Garantiza coherencia energética entre caudal $Q$, velocidad $N$ (RPM) y potencia al eje $P_{\text{shaft}}$ (kW) transmitida por el tren CAT + caja 4:1:

$$\mathcal{R}_P(t) = \frac{- \frac{\pi N^{3} \left(c_{0} + \frac{\Omega_{0} Q c_{1}}{N Q_{BEP}}\right)}{108000000} + P_{shaft}}{P_{ref}}$$

$$\mathcal{L}_{\text{hydro}} = \frac{1}{M} \sum_{j=1}^{M} \mathbf{1}_{\text{on},j}\, \mathcal{R}_P(t_j)^2$$

---

## 5. Escalado e Ingeniería de Características (Resumen)
- **Ventana Hann + seguimiento síncrono de órdenes** (`1X`, `2X`, `6X BPF`, banda de cavitación `400-1050 Hz` excluyendo BPF) sobre canales AC detrendados.
- **Residuo 2X normalizado por torque** (ajustado exclusivamente en *train sano*): neutraliza la colisión espectral de la frecuencia de disparo del motor CAT 16 cil. ($8\cdot f_{\text{eng}} = 2\cdot f_{\text{pump}}$).
- **Alineación estrictamente causal** (`merge_asof(..., direction='backward')`) y `RobustScaler` ajustado únicamente sobre `train` (`processed_data/scaler_stats.json`).
