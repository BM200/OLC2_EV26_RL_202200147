"""Comparación final oficial y réplica voluntaria aislada."""

import streamlit as st

from interfaz.controladores import RAIZ, repetir_prueba_aislada
from interfaz.reportes import comparar, descarga, leer_csv

st.title("Evaluación final")
st.caption("Cinco agentes en las mismas 100 temporadas independientes · Semillas 200000–200099.")

if st.button("Repetir evaluación", icon=":material/replay:", key="repetir_final",
             help="Evalúa los modelos oficiales sin entrenarlos. La réplica solo queda en esta sesión."):
    with st.spinner("Evaluando 500 temporadas…"):
        try:
            st.session_state.replica_final = repetir_prueba_aislada()
        except (OSError, ValueError, KeyError) as error:
            st.error(str(error), title="No se pudo repetir la evaluación")

replica = st.session_state.get("replica_final")
fuente = "Oficial"
if replica:
    fuente = st.segmented_control("Resultados", ("Oficial", "Réplica de esta sesión"),
                                 default="Réplica de esta sesión", key="resultado_final") or "Oficial"
    st.caption("La réplica no sustituye los resultados oficiales.")
try:
    if replica and fuente == "Réplica de esta sesión":
        archivos = replica
    else:
        ruta = RAIZ / "resultados" / "prueba_final"
        archivos = {
            nombre: (ruta / nombre).read_bytes()
            for nombre in ("resumen.csv", "temporadas.csv", "protocolo.json", "crecimiento_vs_agua.png")
        }
    datos = leer_csv(archivos["resumen.csv"])
except (OSError, ValueError) as error:
    st.error(f"No se pudieron leer los resultados de prueba final: {error}")
    st.stop()

mejor = datos.loc[datos["recompensa_promedio"].idxmax()]
with st.container(horizontal=True):
    st.metric("Mayor recompensa media", f"{mejor['recompensa_promedio']:.3f}", mejor["agente"], delta_color="off")
    st.metric("Temporadas registradas", int(datos["temporadas"].sum()))
    st.metric("Agentes comparados", len(datos))

st.header("Comparación de agentes")
comparar(datos, "agente", clave="comparar_final")
st.dataframe(
    datos, hide_index=True,
    column_config={
        "agente": "Agente", "temporadas": "Temporadas",
        "recompensa_promedio": st.column_config.NumberColumn("Recompensa media", format="%.3f"),
        "crecimiento_promedio": st.column_config.NumberColumn("Crecimiento medio", format="%.2f"),
        "agua_promedio": st.column_config.NumberColumn("Riego medio (mm)", format="%.2f"),
        "salud_promedio": st.column_config.NumberColumn("Salud final media", format="%.2f"),
        "supervivencia_porcentaje": st.column_config.NumberColumn("Supervivencia (%)", format="%.0f"),
        "dias_optimos_promedio": st.column_config.NumberColumn("Días óptimos medios", format="%.2f"),
        "dias_ejecutados_promedio": st.column_config.NumberColumn("Días ejecutados medios", format="%.2f"),
    },
    alt="Promedios por agente, incluidos los episodios terminados prematuramente.",
)
st.header("Crecimiento y consumo de agua")
st.image(archivos["crecimiento_vs_agua.png"], width="stretch",
         alt="Dispersión de crecimiento y riego medios por agente; los valores exactos figuran en la tabla.")
st.caption("El consumo se acumula hasta el cierre de cada temporada; los abandonos tempranos pueden reducirlo.")
with st.container(horizontal=True):
    descarga("Descargar temporadas CSV", archivos["temporadas.csv"], "temporadas_prueba_final.csv")
    descarga("Descargar resumen CSV", archivos["resumen.csv"], "resumen_prueba_final.csv")
    descarga("Descargar protocolo JSON", archivos["protocolo.json"], "protocolo_prueba_final.json",
             mime="application/json")
