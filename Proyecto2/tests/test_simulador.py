from dataclasses import fields
from random import Random

import pytest

from entorno import Estado, Simulador
from entorno.simulador import _efectos_humedad, _incremento_crecimiento


def test_ejemplo_de_tres_dias() -> None:
    simulador = Simulador(climas=[0, 1, 2] + [0] * 87)
    assert simulador.estado == Estado(dia=1, clima=0)

    for dia, (accion, humedad, salud, crecimiento, agua, acumulada, optimos) in enumerate(
        [(0, 42, 81, 1, 0, 4, 0), (2, 47, 84, 3, 10, 9, 1), (0, 49, 87, 5, 10, 16, 2)],
        start=1,
    ):
        resultado = simulador.paso(accion)
        estado = resultado.estado
        assert resultado.dia_procesado == dia
        assert estado.dia == dia + 1
        assert estado.humedad == humedad
        assert estado.salud == salud
        assert estado.crecimiento == crecimiento
        assert estado.agua_acumulada == agua
        assert estado.recompensa_acumulada == acumulada
        assert estado.dias_humedad_optima == optimos


@pytest.mark.parametrize(
    ("humedad", "efectos"),
    [
        (0, (-6, -8)), (19, (-6, -8)), (20, (-3, -3)), (29, (-3, -3)),
        (30, (1, 2)), (44, (1, 2)), (45, (3, 5)), (75, (3, 5)),
        (76, (1, 2)), (85, (1, 2)), (86, (-3, -3)), (95, (-3, -3)),
        (96, (-6, -8)), (100, (-6, -8)),
    ],
)
def test_fronteras_de_humedad(humedad: int, efectos: tuple[int, int]) -> None:
    assert _efectos_humedad(humedad) == efectos


@pytest.mark.parametrize(
    ("humedad", "salud", "incremento"),
    [(50, 0, 0), (50, 70, 2), (50, 69, 1), (85, 40, 1),
     (50, 39, 0.2), (86, 100, 0.2)],
)
def test_prioridad_de_crecimiento(humedad: int, salud: int, incremento: float) -> None:
    assert _incremento_crecimiento(humedad, salud) == incremento


def test_limite_superior_de_humedad_y_costo_sin_contar_lluvia() -> None:
    simulador = Simulador(climas=[3] * 90)
    for _ in range(3):
        resultado = simulador.paso(3)

    assert resultado.estado.humedad == 100
    assert resultado.estado.agua_acumulada == 45
    assert resultado.recompensa == -13


def test_recompensa_al_alcanzar_y_mantener_salud_maxima() -> None:
    simulador = Simulador(climas=[1] * 90)
    for _ in range(6):
        simulador.paso(1)

    assert simulador.estado.salud == 98
    alcanza_maximo = simulador.paso(1)
    assert alcanza_maximo.estado.salud == 100
    assert alcanza_maximo.recompensa == 6
    mantiene_maximo = simulador.paso(1)
    assert mantiene_maximo.estado.salud == 100
    assert mantiene_maximo.recompensa == 4


@pytest.mark.parametrize(
    ("dias_estables", "dia_muerte"), [(0, 17), (70, 90)]
)
def test_muerte_sin_crecimiento_ni_bono(
    dias_estables: int, dia_muerte: int
) -> None:
    simulador = Simulador(climas=[1] * dias_estables + [0] * (90 - dias_estables))
    for _ in range(dias_estables):
        simulador.paso(1)
    for _ in range(dia_muerte - dias_estables - 1):
        assert not simulador.paso(0).estado.terminado

    crecimiento_previo = simulador.estado.crecimiento
    resultado = simulador.paso(0)
    assert resultado.dia_procesado == resultado.estado.dia == dia_muerte
    assert resultado.estado.humedad == resultado.estado.salud == 0
    assert resultado.estado.crecimiento == crecimiento_previo
    assert resultado.recompensa == -40
    assert resultado.estado.terminado
    with pytest.raises(RuntimeError):
        simulador.paso(0)


def test_fases_y_bono_por_completar_el_dia_90() -> None:
    simulador = Simulador(climas=[1] * 90)
    for dia in range(1, 91):
        estado = simulador.estado
        assert estado.dia == dia
        assert estado.fase == (("temprana", "media", "tardía")[(dia - 1) // 30])
        assert not estado.terminado
        resultado = simulador.paso(1)

    assert resultado.dia_procesado == resultado.estado.dia == 90
    assert resultado.estado.terminado
    assert resultado.estado.crecimiento == 180
    assert resultado.estado.dias_humedad_optima == 90
    assert resultado.recompensa == 114
    assert resultado.estado.recompensa_acumulada == 484
    with pytest.raises(RuntimeError):
        simulador.paso(1)


def test_clima_reproducible_y_reinicio() -> None:
    esperados = Random(147).choices([0, 1, 2, 3], weights=[45, 30, 15, 10], k=90)
    simulador = Simulador(147)
    # Elegir riegos por clima para mantener la parcela viva y observar los 90 días.
    acciones = (2, 1, 0, 0)
    for clima in esperados:
        assert simulador.estado.clima == clima
        accion = acciones[clima]
        if simulador.estado.humedad >= 60:
            accion = 0
        simulador.paso(accion)

    assert simulador.estado.dia == 90
    assert simulador.estado.terminado and simulador.estado.salud > 0
    assert simulador.reiniciar(147) == Estado(dia=1, clima=esperados[0])
    assert simulador.reiniciar(climas=[3] * 90) == Estado(dia=1, clima=3)
    assert not hasattr(simulador, "climas")
    assert [campo.name for campo in fields(Estado) if "clima" in campo.name] == ["clima"]


@pytest.mark.parametrize("accion", [-1, 4, 1.0, True, "1", None])
def test_rechaza_accion_invalida_sin_cambiar_el_estado(accion: int) -> None:
    simulador = Simulador(147)
    inicial = simulador.estado
    with pytest.raises(ValueError):
        simulador.paso(accion)
    assert simulador.estado is inicial


@pytest.mark.parametrize("climas", [[0] * 89, [0] * 91, [0] * 89 + [4]])
def test_rechaza_calendarios_invalidos_sin_reiniciar(climas: list[int]) -> None:
    simulador = Simulador(147)
    anterior = simulador.paso(0).estado
    with pytest.raises(ValueError):
        simulador.reiniciar(climas=climas)
    assert simulador.estado is anterior
