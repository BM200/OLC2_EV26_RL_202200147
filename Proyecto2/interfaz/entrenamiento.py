"""Vista de entrenamiento voluntario y biblioteca personal."""

from dataclasses import asdict

import pandas as pd
import streamlit as st

from experimentos import ConfiguracionEntrenamiento, Hiperparametros, entrenar
from interfaz.controladores import cargar_modelo_subido, exportar_entrenamiento, guardar_en_biblioteca
from interfaz.reportes import NOMBRES, curva_recompensa, descarga

st.title("Entrenamiento")
st.caption("Entrena una política personal desde cero sin modificar los modelos oficiales.")
with st.form("configuracion_entrenamiento"):
    with st.container(horizontal=True):
        algoritmo = st.selectbox("Algoritmo", tuple(NOMBRES), format_func=NOMBRES.__getitem__)
        episodios = st.number_input("Episodios", 1, 100_000, 2000, step=1)
        semilla = st.number_input("Semilla del agente", 0, 2**31 - 1, 202200147, step=1)
    with st.expander("Hiperparámetros"):
        with st.container(horizontal=True):
            alpha = st.number_input("Alpha", 0.0001, 1.0, 0.1, step=0.01, format="%.4f")
            gamma = st.number_input("Gamma", 0.0, 1.0, 0.95, step=0.01)
        with st.container(horizontal=True):
            epsilon = st.number_input("Epsilon inicial", 0.0, 1.0, 1.0, step=0.01)
            minimo = st.number_input("Epsilon mínimo", 0.0, 1.0, 0.05, step=0.01)
            decaimiento = st.number_input("Decaimiento", 0.0001, 1.0, 0.995, step=0.001, format="%.4f")
    iniciar = st.form_submit_button("Entrenar agente", type="primary", icon=":material/play_arrow:")

if iniciar:
    if minimo > epsilon:
        st.error("El epsilon mínimo no puede superar al inicial.")
    else:
        progreso = st.progress(0.0, text="Preparando el entrenamiento…")
        intervalo = max(1, episodios // 100)

        def actualizar_progreso(registro):
            completados = registro.episodio + 1
            if completados % intervalo == 0 or completados == episodios:
                progreso.progress(completados / episodios, text=f"Episodios: {completados:,} / {episodios:,}")

        try:
            parametros = Hiperparametros(alpha, gamma, epsilon, minimo, decaimiento)
            configuracion = ConfiguracionEntrenamiento(algoritmo, "Personal", episodios, semilla, parametros)
            resultado = entrenar(configuracion, al_finalizar_episodio=actualizar_progreso)
            st.session_state.entrenamiento_personal = resultado
            st.session_state.entrenamiento_csv = exportar_entrenamiento(resultado)
            st.session_state.pop("modelo_personal_guardado", None)
        except (OSError, ValueError) as error:
            st.error(str(error), title="No se completó el entrenamiento")

resultado = st.session_state.get("entrenamiento_personal")
if resultado is not None:
    st.header("Último entrenamiento")
    registros = resultado.registros
    ultimo = registros[-1]
    st.caption(f"{NOMBRES[resultado.configuracion.algoritmo]} · Semilla {resultado.configuracion.semilla_agente}")
    with st.container(horizontal=True):
        st.metric("Episodios ejecutados", len(registros))
        st.metric("Recompensa del último episodio", f"{ultimo.recompensa_total:.2f}")
        st.metric("Supervivencia", f"{sum(r.supervivencia for r in registros) / len(registros):.1%}")
        st.metric("Epsilon final", f"{resultado.agente.epsilon:.4f}")
    datos = pd.DataFrame.from_records(
        ((r.episodio, r.recompensa_total, r.identificador) for r in registros),
        columns=["episodio", "recompensa_total", "identificador"],
    )
    curva_recompensa(datos, clave="curva_personal")
    with st.container(horizontal=True):
        descarga("Descargar registros CSV", st.session_state.entrenamiento_csv, "entrenamiento_personal.csv")
        guardar = st.button("Guardar modelo en mi biblioteca", key="guardar_personal")
    if guardar:
        try:
            st.session_state.modelo_personal_guardado = guardar_en_biblioteca(resultado)
        except OSError as error:
            st.error(str(error), title="No se pudo guardar el modelo")
    guardado = st.session_state.get("modelo_personal_guardado")
    if guardado and guardado.is_file():
        st.success(f"{guardado.name} ya está disponible en la simulación.")
        descarga("Descargar modelo JSON", guardado.read_bytes(), guardado.name, mime="application/json")

st.header("Cargar un modelo externo")
subido = st.file_uploader("Modelo de AgroMind (.json)", type="json", key="entrenamiento_archivo")
if st.button("Cargar para inspección", disabled=subido is None, key="entrenamiento_cargar"):
    try:
        st.session_state.modelo_inspeccion = cargar_modelo_subido(subido.getvalue())
    except (OSError, ValueError) as error:
        st.error(str(error), title="Modelo no válido")
inspeccion = st.session_state.get("modelo_inspeccion")
if inspeccion is not None:
    config = inspeccion.configuracion
    st.caption(f"{NOMBRES[config.algoritmo]} · {config.identificador} · {config.episodios} episodios"
               f" · Semilla {config.semilla_agente} · Epsilon final {inspeccion.agente.epsilon:.4f}")
    st.table(pd.DataFrame([asdict(config.hiperparametros)]))
    st.info("Para usar este archivo en una temporada, selecciona «Cargar JSON» en Simulación.")
