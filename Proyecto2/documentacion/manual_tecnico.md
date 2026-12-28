# AgroMind

**Manual técnico**

Entorno local de simulación y aprendizaje por refuerzo para el riego de un cultivo de papa.

Universidad de San Carlos de Guatemala · Facultad de Ingeniería

Organización de Lenguajes y Compiladores 2 · Proyecto 2

Mario Rodrigo Balam Churunel · Carné 202200147

Escuela de Vacaciones · Diciembre de 2026

## Contenido

1. Arquitectura y estructura modular
2. Entorno y flujo de interacción
3. Agentes, entrenamiento y persistencia
4. Interfaz y evidencias funcionales
5. Experimentación y resultados cuantitativos
6. Calidad, control de versiones y reproducción

---

# 1. Arquitectura y estructura modular

AgroMind separa las reglas del cultivo, las decisiones de los agentes, la coordinación de experimentos y la presentación. Se ejecuta localmente con Streamlit, sin base de datos ni servicios meteorológicos externos.

![Arquitectura lógica de AgroMind. Las flechas indican el uso de módulos y la salida de artefactos locales; el núcleo agrícola no depende de Streamlit.](diagramas/arquitectura.png)

| Módulo | Responsabilidad |
|---|---|
| app.py · interfaz/ | Entrada, vistas, estado de sesión y adaptación de controles. |
| entorno/ | Transición diaria, discretización y trazabilidad. |
| agentes/ | Políticas de referencia y métodos de aprendizaje tabular. |
| experimentos/ | Ciclos de entrenamiento, validación y evaluación final. |
| servicios/ | Persistencia JSON y exportación de resultados y gráficas. |
| modelos/ · resultados/ · tests/ | Políticas oficiales, evidencia reproducible y pruebas. |

---

## 1.1. Árbol del proyecto

La distribución física permite localizar la implementación y la evidencia sin inspeccionar toda la aplicación. No se necesita copiar la carpeta de modelos personales para usar los modelos oficiales.

![Estructura del proyecto en el explorador del editor. La captura muestra la separación entre código, resultados, documentación y pruebas; el listado inferior deja esas rutas disponibles como texto seleccionable.](capturas/13_estructura_proyecto.png){alto=345}

```text
Proyecto2/
├── app.py                 entrada de Streamlit
├── agentes/ · entorno/    decisiones y dinámica
├── experimentos/         protocolos reproducibles
├── interfaz/ · servicios/ presentación y persistencia
├── modelos/ · resultados/ políticas y métricas oficiales
├── documentacion/         manual, diagramas y capturas
└── tests/                 pruebas automatizadas
```

---

# 2. Entorno y flujo de interacción

Cada temporada dura hasta 90 días. El agente observa el clima del día y escoge un código de acción entre 0 y 3 (0, 5, 10 o 15 mm). La semilla climática controla el calendario de la temporada y es independiente del generador de la política aleatoria.

![Ciclo de observación, decisión y transición. La rama terminal impide solicitar otra acción, mientras que la rama activa devuelve la observación siguiente.](diagramas/entorno.png){alto=300}

El simulador acota la humedad actual más riego y precipitación menos pérdida al intervalo [0, 100]. Según la humedad resultante, ajusta la salud y calcula el crecimiento. La recompensa combina humedad, cambio de salud y coste de riego; la muerte añade −30 y completar el día 90 con vida añade 20 + 0,5 × crecimiento. El agua acumulada cuenta solo el riego, no la lluvia.

El estado discreto indexa fase, nivel de humedad, clima y nivel de salud (3 × 5 × 4 × 4 = 240 estados); con cuatro acciones resultan 960 valores por tabla Q. El modelo no asigna índice de aprendizaje a un estado terminal.

---

# 3. Agentes, entrenamiento y persistencia

Las referencias son: elección aleatoria uniforme, riego fijo de 5 mm y riego por umbral (10 mm si la humedad es menor que 45 %, 0 mm en caso contrario). Q-Learning y SARSA entrenan con política ε-greedy y reducen ε al final de cada episodio; en evaluación eligen el menor código empatado entre máximos, sin explorar ni actualizar Q.

## 3.1. Q-Learning

![Flujo de entrenamiento de Q-Learning. El objetivo no terminal toma el máximo sobre las acciones del estado siguiente, independientemente de la acción que se ejecutará allí.](diagramas/q_learning.png){alto=340}

La actualización común es Q(s, a) ← Q(s, a) + α × [objetivo − Q(s, a)]. Si el episodio termina, el objetivo es r y no se consulta la tabla del estado siguiente.

---

## 3.2. SARSA

![Flujo de entrenamiento de SARSA. La acción siguiente se elige antes de actualizar y se reutiliza en el siguiente paso; volver a sortearla cambiaría la transición usada por el algoritmo.](diagramas/sarsa.png){alto=350}

En una transición no terminal el objetivo de SARSA es r + γ Q(s′, a′). A diferencia de Q-Learning, utiliza la acción a′ de la política de comportamiento, incluso si no maximiza Q. Ambos métodos conservan la tabla entre episodios y reducen ε una sola vez por cierre.

---

## 3.3. Persistencia y separación de modelos

El formato JSON registra la versión, algoritmo, configuración, hiperparámetros, semilla, episodios, epsilon final, esquema de discretización y los 960 valores de Q. La carga valida la compatibilidad antes de reconstruir el agente. El formato no restaura el estado del generador para reanudar exactamente un entrenamiento.

![Modelos persistidos en disco. El listado muestra seis políticas entrenadas más el manifiesto; las rutas se detallan abajo para que no sea necesario ampliar la captura.](capturas/16_modelos_persistidos.png)

```text
modelos/
  q_learning_C1.json   q_learning_C2.json   q_learning_C3.json
  sarsa_C1.json        sarsa_C2.json        sarsa_C3.json
  seleccionados.json
```

El manifiesto apunta a Q-Learning C2 y SARSA C2. Los modelos creados desde la interfaz se guardan en modelos_usuario/ y no reemplazan los oficiales.

---

# 4. Interfaz y evidencias funcionales

## 4.1. Operación de la parcela

![Simulación inicial. Sirve para identificar los indicadores previos a la primera acción y comprobar que la parcela comienza sin crecimiento visible.](capturas/01_simulacion_inicial.png)

![Simulación intermedia. El cambio de tamaño de las plantas y los indicadores ilustran la evolución del estado tras aplicar decisiones de riego.](capturas/02_simulacion_intermedia.png)

---

## 4.2. Cierre y registro diario

![Temporada finalizada. El cierre distingue el último estado de una observación activa y deshabilita el avance.](capturas/03_temporada_finalizada.png)

![Trazabilidad diaria. La tabla vincula día, clima, acción y resultados; permite auditar la simulación y descargar el registro en CSV.](capturas/04_trazabilidad_diaria.png)

---

## 4.3. Carga y configuración

![Carga de un modelo JSON. El selector permite iniciar una simulación con un agente entrenado compatible sin reentrenarlo.](capturas/05_carga_modelo.png)

![Configuración de entrenamiento. El formulario separa la edición de parámetros del inicio explícito del entrenamiento.](capturas/06_configuracion_entrenamiento.png)

---

## 4.4. Seguimiento y guardado

![Entrenamiento finalizado en la interfaz. La vista muestra progreso completado, métricas y curva del entrenamiento personal; no representa el protocolo oficial.](capturas/07_entrenamiento_finalizado.png)

![Guardado de un modelo personal. La confirmación indica que se creó un archivo separado de la biblioteca oficial.](capturas/08_guardar_modelo.png)

---

## 4.5. Consulta de experimentos

![Vista de experimentación con curvas y configuraciones. La captura documenta cómo acceder a la comparación de ambas familias de políticas.](capturas/09_comparacion_configuraciones.png)

![Vista de resultados de validación. Permite contrastar las seis configuraciones antes de consultar la selección C2 mostrada en la cabecera de Experimentación.](capturas/10_seleccion_modelos.png)

---

## 4.6. Evaluación en la interfaz

![Comparación de cinco agentes en la aplicación. La captura muestra el acceso a métricas y descargas; el análisis usa los CSV oficiales y no los valores rasterizados.](capturas/11_evaluacion_cinco_agentes.png)

![Vista del compromiso entre crecimiento y consumo. La captura ubica la gráfica en la interfaz; para interpretar los datos se usa la figura original en la sección 5.](capturas/12_crecimiento_consumo.png){alto=275}

---

# 5. Experimentación y resultados cuantitativos

Se entrenaron seis políticas independientes (tres por algoritmo), con 2000 episodios por política y semillas climáticas 0–1999. La semilla del agente fue 202200147. En cada corrida se usó ε inicial = 1, mínimo = 0,05 y decaimiento = 0,995.

| Configuración | α | γ |
|---|---:|---:|
| C1 | 0,1 | 0,95 |
| C2 | 0,2 | 0,95 |
| C3 | 0,1 | 0,99 |

![Original experimental: curvas de recompensa de Q-Learning. La media móvil de 100 episodios permite comparar tendencias, no solo episodios extremos.](../resultados/graficas/entrenamiento_q_learning.png){alto=165}

![Original experimental: curvas de recompensa de SARSA. Muestran la variabilidad entre episodios y la evolución de cada configuración.](../resultados/graficas/entrenamiento_sarsa.png){alto=165}

En C2, la recompensa media de los primeros y últimos 100 episodios pasó de −148,85 a 459,12 en Q-Learning y de −152,99 a 455,52 en SARSA. C1 cerró el entrenamiento con una media mayor que C2 en ambos algoritmos, pero C2 ganó en validación. Por eso la selección se hizo con semillas reservadas y no con la última media móvil de entrenamiento.

---

## 5.1. Validación y selección

La validación utilizó 100 temporadas por configuración con semillas 100000–100099, disjuntas del entrenamiento. La selección maximizó la recompensa media; en empate exacto gana el menor identificador. No se reentrenaron las políticas después de seleccionar.

| Algoritmo | C1 | C2 | C3 |
|---|---:|---:|---:|
| Q-Learning | 445,666 | 480,729 | 451,300 |
| SARSA | 462,859 | 469,735 | 467,510 |

![Original experimental: recompensa media de validación. C2 lideró ambos algoritmos y quedó como política seleccionada para la prueba final.](../resultados/graficas/validacion_recompensa.png){alto=220}

![Original experimental: métricas agrícolas de validación. Todas las configuraciones sobrevivieron; Q-Learning C2 logró 84,41 días óptimos, mientras Q-Learning C3 registró el menor riego medio (364,70 mm).](../resultados/graficas/validacion_metricas.png){alto=235}

---

## 5.2. Prueba final independiente

Se ejecutaron 500 temporadas (100 por agente), con las mismas semillas climáticas 200000–200099 para los cinco agentes. El baseline aleatorio usó semilla climática + 300000. Las dos políticas C2 se cargaron sin modificar sus tablas.

| Agente | Recomp. | Crec. | Salud | Riego mm | Superv. % | Días ópt. | Días ejec. |
|---|---:|---:|---:|---:|---:|---:|---:|
| Q-Learning C2 | 478,217 | 173,694 | 99,88 | 371,50 | 100 | 83,87 | 90,00 |
| SARSA C2 | 467,154 | 170,828 | 99,81 | 371,45 | 100 | 81,46 | 90,00 |
| Riego por umbral | 378,300 | 143,320 | 100,00 | 361,90 | 100 | 53,32 | 90,00 |
| Riego fijo | −18,470 | 72,648 | 19,28 | 319,95 | 28 | 27,16 | 63,99 |
| Aleatorio | −185,470 | 22,826 | 0,00 | 249,45 | 0 | 7,60 | 32,36 |

![Original experimental: comparación de los cinco agentes. Los paneles muestran por qué el agua acumulada no debe interpretarse aisladamente: el riego fijo y el aleatorio terminaron antes con mayor frecuencia.](../resultados/prueba_final/comparacion_agentes.png)

---

## 5.3. Crecimiento frente al uso de agua

![Original experimental: crecimiento final medio frente a riego acumulado medio. El punto de riego por umbral representa una alternativa de menor consumo entre las políticas con supervivencia completa.](../resultados/prueba_final/crecimiento_vs_agua.png)

Q-Learning C2 obtuvo 11,063 puntos más de recompensa media que SARSA C2 y 2,866 unidades más de crecimiento con solo 0,05 mm adicionales de riego medio. El riego por umbral ahorró 9,60 mm respecto a Q-Learning C2, mantuvo el 100 % de supervivencia y obtuvo 30,374 unidades menos de crecimiento. El menor riego de los agentes fijo y aleatorio no demuestra mayor eficiencia, debido a sus menores duraciones y tasas de supervivencia.

Estas comparaciones describen la simulación y las semillas evaluadas. No constituyen evidencia agronómica de campo, intervalos de confianza ni una garantía para otros escenarios.

---

# 6. Calidad, control de versiones y reproducción

## 6.1. Pruebas y aseguramiento de calidad

![Ejecución de pytest en la terminal. La captura documenta la evidencia de regresión; el total y el comando de verificación se repiten como texto.](capturas/14_pruebas_unitarias.png)

**Verificación de esta edición:** 179 pruebas aprobadas. La suite abarca transición y cierre del entorno, discretización, agentes, actualización tabular, persistencia, separación de semillas y controles de la interfaz.

```powershell
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q
```

## 6.2. Inicio local

Desde Proyecto2, con Python 3.13 y las dependencias del proyecto instaladas en el entorno virtual:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

El entrenamiento y la réplica de evaluación se activan de forma explícita en la interfaz. Si se reinicia el servidor, se pierde el estado de sesión; los modelos personales guardados y los resultados oficiales permanecen en disco.

---

## 6.3. Desarrollo incremental y control de versiones

![Historial de commits. La evidencia muestra la integración progresiva de simulación, aprendizaje, resultados e interfaz; los hitos se transcriben abajo para facilitar su lectura.](capturas/15_historial_commits.png){alto=340}

| Commit | Hito |
|---|---|
| 92bf002 · c016906 | Discretización e integración del entorno. |
| b9363ab · 0317eb3 · 8e5a9c1 | Baselines, Q-Learning y SARSA. |
| 20ca678 | Pipeline de entrenamiento y persistencia. |
| ef0d130 | Experimentos reproducibles de hiperparámetros. |
| 94a79aa | Modelos entrenados y resultados de validación. |
| 5dc48b6 · f9844e9 | Implementación y resultados de la prueba final. |
| bc584c3 · f10177c | Implementación e integración de la interfaz. |

**Fuentes primarias del manual:** código y pruebas del proyecto; capturas facilitadas en documentacion/capturas/; datos en resultados/protocolo.json, resultados/validacion/resumen.csv y resultados/prueba_final/resumen.csv. Los diagramas son de elaboración propia y las seis gráficas de la sección 5 son los PNG originales de los experimentos.
