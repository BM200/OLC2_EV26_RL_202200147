# AgroMind

**Manual de usuario**

Guía para simular temporadas de riego, entrenar modelos personales y consultar los resultados de AgroMind.

Universidad de San Carlos de Guatemala · Facultad de Ingeniería

Organización de Lenguajes y Compiladores 2 · Proyecto 2

Mario Rodrigo Balam Churunel · Carné 202200147

Escuela de Vacaciones · Diciembre de 2026

## Contenido

1. Introducción, requisitos e instalación
2. Navegación y elección del agente
3. Simulación e indicadores agrícolas
4. Trazabilidad diaria
5. Entrenamiento y modelos personales
6. Experimentación y evaluación final
7. Descargas y solución de problemas

---

# 1. Introducción e instalación

AgroMind simula el riego de una parcela de papa. Sirve para observar cómo una política responde al clima, comparar estrategias bajo las mismas condiciones y explorar el entrenamiento de modelos. Es una herramienta educativa: sus resultados no sustituyen recomendaciones agronómicas de campo.

## 1.1. Requisitos

Windows, acceso al repositorio, Python 3.13 con pip, PowerShell y un navegador moderno. La instalación inicial necesita acceso a los paquetes de Python; la simulación y la consulta de los resultados oficiales funcionan localmente y no requieren cuentas ni servicios meteorológicos.

## 1.2. Preparar Python y el entorno virtual

Instala Python 3.13 desde python.org. En el instalador de Windows, habilita pip y, si está disponible, el lanzador py. Abre PowerShell en la raíz del repositorio y ejecuta:

```powershell
cd Proyecto2
py -3.13 --version
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Si py no está disponible pero python apunta a Python 3.13, usa python -m venv .venv. Los comandos llaman directamente al intérprete del entorno; no hace falta activarlo ni cambiar la política de PowerShell.

## 1.3. Iniciar la aplicación

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Abre la URL Local que indique la terminal (normalmente http://localhost:8501). Mantén la terminal abierta mientras uses AgroMind. Para detener la aplicación, vuelve a esa terminal y presiona Ctrl+C.

---

# 2. Navegación y elección del agente

El menú lateral abre **Simulación**, para manejar una parcela; **Entrenamiento**, para producir modelos personales; **Experimentación**, para consultar los ensayos oficiales; y **Evaluación final**, para comparar los cinco agentes.

![Pantalla inicial de Simulación. Los indicadores y controles están disponibles antes de que se registre la primera decisión.](capturas/01_simulacion_inicial.png "Figura 01")

En **Configurar una temporada**, selecciona el agente y escribe la **Semilla climática**. Pulsa **Iniciar temporada** para aplicar la configuración. Conserva la misma semilla cuando quieras comparar agentes bajo el mismo clima.

| Agente | Qué hace |
|---|---|
| Riego por umbral | Aplica 10 mm si la humedad es menor que 45 %; en otro caso no riega. |
| Riego fijo | Aplica 5 mm cada día. |
| Aleatorio | Elige entre las cuatro acciones de riego posibles. |
| Q-Learning | Usa una política entrenada de su biblioteca o de un JSON compatible. |
| SARSA | Usa su propia política entrenada. Requiere un modelo SARSA. |

---

## 2.1. Cargar modelos entrenados

1. En **Simulación**, elige **Q-Learning** o **SARSA**.
2. En **Origen del modelo**, selecciona **Biblioteca** para elegir un modelo oficial o uno personal guardado del mismo algoritmo. El modelo oficial seleccionado en ambos algoritmos es C2.
3. Si tienes un archivo externo, elige **Cargar JSON**, adjunta un modelo exportado por AgroMind y pulsa **Iniciar temporada**. El modelo debe coincidir con el algoritmo elegido.

![Selector de origen y carga de JSON. El archivo se usa para tomar decisiones en la parcela; no vuelve a entrenarse.](capturas/05_carga_modelo.png "Figura 02")

# 3. Simulación día por día

Pulsa **Avanzar un día** para ejecutar exactamente una transición. El agente usa el clima del día que se procesa; después se muestra el estado siguiente. La **Última acción** y la **Última recompensa** se refieren al día que acaba de procesarse.

![Parcela durante una temporada. El tamaño de las plantas refleja el crecimiento acumulado y los indicadores muestran la observación vigente.](capturas/02_simulacion_intermedia.png "Figura 03")

---

## 3.1. Completar, reiniciar e interpretar

Pulsa **Completar temporada** para procesar los días restantes hasta el día 90 o hasta la muerte del cultivo. Cuando se alcanza ese estado terminal, ya no puedes avanzar. **Reiniciar** vuelve al día 1 con la configuración activa y borra el historial de la temporada; descarga la traza antes si quieres conservarla. Para cambiar el agente, el modelo o la semilla, pulsa **Iniciar temporada** con la nueva configuración.

![Temporada finalizada. El estado terminal señala que no quedan más decisiones; revisa si el cultivo sobrevivió al cierre.](capturas/03_temporada_finalizada.png "Figura 04")

| Indicador | Cómo interpretarlo |
|---|---|
| Día y fase | La fase es temprana (1–30), media (31–60) o tardía (61–90). |
| Clima actual | Soleado, nublado, lluvia ligera o lluvia fuerte. |
| Humedad (%) | 45–75 % es el rango óptimo del simulador. |
| Salud (0–100) | Indica la condición de la planta. Si llega a 0, la temporada termina. |
| Crecimiento | La barra compara el valor acumulado con el máximo de 180 unidades. |
| Riego acumulado | Milímetros aportados por el agente; no incluye lluvia. |
| Acción y recompensas | Las acciones 0, 1, 2 y 3 equivalen a 0, 5, 10 y 15 mm. La recompensa acumulada suma las de los días ejecutados. |

---

# 4. Trazabilidad diaria

Tras avanzar por lo menos un día, ve a **Trazabilidad diaria**, debajo de la parcela. Cada fila corresponde a un día procesado y registra el clima, la acción, el riego, la humedad antes y después, la salud, el crecimiento, las recompensas y si la transición terminó la temporada.

![Tabla de trazabilidad con las decisiones diarias. Sirve para comprobar qué acción produjo cada resultado y cuál fue el último día procesado.](capturas/04_trazabilidad_diaria.png "Figura 05")

Pulsa **Descargar trazabilidad CSV** para guardar las filas registradas hasta ese momento. Si necesitas comparar dos agentes día por día, ejecuta cada uno con la misma semilla y guarda sus CSV con nombres distintos. Si un cultivo muere antes, su archivo puede tener menos filas.

---

# 5. Entrenamiento personal

En **Entrenamiento**, elige **Q-Learning** o **SARSA**. Indica los episodios y la semilla del agente. En **Hiperparámetros**, ajusta alpha, gamma, epsilon inicial, epsilon mínimo y decaimiento, o conserva los valores sugeridos para una primera prueba. El epsilon mínimo no puede superar al inicial.

![Formulario de configuración. Editar los campos no inicia el entrenamiento; el botón Entrenar agente lo confirma.](capturas/06_configuracion_entrenamiento.png "Figura 06")

Pulsa **Entrenar agente** y espera a que termine. Para familiarizarte con el proceso puedes probar pocos episodios: un entrenamiento corto sirve para verificar el flujo, no para igualar los resultados oficiales.

![Entrenamiento completado. La vista muestra episodios ejecutados, recompensa, supervivencia, epsilon final y la curva de recompensa.](capturas/07_entrenamiento_finalizado.png "Figura 07")

---

## 5.1. Guardar, descargar e inspeccionar

Después de entrenar, **Descargar registros CSV** guarda los resultados de los episodios. Pulsa **Guardar modelo en mi biblioteca** para conservar la política en modelos_usuario/. Se habilita **Descargar modelo JSON**; el modelo también aparece en la biblioteca de Simulación para su algoritmo. Los archivos oficiales no se reemplazan.

![Confirmación de guardado personal. El modelo queda disponible en el selector de Simulación y se puede descargar como JSON.](capturas/08_guardar_modelo.png "Figura 08")

Para revisar un JSON sin simular, usa **Cargar un modelo externo** y **Cargar para inspección** en Entrenamiento. La ficha muestra los parámetros guardados; para usar la política en la parcela debes seleccionarla en Simulación.

---

# 6. Experimentación y evaluación

## 6.1. Consultar las configuraciones oficiales

En **Experimentación**, cambia entre **Q-Learning** y **SARSA** para ver las tres curvas de cada algoritmo. La línea por episodio muestra las fluctuaciones; la media móvil de 100 episodios facilita ver la tendencia. La cabecera indica la configuración seleccionada: **C2** en ambos algoritmos.

![Cabecera y curvas de Experimentación. La cabecera identifica las políticas seleccionadas y el gráfico permite comparar el entrenamiento por algoritmo.](capturas/09_comparacion_configuraciones.png "Figura 09")

En **Resultados de validación**, cambia la **Métrica de comparación** para revisar recompensa, crecimiento, riego, salud, supervivencia o días óptimos. La tabla muestra los valores exactos y la sección **Hiperparámetros** detalla las configuraciones.

![Resultados de validación. Las barras comparan las configuraciones en la métrica elegida y la tabla permite verificar los valores.](capturas/10_seleccion_modelos.png "Figura 10")

---

## 6.2. Comparar los cinco agentes

En **Evaluación final**, consulta las 500 temporadas oficiales: 100 por agente con las mismas semillas climáticas. Puedes cambiar la métrica del gráfico y consultar los promedios exactos en la tabla. **Repetir evaluación** es opcional: usa las políticas oficiales sin entrenarlas y deja la réplica solo en la sesión, sin modificar los archivos originales.

![Comparación final. La recompensa es una medida de desempeño, pero debe leerse junto con supervivencia, riego y duración.](capturas/11_evaluacion_cinco_agentes.png "Figura 11")

![Crecimiento frente a agua de riego. Más arriba significa mayor crecimiento medio; más a la derecha, más agua acumulada. Lee el riego junto a los días ejecutados: una muerte temprana puede reducir el consumo total.](capturas/12_crecimiento_consumo.png "Figura 12")

---

# 7. Descargas y problemas frecuentes

## 7.1. Reportes disponibles

| Vista | Descargas |
|---|---|
| Simulación | Trazabilidad diaria de la temporada activa, en CSV. |
| Entrenamiento | Registros del entrenamiento personal, en CSV, y modelo personal guardado, en JSON. |
| Experimentación | Episodios de entrenamiento oficial, temporadas de validación y resumen, en CSV. |
| Evaluación final | Temporadas y resumen de la fuente elegida, en CSV, y protocolo, en JSON. |

Al abrir los CSV en una hoja de cálculo, importa el archivo como UTF-8 y selecciona la coma como separador si los datos aparecen en una sola columna.

## 7.2. Solución de problemas

| Problema | Acción recomendada |
|---|---|
| No se reconoce py | Verifica la instalación de Python. Si python --version muestra 3.13, usa python en lugar de py -3.13 al crear el entorno. |
| No se encuentra Streamlit | Usa el intérprete de .venv y reinstala las dependencias desde Proyecto2. |
| El puerto 8501 está ocupado | Abre la URL que indique la terminal o agrega --server.port 8502 al comando de inicio. |
| No se puede cargar un JSON | Usa un archivo completo exportado por AgroMind y elige el algoritmo correspondiente. |
| Avanzar un día está deshabilitado | La temporada terminó. Descarga la traza si la necesitas y pulsa Reiniciar. |
| No aparece la descarga de trazabilidad | Avanza al menos un día para crear la primera fila. |
| El entrenamiento tarda | Mantén abierta la sesión y observa la barra de progreso. Para una práctica inicial, reduce los episodios. |
| Se perdió la temporada tras reiniciar el servidor | El estado de sesión no se conserva al reiniciar el servidor; exporta los CSV y guarda los modelos antes de cerrarlo. |

Para consultar las reglas del entorno, los algoritmos y el protocolo experimental, utiliza el manual técnico de AgroMind.
