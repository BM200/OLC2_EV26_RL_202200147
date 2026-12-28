import numpy as np
import pytest

from agentes import AgenteQLearning
from entorno import Estado, Simulador, discretizar_estado


def test_tabla_inicial() -> None:
    tabla = AgenteQLearning().tabla_q
    assert tabla.shape == (3, 5, 4, 4, 4)
    assert tabla.size == 960
    assert np.count_nonzero(tabla) == 0


def test_actualizacion_del_ejemplo_solo_cambia_una_entrada() -> None:
    simulador = Simulador(climas=[0, 1] + [0] * 88)
    estado = simulador.estado
    siguiente = simulador.paso(0).estado
    agente = AgenteQLearning()
    indice = (*discretizar_estado(estado), 0)
    agente.tabla_q[indice] = 2
    agente.tabla_q[discretizar_estado(siguiente)] = [1, 6, 3, 4]
    esperada = agente.tabla_q.copy()

    agente.actualizar(estado, 0, 5, siguiente)

    assert agente.tabla_q[indice] == pytest.approx(2.87)
    esperada[indice] = agente.tabla_q[indice]
    np.testing.assert_array_equal(agente.tabla_q, esperada)


@pytest.mark.parametrize(
    "siguiente", [None, Estado(dia=90, clima=0, terminado=True), Estado(dia=17, clima=0, salud=0)]
)
def test_actualizacion_terminal_sin_valor_futuro(siguiente: Estado | None) -> None:
    agente = AgenteQLearning()
    estado = Estado(dia=1, clima=0)
    indice = (*discretizar_estado(estado), 3)
    agente.tabla_q.fill(100)
    agente.tabla_q[indice] = 2
    agente.actualizar(estado, 3, -40, siguiente)
    assert agente.tabla_q[indice] == pytest.approx(-2.2)


@pytest.mark.parametrize(
    ("epsilon", "acciones_esperadas"), [(1.0, {0, 1, 2, 3}), (0.0, {1, 3})]
)
def test_exploracion_y_explotacion_reproducibles(
    epsilon: float, acciones_esperadas: set[int]
) -> None:
    estado = Estado(dia=1, clima=0)
    primero = AgenteQLearning(epsilon_inicial=epsilon, epsilon_minimo=0, semilla=147)
    segundo = AgenteQLearning(epsilon_inicial=epsilon, epsilon_minimo=0, semilla=147)
    for agente in (primero, segundo):
        agente.tabla_q[discretizar_estado(estado)] = [0, 4, 1, 4]

    acciones = [primero.seleccionar_accion(estado) for _ in range(100)]
    assert set(acciones) == acciones_esperadas
    assert acciones == [segundo.seleccionar_accion(estado) for _ in range(100)]


def test_evaluacion_desempata_sin_cambiar_tabla_hiperparametros_ni_azar() -> None:
    estado = Estado(dia=1, clima=0)
    agente = AgenteQLearning(semilla=147)
    control = AgenteQLearning(semilla=147)
    agente.tabla_q[discretizar_estado(estado)] = [0, 1, 4, 4]
    tabla_original = agente.tabla_q.copy()
    parametros = ("alpha", "gamma", "epsilon", "epsilon_minimo", "decaimiento")
    valores_originales = tuple(getattr(agente, nombre) for nombre in parametros)
    for _ in range(10):
        assert agente.seleccionar_accion(estado, entrenamiento=False) == 2

    np.testing.assert_array_equal(agente.tabla_q, tabla_original)
    assert tuple(getattr(agente, nombre) for nombre in parametros) == valores_originales
    assert [agente.seleccionar_accion(estado) for _ in range(20)] == [
        control.seleccionar_accion(estado) for _ in range(20)
    ]


def test_decaimiento_por_episodio_respeta_el_minimo_y_conserva_la_tabla() -> None:
    agente = AgenteQLearning(epsilon_inicial=0.8, epsilon_minimo=0.3, decaimiento=0.5)
    agente.tabla_q[0, 0, 0, 0, 0] = 12
    tabla_original = agente.tabla_q.copy()
    for esperado in (0.4, 0.3, 0.3):
        agente.finalizar_episodio()
        assert agente.epsilon == pytest.approx(esperado)
    np.testing.assert_array_equal(agente.tabla_q, tabla_original)


@pytest.mark.parametrize(
    "parametros",
    [
        {"alpha": 0}, {"alpha": 1.1}, {"gamma": -0.1}, {"gamma": float("nan")},
        {"epsilon_inicial": 1.1}, {"epsilon_inicial": 0.01},
        {"epsilon_minimo": -0.1}, {"decaimiento": 0}, {"decaimiento": True},
    ],
)
def test_rechaza_hiperparametros_invalidos(parametros: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        AgenteQLearning(**parametros)


@pytest.mark.parametrize(
    ("accion", "recompensa"), [(-1, 5), (4, 5), (True, 5), (0, float("inf")), (0, float("nan"))]
)
def test_rechaza_actualizaciones_invalidas(accion: int, recompensa: float) -> None:
    agente = AgenteQLearning()
    with pytest.raises(ValueError):
        agente.actualizar(Estado(dia=1, clima=0), accion, recompensa, None)
    assert np.count_nonzero(agente.tabla_q) == 0


def test_reutiliza_la_validacion_de_estados() -> None:
    agente = AgenteQLearning()
    valido = Estado(dia=1, clima=0)
    terminal = Estado(dia=90, clima=0, terminado=True)
    invalido = Estado(dia=91, clima=0)
    with pytest.raises(ValueError):
        agente.seleccionar_accion(terminal)
    with pytest.raises(ValueError):
        agente.actualizar(terminal, 0, 5, None)
    with pytest.raises(ValueError):
        agente.actualizar(valido, 0, 5, invalido)
    assert np.count_nonzero(agente.tabla_q) == 0
