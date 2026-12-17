# Reporte Conjunto de Auditoría de Ingeniería — Simulador Multifísico `OE1_Sim` (v2)

**Auditores:**
- **Ingeniero de Control y Sistemas Dinámicos** (estabilidad, identificabilidad, observabilidad, control prescriptivo / MPC / $\Delta\text{RUL}$ — [ver transcripción](conversation://bbf1233a-ad3f-4ef8-85f5-47e66cdc0704))
- **Ingeniero Eléctrico y de Instrumentación** (API 670, Bently Nevada, procesamiento de señales, Nyquist/aliasing, tren de potencia CAT + caja 4:1 — [ver transcripción](conversation://a6f3121e-9780-41f4-a0b2-1973be0b8cc2))

**Alcance auditado:** [config.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/config.py), [simulator.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/simulator.py), [calibrate_from_mb9.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/calibrate_from_mb9.py), [validate_sim_to_real.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/validate_sim_to_real.py), [generate_dataset.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/generate_dataset.py), [calibrated_params_mb9.json](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/calibrated_params_mb9.json), [validacion_sim_to_real_metrics.json](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/validacion_sim_to_real_metrics.json).

---

## 1. Veredicto Ejecutivo Conjunto

El simulador `OE1_Sim` v2 constituye una **base sólida y bien calibrada de gemelo digital de caja gris** para la Fase 1 (OE-1). Ambos ingenieros coinciden en que el reemplazo del motor eléctrico supuesto por el tren real **CAT + caja multiplicadora 4:1**, la conservación de la curva hidráulica certificada de Sulzer con escala calibrada, y la integración térmica exponencial sub-pasada representan decisiones de ingeniería muy acertadas.

Sin embargo, la auditoría conjunta identifica **brechas técnicas críticas** que deben atenderse antes de congelar la extracción de características de la **Fase 2** y antes de ejecutar la optimización prescriptiva de la **Fase 5 ($\Delta\text{RUL}$)**:

| Etapa del Proyecto | Veredicto de Preparación | Bloqueantes Principales |
| :--- | :--- | :--- |
| **Fase 1 (OE-1 — Baseline)** | **Aprobado con observaciones** | Documentar supuestos heurísticos de falla/desgaste y dividir validación cronológicamente. |
| **Fases 2–4 (PINN, LTC-AE, LNN)** | **Requiere parches puntuales** | Ruido de cavitación rompe cinemática PINN ($a \neq \ddot{x}$); colinealidad X/Y por bug de ruido; falta metadata física en `.npz` y armónico 2X de combustión CAT. |
| **Fase 5 (Prescriptivo / $\Delta\text{RUL}$)** | **Requiere refactorización dirigida** | `anom_stress` domina el desgaste (7×–12×), $Q$ y $\Omega$ están desacoplados (sin curva del sistema), $F_{\text{rad}}$ no acopla a térmica/desgaste y falta API `reset()/step(u)`. |

---

## 2. Hallazgos Positivos (Fortalezas Confirmadas por Ambas Disciplinas)

1. **Integración Térmica Exponencial Incondicionalmente Estable ([simulator.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/simulator.py#L202-L231)):**
   - El sub-paso $\Delta t_{\text{sub}} \le 60\text{ s}$ garantiza $k_{\text{tot}}\Delta t_{\text{sub}} \approx 0{,}12 \ll 1$ para $\tau_{\text{on}} \approx 8\text{ min}$, eliminando sobreimpulsos por viscosidad en arranques en frío y logrando un seguimiento en lazo abierto de 60 días con $R^2 = 0{,}9649$ (DE) y $R^2 = 0{,}9683$ (NDE).
2. **Disciplina Física en Hidráulica ([config.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/config.py#L39-L44)):**
   - Al detectar que el ajuste libre sobre la banda estrecha de MB9 ($2.214\text{–}2.915\text{ GPM}$) producía una parábola invertida no física, mantener la curva certificada Sulzer No. 57060 con `HEAD_CALIBRATION_SCALE = 1.012` preservó la estabilidad hasta cierre ($Q = 0$) con **MAPE = 2,84%** en presión de descarga.
3. **Realineación Correcta del Tren de Potencia y Consistencia Energética ([simulator.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/simulator.py#L105-L128)):**
   - La transición al motor CAT + caja 4:1 (`GEARBOX_RATIO = 4.0012`) verifica la identidad mecánica $P = \tau\cdot\omega$ con **99,4%** de acuerdo frente a `JI_420901` y logra **MAPE = 5,86%–5,88%** en torque y potencia al eje.
4. **Solución Analítica Exacta de Jeffcott para Regímenes Sin Cavitación ([simulator.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/simulator.py#L130-L170)):**
   - Elimina errores de diferenciación numérica en ráfagas de $2.560\text{ Hz}$ y garantiza residuos $< 10^{-10}$ para la supervisión física de la PINN.
5. **Correcta Conversión API 670 y Separación Estado vs. Ruido / Privacidad ([calibrate_from_mb9.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/calibrate_from_mb9.py#L48-L52), [simulator.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/simulator.py#L413-L416)):**
   - Conversión correcta `mils pk-pk` $\to$ `μm pk-pk`, separación conceptual AC/DC (`x_dyn` vs `x_m`), ruido de medición aplicado solo a salidas sin corromper estados internos, y exportación libre de datos crudos de OCENSA.

---

## 3. Hallazgos Negativos, Riesgos y Limitaciones

### A. Hallazgos Convergentes (Detectados Independientemente por Ambos Ingenieros)

| ID | Severidad | Hallazgo Técnico | Ubicación | Impacto |
| :--- | :---: | :--- | :--- | :--- |
| **C1** | **ALTA** | **Ruptura cinemática y de residuo PINN en cavitación:** se añade ruido blanco independiente a `x_dyn` y `ax` dejando `vx` intacta ($a_x \neq \ddot{x}$). Además, las ráfagas sin cavitación tienen SNR infinito (cero ruido), facilitando atajos triviales de clasificación. | `simulator.py:172-177` | Invalida $\mathcal{L}_{\text{PINN}}$ en `test_run01_cavitation_cycle` y genera *shortcut learning*. |
| **C2** | **ALTA** | **Colapso de $R^2$ térmico en estado estable ON:** aunque el $R^2$ global (ON+OFF) supera 0,964 por el salto de 55 °C, en operación continua ON es **$-0{,}0897$ (DE)** y **$0{,}2104$ (NDE)**; `a_load_K_s` colapsó a su cota inferior (`1e-6`) y se descartó `T_casing_c`/`T_disch_c`. | `calibrated_params_mb9.json:59,73`; `validacion_sim_to_real_metrics.json:34-51` | El modelo térmico no captura la variabilidad fina en estado estacionario ON ni la sensibilidad a carga hidráulica. |
| **C3** | **ALTA** | **Órbita isotrópica y bug de colinealidad X/Y:** el rotor usa $k_x = k_y$ ignorando la anisotropía real de MB9 ($Y > X$ en ~15,4%), y además `simulator.py:414-439` suma el **mismo escalar aleatorio** `vib_noise_rms`/`vib_noise_pk` a X y a Y. | `simulator.py:152-170, 414-439` | `vib_rms_x` y `vib_rms_y` resultan ~100% colineales; se pierde información elíptica de órbita. |
| **C4** | **MEDIA** | **Validación *in-sample* y solapamiento circular de perfiles:** `validate_sim_to_real.py` evalúa los mismos 60 días usados para calibrar, y `make_perturbed_profile()` envuelve circularmente (Dic 14 $\to$ Oct 15) generando saltos de frontera y solapamiento entre splits. | `validate_sim_to_real.py:19`; `generate_dataset.py:45-47` | Optimismo en métricas de validación y posible fuga de patrones operativos entre Train/Val/Test. |
| **C5** | **BAJA** | **Código muerto / parámetros sin uso:** `ROTOR_INERTIA_WET` (`2.528 kg·m²`) no se utiliza (sin dinámica $J\dot{\omega}$), `engine_power_kw` no se guarda en `df_macro` y `torque_static` es inalcanzable debajo de 100 RPM y despreciable a 3.856 RPM. | `config.py:68`; `simulator.py:53,73,121` | Limpieza técnica menor y omisión de transitorios de aceleración/frenado. |

---

### B. Hallazgos Específicos de Control y Sistemas Dinámicos

1. **[ALTA — H1-Ctrl] Fuga de etiquetas y techo de controlabilidad en la Ley de Archard (`simulator.py:396-410`):**
   - El término exógeno `2.5e-8 * anom_stress` inyectado desde las severidades de escenario es **7× a 12,5× mayor** que los términos físicos de temperatura y vibración (`ARCHARD_K_TEMP`, `ARCHARD_K_VIB`).
   - **Riesgo:** En Fase 5, aunque un controlador reduzca temperatura o vibración, no puede reducir `anom_stress`, bloqueando la ganancia física real de $\Delta\text{RUL}$ y permitiendo que modelos ML aprendan atajos etiqueta $\to$ RUL.
2. **[ALTA — H2-Ctrl] Desacoplamiento $Q$–$\Omega$ y ausencia de curva del sistema de oleoducto (`simulator.py:47-103`):**
   - `flow_gpm` y `speed_rpm` son entradas independientes sin una curva de resistencia hidráulica $H_{\text{sys}}(Q) = H_{\text{est}} + K_{\text{pipe}}Q^2$. Un optimizador SQP/PSO/GA en Fase 5 explotará este vacío reduciendo velocidad al mínimo (o $<100\text{ RPM}$, donde $dW=0$) o elevando `p_lub_psi` sin cota superior ni penalización energética.
3. **[ALTA — H3-Ctrl] Empuje radial $F_{\text{rad}}$ mal escalado y desconectado de térmica/desgaste (`simulator.py:80-86, 179, 379`):**
   - Usa la cabeza total de **6 etapas** (`head_m ~ 1133 m`) en lugar de cabeza por etapa ($H/6$) y flujo sin normalizar por velocidad, generando deflexiones estáticas de **~405 $\mu\text{m}$** (4,5× la holgura radial de 90 $\mu\text{m}$). Además, `eps_orbit` solo toma la componente AC `x_dyn`, por lo que operar fuera del BEP tiene efecto nulo sobre temperatura y RUL.
4. **[MEDIA — M2/M3/M4-Ctrl] Restricciones para MPC/SQP y observabilidad:**
   - Falta una interfaz de estados `reset() / step(u_k)` para rollouts contrafactuales; las bisagras duras `max(0, ...)` tienen derivada discontinua para SQP; `t_free_bearing` (NDE) no retroalimenta la rotodinámica; y `unb_ecc` mezcla desgaste irreversible con severidad exógena (`simulator.py:359`).

---

### C. Hallazgos Específicos Eléctricos y de Instrumentación (API 670 / Señales)

1. **[ALTA — H3-Elec] Colisión espectral: la frecuencia de encendido del motor CAT cae exactamente sobre 2X de la bomba (`config.py:57-68`, `miraflores_MB9_tag_mapping.csv`):**
   - El motor CAT de **16 cilindros y 4 tiempos** a ~964 RPM ($f_{\text{eng}} = 16{,}07\text{ Hz}$) tiene una frecuencia de disparo de $f_{\text{fire}} = 8 \times f_{\text{eng}} = \mathbf{128{,}53\text{ Hz}}$, idéntica a **$2\times f_{\text{pump}} = 128{,}53\text{ Hz}$** (y $4\times f_{\text{eng}} = 1\times f_{\text{pump}}$). En campo, armónicos de combustión o fallas de cilindro (como el salto de +67 °F en Cilindro 9 `TI_420934` el 07/11/2026) pueden producir falsos positivos de desalineación si el clasificador no aprende a separar 2X acoplado a carga/motor de 2X progresivo.
   - Asimismo, faltan el **BPF de 6 álabes (~386 Hz)** (por debajo de Nyquist = 1.280 Hz) y el remolino de aceite (*oil whirl*, 0,42–0,48X), mientras que la frecuencia de engrane de la caja (**GMF ~ 1,6–2,3 kHz**) supera Nyquist y requiere filtro antialiasing si se extiende a acelerómetros de caja (`VI_420928A/B`).
2. **[ALTA — H4-Elec] Contrato de datos PINN (`.npz`) incompleto y desfase AC/DC (`generate_dataset.py:128-139`):**
   - `x_m` y `y_m` guardados en `.npz` incluyen el *offset* DC estático (~50–150 $\mu\text{m}$), mientras que `vib_rms_x` usa `x_dyn` de media cero. Tampoco se exportan los parámetros variantes en el tiempo (`k_bearing`, `c_bearing`, `omega`, `f_radial_n`), obligando a duplicar fórmulas en Fase 2.
3. **[MEDIA — M2/M3/M4-Elec] Realismo de sensores y remuestreo de 10 min:**
   - Temperaturas, presiones, torque y potencia en `df_macro` carecen de ruido de medición y de la **cuantización real de 1 °F (0,556 °C)** observada en las RTDs de MB9; tampoco hay escenarios OOD de fallas de instrumentación (NaN, sensor pegado, línea plana).
   - `resample("10min").mean()` en [validate_sim_to_real.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/validate_sim_to_real.py#L25-L30) promedia transiciones ON/OFF creando estados fantasma a media velocidad (~2.300 RPM) en bordes de arranque/parada.
   - El factor de cresta $2\sqrt{2}$ no aplica de forma exacta bajo 1X+2X o cavitación; y la ventana de $1{,}0\text{ s}$ a 3.856 RPM ($64{,}27\text{ Hz}$) contiene ciclos no enteros, por lo que Fase 2 deberá aplicar **ventaneo Hann/Flattop** en FFT.

---

## 4. Hoja de Ruta Priorizada de Correcciones

### Prioridad 1 — Antes de Congelar Fase 2 (PINN y Extracción Espectral)
1. **Corregir colinealidad X/Y y añadir anisotropía real ($Y/X \approx 1{,}155$):** generar ruido independiente para X y Y en `simulator.py:414-439`, usar $k_y \approx 0{,}85\,k_x$ y calcular `eps_orbit` con norma 2D.
2. **Restaurar consistencia cinemática en cavitación:** inyectar $F_{\text{cav}}(t)$ (banda limitada 400–1.100 Hz) a través de la EDO de Jeffcott (RK4 o ZOH) y añadir ruido electrónico realista de sonda Bently (~0,2 $\mu\text{m}$ RMS) a **todas** las ráfagas (guardando verdad física limpia aparte para $\mathcal{L}_{\text{PINN}}$).
3. **Exportar contrato físico completo en `.npz`:** guardar `x_dyn_m` (AC) separado de `x_m` (DC+AC) junto con `k_x, k_y, c_x, c_y, omega, f_radial_n`, y usar FFT con ventana Hann en Fase 2.
4. **Añadir BPF (6X) y fondo 2X acoplado a torque (combustión CAT):** evita falsos positivos de desalineación en Fases 3–4.

### Prioridad 2 — Antes de Fase 5 (Control Prescriptivo / $\Delta\text{RUL}$)
5. **Eliminar `anom_stress` exógeno de Archard:** hacer que el desgaste dependa estrictamente de estados físicos ($T$, $\varepsilon_{\text{tot}}$, impulsos de cavitación, $\Omega\Delta t$).
6. **Corregir $F_{\text{rad}}$ ($H/6$, flujo normalizado) y acoplar a térmica/desgaste**, más **curva del sistema hidráulico** $H_{\text{sys}}(Q)$ y restricciones operativas ($Q \ge Q_{\text{req}}$, $Q \ge Q_{\text{MCSF}}$, $P_{\text{lub}} \in [30, 50]\text{ psi}$).
7. **Exponer API `reset() / step(u_k)`** y suavizar bisagras `max(0, ...)` (softplus) si se usa SQP en Fase 5.

### Prioridad 3 — Robustez Sim-to-Real y Validación Científica
8. **División cronológica estricta** en calibración/validación (p. ej. Días 1–40 ID, Días 41–60 prueba fuera de muestra) y ventanas contiguas sin *wrap* circular ni promedio de bordes ON/OFF.
9. **Incorporar `T_casing_c` (`TI_420942`)** al LPTN para elevar el $R^2$ térmico en régimen ON, añadir cuantización de 0,556 °C en RTDs y un escenario OOD de falla de sensores.

---

## 5. Registro de Resolución de Parches (Actualización `v2.1` — Verificada)

Todos los hallazgos de **Prioridad 1** y **Prioridad 2** fueron implementados y verificados en [config.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/config.py), [simulator.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/simulator.py), [validate_sim_to_real.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/validate_sim_to_real.py) y [generate_dataset.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim/generate_dataset.py):

| Hallazgo | Estado en `v2.1` | Evidencia de Verificación |
| :--- | :---: | :--- |
| **C1** (Cinemática cavitación + SNR ráfagas) | **RESUELTO** | 12 modos de cavitación (430–1.020 Hz) resueltos vía función de transferencia Jeffcott: residuo EDO $\le 2{,}54\times 10^{-10}\text{ N}$; ruido de sonda Bently (`x_meas_m`, `y_meas_m`) en todas las ráfagas. |
| **C3** (Anisotropía X/Y + bug ruido colineal) | **RESUELTO** | $K_y/K_x = 0{,}945 \Rightarrow Y/X = \mathbf{1{,}149}$ (vs. $1{,}154$ real en MB9); ruido independiente por canal X y Y. |
| **H3-Elec** (Colisión 2X CAT + falta BPF 6X) | **RESUELTO** | Añadidos fondo 2X acoplado a torque (`ENGINE_2X_FORCE_PER_NM`) y armónico 6X BPF (~386 Hz) escalado fuera del BEP. |
| **H4-Elec** (Contrato `.npz` AC/DC + metadata) | **RESUELTO** | Exportados `x_dyn_m` (AC), `x_m` (DC+AC), `x_meas_m` (ruido sonda), `fx_n/fy_n` y vector `meta` (`omega, kx, ky, cx, cy, ...`). |
| **H1-Ctrl** (Atajo `anom_stress` en Archard) | **RESUELTO** | Eliminado `anom_stress`; desgaste 100% físico por $(T, \varepsilon_{\text{tot}}, \sigma_{a,\text{cav}}, \Omega)$ con bisagras `softplus` suaves para SQP. |
| **H2/H3-Ctrl** (Curva sistema $H_{\text{sys}}(Q)$ + $F_{\text{rad}}$ $H/6$ + API) | **RESUELTO** | $F_{\text{rad}}$ escalado por etapa ($H/6$) acoplado a $\varepsilon_{\text{tot}}$; añadidos `solve_system_operating_point()` y API stateful `reset() / step()`. |
| **C4 / M2 / M3** (Splits disjuntos + RTD + remuestreo) | **RESUELTO** | Ventanas MB9 cronológicamente disjuntas (`d0_36` Train, `d36_48` Val, `d48_60` Test), remuestreo por mediana, holdout Días 41–60 ($R^2 = 0{,}974\text{ DE} / 0{,}977\text{ NDE}$, $P_d$ MAPE $2{,}81\%$) y cuantización RTD de $0{,}556^\circ\text{C}$. |
