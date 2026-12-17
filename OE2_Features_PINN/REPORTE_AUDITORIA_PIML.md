# Auditoría Senior de Ciencia de Datos y Physics-Informed ML (Pre-Fase 3 / Colab GPU)

**Auditor:** Senior Data Scientist & Investigador SciML (PINNs, LNNs/LTCs, PHM/RUL — [ver transcripción](conversation://2b884859-4a00-4eab-9b1c-d7b4be8678f8))  
**Veredicto Ejecutivo:** **CONDITIONAL GO** — Aplicar 4 correcciones puntuales antes de lanzar el entrenamiento en Google Colab GPU para evitar explosión de gradientes, sesgo espectral, saturación de compuertas LTC/LSTM e invalidez de métricas AUROC/FAR.

---

## 1. Fortalezas Metodológicas Confirmadas
- **Splits cronológicos sin fuga de datos:** ventanas contiguas disjuntas sobre MB9 (`d0_36`, `d36_48`, `d48_60`), ventanas deslizantes aisladas por `run_name` y ajustes (`RobustScaler` y línea base CAT 2X) estrictamente sobre `train`.
- **Ingeniería espectral con dominio físico:** detrending AC, ventana Hann con corrección de amplitud, seguimiento síncrono de órdenes (`1X`, `2X`, `6X BPF`), banda de cavitación excluyendo BPF y residuo 2X normalizado por torque.
- **Cinemática exacta micro (v2.1):** residuo de Jeffcott `3.99e-15` incluso bajo cavitación severa, con ruido realista de sonda Bently en todas las ráfagas.
- **Trazabilidad simbólica $\to$ diferenciable:** `SymPy` (`FORMULACION_PERDIDA_FISICA.md`) conectado directamente a `HybridPhysicsLoss`.

---

## 2. Riesgos y Brechas Críticas (Pre-Fase 3)

| ID | Severidad | Hallazgo | Ubicación |
| :--- | :---: | :--- | :--- |
| **H1** | **ALTA** | **Escala de salida PINN, explosión de gradientes (`1.48e8`), sesgo espectral y aliasing:** `jeffcott_residual_autograd` diferencia metros crudos respecto a segundos crudos (disparidad $10^6\text{–}10^8$); un MLP `Tanh` estándar colapsa por sesgo espectral en 64–1.020 Hz (se requiere RFF o SIREN); y `np.linspace` en `MicroPINNDataset` introduce *aliasing* sobre 2X/6X/cavitación. | `physics_loss.py:89-116`; `colab_dataset_loader.py:61-66` |
| **H2** | **ALTA** | **Contradicción AC/DC en el forzamiento PINN:** `x_meas_m` es puramente AC (media cero), mientras que `fx_n/fy_n` incluyen las fuerzas estáticas DC (`+f_radial_n`, `-m*g`), generando una contradicción de 40–60 μm entre pérdida de datos y pérdida física. | `simulator.py:262-263, 304-307`; `colab_dataset_loader.py:48-81` |
| **H3** | **ALTA** | **Explosión de `RobustScaler` en variables con ceros / OFF:** `hydro_eff_proxy` salta a **`-188σ`** en cada parada (`pump_on == 0`); `spec_2x_residual_um` alcanza **`+150σ` a `+550σ`** en desalineación; `spec_cav_band_um` salta a **`+60σ` a `+600σ`** en OOD; `pump_on` se escaló a `{0, -1}`. | `spectral_features.py:216-224`; `scaler_stats.json` |
| **H4** | **ALTA** | **Sin corridas sanas en Val/Test y rango RUL truncado:** Val y Test tienen **0 corridas sanas** (impide calibrar umbral de anomalía y calcular FAR/AUROC); ninguna corrida baja de `63.58%` RUL. | `dataset_summary.csv`; `generate_dataset.py:91-105` |
| **H5** | **ALTA** | **Rigidez y transiciones en `L_LPTN` + `q_mis` omitido:** `lptn_thermal_residual` aplica trapecio de 1 paso ($\Delta t/\tau_{\text{on}} \approx 1.18$) sobre saltos `pump_on` 0↔1 sin enmascarar; además omite `q_mis` (correcto si LTC-AE se entrena **solo en sanos**, pero conflictivo si se entrena en fallas). | `physics_loss.py:119-158` |
| **M1** | **MEDIA** | **Arrastre de espectro obsoleto en reinicios OFF→ON:** los primeros 1–5 pasos tras un arranque heredan características espectrales del ciclo ON anterior. | `spectral_features.py:134-139` |
| **M2–M4** | **MEDIA** | `eps_orbit_tot` no es observable en planta real (requiere proxy observable para *zero-shot* MB9); `dynamic_balance` cambia pesos entre `train` y `eval`; `self._cache` de `NpzFile` no es seguro para `num_workers > 0`. | `colab_dataset_loader.py:26, 109`; `physics_loss.py:191-207` |
| **L1** | **BAJA** | Typo de unidades en LaTeX simbólico (`Omega_0 / rpm` $\to$ `N_0 / N`). | `symbolic_residuals.py:65` |

---

## 3. Lista de Correcciones Obligatorias Pre-Fase 3

1. **Coordenadas adimensionales + AC/DC consistente + sub-ventanas contiguas (`physics_loss.py`, `colab_dataset_loader.py`):**
   - Formular `jeffcott_residual_autograd` en $\hat{x}(\tau) = x/c_{\text{clear}}$, $\tau = \Omega_0 t$ (todos los coeficientes $\mathcal{O}(1)$).
   - Separar claramente forzamiento AC (`fx_dyn_n, fy_dyn_n`) para entrenamiento sobre `x_meas_m`.
   - Reemplazar `np.linspace` por sub-ventanas contiguas (p. ej. 256–512 muestras consecutivas a 2.560 Hz) y hacer el loader seguro para `num_workers > 0`.
2. **Escalado robusto estable y corrección de reinicios (`spectral_features.py`):**
   - Aplicar `log1p` a variables espectrales/vibracionales asimétricas antes de escalar; dejar `pump_on` en `{0, 1}`; ajustar `RobustScaler` solo en `pump_on == 1` para variables ON-only, fijar OFF a `0.0` y aplicar recorte suave (`[-10, 10]`).
   - Alinear `merge_asof` por segmento ON contiguo (`by="on_seg_id"`).
3. **Estabilidad de `L_LPTN` y balanceo (`physics_loss.py`, `symbolic_residuals.py`):**
   - Enmascarar transiciones `pump_on` 0↔1 y usar residuo exponencial exacto de 1 paso en `lptn_thermal_residual`.
   - Usar pesos estáticos consistentes entre `train` y `val` (desactivar `dynamic_balance` por defecto) y corregir `N_0 / N` en `symbolic_residuals.py`.
4. **Completar splits Val/Test con corridas sanas (`generate_dataset.py`):**
   - Añadir `val_run00_healthy` (MB9 Días 36–48) y `test_run00_healthy` (MB9 Días 48–60) para calibrar umbrales, FAR y AUROC, más una tabla **zero-shot real MB9 (Días 48–60)** para evaluación en planta real.

---

## 4. Protocolo Experimental Recomendado para Fase 3 (Colab GPU)
- **Track A (Micro-PINN 2.560 Hz):** Denoising e identificación inversa de parámetros/fuerzas con ablación de sesgo espectral (**Vanilla Tanh MLP vs. Random Fourier Features MLP vs. SIREN**) y ablación física ($\lambda_{\text{mech}} = 0$ vs. $> 0$).
- **Track B (Macro LTC-AE / LNN 10 min):** Detección de anomalías no supervisada regularizada por física entrenada **estrictamente en operación sana** (donde `q_mis = 0` hace exacto a `L_LPTN`), comparando **MLP-AE, LSTM-AE, 1D-TCN-AE, LTC-AE puro y Physics-Regularized LTC-AE** en 3–5 semillas con AUROC, AUPRC, F1, FAR en **MB9 real zero-shot (Días 48–60)**, tiempo de anticipación y residuos físicos.
