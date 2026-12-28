from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

import experimentos
from interfaz import controladores
from interfaz.controladores import RAIZ, TemporadaInteractiva, cargar_modelo_subido


def test_simulacion_avance_reinicio_y_cierre() -> None:
    app = AppTest.from_file(str(RAIZ / "app.py")).run()
    assert not app.exception
    assert app.metric[0].value == "1 / 90"

    app.button(key="sim_avanzar").click().run()
    assert app.metric[0].value == "2 / 90"
    assert len(app.session_state.temporada.historial) == 1
    assert len(app.get("download_button")) == 1
    app.run()
    assert len(app.session_state.temporada.historial) == 1

    app.button(key="sim_reiniciar").click().run()
    assert app.metric[0].value == "1 / 90"
    assert not app.session_state.temporada.historial

    app.selectbox(key="sim_agente").select("Q-Learning").run()
    app.button(key="sim_iniciar").click().run()
    temporada = app.session_state.temporada
    assert temporada.modelo.configuracion.identificador == "C2"
    tabla = temporada.modelo.agente.tabla_q.copy()
    app.button(key="sim_completar").click().run()
    assert not app.exception
    assert app.button(key="sim_avanzar").disabled
    assert app.button(key="sim_completar").disabled
    assert temporada.simulador.estado.terminado
    assert len(temporada.historial) == temporada.simulador.estado.dia == 90
    np.testing.assert_array_equal(temporada.modelo.agente.tabla_q, tabla)


def test_carga_json_y_reinicio_reproducible() -> None:
    contenido = (RAIZ / "modelos" / "sarsa_C2.json").read_bytes()
    modelo = cargar_modelo_subido(contenido)
    assert modelo.configuracion.algoritmo == "sarsa"
    with pytest.raises(ValueError):
        cargar_modelo_subido(b'{"invalido":')
    with pytest.raises(ValueError):
        TemporadaInteractiva("Q-Learning", 147, modelo)

    temporada = TemporadaInteractiva("Aleatorio", 147)
    temporada.completar()
    registro = temporada.historial.copy()
    temporada.avanzar()
    assert temporada.historial == registro
    temporada.reiniciar()
    temporada.completar()
    assert temporada.historial == registro


def test_entrenamiento_solo_pulsando_y_modelo_separado(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    biblioteca = tmp_path / "modelos_usuario"
    monkeypatch.setattr(controladores, "MODELOS_USUARIO", biblioteca)
    original = experimentos.entrenar
    llamadas = []

    def entrenar_observado(configuracion, **opciones):
        llamadas.append(configuracion)
        return original(configuracion, **opciones)

    monkeypatch.setattr(experimentos, "entrenar", entrenar_observado)
    app = AppTest.from_file(str(RAIZ / "app.py")).run()
    app.switch_page("interfaz/entrenamiento.py").run()
    app.run()
    assert not llamadas
    assert not biblioteca.exists()

    next(widget for widget in app.number_input if widget.label == "Episodios").set_value(2)
    next(boton for boton in app.button if boton.label == "Entrenar agente").click().run()
    assert not app.exception
    assert len(llamadas) == 1
    assert llamadas[0].episodios == 2
    assert len(app.session_state.entrenamiento_csv.splitlines()) == 3
    assert len(app.get("plotly_chart")) == 1
    app.button(key="guardar_personal").click().run()
    assert not app.exception
    assert len(llamadas) == 1
    guardado, = biblioteca.glob("*.json")
    assert cargar_modelo_subido(guardado.read_bytes()).configuracion.episodios == 2
    assert len(app.get("download_button")) == 2


def test_resultados_oficiales_y_replica_sin_escritura_oficial() -> None:
    rutas = [ruta for carpeta in ("modelos", "resultados") for ruta in (RAIZ / carpeta).rglob("*")
             if ruta.is_file()]
    originales = {ruta: sha256(ruta.read_bytes()).digest() for ruta in rutas}
    app = AppTest.from_file(str(RAIZ / "app.py")).run()
    app.switch_page("interfaz/experimentacion.py").run()
    assert not app.exception
    assert len(app.get("plotly_chart")) == 2
    assert len(app.get("download_button")) == 3
    app.switch_page("interfaz/evaluacion.py").run()
    assert not app.exception
    assert app.metric[1].value == "500"
    assert len(app.get("download_button")) == 3
    assert "replica_final" not in app.session_state
    app.button(key="repetir_final").click().run()
    assert not app.exception
    archivos = app.session_state.replica_final
    assert archivos["temporadas.csv"] == (RAIZ / "resultados/prueba_final/temporadas.csv").read_bytes()
    assert len(archivos["temporadas.csv"].splitlines()) == 501
    assert archivos["crecimiento_vs_agua.png"].startswith(b"\x89PNG")
    assert originales == {ruta: sha256(ruta.read_bytes()).digest() for ruta in rutas}
