"""Punto de entrada de AgroMind."""

import streamlit as st

st.set_page_config(page_title="AgroMind", page_icon=":material/eco:", layout="wide")
st.sidebar.title("AgroMind")
st.sidebar.caption("Laboratorio de riego para cultivo de papa")

st.navigation([
    st.Page("interfaz/simulacion.py", title="Simulación", icon=":material/eco:", default=True),
    st.Page("interfaz/entrenamiento.py", title="Entrenamiento", icon=":material/model_training:"),
    st.Page("interfaz/experimentacion.py", title="Experimentación", icon=":material/analytics:"),
    st.Page("interfaz/evaluacion.py", title="Evaluación final", icon=":material/assessment:"),
]).run()
