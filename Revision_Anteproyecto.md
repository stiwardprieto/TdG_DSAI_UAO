# Reporte de Revisión y Análisis del Anteproyecto

Este documento presenta el desglose de las modificaciones aplicadas al anteproyecto en el archivo [Plantilla.tex](file:///C:/Users/ASUS/Documents/Anteproyecto/Plantilla.tex) para atender las observaciones del director. Adicionalmente, incluye un análisis metodológico y conceptual alineado con el estado del arte del Mantenimiento Predictivo (PdM) y Prescriptivo (RxM) industrial para el año 2026, utilizando Redes Neuronales Físicamente Informadas (PINN) y Redes Neuronales Líquidas (LNN).

---

## 1. Matriz de Modificaciones y Ajustes Realizados

A continuación se detallan los cambios implementados directamente en el código de [Plantilla.tex](file:///C:/Users/ASUS/Documents/Anteproyecto/Plantilla.tex):

| Recomendación del Director | Sección / Ubicación | Ajuste Realizado en el Texto | Justificación Técnica y Científica |
| :--- | :--- | :--- | :--- |
| **1. Explicar el efecto térmico en la viscosidad y su impacto en el modelo de Jeffcott ($c$ y $k$).** | **Sección 4.3 (Fusión de señales)**<br>*(Líneas ~364-376)* | Se añadieron las ecuaciones de movimiento del rotor y la explicación de cómo la viscosidad dinámica del lubricante $\mu(T)$ acopla la temperatura ($T$) con el amortiguamiento ($c$) y la rigidez ($k$). | Justifica físicamente la fusión multivariada. La PINN aprovecha la dependencia del desgaste y la fricción térmica para regularizar el comportamiento vibracional a través de un espacio latente físicamente coherente. |
| **2. Aclarar si la Fase 3 usa LNN pura o la estructura Liquid Autoencoder (LTC-AE).** | **Fase 3: Metodología**<br>*(Líneas ~453-472)* | Se especificó que la arquitectura predictiva implementará un **Autoencoder Líquido de Constante de Tiempo (LTC-AE)** para la fusión espacio-temporal de datos, y que el espacio latente estará regularizado por la PINN. | Evita ambigüedades. Un autoencoder líquido (LTC-AE) permite proyectar señales de frecuencias dispares (vibración rápida y temperatura lenta) en un espacio de baja dimensión adaptativo y continuo en el tiempo. |
| **3. Especificar los algoritmos de optimización para la Fase 5.** | **Fase 5: Metodología**<br>*(Líneas ~485-504)* | Se definieron explícitamente los algoritmos de **Programación Cuadrática Secuencial (SQP)** para optimización local rápida (basada en gradientes) y **Algoritmos Genéticos (GA) / Enjambre de Partículas (PSO)** para búsqueda global. | SQP aprovecha los gradientes analíticos de las redes (diferenciación automática), acelerando la convergencia. PSO/GA asegura encontrar el óptimo global en espacios operativos altamente no convexos con múltiples mínimos locales. |
| **4. Definir y justificar la métrica principal de validación en la Fase 5.** | **Fase 5 y Resultados Esperados**<br>*(Líneas ~485-504 y ~610-615)* | Se formalizó la métrica **Delta RUL ($\Delta\text{RUL} = \text{RUL}_{\text{contrafactual}} - \text{RUL}_{\text{base}}$)**. También se corrigió un elemento huérfano en la lista de verificación de entregables. | Cuantifica de forma directa el beneficio operativo de la prescripción. Demuestra matemáticamente cuánto se prolonga la vida útil del activo bajo la acción recomendada frente a no hacer nada. |
| **5. Alinear cada fase metodológica a un solo objetivo específico (OE).** | **Fases 1 a 5 de la Metodología**<br>*(Líneas ~407-504)* | Se modificó la redacción introductoria de cada fase para establecer un mapeo unívoco: Fase 1 $\rightarrow$ OE-1; Fase 2 $\rightarrow$ OE-2; Fase 3 $\rightarrow$ OE-2; Fase 4 $\rightarrow$ OE-3; Fase 5 $\rightarrow$ OE-4. | Garantiza rigor metodológico y consistencia en el diseño de proyectos de investigación. Evita que una fase responda a objetivos dispersos, facilitando la evaluación del proyecto. |

---

## 2. Justificación Física y Matemática del Acoplamiento Termo-Mecánico

La fusión de vibraciones mecánicas y temperatura en cojinetes no puede ser una simple concatenación estadística (data-driven pura). El calor generado por fricción viscosa en la película de lubricante disipa energía mecánica en forma de energía térmica.

### El Mecanismo de Acoplamiento

1. **Viscosidad del Lubricante vs. Temperatura ($T$):**
   La viscosidad dinámica del lubricante ($\mu$) disminuye drásticamente al aumentar la temperatura, siguiendo modelos empíricos como la ecuación de Vogel:
   $$\mu(T) = a \cdot e^{\frac{b}{T - c}}$$
   o la ley de Reynolds:
   $$\mu(T) = \mu_0 \cdot e^{-\beta(T - T_0)}$$

2. **Coeficientes del Cojinete vs. Viscosidad ($\mu$):**
   En cojinetes hidrodinámicos, la rigidez ($k$) y el amortiguamiento ($c$) son funciones directas de la viscosidad $\mu$ del fluido soporte. Al reducirse $\mu$, la capacidad de carga del cojinete se reduce, disminuyendo la rigidez de soporte y modificando la amortiguación del sistema:
   $$k(T) = f_k(\mu(T)), \quad c(T) = f_c(\mu(T))$$

3. **Ecuación Dinámica del Modelo de Jeffcott Acoplado:**
   Al incorporar esta dependencia térmica en el modelo de Jeffcott para un rotor con desbalance, las ecuaciones diferenciales del movimiento en los ejes coordenados $x$ e $y$ quedan acopladas con el campo de temperaturas:
   $$m \ddot{x} + c(T)\dot{x} + k(T)x = m e \Omega^2 \cos(\Omega t)$$
   $$m \ddot{y} + c(T)\dot{y} + k(T)y = m e \Omega^2 \sin(\Omega t) - mg$$

### Implicación para la PINN

Durante el entrenamiento de la PINN, la función de pérdida no solo minimiza el error de predicción temporal, sino que evalúa el residuo físico de las ecuaciones diferenciales anteriores:
$$\mathcal{L}_{\text{physics}} = \frac{1}{N} \sum_{i=1}^N \left\| m \ddot{\hat{x}}_i + c(\hat{T}_i)\dot{\hat{x}}_i + k(\hat{T}_i)\hat{x}_i - F_{x,i} \right\|^2$$

De esta forma, la red se ve obligada a aprender una representation latente donde los cambios de vibración mecánica y las variaciones térmicas sean físicamente consistentes. Una anomalía de temperatura (v.g. recalentamiento por falla de flujo de lubricante) alterará instantáneamente el comportamiento vibracional esperado, permitiendo una detección extremadamente temprana y físicamente explicable.

---

## 3. Análisis Metodológico e Integración con el Estado del Arte (2026)

La combinación de **PINNs** y **LNNs (Liquid Neural Networks)** representa la frontera tecnológica en el Mantenimiento Prescriptivo (RxM) de activos industriales de alta criticidad en el año 2026. A continuación se analiza la metodología planteada bajo este marco científico y cómo optimizarla.

### 3.1. Physics-Informed Neural Networks (PINNs): Desafíos Metodológicos y Soluciones

El uso de PINNs en dinámica rotacional presenta tres grandes retos técnicos que deben incorporarse en el desarrollo del proyecto:

1. **Patologías de Gradiente (Gradient Pathologies):**
   En problemas multifísicos (mecánico + térmico), la función de pérdida posee múltiples términos (error de datos, residuo de Jeffcott, residuo térmico). Es común que los gradientes de un término dominen sobre los demás, provocando que la red ignore la física o falle en converger.
   * *Propuesta de mejora:* Implementar ponderación adaptativa de la pérdida utilizando el **Kernel Tangente Neuronal (Neural Tangent Kernel - NTK)** o algoritmos de balance dinámico de tasas de aprendizaje (como *Learning Rate Annealing*).

2. **Discrepancia de Escala y Parámetros Adimensionales:**
   Los parámetros físicos tienen órdenes de magnitud sumamente dispares: la rigidez ($k$) puede ser de $10^7$ N/m, los desplazamientos ($x$) de $10^{-6}$ m y las viscosidades ($\mu$) de $10^{-3}$ Pa·s. Alimentar estos valores directamente a la red causa inestabilidad numérica severa.
   * *Propuesta de mejora:* Definir una etapa formal de **adimensionalización** de las ecuaciones diferenciales en la Fase 2, escalando todas las variables operativas al rango $[-1, 1]$ utilizando valores base de diseño ($x_{\text{base}}, T_{\text{base}}, \omega_{\text{base}}$).

### 3.2. Liquid Neural Networks (LNNs): Dinámica Continua e Incertidumbre

Las LNNs (específicamente las LTC - Liquid Time-Constant) superan a las LSTM clásicas en el diagnóstico industrial debido a su formulación basada en ecuaciones diferenciales ordinarias (ODEs).

1. **Fusión Multimodal mediante LTC-AE:**
   Las señales de vibración típicamente se muestrean a altas frecuencias (kHz), mientras que la temperatura varía lentamente (Hz o mHz). Las redes recurrentes discretas fallan al alinear estas escalas. El **LTC-AE (Liquid Autoencoder)** opera bajo tiempo continuo, resolviendo nativamente la fusión multimodal sin necesidad de submuestreos destructivos o interpolaciones artificiales.

2. **Cuantificación de Incertidumbre (Uncertainty-Aware LNN):**
   Prescribir una acción operativa (por ejemplo, reducir la velocidad de una turbina de generación) tiene un costo económico severo. Si el modelo prescribe basándose en datos ruidosos o anómalos (por ejemplo, un sensor dañado), puede causar pérdidas injustificadas.
   * *Propuesta de mejora:* Implementar **UA-LNN (Uncertainty-Aware LNN)** utilizando técnicas como *Monte Carlo Dropout* o *Deep Ensembles*. Esto permite que el clasificador de la Fase 4 no solo emita una etiqueta de fallo, sino un intervalo de confianza y una probabilidad de certeza. Si la incertidumbre es alta, el sistema debe solicitar inspección en lugar de ejecutar una acción prescriptiva automática.

### 3.3. Mantenimiento Prescriptivo (RxM): Simulación Contrafactual y Optimización

El mantenimiento prescriptivo no se limita a predecir la falla, sino a simular escenarios alternativos de operación para extender la vida útil remanente (RUL).

1. **Modelado Contrafactual:**
   Consiste en responder: *"¿Cuál sería la tasa de degradación si disminuyo la velocidad de operación en un 15% y aumento la presión de lubricante en 1 bar?"*.
   Al tener una PINN termomecánica acoplada, el simulador puede evaluar de forma físicamente consistente este escenario de manera instantánea, sirviendo como un **Gemelo Digital Subrogado (Surrogate Digital Twin)**.

2. **Algoritmos de Optimización Restringida (SQP + PSO):**
   * **Programación Cuadrática Secuencial (SQP):** Es idónea porque las PINNs y LNNs son redes diferenciables. Mediante *diferenciación automática*, podemos obtener de forma analítica el gradiente de la RUL proyectada respecto a las RPM o flujos de lubricante, haciendo que la optimización local sea extremadamente rápida.
   * **Optimización por Enjambre de Partículas (PSO):** Dado que las restricciones operativas y de seguridad en plantas industriales pueden generar espacios de búsqueda no convexos (con múltiples óptimos locales), el PSO actúa como un optimizador de inicialización global que luego refina sus resultados mediante SQP.

3. **Métrica Delta RUL ($\Delta\text{RUL}$):**
   Definida formalmente como:
   $$\Delta\text{RUL} = \text{RUL}_{\text{contrafactual}}(\mathbf{u}_{\text{opt}}) - \text{RUL}_{\text{base}}(\mathbf{u}_{\text{actual}})$$
   donde $\mathbf{u}$ representa el vector de variables operacionales (RPM, flujo, presiones). Esta métrica es la óptima para justificar económicamente el sistema de prescripción ante la gerencia industrial, al cuantificar el margen de seguridad y tiempo ganado antes de la parada de mantenimiento necesaria.

---

## 4. Recomendaciones Metodológicas para el Éxito del Proyecto

Para robustecer la sustentación del anteproyecto frente a jurados y asegurar una ejecución impecable, se sugiere incorporar los siguientes puntos en el radar del equipo:

1. **Uso de un "Dataset Dorado" Híbrido:**
   Aunque el simulador de la Fase 1 es excelente para generar datos limpios, se recomienda planificar la validación de las arquitecturas (Fase 3 y 4) usando por lo menos un conjunto de datos real de la literatura (ej. el dataset de rodamientos de la Universidad de Paderborn o el dataset del IMS), adaptándolos para probar la robustez del modelo híbrido ante ruido industrial real.
2. **Definición de Límites de Control Operativo:**
   En la Fase 5, el optimizador debe operar dentro de una frontera de seguridad estricta (el espacio admisible de operación del activo). Es vital aclarar que las recomendaciones prescriptivas jamás violarán las especificaciones de diseño del fabricante (límites de sobrevelocidad, temperaturas de alarma, presiones mínimas).
3. **Eficiencia Computacional para Tiempo Real:**
   Las LNNs tradicionales requieren integradores numéricos de ODEs que pueden ser computacionalmente costosos. Para la fase de implementación (y para justificar el uso de los recursos en la nube descritos en el presupuesto), se debe mencionar el uso de versiones eficientes como las **Closed-Form Continuous-Time (CfC)** Neural Networks, que resuelven de forma aproximada y analítica las ODEs de tiempo continuo sin necesidad de solucionadores numéricos iterativos.
