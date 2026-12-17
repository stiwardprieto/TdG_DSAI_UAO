# Cómo Funciona Nuestro Simulador Multifísico y Por Qué Es Físicamente Consistente

**Propósito:** Guía técnica y defensa metodológica de [OE1_Sim](file:///C:/Users/ASUS/Documents/Anteproyecto/OE1_Sim) (v2, calibrado con Miraflores MB9) sustentada en normas internacionales de maquinaria rotativa (API 610, API 670, ISO 20816-3) y literatura científica de referencia.

---

## 1. ¿Cómo ocurre paso a paso la simulación?

El simulador no genera "números aleatorios con tendencias"; resuelve en cada instante de tiempo un **sistema acoplado de dos escalas temporales** (co-simulación *Macro* + *Micro*) que imita cómo responde físicamente la bomba multietapa Sulzer Bingham 8x10x13B MSD de Miraflores:

```mermaid
flowchart LR
    A["1. Frontera Operativa<br/>ON/OFF, Q(t), Ω(t), Ps(t), Toil_in(t)"] --> B["2. Hidráulica Sulzer<br/>H(Q,Ω), ΔP, F_radial, Cavitación"]
    B --> C["3. Tren de Potencia<br/>CAT + Caja 4:1 -> τ(Q,Ω), P_eje"]
    B --> D["4. Rotodinámica 2D Jeffcott<br/>Ráfaga 1s @ 2560 Hz (x,y,v,a)"]
    E["5. Red Térmica LPTN DE/NDE<br/>EDO sub-pasada <= 60s -> T(t)"] -->|"μ(T) -> k(T), c(T)"| D
    D -->|"Órbita ε = R_rms / c"| E
    D --> F["6. Desgaste Archard<br/>W(t) -> RUL(t)"]
    E -->|"Sobretemp > 88°C"| F
```

1. **Entrada (Condiciones de frontera reales perturbadas):** Cada paso macro ($\Delta t = 10\text{ min}$) recibe el estado `ON/OFF`, velocidad del eje $\Omega(t)$, caudal $Q(t)$, presión de succión $P_s(t)$ y temperatura de entrada del aceite $T_{\text{oil,in}}(t)$. En 7 de las 10 corridas, estas trayectorias provienen de ventanas desplazadas y perturbadas de los 60 días reales de MB9, conservando arranques en frío, paradas y cambios de carga reales sin copiar datos crudos de planta.
2. **Hidráulica y Tren de Potencia:** A partir de $(Q, \Omega)$ se calcula la altura manométrica $H$ mediante las **leyes de afinidad** sobre la curva de fábrica Sulzer No. 57060, la presión de descarga $P_d = P_s + \Delta P$, el empuje radial $F_{\text{radial}}$ por desviación respecto al BEP, la severidad de cavitación ($NPSH_a < NPSH_r$ o recirculación $Q < Q_{\text{MCSF}}$), el torque al eje $\tau$ y la potencia transmitida por el motor CAT y su caja multiplicadora 4:1.
3. **Acoplamiento Termo-Mecánico (el corazón de la PINN):**
   - La temperatura actual del cojinete $T$ determina la viscosidad del aceite ISO VG 46 mediante la ley exponencial de Reynolds: $\mu(T) = \mu_0 e^{-\beta(T - T_0)}$.
   - Esa viscosidad modifica instantáneamente la rigidez $k(T, W)$ y el amortiguamiento $c(T)$ de la película de aceite.
   - Con esos $(k, c)$ y las fuerzas dinámicas activas (desbalance $1\times$, desalineación $2\times$, empuje radial y choques de cavitación), el módulo micro resuelve de forma analítica exacta la órbita 2D de Jeffcott a $2.560\text{ Hz}$ durante $1\text{ s}$.
   - La amplitud orbital resultante ($\varepsilon = R_{\text{rms}}/c$) entra de vuelta en la ecuación térmica LPTN aumentando la disipación por fricción viscosa, cerrando el **lazo de retroalimentación termo-mecánico** (más vibración $\rightarrow$ más calor $\rightarrow$ menor viscosidad $\rightarrow$ menor rigidez $\rightarrow$ aún más vibración).
4. **Degradación y RUL:** Finalmente, la ley de Archard acumula desgaste irreversible $W(t)$ acelerado por sobretemperatura ($T > 88^\circ\text{C}$), excentricidad orbital excesiva y severidad de falla, proyectando el $\text{RUL}(t)$.

---

## 2. ¿Por qué podemos afirmar que el simulador es consistente? (Evidencia Científica y Normativa)

Podemos sostener la consistencia del simulador sobre **cinco pilares verificables**:

### Pilar 1: Consistencia Termodinámica y Normativa Industrial (API 670 / ISO VG 46)
- En cojinetes hidrodinámicos de metal *Babbitt* lubricados con aceite ISO VG 46, la literatura y la práctica industrial bajo **API 670** (*Machinery Protection Systems*) establecen que la temperatura normal de metal en operación continua se sitúa entre **65 °C y 80 °C**, con alarmas típicas alrededor de **90 °C** (10–15 °C sobre el régimen estable) y disparos (*trip*) en **100 °C** antes de que el Babbitt pierda resistencia a compresión (>110–120 °C).
- Nuestro simulador calibrado reproduce exactamente este régimen: en operación sana, el cojinete DE/acople estabiliza en **~81 °C** y el NDE/libre en **~75 °C** (MAE de **1,37 °C** y **1,05 °C** frente a MB9), y fija el umbral de desgaste acelerado en **88 °C**.
- **Consistencia numérica:** Al integrar la EDO térmica mediante sub-pasos exponenciales ($\Delta t_{\text{sub}} \le 60\text{ s}$), la solución es incondicionalmente estable y libre de sobreimpulsos en arranques en frío, alcanzando **$R^2 = 0{,}9649$ (DE)** y **$R^2 = 0{,}9683$ (NDE)** en simulación de **lazo abierto durante 60 días completos** (~56 arranques/paradas).

### Pilar 2: Consistencia Rotodinámica y de Severidad Vibracional (ISO 20816-3)
- Bajo **ISO 20816-3 (Anexo B)** (que reemplaza a ISO 7919-3 para vibración relativa de eje en cojinetes de película fluida), el límite entre **Zona A ("Bueno")** y **Zona B ("Aceptable")** viene dado por:
  $$S_{\text{pk-pk, A/B}} = \frac{4800}{\sqrt{n}}$$
  A la velocidad operativa real de MB9 ($n = 3.856\text{ RPM}$), esto equivale a **$77{,}3\text{ }\mu\text{m pk-pk}$** (acotado además por el Anexo C a $0{,}4 \times \text{holgura diametral} = 0{,}4 \times 180 = 72\text{ }\mu\text{m pk-pk}$).
- Nuestra línea base sana calibrada ($e_0 = 3{,}91\text{ }\mu\text{m}$) genera **$24{,}4\text{ }\mu\text{m pk-pk}$** (vs. **$23{,}6\text{ }\mu\text{m pk-pk}$** real en las sondas Bently Nevada `VI_420922A/B`), ubicándose limpiamente en el tercio inferior de Zona A. Al inyectar desbalance severo ($1\times$) o desalineación ($2\times$), la órbita crece hacia Zona B/C de forma físicamente proporcional.
- Además, al resolver el modelo de Jeffcott de forma analítica exacta, cada ráfaga micro satisface la EDO $m\ddot{x} + c\dot{x} + kx = F_x(t)$ con residuo $< 10^{-10}$, lo que garantiza que la **PINN** (Raissi et al., 2019) evalúe derivadas cinemáticamente exactas sin artefactos de truncamiento.

### Pilar 3: Consistencia Hidráulica y de Cavitación (Gülich / API 610)
- Como documenta **Gülich** (*Centrifugal Pumps*, Springer), la fuerza radial hidráulica obedece $F_r = K_r D_2 b_2 \rho g H$, alcanzando su mínimo en el BEP y creciendo parabólicamente al alejarse de este; además, operar por debajo del flujo mínimo continuo estable (**MCSF**, $1.425\text{ GPM}$) induce **recirculación interna** y fuerzas estocásticas de impacto por cavitación que aceleran la fatiga del rotor.
- Al conservar el polinomio certificado de Sulzer (Curva No. 57060) escalado solo un 1,2% para MB9, el simulador mantiene un **MAPE de 2,84%** en presión de descarga sobre datos reales **sin perder validez física** al extrapolar hacia $Q \to 0$ o cavitación en los escenarios OOD.

### Pilar 4: Consistencia Energética y de Tren de Potencia
- En MB9 real, la potencia medida (`JI_420901`, mediana 3.591 HP) coincide en un **99,4%** con el producto mecánico $\tau \cdot \omega$ del torquímetro (`MI_420901` $\times$ `SI_420916`), y la relación de caja multiplicadora es exactamente $4{,}0012:1$. Al reemplazar el motor eléctrico supuesto por este acoplamiento mecánico real, el modelo de torque y potencia al eje alcanza un **MAPE de 5,86%–5,88%** sobre 55.738 minutos de operación real.

### Pilar 5: Consistencia Metodológica para PHM, PINNs y LNNs
- **Sin sesgo de circularidad ni *data leakage*:** Tal como advierten **Matania et al. (2024)** sobre benchmarks clásicos como CWRU e IMS, dividir series temporales aleatoriamente provoca fuga de datos y memorización. Nuestro generador aplica **división estricta por trayectoria completa independiente** (*trajectory split*) y reserva escenarios no vistos (cavitación, falla compuesta desbalance+lubricación y estrés extremo) exclusivamente para `test_ood`.
- **Alineación con PINNs y LNNs:** El volumen generado (**48.960 pasos macro** y **6.077 ráfagas micro $\approx 15{,}6\text{ millones}$ de puntos de colocación**) cumple simultáneamente los requisitos de regularización física continua de las PINNs (**Raissi et al., 2019**) y la dinámica adaptativa de tiempo continuo de las *Liquid Time-Constant Networks* (**Hasani et al., 2021**), mientras que la ley tribológica de **Archard (1953)** proporciona una métrica cuantitativa y monotónica para evaluar $\Delta\text{RUL}$ en la Fase 5.

---

## 3. Referencias Clave que Sustentan el Simulador

1. **API Standard 610 / ISO 13709:** *Centrifugal Pumps for Petroleum, Petrochemical and Natural Gas Industries*. American Petroleum Institute.
2. **API Standard 670:** *Machinery Protection Systems* (instrumentación de sondas de proximidad, desplazamiento axial y RTDs en cojinetes Babbitt). American Petroleum Institute.
3. **ISO 20816-3:2022 (Anexos B y C):** *Mechanical vibration — Measurement and evaluation of machine vibration — Part 3: Industrial machinery with a power rating above 300 kW and speeds between 120 r/min and 30 000 r/min* (reemplaza a ISO 7919-3).
4. **Gülich, J. F. (2020).** *Centrifugal Pumps* (4th ed.). Springer-Verlag (empuje radial $K_r$, operación fuera de BEP, MCSF, recirculación interna y cavitación).
5. **Archard, J. F. (1953).** Contact and Rubbing of Flat Surfaces. *Journal of Applied Physics*, 24(8), 981–988.
6. **Raissi, M., Perdikaris, P., & Karniadakis, G. E. (2019).** Physics-informed neural networks: A deep learning framework for solving forward and inverse problems involving nonlinear partial differential equations. *Journal of Computational Physics*, 378, 686–707.
7. **Hasani, R., Lechner, M., Amini, A., Rus, D., & Grosu, R. (2021).** Liquid Time-constant Networks. *Proceedings of the AAAI Conference on Artificial Intelligence*, 35(9), 7657–7666.
8. **Matania, O., Bachar, L., Bechhoefer, E., & Bortman, J. (2024).** Systematic review of benchmarks and data leakage pitfalls in rotating machinery fault diagnosis (citado en el marco teórico del anteproyecto).
