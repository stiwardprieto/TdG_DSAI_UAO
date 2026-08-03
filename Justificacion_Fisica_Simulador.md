# Consistencia Física y Justificación Metodológica del Simulador Multifísico (Fase 1)

Este documento detalla la fundamentación científica, la consistencia física y la justificación metodológica de cada módulo del simulador implementado en [simular_datos.py](file:///C:/Users/ASUS/Documents/Anteproyecto/simular_datos.py). La simulación de este entorno es el núcleo de la **Fase 1 (Modelado Dinámico y Simulación)** y establece las bases de datos ("dataset dorado") necesarias para entrenar y validar los modelos predictivos y prescriptivos basados en **PINN (Physics-Informed Neural Networks)** y **LNN (Liquid Neural Networks)**.

---

## 1. Desglose de Módulos: Consistencia Física y Requisitos del Anteproyecto

El simulador no es un mero generador estocástico; acopla cuatro campos físicos (eléctrico, fluidodinámico, térmico y rotodinámico) mediante ecuaciones constitutivas y leyes de conservación.

```
+-------------------------------------------------------------+
|                     MÓDULO ELÉCTRICO                        |
|   Tensión (V) + Carga (Torque τ) ---> Corriente I           |
|   Pérdidas Joule en Stator: P_loss = 3 * R_s * I^2          |
+------------------------------+------------------------------+
                               | (Conducción Térmica)
                               v
+-------------------------------------------------------------+
|                     MÓDULO FLUIDODINÁMICO                   |
|   Presión Lubricante (P) ---> Flujo Q_lub = K * sqrt(P)    |
|   Pérdidas de Presión (Obstrucciones) ---> Fallo Térmico     |
+------------------------------+------------------------------+
                               | (Capacidad de Enfriamiento)
                               v
+-------------------------------------------------------------+
|                     MÓDULO TÉRMICO (LPTN)                   |
|   Balance Calor cojinete:                                   |
|   M*c*dT/dt = Friction_Heat + Motor_Heat - Cooling          |
|   Viscosidad Lubricante: μ(T) = μ0 * exp(-β*(T-T0))         |
+------------------------------+------------------------------+
                               | (Degradación de Viscosidad)
                               v
+-------------------------------------------------------------+
|                     MÓDULO ROTODINÁMICO                     |
|   Rigidez: k(T) = k0*(μ/μ0)^0.6 | Amortig: c(T) = c0*(μ/μ0)^0.8|
|   Vibración (Jeffcott): R = e*Ω^2 / sqrt((k/m-Ω^2)^2 + ...) |
|   Órbita-Fricción: E_fric = E_base / sqrt(1 - (R/c_clear)^2)|
+-------------------------------------------------------------+
```

### 1.1. Módulo Eléctrico (Corriente y Pérdidas Joule)
* **Ecuación física:** 
  $$I(t) = \sqrt{I_{\text{vacío}}^2 + K_{\text{load}} \left( \frac{\tau(t)}{V(t)} \right)^2}$$
  $$P_{\text{loss, elec}}(t) = 3 \cdot R_s \cdot I(t)^2$$
* **Consistencia Física:** En un motor de inducción real, la corriente eléctrica ($I$) no es constante; responde al torque mecánico resistente ($\tau$) y varía inversamente con la tensión de red ($V$) para mantener el balance de potencia activa. Las pérdidas eléctricas disipan calor en los devanados del estator según la ley de Joule ($P_{\text{loss}}$).
* **Justificación para el Anteproyecto:** Cumple el requisito de proveer variables de entrada de voltaje y corriente. Además, vincula el módulo eléctrico con el térmico: las pérdidas en el cobre del estator conducen calor directo hacia el cojinete del lado acoplamiento ($T_{\text{couple}}$), reproduciendo un patrón real donde el cojinete del acople suele operar más caliente que el libre debido a la vecindad con el devanado del estator.

### 1.2. Módulo Fluidodinámico (Presión a Flujo de Refrigerante)
* **Ecuación física:**
  $$Q_{\text{lub}}(t) = K_{\text{flow}} \cdot \sqrt{P(t)}$$
  $$\dot{m}_{\text{oil}} = \rho_{\text{oil}} \cdot Q_{\text{lub}}$$
* **Consistencia Física:** Basado en el teorema de Bernoulli para flujo a través de orificios/toberas de lubricación, el caudal volumétrico ($Q_{\text{lub}}$) es proporcional a la raíz cuadrada de la presión manométrica de suministro ($P$). La masa de aceite que circula por segundo transporta calor fuera del cojinete según el flujo de calor convectivo:
  $$Q_{\text{oil}} = \dot{m}_{\text{oil}} \cdot c_p \cdot (T - T_{\text{in}})$$
* **Justificación para el Anteproyecto:** Justifica la variable de entrada de **presión**. En la práctica de PdM, una anomalía de lubricación (como obstrucción de filtros o fuga) se manifiesta como una caída de presión, lo cual reduce el caudal y deteriora la refrigeración del activo, provocando un fallo térmico en cadena.

### 1.3. Módulo Térmico y de Viscosidad (LPTN - Lumped Parameter Thermal Network)
* **Ecuación física:**
  $$M \cdot c_p \cdot \frac{dT}{dt} = E_{\text{fric}}(T, \Omega) + E_{\text{conduct}}(I) - Q_{\text{conv}}(T) - Q_{\text{oil}}(T, Q_{\text{lub}})$$
  $$\mu(T) = \mu_0 \cdot e^{-\beta(T - T_0)}$$
* **Consistencia Física:** Sigue la ley de conservación de energía (termodinámica). La temperatura del cojinete ($T$) responde en estado transitorio al balance entre las fuentes de calor (fricción viscosa interna y conducción eléctrica desde el motor) y los mecanismos de enfriamiento (convección con el aire ambiente y remoción de calor por el flujo forzado de aceite). La viscosidad dinámica ($\mu$) cae de forma exponencial con la temperatura de acuerdo a la ley de Reynolds.
* **Justificación para el Anteproyecto:** Es clave para la regularización de la **PINN** en la Fase 3. La PINN utilizará este residuo térmico en su función de pérdida para aprender a predecir la temperatura respetando el principio de conservación de la energía, evitando predicciones térmicamente imposibles.

### 1.4. Módulo Rotodinámico (Modelo de Jeffcott y Fricción Órbita-Cojinete)
* **Ecuación física:**
  $$k(T) = k_0 \cdot \left( \frac{\mu(T)}{\mu_0} \right)^{0.6}, \quad c(T) = c_0 \cdot \left( \frac{\mu(T)}{\mu_0} \right)^{0.8}$$
  $$R = \frac{e(W) \cdot \Omega^2}{\sqrt{(k(T)/m_r - \Omega^2)^2 + (c(T) \cdot \Omega / m_r)^2}}$$
  $$E_{\text{fric}}(T, \Omega, R) = \frac{K_{\text{fric}} \cdot \mu(T) \cdot \Omega^2}{\sqrt{1 - \left( \frac{R}{c_{\text{clearance}}} \right)^2}}$$
* **Consistencia Física:** En cojinetes hidrodinámicos, la rigidez y el amortiguamiento de la película de fluido dependen fuertemente de la viscosidad del lubricante. El modelo de Jeffcott predice la amplitud de vibración (órbita $R$) de un rotor con excentricidad $e$ sometido a fuerzas de desbalance. A su vez, a medida que el eje describe una órbita mayor (se acerca a la holgura del cojinete $c_{\text{clearance}}$), la velocidad de cizalladura en el aceite aumenta, lo que eleva drásticamente la fricción viscosa ($E_{\text{fric}}$) por la excentricidad dinámica ($\epsilon = R / c_{\text{clearance}}$).
* **Justificación para el Anteproyecto:** Este es el **acoplamiento termo-mecánico principal** que solicitó el director. Justifica matemáticamente por qué la PINN puede fusionar las señales de vibración y temperatura: la vibración depende de la rigidez/amortiguamiento (que varían con la viscosidad-temperatura), y la temperatura del cojinete depende de la fricción viscosa (que se dispara según el tamaño de la órbita de vibración).

### 1.5. Módulo de Desgaste Dinámico y Mantenimiento (Prognosis y Prescripción)
* **Ecuación física:**
  $$\frac{dW}{dt} = \left[ K_{\text{base}} + K_{\text{temp}} \cdot (T - T_{\text{umbral}}) + K_{\text{vib}} \cdot \left(\frac{R}{c_{\text{clearance}}}\right) + K_{\text{anom}} \cdot (\text{severidad}) \right] \cdot \left( \frac{\Omega}{\Omega_0} \right)$$
  $$\text{RUL}(t) = 100 \cdot \left( 1.0 - \frac{W(t)}{W_{\text{límite}}} \right)$$
* **Consistencia Física:** El desgaste mecánico acumulado ($W$) progresa según la fatiga cíclica (proporcional a las RPM $\Omega$), el estrés térmico (temperatura excesiva debilita el metal y adelgaza la película hidrodinámica) y el estrés vibracional mecánico. La vida útil remanente (RUL) decrece de forma consistente con este desgaste. Una parada correctiva resetea el rodamiento a nuevo ($W=0.0$), y una preventiva limpia el desgaste superficial y mejora las condiciones de operación ($W=0.01$).
* **Justificación para el Anteproyecto:** Es indispensable para la **Fase 5 (Módulo Prescriptivo)**. Sin un desgaste y una RUL dinámicos que dependan de las acciones tomadas y del estado de las anomalías, sería imposible evaluar la métrica **$\Delta\text{RUL}$** recomendada por el director. El optimizador restringido (SQP/PSO) usará este modelo para buscar las RPM, presiones y flujos óptimos que aplanen la pendiente de acumulación de desgaste.

---

## 2. Cumplimiento de las Actividades de la Fase 1 del Anteproyecto

El script de simulación responde con exactitud al plan de trabajo aprobado en el diseño metodológico:

| Actividad Planificada (Fase 1) | Implementación Concreta en el Código |
| :--- | :--- |
| **A1.1: Formulación de las ecuaciones diferenciales del rotor acopladas.** | Se codificó la ecuación del rotor de Jeffcott a dos extremos (eje libre y acople) acoplado a la termodinámica del lubricante. |
| **A1.2: Modelado térmico por conducción y convección en cojinetes.** | Se implementó el balance térmico LPTN (convección ambiental, conducción del estator y refrigeración forzada por flujo de aceite). |
| **A1.3: Definición e inyección matemática de variables exógenas.** | El script genera perfiles con ruido de Voltaje, RPM, Torque, Presión y Temperatura de Entrada/Ambiente con ciclos diarios reales. |
| **A1.4: Simulación de modos de fallo comunes.** | Se inyectan desbalances variables, caídas de presión de aceite (fallo lubricación), desalineaciones y sags/overloads eléctricos. |
| **A1.5: Inyección de ruido que simule entornos reales.** | Se inyecta **ruido de proceso** (fluctuaciones estocásticas de temperatura y carga) y **ruido de medición** (errores típicos de termocuplas y acelerómetros). |
| **A1.6: Validación de coherencia física en las señales.** | El script genera de forma automática la gráfica de validación [validacion_fisica.png](file:///C:/Users/ASUS/Documents/Anteproyecto/validacion_fisica.png) para auditar visualmente que la termodinámica y vibración concuerdan. |
