"""Consulta de los artefactos oficiales del protocolo de experimentación."""

import json

import pandas as pd
import streamlit as st

from interfaz.controladores import RAIZ
from interfaz.reportes import NOMBRES, comparar, curva_recompensa, descarga, leer_csv

st.title("Experimentación")
st.caption("Seis configuraciones oficiales · 2000 episodios y 100 temporadas de validación por configuración.")
try:
    resultados = RAIZ / "resultados"
    protocolo = json.loads((resultados / "protocolo.json").read_text(encoding="utf-8"))
    seleccion = json.loads((RAIZ / "modelos" / "seleccionados.json").read_text(encoding="utf-8"))
    csv_entrenamiento = (resultados / "entrenamiento" / "episodios.csv").read_bytes()
    csv_resumen = (resultados / "validacion" / "resumen.csv").read_bytes()
    csv_temporadas = (resultados / "validacion" / "temporadas.csv").read_bytes()
except (OSError, ValueError) as error:
    st.error(f"No se pudieron leer los resultados oficiales: {error}")
    st.stop()

with st.container(horizontal=True):
    for algoritmo, datos in seleccion.items():
        st.metric(f"{NOMBRES[algoritmo]} · Seleccionado", datos["identificador"],
                  f"{datos['recompensa_promedio']:.3f} puntos de validación", delta_color="off")
criterio = protocolo["criterio"]
st.caption(criterio)

st.header("Curvas de entrenamiento")
algoritmo = st.segmented_control("Algoritmo", tuple(NOMBRES), format_func=NOMBRES.__getitem__,
                                default="q_learning", key="experimento_algoritmo")
if algoritmo is not None:
    datos = leer_csv(csv_entrenamiento)
    curva_recompensa(datos.loc[datos["algoritmo"] == algoritmo], clave="curva_oficial")

st.header("Resultados de validación")
resumen = leer_csv(csv_resumen)
resumen["Política"] = resumen["algoritmo"].map(NOMBRES) + " " + resumen["identificador"]
comparar(resumen, "Política", clave="comparar_validacion")
st.dataframe(
    resumen.drop(columns=["algoritmo", "identificador"]),
    column_order=["Política", "recompensa_promedio", "crecimiento_promedio", "agua_promedio",
                  "salud_promedio", "supervivencia_porcentaje", "dias_optimos_promedio",
                  "dias_ejecutados_promedio", "temporadas"],
    column_config={
        "recompensa_promedio": st.column_config.NumberColumn("Recompensa media", format="%.3f"),
        "crecimiento_promedio": st.column_config.NumberColumn("Crecimiento medio", format="%.2f"),
        "agua_promedio": st.column_config.NumberColumn("Riego medio (mm)", format="%.2f"),
        "salud_promedio": st.column_config.NumberColumn("Salud final media", format="%.2f"),
        "supervivencia_porcentaje": st.column_config.NumberColumn("Supervivencia (%)", format="%.0f"),
        "dias_optimos_promedio": st.column_config.NumberColumn("Días óptimos medios", format="%.2f"),
        "dias_ejecutados_promedio": st.column_config.NumberColumn("Días ejecutados medios", format="%.2f"),
        "temporadas": "Temporadas",
    },
    hide_index=True, alt="Resultados de las seis configuraciones en las mismas temporadas de validación.",
)

st.subheader("Hiperparámetros")
configuraciones = pd.json_normalize(protocolo["configuraciones"])
configuraciones["algoritmo"] = configuraciones["algoritmo"].map(NOMBRES)
configuraciones.columns = configuraciones.columns.str.removeprefix("hiperparametros.")
st.dataframe(configuraciones, hide_index=True, alt="Hiperparámetros y semillas de los seis entrenamientos oficiales.")
with st.container(horizontal=True):
    descarga("Descargar episodios CSV", csv_entrenamiento, "episodios_oficiales.csv")
    descarga("Descargar validación CSV", csv_temporadas, "temporadas_validacion.csv")
    descarga("Descargar resumen CSV", csv_resumen, "resumen_validacion.csv")
