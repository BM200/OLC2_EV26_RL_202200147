import numpy as np
import pytest

from agentes import AgenteQLearning, AgenteSARSA
from entorno import Estado, Simulador, discretizar_estado


def test_tablas_independientes_e_inicializacion() -> None:
    sarsa = AgenteSARSA()
    q_learning = AgenteQLearning()
    assert sarsa.tabla_q.shape == (3, 5, 4, 4, 4)
    assert np.count_nonzero(sarsa.tabla_q) == 0
    sarsa.tabla_q[0, 0, 0, 0, 0] = 2
    assert np.count_nonzero(q_learning.tabla_q) == 0
    assert np.count_nonzero(AgenteSARSA().tabla_q) == 0


def test_actualiza_solo_la_entrada_actual_usando_la_accion_elegida(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    simulador = Simulador(climas=[0, 1] + [0] * 88)
    estado = simulador.estado
    siguiente = simulador.paso(0).estado
    agente = AgenteSARSA(semilla=147)
    indice = (*discretizar_estado(estado), 0)
    agente.tabla_q[indice] = 2
    agente.tabla_q[discretizar_estado(siguiente)] = [6, 1, 4, 3]
    tabla_original = agente.tabla_q.copy()
    azar_original = agente._generador.getstate()

    def seleccion_no_permitida(*args: object, **kwargs: object) -> int:
        pytest.fail("La actualización no debe elegir otra acción.")

    monkeypatch.setattr(agente, "seleccionar_accion", seleccion_no_permitida)
    agente.actualizar(estado, 0, 5, siguiente, 2)

    assert agente.tabla_q[indice] == pytest.approx(2.68)
    tabla_original[indice] = agente.tabla_q[indice]
    np.testing.assert_array_equal(agente.tabla_q, tabla_original)
    assert agente._generador.getstate() == azar_original


@pytest.mark.parametrize(
    "siguiente",
    [None, Estado(dia=90, clima=0, terminado=True), Estado(dia=17, clima=0, salud=0)],
)
def test_terminal_ignora_la_accion_siguiente(siguiente: Estado | None) -> None:
    agente = AgenteSARSA()
    estado = Estado(dia=1, clima=0)
    indice = (*discretizar_estado(estado), 0)
    agente.tabla_q.fill(100)
    agente.tabla_q[indice] = 2

    agente.actualizar(estado, 0, -40, siguiente, siguiente_accion=99)
    assert agente.tabla_q[indice] == pytest.approx(-2.2)


@pytest.mark.parametrize("accion", [None, -1, 4, True])
def test_rechaza_accion_siguiente_invalida_en_transicion_no_terminal(
    accion: int | None,
) -> None:
    agente = AgenteSARSA()
    estado = Estado(dia=1, clima=0)
    siguiente = Estado(dia=2, clima=1)
    with pytest.raises(ValueError):
        agente.actualizar(estado, 0, 5, siguiente, accion)
    assert np.count_nonzero(agente.tabla_q) == 0


@pytest.mark.parametrize(("epsilon", "acciones"), [(1.0, {0, 1, 2, 3}), (0.0, {1, 3})])
def test_politica_de_entrenamiento_reproducible(epsilon: float, acciones: set[int]) -> None:
    estado = Estado(dia=1, clima=0)
    primero = AgenteSARSA(epsilon_inicial=epsilon, epsilon_minimo=0, semilla=147)
    segundo = AgenteSARSA(epsilon_inicial=epsilon, epsilon_minimo=0, semilla=147)
    for agente in (primero, segundo):
        agente.tabla_q[discretizar_estado(estado)] = [0, 4, 1, 4]
    secuencia = [primero.seleccionar_accion(estado) for _ in range(100)]
    assert set(secuencia) == acciones
    assert secuencia == [segundo.seleccionar_accion(estado) for _ in range(100)]


def test_evaluacion_desempata_sin_modificar_tabla_ni_consumir_azar() -> None:
    agente = AgenteSARSA(semilla=147)
    estado = Estado(dia=1, clima=0)
    agente.tabla_q[discretizar_estado(estado)] = [0, 1, 4, 4]
    tabla_original = agente.tabla_q.copy()
    azar_original = agente._generador.getstate()
    for _ in range(10):
        assert agente.seleccionar_accion(estado, entrenamiento=False) == 2
    np.testing.assert_array_equal(agente.tabla_q, tabla_original)
    assert agente._generador.getstate() == azar_original
    assert agente.epsilon == 1.0


def test_decaimiento_respeta_el_minimo_y_conserva_la_tabla() -> None:
    agente = AgenteSARSA(epsilon_inicial=0.8, epsilon_minimo=0.3, decaimiento=0.5)
    agente.tabla_q[0, 0, 0, 0, 0] = 12
    tabla_original = agente.tabla_q.copy()
    for esperado in (0.4, 0.3, 0.3):
        agente.finalizar_episodio()
        assert agente.epsilon == pytest.approx(esperado)
    np.testing.assert_array_equal(agente.tabla_q, tabla_original)
