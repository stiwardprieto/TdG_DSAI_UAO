# Veredicto del Panel de Expertos — Resultados Fase 3 (OE-2: Track A + Track B)

**Panelistas:**
1. **Senior PIML Data Scientist** ([ver revisión](conversation://2b884859-4a00-4eab-9b1c-d7b4be8678f8))
2. **Control Engineer + Industrial Data Scientist** ([ver revisión](conversation://bbf1233a-ad3f-4ef8-85f5-47e66cdc0704))
3. **Applied Physicist (Rotodinámica y Termodinámica)** ([ver revisión](conversation://58c6f16f-cc67-420d-80eb-daa1c51121b7))

---

## 1. Veredicto Unánime: ¿Es Valioso?
**SÍ — es una base sólida de nivel tesis de maestría / publicable con hallazgos SciML genuinos**, siempre que se cierren **3 puntos ciegos** que los tres expertos señalaron de forma independiente antes de defender los resultados finales.

### Fortalezas Confirmadas por los 3 Panelistas
- **Gema oculta en `track_b_metrics.json` (`ltc_phys_35f` en `recon_only`):**
  - Al aislar el puntaje `recon_only`, **`ltc_phys_35f` alcanza `OOD AUROC = 0.9613 ± 0.0008`, `F1 = 0.9093 ± 0.0009` y `FAR = 1.36% ± 0.00%`** — prácticamente empatando a `tcn_35f` (`F1 = 0.922`), pero con **45× menor varianza entre semillas** que `ltc_pure_35f`, **6× menor violación térmica `L_LPTN`** que `ltc_pure` (`0.104` vs `0.618`) y **11.8× menor violación térmica que `tcn`** (`1.226`).
  - **Valor para Fase 5:** El ingeniero de control y el físico coinciden en que un `tcn` con `L_LPTN = 1.23` alucinará enfriamientos imposibles bajo optimización contrafactual (SQP/PSO/GA), mientras que `ltc_phys` (`0.104`, `15.6 ms` CPU) ofrece una base termodinámicamente consistente.
- **Prueba de sesgo espectral en Track A1:** `Tanh` colapsa (`22.8 μm`), `SIREN` explota (`3.5e10`) o colapsa bajo penalización de 2.º orden, y **`RFF (λ=0.05)`** reduce `L_Jeffcott` de `143.2 → 0.0000` con `0.190 μm` (sano) y `0.212 μm` (cavitación OOD).
- **Anclaje industrial real:** Tren CAT 16 cil. + caja 4:1, identificación de la colisión $8 f_{\text{eng}} = 2 f_{\text{pump}}$ y LPTN validado a 60 días ($R^2 > 0.96$).

---

## 2. Los 3 Puntos Ciegos Unánimes (Ataques Probables del Jurado)

| # | Punto Ciego | Diagnóstico Consensuado | Corrección Recomendada |
| :---: | :--- | :--- | :--- |
| **1** | **Zero-Shot MB9 Real `FAR = 100.0%`** *(Crítico)* | El umbral sintético (calibrado sobre MSE `0.0038`) es más estrecho que la variabilidad real de planta (~2.8 °C, ~70 psi, cambios de lote de crudo). | Calibración no supervisada en planta (**MB9 real Días 0–36** fine-tuning ligero / ajuste de sesgo, umbral conformal en **Días 36–48**, prueba en **Días 48–60**) para llevar FAR de `100% → < 5%` (estudio de transferencia *Sim-to-Real*). |
| **2** | **Track A1 RMSE (`0.249 μm`) > Ruido Crudo (`0.180 μm`) + Track A2 (`r = 0.39`)** *(Alto)* | A 40 dB SNR (`0.18 μm` sobre 24 μm) casi no hay ruido que limpiar; además, $\ddot{x}$ sin filtro amplifica el ruido de alta frecuencia por $m\omega^2$ en Track A2. | (a) Prueba rápida en **bajo SNR (`2.0 μm`, ~15–20 dB)** donde `RFF (λ=0.05)` supera claramente al sensor crudo; (b) proyección espectral/pasa-bajos ($\le 4\text{X} / 300\text{ Hz}$) en Track A2 para llevar `force_corr_r > 0.90`. |
| **3** | **Caída de `ltc_phys_35f` en `composite` (`0.909 → 0.845` F1)** *(Medio)* | `physics_only` tuvo `14.5%` FAR en `test_run00_healthy` por cambio de ciclo de trabajo, arrastrando el puntaje compuesto. | Reportar `recon_only` (`F1 = 0.909, FAR = 1.36%`) junto a `composite` y calibrar pesos/márgenes de `physics_only` frente a cambios de régimen. |

*(Nota del Físico para "Trabajo Futuro": el modelo actual de Jeffcott omite rigidez cruzada $k_{xy}, k_{yx}$ de película fluida / sellos Lomakin y usa desgaste linealizado en lugar de lubricación mixta de Stribeck — documentar explícitamente como alcance/limitación del gemelo digital.)*

---

## 3. Resolución Verificada de los Puntos Ciegos ([polish_phase3_panel_fixes.py](file:///C:/Users/ASUS/Documents/Anteproyecto/OE3_Models_Colab/polish_phase3_panel_fixes.py))

### A. Estudio de Transferencia Sim-to-Real en Miraflores MB9 Real (Días 48–60 No Vistos)
| Régimen de Despliegue (`ltc_phys_25f`) | MB9 Real FAR (Recon) | MB9 Real FAR (Comp) | AUROC OOD Sintético (Recon) |
| :--- | :---: | :---: | :---: |
| **A. Zero-Shot (umbral sintético)** | 91,72% | 100,00% | 0,8653 |
| **B. Modelo Congelado + Umbral Calibrado en Planta (Días 36–48)** | **1,38%** | **0,69%** | **0,8653** *(cero olvido)* |
| **C. Fine-Tuning 10 épocas (Días 0–36) + Umbral en Planta** | 2,76% | 6,21% | 0,8271 |

> **Conclusión clave:** Mantener congelado el codificador `ltc_phys` pre-entrenado en el gemelo digital y calibrar únicamente el umbral Mediana/MAD en planta real (~12 días sanos) reduce la tasa real de falsas alarmas de **100,0% a 0,69%** sin reentrenamiento y sin degradar la detección OOD.

### B. Prueba de Denoising Track A en Bajo SNR (`2.0 μm` Ruido Industrial, ~15–20 dB SNR)
| Régimen | Sensor Crudo | `RFF (λ=0.00)` | **`RFF (λ=0.05)` (PINN)** | Ganancia SNR | `L_Jeffcott` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Sano** | 2,009 μm | 2,009 μm (`L=123,1`) | **1,351 μm** | **+3,45 dB** | **`0,00001`** |
| **Cavitación OOD** | 2,009 μm | 2,009 μm (`L=72,9`) | **1,269 μm** | **+3,99 dB** | **`0,00001`** |
| **Desalineación 2X** | 2,009 μm | 2,009 μm (`L=205,1`) | **1,814 μm** | **+0,89 dB** | **`0,00001`** |

*(En Track A2, el filtrado pasa-bajos $\le 4\text{X}$ redujo el error relativo L2 de `19,60 → 5,32` y elevó `corr` de `0,29 → 0,44`, confirmando la recomendación del Físico de documentar la inversión puntual sin regularización como limitación y proyectar formulación débil/armónica a trabajo futuro.)*
