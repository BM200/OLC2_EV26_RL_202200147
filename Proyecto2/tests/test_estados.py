from dataclasses import replace
from itertools import product

import pytest

from entorno import (
    DIMENSIONES_ESTADO,
    DIMENSIONES_ESTADO_ACCION,
    Estado,
    Simulador,
    discretizar_estado,
)
from entorno.configuracion import RIEGOS


def test_discretiza_los_dos_primeros_dias_sin_modificar_el_estado() -> None:
    simulador = Simulador(climas=[0, 1] + [0] * 88)
    assert discretizar_estado(simulador.estado) == (0, 2, 0, 3)

    estado = simulador.paso(0).estado
    copia_exacta = replace(estado)
    assert discretizar_estado(estado) == (0, 1, 1, 3)
    assert simulador.estado is estado
    assert estado == copia_exacta
    assert (estado.humedad, estado.salud) == (42, 81)


@pytest.mark.parametrize(
    ("humedad", "nivel"),
    [(0, 0), (29, 0), (30, 1), (44, 1), (45, 2), (75, 2),
     (76, 3), (85, 3), (86, 4), (100, 4)],
)
def test_limites_de_humedad(humedad: int, nivel: int) -> None:
    assert discretizar_estado(Estado(dia=1, clima=0, humedad=humedad))[1] == nivel


@pytest.mark.parametrize(
    ("salud", "nivel"),
    [(1, 0), (24, 0), (25, 1), (49, 1), (50, 2), (69, 2), (70, 3), (100, 3)],
)
def test_limites_de_salud(salud: int, nivel: int) -> None:
    assert discretizar_estado(Estado(dia=1, clima=0, salud=salud))[3] == nivel


@pytest.mark.parametrize(
    ("dia", "fase"), [(1, 0), (30, 0), (31, 1), (60, 1), (61, 2), (90, 2)]
)
def test_fases(dia: int, fase: int) -> None:
    assert discretizar_estado(Estado(dia=dia, clima=0))[0] == fase


@pytest.mark.parametrize("clima", [0, 1, 2, 3])
def test_conserva_el_codigo_climatico(clima: int) -> None:
    assert discretizar_estado(Estado(dia=1, clima=clima))[2] == clima


def test_combinaciones_de_estados_y_pares_estado_accion() -> None:
    estados = {
        discretizar_estado(Estado(dia=dia, humedad=humedad, clima=clima, salud=salud))
        for dia, humedad, clima, salud in product(
            (1, 31, 61), (0, 30, 45, 76, 86), range(4), (1, 25, 50, 70)
        )
    }
    assert DIMENSIONES_ESTADO == (3, 5, 4, 4)
    assert DIMENSIONES_ESTADO_ACCION == (3, 5, 4, 4, 4)
    assert estados == set(product(*(range(nivel) for nivel in DIMENSIONES_ESTADO)))
    assert len(estados) == 240
    assert len(set(product(estados, range(len(RIEGOS))))) == 960


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("dia", 0), ("dia", 91), ("dia", 1.5),
        ("humedad", -1), ("humedad", 101), ("humedad", 50.0),
        ("clima", -1), ("clima", 4), ("clima", True),
        ("salud", -1), ("salud", 101), ("salud", "80"),
    ],
)
def test_rechaza_campos_invalidos(campo: str, valor: object) -> None:
    estado = replace(Estado(dia=1, clima=0), **{campo: valor})
    with pytest.raises(ValueError):
        discretizar_estado(estado)


def test_rechaza_salud_cero_aunque_no_este_marcado_como_terminal() -> None:
    with pytest.raises(ValueError, match="terminal"):
        discretizar_estado(Estado(dia=1, clima=0, salud=0))


def test_rechaza_estado_final_con_salud_positiva() -> None:
    simulador = Simulador(climas=[1] * 90)
    for _ in range(90):
        simulador.paso(1)

    assert simulador.estado.terminado and simulador.estado.salud > 0
    with pytest.raises(ValueError, match="terminal"):
        discretizar_estado(simulador.estado)
