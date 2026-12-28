from csv import DictReader
from pathlib import Path

import numpy as np
import pytest

from agentes import AgenteQLearning, AgenteSARSA
from entorno import Estado, Simulador
from experimentos import (
    ConfiguracionEntrenamiento,
    Hiperparametros,
    RegistroEpisodio,
    entrenar,
    exportar_registros_csv,
)


@pytest.mark.parametrize("algoritmo", ["q_learning", "sarsa"])
def test_entrenamiento_reproducible_con_registros_y_decaimiento(algoritmo: str) -> None:
    hiperparametros = Hiperparametros(epsilon_minimo=0.3, decaimiento=0.5)
    configuracion = ConfiguracionEntrenamiento(algoritmo, "piloto", 3, 147, hiperparametros)
    progreso = []
    resultado = entrenar(configuracion, al_finalizar_episodio=progreso.append)
    replica = entrenar(configuracion)
    np.testing.assert_array_equal(resultado.agente.tabla_q, replica.agente.tabla_q)
    assert np.count_nonzero(resultado.agente.tabla_q) > 0
    assert resultado.registros == replica.registros == tuple(progreso)
    assert [registro.episodio for registro in progreso] == [0, 1, 2]
    assert [registro.semilla_climatica for registro in progreso] == [0, 1, 2]
    assert [registro.epsilon for registro in progreso] == [1, 0.5, 0.3]
    assert resultado.agente.epsilon == 0.3
    for registro in progreso:
        assert registro.algoritmo == algoritmo
        assert registro.identificador == "piloto"
        assert registro.semilla_agente == 147
        assert registro.hiperparametros == hiperparametros


@pytest.mark.parametrize("clase", [AgenteQLearning, AgenteSARSA])
@pytest.mark.parametrize("accion", [0, 1])
def test_ciclo_conserva_tabla_y_registra_metricas_tras_terminar(
    clase: type[AgenteQLearning] | type[AgenteSARSA],
    accion: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    algoritmo = "sarsa" if clase is AgenteSARSA else "q_learning"
    agente = clase(semilla=147)
    snapshots = []
    selecciones = []
    terminales = []
    actualizar = agente.actualizar

    def seleccionar(estado: Estado) -> int:
        assert not estado.terminado
        selecciones.append(estado)
        if estado.dia == 1 and snapshots:
            np.testing.assert_array_equal(agente.tabla_q, snapshots[-1])
        return accion

    def registrar_actualizacion(estado, accion, recompensa, siguiente, *extra):
        if siguiente is None:
            assert not extra
            terminales.append((estado.dia, recompensa))
        actualizar(estado, accion, recompensa, siguiente, *extra)

    def registrar_progreso(registro: RegistroEpisodio) -> None:
        snapshots.append(agente.tabla_q.copy())

    monkeypatch.setattr(ConfiguracionEntrenamiento, "crear_agente", lambda _: agente)
    monkeypatch.setattr(agente, "seleccionar_accion", seleccionar)
    monkeypatch.setattr(agente, "actualizar", registrar_actualizacion)
    resultado = entrenar(
        ConfiguracionEntrenamiento(algoritmo, "piloto", 2),
        al_finalizar_episodio=registrar_progreso,
    )
    assert len(terminales) == 2
    assert len(selecciones) == sum(registro.dias_ejecutados for registro in resultado.registros)
    assert np.count_nonzero(snapshots[0]) > 0
    for semilla, registro in enumerate(resultado.registros):
        simulador = Simulador(semilla)
        while not simulador.estado.terminado:
            paso = simulador.paso(accion)
        final = paso.estado
        assert terminales[semilla] == (final.dia, paso.recompensa)
        assert registro.dias_ejecutados == final.dia
        assert registro.recompensa_total == final.recompensa_acumulada
        assert registro.crecimiento_final == final.crecimiento
        assert registro.salud_final == final.salud
        assert registro.agua_acumulada == final.agua_acumulada
        assert registro.supervivencia == (final.salud > 0)
        assert registro.dias_humedad_optima == final.dias_humedad_optima


def test_sarsa_ejecuta_la_accion_ya_elegida_antes_de_actualizar(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    eventos = []
    seleccionar = AgenteSARSA.seleccionar_accion
    actualizar = AgenteSARSA.actualizar
    paso = Simulador.paso

    def observar_seleccion(self, estado):
        accion = seleccionar(self, estado)
        eventos.append(("seleccion", estado.dia, accion))
        return accion

    def observar_actualizacion(self, estado, accion, recompensa, siguiente, siguiente_accion=None):
        eventos.append(("actualizacion", estado.dia, siguiente_accion))
        actualizar(self, estado, accion, recompensa, siguiente, siguiente_accion)

    def observar_paso(self, accion):
        eventos.append(("paso", self.estado.dia, accion))
        return paso(self, accion)

    monkeypatch.setattr(AgenteSARSA, "seleccionar_accion", observar_seleccion)
    monkeypatch.setattr(AgenteSARSA, "actualizar", observar_actualizacion)
    monkeypatch.setattr(Simulador, "paso", observar_paso)
    registro, = entrenar(ConfiguracionEntrenamiento("sarsa", "piloto", 1)).registros
    primer_tipo, primer_dia, accion = eventos[0]
    assert (primer_tipo, primer_dia) == ("seleccion", 1)
    for dia in range(1, registro.dias_ejecutados):
        posicion = 1 + (dia - 1) * 3
        accion_siguiente = eventos[posicion + 1][2]
        assert eventos[posicion : posicion + 3] == [
            ("paso", dia, accion),
            ("seleccion", dia + 1, accion_siguiente),
            ("actualizacion", dia, accion_siguiente),
        ]
        accion = accion_siguiente
    assert eventos[1 + (registro.dias_ejecutados - 1) * 3 :] == [
        ("paso", registro.dias_ejecutados, accion),
        ("actualizacion", registro.dias_ejecutados, None),
    ]


def test_exportar_csv(tmp_path: Path) -> None:
    configuracion = ConfiguracionEntrenamiento("sarsa", "riego, piloto", 2, 147)
    resultado = entrenar(configuracion)
    ruta = tmp_path / "episodios.csv"
    exportar_registros_csv(ruta, resultado.registros)
    with ruta.open(encoding="utf-8", newline="") as archivo:
        filas = list(DictReader(archivo))
    assert len(filas) == 2
    assert filas[0]["identificador"] == "riego, piloto"
    assert filas[0]["semilla_agente"] == "147"
    assert filas[1]["semilla_climatica"] == "1"
    assert float(filas[0]["alpha"]) == configuracion.hiperparametros.alpha
    assert float(filas[1]["recompensa_total"]) == resultado.registros[1].recompensa_total


@pytest.mark.parametrize("episodios", [0, 100001, True])
def test_rechaza_cantidades_de_episodios_fuera_del_protocolo(episodios: int) -> None:
    with pytest.raises(ValueError):
        ConfiguracionEntrenamiento("sarsa", "piloto", episodios)


def test_cantidad_predeterminada_de_episodios() -> None:
    assert ConfiguracionEntrenamiento("q_learning", "normal").episodios == 2000
