"""Lectura de informes y visualización interactiva para las vistas."""

from io import BytesIO

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

COLORES = ("#347352", "#A35831", "#326C83", "#764E78", "#677547")
NOMBRES = {"q_learning": "Q-Learning", "sarsa": "SARSA"}


@st.cache_data(max_entries=12)
def leer_csv(contenido: bytes) -> pd.DataFrame:
    return pd.read_csv(BytesIO(contenido))


def descarga(etiqueta: str, contenido: bytes, nombre: str, *, mime: str = "text/csv") -> None:
    st.download_button(etiqueta, contenido, nombre, mime, on_click="ignore", key=f"descarga_{nombre}")


def curva_recompensa(datos: pd.DataFrame, *, clave: str) -> None:
    figura = go.Figure()
    for color, (nombre, grupo) in zip(COLORES, datos.groupby("identificador", sort=True)):
        grupo = grupo.sort_values("episodio")
        figura.add_scatter(
            x=grupo["episodio"], y=grupo["recompensa_total"], mode="lines", name=f"{nombre} · episodio",
            line={"color": color, "width": 1}, opacity=0.35,
        )
        if len(grupo) >= 100:
            figura.add_scatter(
                x=grupo["episodio"], y=grupo["recompensa_total"].rolling(100).mean(),
                mode="lines", name=f"{nombre} · media móvil (100)", line={"color": color, "width": 2.5},
            )
    figura.update_layout(xaxis_title="Índice de episodio", yaxis_title="Recompensa total (puntos)",
                         legend={"orientation": "h", "y": -0.25}, height=400)
    st.plotly_chart(figura, key=clave, alt="Recompensa por episodio y media móvil cuando hay 100 episodios.")


def comparar(datos: pd.DataFrame, categoria: str, *, clave: str) -> None:
    opciones = {
        "Recompensa": ("recompensa_promedio", "Recompensa media (puntos)"),
        "Agua de riego": ("agua_promedio", "Agua media (mm)"),
        "Crecimiento": ("crecimiento_promedio", "Crecimiento final medio (unidades)"),
        "Salud": ("salud_promedio", "Salud final media (puntos)"),
        "Supervivencia": ("supervivencia_porcentaje", "Supervivencia (%)"),
        "Días óptimos": ("dias_optimos_promedio", "Días con humedad óptima"),
    }
    opcion = st.selectbox("Métrica de comparación", list(opciones), key=f"{clave}_metrica")
    columna, etiqueta = opciones[opcion]
    figura = px.bar(
        datos, x=categoria, y=columna, color=categoria, color_discrete_sequence=COLORES,
        labels={columna: etiqueta, categoria: "Política"}, height=380,
    )
    figura.update_layout(showlegend=False)
    st.plotly_chart(figura, key=clave, alt=f"Comparación de {etiqueta.lower()} entre las políticas.")
