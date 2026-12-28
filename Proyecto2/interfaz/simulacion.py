"""Vista de simulación interactiva y trazabilidad."""

from pathlib import Path

import pandas as pd
import streamlit as st

from interfaz.controladores import (
    AGENTES, MODELOS_USUARIO, RAIZ, TemporadaInteractiva, cargar_modelo_subido,
)
from interfaz.parcela import CLIMAS, CRECIMIENTO_MAXIMO, dibujar_parcela
from servicios import cargar_modelo

st.title("Parcela de papa")
st.caption("Simulación agrícola · Observa cómo las decisiones de riego afectan el cultivo.")

if "temporada" not in st.session_state:
    st.session_state.temporada = TemporadaInteractiva("Riego por umbral", 147)

with st.expander("Configurar una temporada", icon=":material/tune:"):
    with st.container(horizontal=True, vertical_alignment="bottom"):
        agente = st.selectbox("Agente", AGENTES, key="sim_agente", persist_state="session")
        semilla = st.number_input(
            "Semilla climática", min_value=0, max_value=2**31 - 1, value=147, step=1,
            key="sim_semilla", persist_state="session",
        )
    archivo = None
    ruta = None
    fuente = None
    if agente in ("Q-Learning", "SARSA"):
        fuente = st.segmented_control(
            "Origen del modelo", ("Biblioteca", "Cargar JSON"), default="Biblioteca",
            key="sim_fuente", persist_state="session",
        )
        algoritmo = "q_learning" if agente == "Q-Learning" else "sarsa"
        if fuente == "Biblioteca":
            rutas = [
                RAIZ / "modelos" / f"{algoritmo}_C2.json",
                *(RAIZ / "modelos" / f"{algoritmo}_{clave}.json" for clave in ("C1", "C3")),
                *sorted(MODELOS_USUARIO.glob(f"{algoritmo}_*.json"), reverse=True),
            ]
            ruta = st.selectbox(
                "Modelo entrenado", [ruta for ruta in rutas if ruta.is_file()],
                format_func=lambda ruta: ruta.name + (" · personal" if ruta.parent == MODELOS_USUARIO else ""),
                key=f"sim_modelo_{algoritmo}", persist_state="session",
            )
        elif fuente == "Cargar JSON":
            archivo = st.file_uploader("Modelo de AgroMind (.json)", type="json", key="sim_archivo")
    if st.button("Iniciar temporada", type="primary", key="sim_iniciar"):
        try:
            modelo = cargar_modelo_subido(archivo.getvalue()) if archivo else (
                cargar_modelo(Path(ruta)) if ruta else None
            )
            st.session_state.temporada = TemporadaInteractiva(agente, semilla, modelo)
        except (OSError, ValueError) as error:
            st.error(str(error), title="No se inició la temporada")

temporada = st.session_state.temporada
with st.container(horizontal=True):
    if st.button("Avanzar un día", type="primary", disabled=temporada.simulador.estado.terminado,
                 key="sim_avanzar", icon=":material/skip_next:"):
        temporada.avanzar()
        st.rerun()
    if st.button("Completar temporada", disabled=temporada.simulador.estado.terminado, key="sim_completar"):
        temporada.completar()
        st.rerun()
    if st.button("Reiniciar", icon=":material/restart_alt:", key="sim_reiniciar"):
        temporada.reiniciar()
        st.rerun()

estado = temporada.simulador.estado
ultimo = temporada.historial[-1] if temporada.historial else None
riego = ultimo.riego_mm if ultimo else 0
modelo_actual = f" · Modelo {temporada.modelo.configuracion.identificador}" if temporada.modelo else ""
st.caption(f"{temporada.nombre}{modelo_actual} · Semilla {temporada.semilla} · Fase {estado.fase}")
with st.container(horizontal=True):
    st.metric("Día actual", f"{estado.dia} / 90")
    st.metric("Clima actual", CLIMAS[estado.clima])
    st.metric("Humedad", f"{estado.humedad} %")
    st.metric("Salud", f"{estado.salud} / 100")

st.image(
    dibujar_parcela(estado, riego), width="stretch",
    alt=f"Parcela con clima {CLIMAS[estado.clima].lower()}, humedad {estado.humedad} %, "
        f"salud {estado.salud} y crecimiento acumulado {estado.crecimiento:.1f}.",
)
st.progress(min(1.0, estado.crecimiento / CRECIMIENTO_MAXIMO),
            text=f"Crecimiento: {estado.crecimiento:.1f} / {CRECIMIENTO_MAXIMO}"
                 f" · {estado.crecimiento / CRECIMIENTO_MAXIMO:.1%} del máximo")
with st.container(horizontal=True):
    st.metric("Riego acumulado", f"{estado.agua_acumulada} mm")
    st.metric("Última acción", f"{ultimo.accion} · {riego} mm" if ultimo else "—")
    st.metric("Última recompensa", f"{ultimo.resultado.recompensa:+.1f}" if ultimo else "—")
    st.metric("Recompensa acumulada", f"{estado.recompensa_acumulada:.1f}")

if estado.terminado:
    if estado.salud:
        st.success("El cultivo completó la temporada.", title="Temporada terminada")
    else:
        st.warning(f"El cultivo murió el día {estado.dia}.", title="Temporada terminada")
else:
    st.badge("Temporada en curso", icon=":material/monitor_heart:", color="green")

st.header("Trazabilidad diaria")
if temporada.historial:
    datos = pd.DataFrame([
        {
            "Día": dia.resultado.dia_procesado, "Fase": dia.estado_inicial.fase,
            "Clima": CLIMAS[dia.estado_inicial.clima], "Acción": dia.accion, "Riego (mm)": dia.riego_mm,
            "Humedad inicial (%)": dia.estado_inicial.humedad, "Humedad final (%)": dia.resultado.estado.humedad,
            "Salud": dia.resultado.estado.salud, "Crecimiento": dia.resultado.estado.crecimiento,
            "Recompensa": dia.resultado.recompensa, "Recompensa acumulada": dia.resultado.estado.recompensa_acumulada,
            "Temporada terminada": dia.resultado.estado.terminado,
        }
        for dia in temporada.historial
    ])
    st.dataframe(datos, hide_index=True, alt="Clima, acción y resultados de cada día procesado.")
    st.download_button("Descargar trazabilidad CSV", datos.to_csv(index=False).encode("utf-8-sig"),
                       "trazabilidad.csv", "text/csv", on_click="ignore")
else:
    st.caption("Avanza un día para registrar la primera decisión.")
