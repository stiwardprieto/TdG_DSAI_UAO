# Fundamentación Física, Calibración MB9 y Documentación del Simulador (OE-1, v2)

**Proyecto:** Implementación de un marco metodológico para la prescripción de anomalías en dispositivos rotodinámicos basado en Physics-Informed Neural Networks y Liquid Neural Networks.  
**Programa:** Maestría en Inteligencia Artificial y Ciencia de Datos — Universidad Autónoma de Occidente (UAO).  
**Caso de Estudio:** Bomba Centrífuga Multietapa de Oleoducto **Sulzer Bingham 8x10x13B MSD (6 etapas)**, Estación de Transporte de Crudo Miraflores, **Oleoducto Central S.A. (OCENSA)** — Unidad **MB9** (accionada por motor de combustión Caterpillar + caja multiplicadora 4:1).

---

## 1. Arquitectura del Gemelo Digital Subrogado de Caja Gris (v2)

El simulador ([simulator.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/simulator.py), [config.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/config.py)) implementa un **Gemelo Digital de Caja Gris** doblemente anclado:
1. **Leyes físicas y curvas de fábrica certificadas:** `MR_Pump_Curve.pdf` (Curva Sulzer No. 57060 y Curva *Torque vs. Speed*).
2. **Identificación de sistemas sobre telemetría industrial real (privada):** 60 días de historiador a 1 minuto (87.280 registros, ~56 ciclos reales de arranque/parada) de la unidad **Miraflores MB9**, manteniendo los datos crudos de OCENSA fuera del dataset de entrenamiento para preservar la confidencialidad industrial.

```
[Condiciones de Frontera (MB9 Perturbado o Paramétrico): ON/OFF, Q(t), Ω(t), Ps(t), Toil_in(t)]
                 │
                 ├──> 1. Módulo Hidráulico (Curvas Sulzer No. 57060 + Afinidad + Cavitación MCSF)
                 │         │
                 │         ├──> 2. Tren de Potencia Real (Motor CAT + Caja Multiplicadora 4:1)
                 │         │         │
                 │         │         └──> 4. Red Térmica LPTN DE/NDE (Sub-paso <= 60 s, R² > 0.96)
                 │         │                   │
                 │         └──> 3. Rotodinámica 2D Jeffcott (2.560 Hz Exacta) <──┘ (Viscosidad μ(T))
                 │                   │
                 └───────────────────┴──> 5. Desgaste Dinámico de Archard y RUL (Umbral 88 °C)
```

---

## 2. Formulación Matemática de los Módulos

### 2.1. Módulo Hidráulico y Cavitación
Crudo de oleoducto con $\text{GE} = 0{,}903$ ($\rho = 903\text{ kg/m}^3$) y viscosidad dinámica $\mu_{\text{crudo}} = 33{,}3\text{ cP}$:

1. **Cabeza Hidráulica ($H$) y Presión Diferencial ($\Delta P$):**
   $$H(Q, \Omega) = s_H \cdot \left(\frac{\Omega}{\Omega_0}\right)^2 \left[ a_0 + a_1 Q_{\text{eq}} + a_2 Q_{\text{eq}}^2 \right], \qquad Q_{\text{eq}} = Q \frac{\Omega_0}{\Omega}$$
   $$\Delta P(Q, \Omega) = \frac{H(Q, \Omega)\cdot \text{GE}}{2{,}31} \quad [\text{psi}], \qquad P_d = P_s + \Delta P$$
   donde $a_0 = 4.550$, $a_1 = -0{,}0248$, $a_2 = -7{,}21\times 10^{-5}$ (curva de fábrica Sulzer válida hasta $Q=0$) y $s_H = 1{,}012$ (factor de escala calibrado sobre MB9).

2. **Empuje Hidráulico Radial Dinámico (Gülich):**
   $$F_{\text{radial}}(Q) = K_r \left| 1 - \left(\frac{Q}{Q_{\text{BEP}}}\right)^2 \right| \rho g H D_2 b_2 \quad [\text{N}]$$

3. **Cavitación por $NPSH_a$ y Recirculación Interna ($Q < Q_{\text{MCSF}}$):**
   $$NPSH_r(Q, \Omega) = NPSH_{r,0} \left(\frac{Q}{Q_{\text{BEP}}}\right)^2 \left(\frac{\Omega}{\Omega_0}\right)^{1{,}5}$$
   $$S_{\text{cav}} = \max\!\left(0, \frac{NPSH_r - NPSH_a}{10}\right) + \max\!\left(0, \frac{Q_{\text{MCSF}} - Q}{150}\right)$$

---

### 2.2. Tren de Potencia Real (Motor CAT + Caja Multiplicadora 4:1)
En la versión v2 se reemplazó el motor eléctrico hipotético de 4.160 V por la arquitectura real verificada en MB9 (`SI_420913`, `SI_420916`, `MI_420901`, `JI_420901`):
- **Relación de transmisión:** $R_{\text{gb}} = \Omega_{\text{bomba}} / \Omega_{\text{motor}} = 4{,}0012$ ($\eta_{\text{gb}} = 0{,}985$).
- **Torque mecánico al eje calibrado ($\tau$):**
  $$\tau(Q, \Omega) = \tau_{\text{break}} e^{-\Omega / 150} + \left(\frac{\Omega}{60}\right)^2 \left(c_0 + c_1 \frac{Q_{\text{eq}}}{Q_{\text{BEP}}}\right) \quad [\text{N}\cdot\text{m}]$$
  con $c_0 = 0{,}3828$ y $c_1 = 1{,}5579$ (calibrado sobre 55.738 min de MB9, MAPE = 5,86%).
- **Potencia al eje:** $P_{\text{shaft}} = \tau \cdot \omega / 1000\text{ [kW]}$ ($P_{\text{HP}} = P_{\text{shaft}} / 0{,}7457$). La consistencia medida en MB9 entre `JI_420901` y $\tau \cdot \omega$ es del **99,4%**.

---

### 2.3. Rotodinámica 2D de Jeffcott (Micro-Escala a 2.560 Hz para la PINN)
Integra de forma analítica exacta (residuo de EDO $< 10^{-10}$) las ecuaciones de movimiento transversal $(x, y)$ en ráfagas de $1{,}0\text{ s}$ ($2.560\text{ muestras}$):

$$\begin{cases}
m \ddot{x} + c(T)\dot{x} + k(T, W)x = m e \Omega^2 \cos(\Omega t) + F_{\text{mis}} \cos(2\Omega t) + F_{\text{radial}}(Q) + F_{\text{cav},x}(t) \\
m \ddot{y} + c(T)\dot{y} + k(T, W)y = m e \Omega^2 \sin(\Omega t) + F_{\text{mis}} \sin(2\Omega t) - m g + F_{\text{cav},y}(t)
\end{cases}$$

Con $e_0 = 3{,}91\text{ }\mu\text{m}$ calibrado frente a las sondas Bently Nevada DE (`VI_420922A/B`), produciendo una mediana sana de $24{,}4\text{ }\mu\text{m pk-pk}$ (vs. $23{,}6\text{ }\mu\text{m pk-pk}$ real en MB9, dentro de Zona A de ISO 20816-3).

---

### 2.4. Red Térmica LPTN de Cojinetes DE y NDE (Calibrada MB9)
La viscosidad del aceite ISO VG 46 sigue la ley exponencial de Reynolds $\mu(T) = \mu_0 e^{-\beta(T - T_0)}$ y retroalimenta la rigidez $k(T,W)$ y el amortiguamiento $c(T)$. Para cada cojinete radial (DE/acople `TI_420938` y NDE/libre `TI_420939`), la EDO normalizada por capacidad térmica $C_{\text{th}}$ se integra mediante **sub-paso exponencial ($\Delta t_{\text{sub}} \le 60\text{ s}$)** para evitar sobreimpulsos numéricos en arranques en frío:

$$\frac{dT}{dt} = \mathbf{1}_{\text{on}} \left[ a_{\text{speed}}\left(\frac{\Omega}{\Omega_0}\right)^2 \left(\frac{\mu(T)}{\mu_0}\right)^{0{,}5} \frac{\sqrt{1-\varepsilon_0^2}}{\sqrt{1-\varepsilon^2}} + q_{\text{mis}} \right] - k_{\text{oil}}(\text{on}, P_{\text{lub}})(T - T_{\text{oil,in}}) - k_{\text{amb}}(T - T_{\text{amb}})$$

donde $k_{\text{oil}}(1, P_{\text{lub}}) = k_{\text{oil,on}} \sqrt{\max(P_{\text{lub}}, 2) / P_{\text{lub,base}}}$.

---

### 2.5. Desgaste Tribológico Dinámico (Ley de Archard) y RUL
$$\frac{dW}{dt} = \mathbf{1}_{\text{on}} \left[ K_{\text{base}} + K_{\text{temp}}\max(0, T_{\max} - 88^\circ\text{C}) + K_{\text{vib}}\max(0, \varepsilon - \varepsilon_0) + 2{,}5\times 10^{-8}\cdot S_{\text{anom}} \right]\left(\frac{\Omega}{\Omega_0}\right)$$
$$\text{RUL}(t) = 100 \cdot \max\!\left(0,\; 1 - \frac{W(t)}{W_{\text{limit}}}\right) \quad [\%]$$
El umbral térmico se fijó en **$88^\circ\text{C}$** (~7 °C por encima del régimen sano real de 81 °C y justo antes del umbral de alarma industrial API 670 de ~90 °C).

---

## 3. Validación Sim-to-Real (60 Días en Lazo Abierto vs. Miraflores MB9)

Evaluado en [validate_sim_to_real.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/validate_sim_to_real.py) sobre **8.729 pasos de 10 minutos** sin reinicio de estados ([validacion_sim_to_real_mb9.png](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/validacion_sim_to_real_mb9.png), [validacion_sim_to_real_metrics.json](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/validacion_sim_to_real_metrics.json)):

| Variable Física | Régimen Evaluado | RMSE | MAE | MAPE (%) | $R^2$ |
| :--- | :--- | :---: | :---: | :---: | :---: |
| Presión de Descarga ($P_d$) | Operación ON | 70,20 psi | 51,98 psi | **2,84%** | 0,580 |
| Presión Diferencial ($\Delta P$) | Operación ON | 70,20 psi | 51,98 psi | **3,38%** | 0,519 |
| Torque al Eje ($\tau$) | Operación ON | 448,36 N·m | 369,90 N·m | **5,86%** | 0,594 |
| Potencia al Eje ($P_{\text{HP}}$) | Operación ON | 244,82 HP | 196,85 HP | **5,88%** | 0,667 |
| Temp. Cojinete DE (`TI_420938`) | 60 días (ON+OFF) | 4,61 °C | 2,54 °C | 6,67% | **0,9649** |
| Temp. Cojinete DE (`TI_420938`) | Operación ON | 2,84 °C | **1,37 °C** | **2,00%** | — |
| Temp. Cojinete NDE (`TI_420939`) | 60 días (ON+OFF) | 4,01 °C | 2,07 °C | 5,78% | **0,9683** |
| Temp. Cojinete NDE (`TI_420939`) | Operación ON | 2,60 °C | **1,05 °C** | **1,73%** | — |
| Vibración pk-pk DE (`VI_420922`) | Mediana ON | — | — | Real: **23,64 $\mu\text{m}$** | Sim: **24,40 $\mu\text{m}$** |

---

## 4. Estructura del Dataset Sintético v2 ([dataset_summary.csv](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/data/dataset_summary.csv))

Generado por [generate_dataset.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/generate_dataset.py) con división estricta por **trayectoria independiente** (*trajectory split*, cero *data leakage*):

| Conjunto | Corridas | Días | Escenarios | Filas Macro (10 min) | Ráfagas PINN (2.560 Hz) |
| :--- | :---: | :---: | :--- | :---: | :---: |
| **Train** | 5 | 180 | Sano (MB9 + continuo), Desbalance 1X, Desalineación 2X, Caída Lubricación | 25.920 | 3.474 ($\sim 8{,}9\text{M}$ pts) |
| **Validation** | 2 | 70 | Caída Lubricación (MB9), Desbalance 1X (MB9) | 10.080 | 1.001 ($\sim 2{,}6\text{M}$ pts) |
| **Test (OOD)** | 3 | 90 | Cavitación (MB9), Compuesta Desbalance+Lubricación (MB9), Estrés OOD Extremo | 12.960 | 1.602 ($\sim 4{,}1\text{M}$ pts) |
| **TOTAL** | **10** | **340** | **7 Regímenes Operativos y de Falla** | **48.960** | **6.077 ($\sim 15{,}6\text{M}$ pts)** |
