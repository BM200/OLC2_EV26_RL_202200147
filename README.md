# AgroMind

AgroMind es un simulador local de riego para un cultivo de papa. Permite comparar Q-Learning y SARSA con tres estrategias de referencia —riego aleatorio, fijo y por umbral—, entrenar políticas personales y consultar resultados reproducibles mediante una interfaz de Streamlit. Es un proyecto académico de simulación, no un sistema de control agronómico de campo.

## Información académica

- **Universidad de San Carlos de Guatemala**, Facultad de Ingeniería
- **Curso:** Organización de Lenguajes y Compiladores 2
- **Proyecto 2:** Escuela de Vacaciones, diciembre de 2026
- **Estudiante:** Mario Rodrigo Balam Churunel
- **Carné:** 202200147

## Tecnologías

Python 3.13, NumPy para las tablas Q, Streamlit para la interfaz, Pandas para los datos, Matplotlib y Plotly para las gráficas y pytest para las pruebas. Los modelos se almacenan en JSON y los registros se exportan en CSV.

## Estructura del repositorio

| Ruta | Contenido |
|---|---|
| [Proyecto2/app.py](Proyecto2/app.py) · [interfaz/](Proyecto2/interfaz/) | Entrada y vistas de Streamlit. |
| [entorno/](Proyecto2/entorno/) | Simulador agrícola, discretización y trazabilidad. |
| [agentes/](Proyecto2/agentes/) | Q-Learning, SARSA y agentes de referencia. |
| [experimentos/](Proyecto2/experimentos/) · [servicios/](Proyecto2/servicios/) | Entrenamiento, validación, prueba final, persistencia y reportes. |
| [modelos/](Proyecto2/modelos/) · [resultados/](Proyecto2/resultados/) | Políticas oficiales y resultados de entrenamiento, validación y prueba final. |
| [tests/](Proyecto2/tests/) · [documentacion/](Proyecto2/documentacion/) | Pruebas automatizadas, manuales y figuras. |

## Instalación y ejecución en Windows

Instala [Python 3.13](https://www.python.org/downloads/) con pip. Desde la raíz de un clon del repositorio, abre PowerShell y ejecuta:

```powershell
cd Proyecto2
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Si no tienes el lanzador `py` y `python --version` indica 3.13, sustituye `py -3.13` por `python`. No es necesario activar el entorno virtual. Abre la URL local indicada en la terminal (por defecto, http://localhost:8501).

## Pruebas

Desde [Proyecto2/](Proyecto2/):

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Reproducir experimentos y prueba final

Desde [Proyecto2/](Proyecto2/), estos comandos ejecutan los protocolos completos. **Úsalos en una copia de trabajo si quieres conservar intactos los modelos y resultados oficiales:** cada módulo escribe sus salidas en las rutas del proyecto.

```powershell
# Entrena seis configuraciones (2000 episodios cada una) y valida 100 temporadas por configuración.
.\.venv\Scripts\python.exe -m experimentos.experimentacion

# Evalúa las dos políticas C2 seleccionadas y los tres baselines: 500 temporadas, sin entrenar.
.\.venv\Scripts\python.exe -m experimentos.prueba_final
```

La prueba final se puede ejecutar por separado con los modelos C2 versionados. Usa semillas climáticas 200000–200099, distintas de las de entrenamiento y validación. Los resultados quedan en [resultados/prueba_final/](Proyecto2/resultados/prueba_final/). En Streamlit, **Repetir evaluación** permite consultar una réplica en la sesión sin sobrescribir los resultados oficiales.

## Modelos y manuales

- [Modelos oficiales](Proyecto2/modelos/): seis archivos JSON. El [manifiesto](Proyecto2/modelos/seleccionados.json) identifica las políticas [Q-Learning C2](Proyecto2/modelos/q_learning_C2.json) y [SARSA C2](Proyecto2/modelos/sarsa_C2.json). Los modelos personales se guardan aparte en `Proyecto2/modelos_usuario/`.
- [Manual de usuario (PDF)](Proyecto2/documentacion/Manual_usuario_AgroMind.pdf): instalación, simulación, entrenamiento y consulta de resultados.
- [Manual técnico (PDF)](Proyecto2/documentacion/Manual_tecnico_AgroMind.pdf): arquitectura, algoritmos, protocolos y análisis cuantitativo.
