![Imagen](Figuras/horizontal-color.png)

**DATOS GENERALES DEL ESTUDIANTE**

| **Nombre Estudiant** | Rommel Stiward Prieto Estacio |
| --- | --- |
| **Programa Académico** | Maestría en Inteligencia Artificial y Ciencia de Datos |
| **Cédula** | C.C. 1007784376 |
| **Código Estudiantil** |  |
| **Correo** | rommel.prieto@uao.edu.co |

| **Nombre Estudiante** | Jacobo Unzueta Barreto |
| --- | --- |
| **Programa Académico** | Maestría en Inteligencia Artificial y Ciencia de Datos |
| **Cédula** |  |
| **Código Estudiantil** |  |
| **Correo** | jacobo.unzueta@uao.edu.co |

**DATOS GENERALES DEL DIRECTOR**

| **Nombre Director** | Jose Luis Paniagua Jaramillo |
| --- | --- |
| **Correo** | jlpaniagua@uao.edu.co |
| **Nombre Codirector** |  |
| **Correo** |  |

**DATOS DEL ANTEPROYECTO**

| **TÍTULO DEL PROYECTO** |
| --- |
| Implementación de un marco metodológico para la prescripción de anomalías en dispositivos rotodinámicos basado en Physics-Informed Neural Networs y Liquid Neural Networks. |
| **PALABRAS CLAVES/KEY WORDS** |
| Mantenimiento prescriptivo, Redes Neuronales Físicamente Informadas, Redes Neuronales Líquidas, Equipos rotodinámicos, Fusión multivariada, Detección de anomalías |
| **RESUMEN** |
| El presente documento expone una propuesta de investigación orientada a transformar la gestión de la salud de los activos industriales, proponiendo una evolución desde el mantenimiento predictivo hacia un paradigma de mantenimiento prescriptivo. En la actualidad, el diagnóstico de equipos rotodinámicos está dominado por modelos de Aprendizaje Profundo que operan como "cajas negras" estadísticas. Estos enfoques carecen de interpretabilidad, generalizan de manera deficiente ante condiciones operativas dinámicas, y requieren grandes volúmenes de datos anómalos etiquetados que son inusuales en entornos industriales reales. Además, se señala que los modelos estadísticos actuales suelen sobreajustarse a datos de laboratorio artificiales, fracasando en su transferencia a la operación real. |
| [0.3cm]
Para solucionar esto, el proyecto identifica diversas brechas técnicas que limitan la inteligencia artificial moderna: la inconsistencia física de las predicciones, la inestabilidad en la estimación de parámetros dinámicos, la ausencia de marcos que combinen ecuaciones de movimiento y de conducción de calor, y una desconexión operativa profunda donde el diagnóstico no ofrece acciones de mitigación concretas. Como contramedida, se propone el desarrollo de un marco computacional híbrido fundamentado en Redes Neuronales Físicamente Informadas (PINN) y Redes Neuronales Líquidas (LNN). Las PINN aseguran que el modelo respete restricciones físicas explícitas, como la cinemática de vibraciones y la termodinámica de transferencia de calor, integrando ecuaciones diferenciales en su función de pérdida. Simultáneamente, las LNN aportan una adaptabilidad superior frente al ruido continuo y a los cambios de régimen operacional en el tiempo. |
| [0.3cm]
El objetivo central es comparar directamente estas arquitecturas predictivas y construir un sistema robusto que opere mediante la fusión multivariada de señales de vibración y temperatura. La ejecución del proyecto está estructurada a través de una metodología de cinco fases: |
| [0.3cm]

    - Diseño de un entorno de simulación dinámico y realista basado en las ecuaciones de Euler-Bernoulli y un modelo paramétrico para generar conjuntos de datos sin comprometer información industrial sensible.
- Fase 2: Ingeniería de características físicas, alineación de variables y derivación analítica de los residuos físicos para actuar como regularizadores.
- Fase 3: Diseño, entrenamiento e implementación de las arquitecturas predictivas basadas en modelos clásicos, PINN y LNN.
- Fase 4: Desarrollo de un módulo de diagnóstico adaptativo de tiempo continuo, capaz de asimilar el ruido y clasificar modos de falla probabilísticamente en condiciones cambiantes.
- Fase 5: Creación de un módulo prescriptivo alimentado por algoritmos de optimización que traduzca el diagnóstico de las redes en acciones operativas concretas (simulaciones contrafactuales) para maximizar la vida útil del activo. |
| [0.3cm]
Como resultados tangibles de investigación, se entregará el código fuente del simulador multifísico, los distintos modelos predictivos validados y un motor de recomendación de inferencia causal operativo. El proyecto está programado para ejecutarse en un cronograma de doce meses y contempla un presupuesto de 67.538.900 COP, destinados a capital humano, hardware de inteligencia artificial, procesamiento en la nube, infraestructura y publicación de resultados. En conclusión, la investigación busca superar el límite de las redes puramente estadísticas para garantizar la confiabilidad, transparencia y autonomía operativa que demanda la Industria 4.0. |

\setcounter{table}{0}

> ### **{\MakeUppercase {Implementación de un marco metodológico para la prescripción de anomalías en dispositivos rotodinámicos basado en Physics-Informed Neural Networs y Liquid Neural Networks.**}\\
> ![Imagen](Figuras/horizontal-color.png)
> \\
> {\MakeUppercase {{ROMMEL STIWARD PRIETO ESTACIO}} \\
> {CÓDIGO}\\
> {\MakeUppercase {JACOBO UNZUETA BARRETO}} \\
> {CÓDIGO}}\\
> \vfill
> {UNIVERSIDAD AUTÓNOMA DE OCCIDENTE} \\
> {\MakeUppercase {FACULTAD DE INGENIERÍA Y CIENCIAS BÁSICAS}} \\
> {\MakeUppercase {PROGRAMA DE MAESTRÍA EN INTELIGENCIA ARTIFICIAL Y CIENCIA DE DATOS}} \\
> {SANTIAGO DE CALI} \\
> {2026}} \\

> ### **{\MakeUppercase {Implementación de un marco metodológico para la prescripción de anomalías en dispositivos rotodinámicos basado en Physics-Informed Neural Networs y Liquid Neural Networks.**}\\
> ![Imagen](Figuras/horizontal-color.png)
> \\
> {\MakeUppercase {ROMMEL STIWARD PRIETO ESTACIO}} \\
> {\MakeUppercase {JACOBO UNZUETA BARRETO}} \\
> {Anteproyecto de grado para optar al título de} \\
> {Magíster en Inteligencia Artificial y Ciencia de Datos} \\
> {Director} \\
> {\MakeUppercase {JOSE LUIS PANIAGUA JARAMILLO}} \\
> {Título académico} \\
> {Codirector} \\%si no tiene codirector, comente las líneas correspondientes a codirector
> {\MakeUppercase {NOMBRE DEL DIRECTOR DEL PROYECTO}} \\
> {Título académico} \\
> \vfill
> {UNIVERSIDAD AUTÓNOMA DE OCCIDENTE} \\
> {\MakeUppercase {FACULTAD DE INGENIERÍA Y CIENCIAS BÁSICAS}} \\
> {\MakeUppercase {PROGRAMA DE MAESTRÍA EN INTELIGENCIA ARTIFICIAL Y CIENCIA DE DATOS}} \\
> {SANTIAGO DE CALI} \\
> {2026}} \\

\setcounter{page}{3} 

\setlength{\cftfigindent}{0pt} 
\setlength{\cfttabindent}{0pt} 

 \par}
\textbf{}

# INTRODUCCIÓN

\addcontentsline{toc}{section}{INTRODUCCIÓN}

## Contexto histórico y evolución del mantenimiento predictivo

Gestionar la salud de los activos industriales, entre los que se incluyen equipos rotodinámicos, bombas, HVACs, ha sido materia de interés con una evolución reciente marcada por la necesidad de eficiencia operativa. Desde la primera revolución industrial, se han transitado estrategias reactivas que se limitan a la reparación tras la falla, seguidas de estrategias de mantenimiento preventivo. Ambas estrategias tienen desventajas, por su parte el mantenimiento correctivo reduce significativamente el tiempo de operación del activo, mientras que el mantenimiento preventivo, aunque reduce la presencia de averías mediante inspecciones programadas, introdujo ineficiencias por mantenimientos innecesarios, especialmente en forma de costos e intervenciones inadecuadas. Este panorama impulsó el surgimiento del mantenimiento basado en la condición (CbM) y el mantenimiento predictivo (PdM), estrategias más recientes que buscan aprovechar los datos de sensores incorporados al activo para intervenir en el momento adecuado.

En los últimos años, el PdM ha sido dominado por modelos de Aprendizaje Automático clásico y modelos de Aprendizaje Profundo; en esta última área las redes neuronales convolucionales (CNN) y de memoria a corto y largo plazo (LSTM) han demostrado una precisión importante en la clasificación de comportamientos anómalos y la predicción de la vida útil remanente a partir de señales físicas representativas como la vibración, sonido o temperatura.

## La Importancia y Presencia de la Física en la Inteligencia Artificial

A pesar de los avances en Deep Learning, la industria ha identificado que sus enfoques, siendo primordialmente estadísticos, actúan como modelos de caja negra, con baja interpretabilidad y que carecen de una capacidad de generalización sostenida en el tiempo y robusta ante condiciones operativas dinámicas. Además, en muchos casos el rendimiento de estos modelos puede estar sesgado por el uso de datos sin contexto, sesgados o restringidos a un comportamiento muy específico, sea porque estos datos son generados en condiciones de laboratorio muy controladas o porque solo responden a una forma de operar particular. Esto hace que no puedan representar con precisión el desgaste natural de los equipos industriales.

Ante este límite funcional, surge el paradigma del Aprendizaje Automático Físicamente Informado (PIML), que permite la integración de leyes físicas y redundancia analítica combinada con la adaptabilidad de las redes neuronales. Esto ofrece un camino hacia predicciones transparentes, robustas y entrenables incluso con escasez de datos.

## Propósito y Metodología del Proyecto de Grado

El propósito de este trabajo es desarrollar un marco de detección y prescripción de anomalías que desafíe el paradigma actual basado en modelos de Deep Learning tradicionales basado en la fusión de señales de vibración y temperatura y utilizando un modelado que respete explícitamente las restricciones físicas a las que pueden estar sometidos los activos industriales reales con dispositivos rotodinámicos seleccionados como sujeto de análisis. Para esto, se propone el uso de Redes Neuronales Físicamente Informadas (PINN) y Redes Neuronales Líquidas (LNN), pues por su estructura permiten acotación a la realidad física del dispositivo y generalización comprensiva de los cambios en dinámica que puedan ocurrir en una planta.

La metodología empleada consiste en:

    - Formulación de una función de pérdida que integre ecuaciones diferenciales parciales y que pueda capturar la consistencia física del sujeto.
- Fusión multivariada de datos para capturar la complejidad de las anomalías que se manifiestan durante una operación real
- Desarrollo de mecanismos de control que asocien la inferencia causal con acciones operativas relevantes y ejecutables.

## Estructura del documento

El presente documento se organiza en siete capítulos: el primero establece la problemática y la pregunta de investigación; el segundo define los objetivos general y específicos; el tercero establece una justificación y alcance del proyecto ubicado en el paradigma real del mantenimiento prescriptivo y las aplicaciones que se pueden o no alcanzar con enfoques PINN-LNN en la detección y prescripción de anomalías en equipos rotodinámicos; el cuarto profundiza en el estado del arte; el quinto establece la fundamentación teórica necesaria para ejecutar el proyecto; el sexto capítulo establece una metodología que permita responder la pregunta de investigación, y el séptimo define los recursos necesarios para la realización a cabalidad del proyecto de grado.

# PLANTEAMIENTO DEL PROBLEMA

## Contextualización y Desafío Industrial

En la realidad industrial moderna, la confiabilidad en los equipos rotativos es imprescindible y fundamental para la continuidad de la producción. El mantenimiento predictivo actual enfrenta un estancamiento técnico: los modelos de Inteligencia Artificial más utilizados en la actualidad dependen de volúmenes masivos de datos anómalos etiquetados que son notablemente inusuales en la realidad operativa, y que dependen completamente de una percepción que es físicamente ciega, tanto por la naturaleza de los modelos estadísticos como por los arquitectos que los entrenan y los usuarios que no tienen las herramientas para hacer una interpretación adecuada de los resultados. Esto genera una brecha crítica entre lo que puede observarse en la realidad operativa y un modelamiento muy restringido.

## Descripción de la Problemática Central y las Brechas Técnicas

Se han identificado tres brechas fundamentales (BM) que limitan la efectividad de las soluciones de IA actuales:

    - BM-1 (Inconsistencia Física): los modelos estadísticos que son fuerte o exclusivamente fundamentados en la extracción de características no restringen el espacio latente para que cumpla simultáneamente con las leyes físicas que gobiernan cada dispositivo, por lo que sus predicciones carecen de este fundamento.
- BM-2 (Inestabilidad dinámica): existe una limitación inherente para la estimación de parámetros dinámicos relevantes en la veracidad de la salida y en la interpretación de los comunes cambios en la realidad dinámica que se vive en la operación diaria. Además, esta inestabilidad está permeada por la falta de adaptabilidad a variables exógenas que alteran el proceso.
- BM-3 (Desacoplamiento operativo): las estrategias de mantenimiento actuales culminan en una alerta o diagnóstico, pero no ofrecen una respuesta operativa directa. Hay una separación entre los algoritmos de detección y los sistemas de control de operación
- BM-4 (Enfoque de modelos mixtos): incluso en los desarrollos recientes, no hay marcos que implementen ecuaciones de movimiento rotacional y la ecuación de conducción de calor en cojinetes dentro de una sola función de pérdida física.

No abordar estas brechas implica que la industria seguirá dependiendo de alertas aisladas que requiren intervención humana experta, manteniendo un riesgo residual de fallas evitables por diagnósticos físicamente incoherentes y/o desasociados de la realidad. La importancia de este estudio radica en la transición hacia la **prescripcion**: un sistema capaz de predecir anomalías físicamente coherentes, comprensivas del contexto y, simultáneamente, capaz de prescripbir acciones de mitigación que puedan extender la vida útil del activo.

## Pregunta de Investigación

¿En qué medida pueden las arquitecturas que integren modelamiento predictivo basado en Physics-Informed Neural Networks y Liquid Neural Networks  mejorar la capacidad prescriptiva en la detección de anomalías en señales de vibración y temperatura de equipos rotodinámicos industriales frente a los modelos de aprendizaje profundo convencionales?

# OBJETIVOS

## Objetivo General

Desarrollar un marco computacional que permita la comparación directa entre Physics-Informed Neural Networks y Liquid Neural Networks como motor del módulo predictivo de un sistema para la detección y prescripción de anomalías en 

## Objetivos Específicos

    - **OE-1**: Diseñar un entorno de simulación física construyendo un modelo sintético que genere datos de vibración, temperatura y las variables principales que las afectan basado en las ecuaciones de Euler-Bernoulli y el modelo Jeffcott, que genere un entorno realista y permita el entrenamiento de modelos sin compremeter datos industriales sensibles.
- **OE-2**: Implementar modelos predictivos que utilicen arquitecturas basadas en Physics-Informed Neural Networks y Liquid Neural Networks que puedan entender la dinámica del sistema rotativo y/o su dinámica cambiante para predecir el comportamiento de las series de tiempo.
- **OE-3**: Configurar el módulo de diagnóstico y prescripción que permita clasificar modos de falla y comportamientos anómalos a partir de los resultados de predicción.
- **OE-4**: Evaluar la capacidad prescriptiva desarrollando una métrica que permita medir el impacto de aplicar una acción operativa sobre el sistema como contramedida mientras ocurre una acción programada de mantenimiento.

# JUSTIFICACIÓN Y ALCANCE

La transición hacia el mantenimiento prescriptivo en la industria 4.0 ha generado una explosión de soluciones basadas en inteligencia artificial para el monitoreo de activos rotodinámicos. Sin embargo, la práctica científica y la implementación industrial han revelado una paradoja fundamental: los modelos con mayor capacidad de aprendizaje estadístico (como las redes neuronales convolucionales o las LSTM) son intrínsecamente “ciegos” al comportamiento físico de los sistemas que monitorizan, lo que limita severamente su interpretabilidad, generalización y robustez fuera de las condiciones de entrenamiento.

El presente proyecto se justifica científicamente por la necesidad de superar esta paradoja, proponiendo una arquitectura híbrida que integra conocimiento físico formal con mecanismos de adaptación dinámica, y que aborda cuatro lagunas de conocimiento que la literatura actual no ha resuelto de manera conjunta. No se trata de la aplicación incremental de una técnica existente, sino de la articulación sinérgica de tres pilares: modelado físico acoplado (PINN termo-mecánica), adaptación dinámica (LNN) y prescripción con incertidumbre. Lo anterior ha demostrado su valor en campos distintos, por tanto se propone unificarlos en un solo marco para abordar las necesidades del mantenimiento predictivo moderno. 

Esta síntesis no solo promete un rendimiento superior frente a arquitecturas tradicionales en escenarios de datos escasos y condiciones cambiantes, también generará un conocimiento transferible sobre cómo las limitaciones de las cajas negras estadísticas pueden ser superadas mediante la incorporación explícita y relevante de la física del activo. 

En consecuencia, el proyecto contribuye a cerrar la brecha entre el potencial teórico de la inteligencia artificial y las exigencias de confiabilidad, transparencia y robustez que demanda la operación industrial real.

# ANTECEDENTES Y ESTADO DEL ARTE

## Evolución del mantenimiento predictivo

A lo largo de su existencia, la gestión de la salud de los equipos rotodinámicos y de sistemas de ingeniería en general ha evolucionado desde estrategias de mantenimiento reactivo y preventivo programado, basado en inspecciones programadas que a menudo resultan en un sobremantenimiento ineficiente[neupane_data-driven_2025] hacia el mantenimiento predictivo (PdM) y el mantenimiento basado en la condición (CbM)[chevtchenko_anomaly_2023][chen_advance_2023]. El objetivo del PdM es utilizar datos provenientes de sensores del Internet de las Cosas (IoT) para predecir fallas y optimizar las intervenciones. En la última década, este campo ha estado dominado por modelos puramente impulsados por datos (Data-Driven) de aprendizaje automático (ML), los cuales han demostrado una alta capacidad para mapear relaciones complejas sin modelado manual [li_perspective_2021][paolini_advanced_2026].
Sin embargo, a medida que la industria transita hacia sistemas más complejos (Industria 4.0), los enfoques puramente estadísticos han revelado deficiencias críticas: operan como "cajas negras" carentes de interpretabilidad, lo que genera desconfianza en aplicaciones de seguridad crítica[shang_physics-informed_2026][chen_advance_2023]; requieren volúmenes masivos de datos anómalos etiquetados que rara vez existen en la industria[wang_novel_2026], y presentan una pobre generalización ante condiciones operativas no vistas.
Para superar el estancamiento de los modelos puramente estadísticos, la investigación reciente ha convergido hacia el Aprendizaje Automático Informado por la Física (PIML) y los Gemelos Digitales (DT)[pashmforoush_physics-informed_2024][shang_physics-informed_2026]. Estos enfoques híbridos integran leyes físicas y redundancia analítica con la adaptabilidad de las redes neuronales, ofreciendo predicciones transparentes, robustas y entrenables con escasos datos de falla[li_physics-informed_2026]

## Aprendizaje profundo para diagnóstico de equipos rotativos

El estado actual dominante en el diagnóstico de equipos rotativos está fundamentado principalmente en arquitecturas de aprendizaje porfundo para aprovechar sus capacidades de extracción automática de características, y el paradigma principal se constituye alrededor de la vibración como señal física de interés[gao_pet-ae_2025][zhang_deep_2023]. Las redes neuronales convolucionales (CNN), tanto en 1D para series temporales crudas como en 2D para representaciones de tiempo-frecuencia (espectrogramas), han demostrado una precisión significativa en la clasificaicón espacial de defectos. Simultáneamente, las redes de Memoria a Corto y Largo Plazo (LSTM) se han consolidado para el análisis de dependencias temporales y la predicción de la vida útil remanente (RUL)[puntambekar_survey_2026]. Por su parte, los autoencoders (AE) y sus variantes se utilizan intensivamente para la extracción no supervisada de características y la reducción de dimensionalidad frente a datos ruidosos.
No obstante, el techo de estos enfoques puramente estadísticos ha quedado expuesto por los sesgos inherentes a los benchmarks académicos más utilizados, como los conjuntos de datos de rodamientos de CWRU e IMS[matania_systematic_2024][yang_deep_2023][bagri_vibration_2024]. La literatura reporta que el rendimiento casi perfecto de los modelos de aprendizaje profundo sobre este tipo de conjuntos puede ser engañoso: las fallas fueron inducidas artificialmente por electroerosión, lo que no representa el desgaste natural[puntambekar_survey_2026], además de una propensión al data leakage generalizado por divisiones aleatorias de señales continuas que permite a los modelos memorizar patrones en lugar de aprenderlos; además, las variaciones de carga apuntan a ser dinámicamente insignificantes para la cinemática del rodamiento, invalidando las pruebas de adaptabilidad de dominio. Estos sesgos indican que el aprendizaje profundo tradicional sobreajusta características específicas del laboratorio y fracasa en la transferencia a entornos industriales más reales, justificando la necesidad imperativa de restricciones físicas como la que ofrecen las PINNs

## Fusión de señales vibracion-temperatura

El diagnóstico basado exclusivamente en señales de vibración es un enfoque unimodal insuficiente para capturar la complejidad de las fallas industriales que se manifiestan a través de múltiples campos físicos acoplados[li_physics-informed_2026]. Esto justifica la transición hacia un problema multivariado mediante la fusión de señales de vibración y temperatura.
Físicamente, ambas variables están íntimamente vinculadas por el principio de conservación de la energía y la termodinámica. En un sistema rotodinámico (como un motor o un eje), la energía de entrada se convierte en energía cinética y energía interna[wang_digital_2024][xu_physics-informed_2025]. La fricción anómala, el estrés y la deformación volumétrica en componentes degradados generan tanto vibración mecánica (energía cinética) como disipación térmica (calor) que se transfiere al lubricante y a las carcasas. A pesar de esta innegable relación física, existe una brecha crítica en la literatura: la mayoría de los modelos actuales de fusión multivariada simplemente concatenan los datos de vibración y temperatura a nivel de entrada o de características sin imponer ningún fundamento o restricción termodinámica. La ausencia de un modelo que fusione estas señales respetando explícitamente sus ecuaciones de flujo de energía hace imperativa una investigación basada en física.

## Physics-Informed Neural Networks: fundamentos y aplicaciones en sistemas mecánicos

Las Redes Neuronal Fisicamente Informadas (PINNs), formuladas por [raissi_physics-informed_2019], representan el núcleo teórico para resolver problemas inversos y directos al incrustar ecuaciones diferenciales parciales y leyes físicas directamente en la función de pérdida de la red. Estas capacidades han dirigido a aplicaciones en sistemas mecánicos para estimar desgaste, predecir fatiga y construir gemelos digitales consistentes [shang_physics-informed_2026]

Sobre este marco, la presente propuesta de investigación aborda dos brechas fundamentales:

    - Brecha BM-1 (Inconsistencia física en la fusión multivariada): Las arquitecturas generativas tradicionales no restringen el espacio latente. Esto se soluciona forzando a que las representaciones latentes cumplan simultáneamente con la cinemática de vibraciones y la termodinámica de transferencia de calor[han_self-adaptive_2026]
- Brecha BM-2 (Discrepancias de escala y parámetros dinámicos): Al estimar parámetros físicos reales (ej. rigidez vs. amortiguamiento), el modelo enfrenta inestabilidad debido a disparidades de escala extremas (de 6 a 8 órdenes de magnitud). Esto requiere implementar transformaciones a parámetros adimensionales y mecanismos de ponderación adaptativa en la función de pérdida (mediante incertidumbre o competencia de gradientes) para evitar que una restricción física domine sobre las demás . A su vez, para modelar dinámicas continuas dependientes del tiempo, las Redes Neuronales Líquidas (LNN) ofrecen ventajas superiores de adaptabilidad, pero sufren de sobreconfianza predictiva; una variante consciente de la incertidumbre (UA-LNN mediante MC dropout) es necesaria para robustecer la fiabilidad ante datos ruidosos
- Brecha BM-3: La literatura actual evidencia un profundo desacoplamiento entre el diagnóstico (predicción) y el control operativo (acción). Esto constituye la Brecha BM-3: la ausencia de un marco en lazo cerrado que una la inferencia de fallas con la toma de decisiones.
La convergencia de estas brechas fundamenta de manera concluyente la investigación: los enfoques estadísticos han tocado su límite funcional. Un marco unificado basado en PINNs, UA-LNNs y Gemelos Digitales aborda directamente BM-1, BM-2 y BM-3, constituyendo el paso decisivo hacia la autonomía, robustez y prescriptividad del mantenimiento industrial de próxima generación.
La convergencia de estas brechas fundamenta de manera concluyente la investigación: los enfoques estadísticos han tocado su límite funcional. Un marco unificado basado en PINNs, UA-LNNs y Gemelos Digitales aborda directamente BM-1, BM-2 y BM-3, constituyendo el paso decisivo hacia la autonomía, robustez y prescriptividad del mantenimiento industrial de próxima generación.

# MARCO TEÓRICO

## Mantenimiento Predictivo y Prescriptivo

El mantenimiento ha evolucionado de correctivo a preventivo y luego a basado en condición (CbM). El mantenimiento prescriptivo representa la frontera actual, donde no solo se predice "cuándo" fallará un activo (prognóstico de Vida Útil Remanente, RUL), sino que también se prescribe "qué hacer" para evitarlo o mitigarlo [deflorio_gearbox_2026]. Este proyecto se sitúa en esta transición, buscando cerrar el ciclo detección-diagnóstico-prescripción mediante una arquitectura físicamente coherente.
En escenarios industriales, los equipos operan en condiciones saludables la mayor parte del tiempo, lo que genera un desequilibrio extremo de datos (escasez de muestras anómalas)[wang_novel_2026] [li_perspective_2021]. Además, estos modelos estadísticos fallan al intentar generalizar ante condiciones operativas dinámicas o fallas no vistas, limitando su confiabilidad en sistemas críticos
Para superar esto, la integración de conocimientos físicos previos actúa como un agente regularizador que restringe el espacio de soluciones admisibles, mejorando la interpretabilidad y reduciendo la dependencia de datos masivos

## Redes Neuronales Físicamente Informadas

Formuladas como aproximadores universales de funciones, las PINNs son redes neuronales que se entrenan para resolver tareas de aprendizaje supervisado respetando las leyes de la física descritas por ecuaciones diferenciales parciales (PDEs) no lineales. Las PINNs explotan la diferenciación automática para calcular las derivadas de la red neuronal con respecto a sus coordenadas de entrada y parámetros del modelo. La función de pérdida total en una PINN se compone de dos partes: una pérdida basada en los datos (Data Reconstruction Loss) que mide el error frente a las mediciones, y una pérdida de consistencia física (Physics-Informed Loss) que penaliza las predicciones que violan las ecuaciones físicas subyacentes.  Esta estructura actúa como un mecanismo de regularización que amplifica el contenido de información de los datos, permitiendo a los algoritmos converger rápidamente y generalizar de forma correcta incluso en regímenes de datos escasos

## Redes Neuronales Líquidas (LNNs) y su capacidad de generalización dinámica

A diferencia de las Redes Neuronales Recurrentes (RNNs) tradicionales que operan en pasos de tiempo discretos, las LNNs describen la evolución continua de sus estados neuronales a través de ecuaciones diferenciales ordinarias (ODEs), inspirándose en los sistemas nerviosos biológicos [zong_accuracy_2025][akpinar_novel_2025]. La innovación central de la familia LNN, como las redes de Constante de Tiempo Líquida (LTC), radica en que la constante de tiempo de las neuronas es dinámica y el propio modelo la aprende y adapta en función de la entrada y el estado actual.
Esta propiedad continua y adaptativa confiere a las LNNs una capacidad superior para capturar la estructura causal subyacente del sistema en lugar de memorizar patrones estadísticos, otorgándoles una excepcional resistencia frente al ruido y una alta capacidad de generalización fuera de la distribución (Out-Of-Distribution, OOD). En consecuencia, proporcionan predicciones mucho más robustas ante cambios drásticos en el entorno de operación o muestreos irregulares de los sensores. Además, al integrar técnicas de Monte Carlo Dropout, variantes como las UA-LNN (Uncertainty-Aware LNN) logran cuantificar la incertidumbre de la predicción, evitando resultados excesivamente confiados ante datos ruidosos o incompletos.
**Aplicación al proyecto**: Se emplearán autoencoders líquidos (LTC-AE) para la fusión y representación de las señales de vibración y temperatura, garantizando que el espacio latente capture la dinámica cambiante del equipo. La combinación de PINN (consistencia física) + LNN (adaptabilidad dinámica) constituye la arquitectura híbrida propuesta, que aborda las brechas BM-1 y BM-2.

## Fusión de datos multimodal en el mantenimiento prescriptivo

La detección de anomalías en maquinaria compleja requiere evaluar variables acopladas. Los Autoencoders Informados por la Física (PIAE) permiten embeber restricciones termodinámicas (como el balance de calor o la conservación de energía) directamente en la capa de salida del decodificador. Si ocurre una falla, el principio de conservación de energía se altera, lo que resulta en un aumento anormal de los residuos físicos, facilitando la detección de la anomalía. Un desafío crítico al integrar restricciones físicas es que los parámetros dinámicos exhiben discrepancias de escala extremas; por ejemplo, el coeficiente de amortiguamiento y la rigidez pueden diferir en varios órdenes de magnitud.
Para evitar inestabilidad computacional y que una función de pérdida domine sobre las demás, se requieren dos estrategias: la transformación a parámetros adimensionales dividiendo los parámetros físicos por valores base del sistema, y la asignación dinámica/adaptativa de pesos en la función de pérdida. Esta ponderación dinámica puede lograrse mediante parámetros de incertidumbre aprendibles o metodologías de competencia de gradientes (entrenamiento adversarial), permitiendo que la red equilibre autónomamente la reconstrucción de datos y la consistencia física según evolucionen las condiciones operativas[han_self-adaptive_2026]

El proyecto se sustenta en la triada formada por

    - **PINN Termomecánica**: proporciona la estructura física, garantizando que las predicciones respeten las leyes del movimiento y la termodinámica.
- **LNN (LTC-AE)**: permite la respuesta adaptable de los modelos a los cambios dinámicos en tiempo real que se presentan en los dispositivos rotativos.
- **Módulo prescriptivo**: traduce el estado de salud estimado en acciones operativas, cerrando el ciclo de mantenimiento autónomo.

# DISEÑO METODOLÓGICO

Para responder a la pregunta de investigación se propone una metodología fuera del enfoque clásico, una variante adaptada de la metodología CRSIP-DM que se acople con el modelado basado en física. Esta propuesta metodológica consta de cinco fases.

## Fase 1. Modelado Dinámico y Simulación Multifísica

En esta fase se busca construir un simulador sintético pero realista que genere datos de vibración y temperatura basados en ecuaciones Euler-Bernoulli y modelos de estimación paramétrica de orden reducido para la simulación de las variables del motor. Esta fase se relaciona con el OE-1

### Actividades

    - Formulación de las ecuaciones diferenciales del rotor acopladas con el modelo de Euler-Bernoulli para la dinámica de deflexión del eje.
- Modelado de la transferencia de calor por conducción y convección en los cojinetes utilizando un modelo de parámetros concentrados
- Definición e inyección matemática de variables exógenas de frontera
- Simulación de modos de fallo comunes como desbalance, desalineación y recalentamiento.
- Inyección de ruido que simule entornos reales.
- Validar coherencia física en las señales de vibración y temperatura según las leyes de la termodinámica

### Técnicas y herramientas

    - Solucionadores numéricos de Ecuaciones Diferenciales Ordinarias y Ecuaciones Diferenciales Parciales
- Librerías científicas
- Entornos computacionales de código abierto.

### Entregables

La fase 1 se da por culminada con dos hitos en forma de entregable:

    - Código fuente del simulador multifísico parametrizado con la documentación de las ecuaciones
- Dataset sintético que contenga las series temporales correlacionadas de vibración, temperatura y variables exógenas operativas.
- Reporte de características del dataset - Análisis Exploratorio de Datos.

## Fase 2. Ingeniería de características físicas y diseño de la función de pérdida híbrida.

Asociación de las leyes físicas de la fase 1 con restricciones matemáticas asimilables por la red predictiva. Esta fase está alineada con los OE-1 y OE-2.

### Actividades

    - Alineación temporal y preprocesamiento de las señales de vibración de alta frecuencia y temperatura de respuesta lenta.
- Derivación analítica de los residuos físicos para actuar como regularizadores probabilísticos.

### Técnicas y herramientas

    - Python, Pandas y herramientas de análisis y ciencia de datos.
- Análisis espectral para validación.
- Cálculo simbólico.para extracción de derivadas formales.

### Entregables

El entregable de esta fase es la formulación matemática explícita de la función de pérdida física que utilizará la PINN de la fase 3.

## Fase 3. Desarrollo e implementación de los predictores

Diseño y entrenamiento de las arquitecturas predictivas de caja gris que alimentarán al módulo prescriptivo. Esta fase está alineada con el OE-2

### Actividades

    - Entrenamiento de modelos baseline conforme al Estado del Arte.
- Diseño de la arquitectura de red neuronal clásica que actuará como base de las redes neuronales PINN y LNN.
- Diseño de arquitecturas específicas para PINN y LNN.
- Entrenamiento y ajuste de hiperparámetros utilizando el dataset sintético.

### Técnicas y herramientas

Frameworks de aprendizaje profundo con soporte de diferenciación automática en grafos dinámicos como PyTorch.

### Entregables

    - Script de entrenamiento.
- Pesos optimizados de los modelos predictivos.
- Métricas de entrenamiento respecto a error físico y estadístico.

## Fase 4. Configuración de la arquitectura LNN para diagnóstico adaptativo

Esta fase implementa la capa de aprendizaje continuo basada en Liquid Neural Networks para clasificar las anomalías aislando el ruido y adaptándose a los cambios en el tiempo. Esta fase responde al OE-3.

### Actividades

    - Entrenamiento del clasificador para identificar los clústeres de modo de falla bajo condiciones de irregularidad o variaciones drásticas en las variables exógenas operativas.
- Diseño de la red de constantes de tiempo líquidas acoplada a las salidas predictivas.

### Técnicas y herramientas

Marcos de Inteligencia Artificial de tiempo continuo.

### Entregables

Módulo de diagnóstico adaptativo LNN capaz de emitir la probabilidad de presencia de un modo específico de falla en tiempo real.

## Fase 5. Diseño del Módulo Prescriptivo y Simulación Contrafactual

Construcción de la capa inteligente que conecta el diagnóstico con acciones correctivas lógicas y computables. Esto responde al OE-4.

### Actividades

    - Desarrollo de un algoritmo de optimización restringida que tome el diagnóstico de la LNN clasificadora y utilice la física de la PINN para proyectar escenarios contrafactuales.
- Definición de una métrica que permita determinar el impacto de las acciones operativas.
- Cálculo automatizado de la mitigación operativa óptima buscando maximizar el tiempo hasta el mantenimiento programado.

### Técnicas y herramientas

    - Algoritmos de optimización matemática.
- Evaluación del incremento de la vida útil remanente.

### Entregables

    - Código del motor de recomendación
- Reportes de simulación que validen la efectividad de las acciones sugeridas ante fallas simuladas.

## Cronograma

\resizebox{\textwidth}{!}{
\begin{ganttchart}[
    hgrid,
    vgrid,
    x unit=0.22cm,
    y unit title=0.6cm,
    y unit chart=0.6cm,
    title height=1,
    progress label text={},
    group right shift=0,
    group top shift=0.1,
    group height=0.2,
    bar height=0.4,
    bar top shift=0.1
]{1}{52}

    
    \gantttitle{Mes 1}{4}
    \gantttitle{Mes 2}{4}
    \gantttitle{Mes 3}{4}
    \gantttitle{Mes 4}{4}
    \gantttitle{Mes 5}{4}
    \gantttitle{Mes 6}{4}
    \gantttitle{Mes 7}{4}
    \gantttitle{Mes 8}{4}
    \gantttitle{Mes 9}{4}
    \gantttitle{Mes 10}{4}
    \gantttitle{Mes 11}{4}
    \gantttitle{Mes 12}{4} \\

    
    \gantttitlelist{1,...,13}{4} \\

    
    \ganttgroup{Fase 1: Modelado Dinámico y Simulación}{1}{14} \\
    \ganttbar{A1.1: Ecuaciones diferenciales rotor}{1}{4} \\
    \ganttbar{A1.2: Modelado transferencia calor}{3}{6} \\
    \ganttbar{A1.3: Definición variables exógenas}{5}{8} \\
    \ganttbar{A1.4: Simulación modos de fallo}{7}{10} \\
    \ganttbar{A1.5: Inyección de ruido}{9}{12} \\
    \ganttbar{A1.6: Validación coherencia física}{12}{14} \\

    
    \ganttgroup{Fase 2: Ingeniería de Características Físicas}{13}{22} \\
    \ganttbar{A2.1: Preprocesamiento de señales}{13}{17} \\
    \ganttbar{A2.2: Derivación residuos físicos}{16}{22} \\

    
    \ganttgroup{Fase 3: Desarrollo predictores PINN y LNN}{21}{34} \\
    \ganttbar{A3.1: Entrenamiento modelos baseline}{21}{25} \\
    \ganttbar{A3.2: Diseño arquitectura base clásica}{24}{28} \\
    \ganttbar{A3.3: Diseño arquitecturas PINN y LNN}{27}{31} \\
    \ganttbar{A3.4: Entrenamiento y ajuste}{30}{34} \\

    
    \ganttgroup{Fase 4: Configuración Diagnóstico LNN}{33}{44} \\
    \ganttbar{A4.1: Diseño red de constantes líquidas}{33}{39} \\
    \ganttbar{A4.2: Entrenamiento clasificador}{38}{44} \\

    
    \ganttgroup{Fase 5: Módulo Prescriptivo y Simulación}{43}{52} \\
    \ganttbar{A5.1: Algoritmo optimización restringida}{43}{47} \\
    \ganttbar{A5.2: Definición métrica de impacto}{46}{50} \\
    \ganttbar{A5.3: Cálculo de mitigación operativa}{49}{52}

\end{ganttchart}
}

## Resultados Esperados

Los resultados esperados de esta investigación representan los productos tangibles, verificables y de aplicación práctica derivados directamente del cumplimiento de los objetivos específicos formulados. Al enmarcarse en una maestría en profundización en Inteligencia Artificial y Ciencia de Datos, estos resultados se orientan al diseño de soluciones computacionales robustas para la resolución de problemáticas industriales reales, acompañados de la respectiva validación científica y producción intelectual.

A continuación, se detallan los resultados previstos categorizados por su naturaleza técnica y académica:

### Resultados Técnicos y Tecnológicos

    - **Entorno de Simulación Multifísico Independiente (Asociado a OE-1):** 
    Un simulador computacional programado en un entorno de código abierto, independiente de plataformas propietarias, basado en el acoplamiento analítico de las ecuaciones de Euler-Bernoulli, el modelo de Jeffcott y redes térmicas de parámetros concentrados. Este entorno será capaz de inyectar variables exógenas operativas (flujo, presiones, velocidad y torque) y modelar perfiles de degradación y modos de falla mecánicos y térmicos comunes en equipos rotodinámicos.
    
- *Evidencia de verificación:* Código fuente documentado en un repositorio y un dataset sintético balanceado, etiquetado y físicamente coherente ("dataset dorado") que contenga las series temporales multivariadas de vibración, temperatura y variables operacionales.

    - **Modelo Predictivo con Restricciones Físicas - PINN (Asociado a OE-2):** 
    Una arquitectura de red neuronal informada por la física (PINN) entrenada y validada, cuya función de pérdida integre formalmente los residuos de las ecuaciones de movimiento rotacional y conducción de calor en cojinetes. Este modelo garantizará predicciones de series temporales de vibración y temperatura mecánicamente viables, mitigando la inconsistencia física propia de los modelos de caja negra convencionales.
    
- *Evidencia de verificación:* Script de entrenamiento y curvas de validación, arquitectura del grafo computacional de diferenciación automática y un reporte técnico de rendimiento que demuestre la consistencia de las predicciones frente a las leyes físicas formuladas.

    - **Modelo Predictivo con Restricciones Físicas - LNN (Asociado a OE-2):** 
    Una arquitectura de red neuronal líquida entrenada y validada. Este modelo garantizará predicciones de series temporales de vibración y temperatura que entiendan los cambios de régimen y contextos operacionales.
    
- *Evidencia de verificación:* Script de entrenamiento y curvas de validación.

    - **Módulo de Diagnóstico Adaptativo de Tiempo Continuo - LNN (Asociado a OE-3):** 
    Un clasificador dinámico basado en Redes Neuronales Líquidas (LNN) acoplado a la salida predictiva de la PINN. Este módulo será capaz de identificar y categorizar clústeres de modos de falla específicos en tiempo real, asimilando de manera robusta el ruido, la irregularidad temporal de los datos y los cambios dinámicos del proceso causados por variables exógenas.
    
- *Evidencia de verificación:* Módulo de software ejecutable y matrices de confusión/curvas ROC que evalúen la precisión de la clasificación frente a diferentes niveles de ruido e inestabilidad dinámica simulada.

    - **Capa de Inferencia Prescriptiva mediante Simulación Contrafactual (Asociado a OE-4):** 
    Un algoritmo de optimización restringida que actúe sobre el diagnóstico de la LNN y las proyecciones de la PINN para generar recomendaciones operativas directas (ajustes óptimos de RPM, flujos o presiones) ante la presencia de anomalías. 
    
- *Evidencia de verificación:* Un informe de validación experimental en el entorno simulado que demuestre cuantitativamente mejoras en los indicadores clave definidos, específicamente:

# RECURSOS Y ASPECTOS ECONÓMICOS

}
\label{tab:presupuesto}

| **Tipo de recurso** | **Descripción** | **Justificación técnica** | **Cantidad** | **Costo unit. (COP)** | **Costo total (COP)** |
| --- | --- | --- | --- | --- | --- |
| Capital Humano | Honorarios para dos ingenieros de apoyo medio tiempo durante 6 meses. | Se requiere personal para instalación de sensores, curaduría de datos, implementación de modelos baseline y pruebas de validación. | 2 personas $\times$ 6 meses | \$3.000.000 | \$36.000.000 |
| Tecnologías Duras (Hardware ML) | Estación de trabajo Intel Core Ultra 7 256kf (20 núcleos), GPU NVIDIA RTX 5080 (16 GB VRAM), 32 GB RAM, 512GB NVMe SSD. | Entrenamiento de redes PINN y LNN con datos multimodales (vibración + temperatura). La GPU es indispensable para reducir tiempos de cómputo. | 1 equipo | \$17.999.000 | \$17.999.000 |
| Tecnologías Blandas (Nube) | Horas GPU en AWS EC2 (instancias g4dn.xlarge o superiores) o Google Colab Pro+. | Entrenamientos extensivos de hiperparámetros y arquitecturas LNN que requieren mayor capacidad que la estación local. | 500 horas | \$5.000 | \$2.500.000 |
| Infraestructura | Uso de laboratorio de ingeniería, electricidad, internet de alta velocidad, puesto de trabajo. | Soporte para desarrollo de código, simulación y análisis de datos durante 12 meses. | 12 meses | \$200.000 | \$2.400.000 |
| Publicación | Costo de procesamiento de artículo (APC) en revista científica Q3/Q4 o conferencia internacional. | Se espera un artículo derivado del proyecto (resultados esperados). | 1 | \$2.500.000 | \$2.500.000 |
| Imprevistos | 10\% del subtotal de recursos directos. | Cubrir fluctuaciones de precios, repuestos, licencias adicionales o software complementario. | -- | -- | \$6.139.900 |
| **TOTAL GENERAL** | -- | -- | -- | -- | **\$67.538.900** |

\addcontentsline{toc}{section}{REFERENCIAS}