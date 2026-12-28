"""Representación discreta de las observaciones agrícolas no terminales."""

from bisect import bisect_right
from typing import Final

from .configuracion import CLIMAS, DIAS_EPISODIO, HUMEDAD_ACEPTABLE, HUMEDAD_OPTIMA, RIEGOS
from .simulador import Estado

type EstadoDiscreto = tuple[int, int, int, int]

_FASES: Final = {"temprana": 0, "media": 1, "tardía": 2}
# Cada corte es el primer valor del siguiente nivel.
_CORTES_HUMEDAD: Final = (
    HUMEDAD_ACEPTABLE.start,
    HUMEDAD_OPTIMA.start,
    HUMEDAD_OPTIMA.stop,
    HUMEDAD_ACEPTABLE.stop,
)
_CORTES_SALUD: Final = (25, 50, 70)

DIMENSIONES_ESTADO: Final = (
    len(_FASES),
    len(_CORTES_HUMEDAD) + 1,
    len(CLIMAS),
    len(_CORTES_SALUD) + 1,
)
DIMENSIONES_ESTADO_ACCION: Final = (*DIMENSIONES_ESTADO, len(RIEGOS))


def discretizar_estado(estado: Estado) -> EstadoDiscreto:
    """Devuelve (fase, nivel de humedad, clima, nivel de salud).

    Lanza ValueError si la observación es terminal o contiene valores inválidos.
    """
    if estado.terminado or estado.salud == 0:
        raise ValueError("No se puede discretizar un estado terminal.")
    if type(estado.dia) is not int or not 1 <= estado.dia <= DIAS_EPISODIO:
        raise ValueError(f"El día debe ser un entero entre 1 y {DIAS_EPISODIO}.")
    if type(estado.humedad) is not int or not 0 <= estado.humedad <= 100:
        raise ValueError("La humedad debe ser un entero entre 0 y 100.")
    if type(estado.clima) is not int or estado.clima not in CLIMAS:
        raise ValueError("El clima debe ser un código entero del 0 al 3.")
    if type(estado.salud) is not int or not 1 <= estado.salud <= 100:
        raise ValueError("La salud debe ser un entero entre 1 y 100.")

    return (
        _FASES[estado.fase],
        bisect_right(_CORTES_HUMEDAD, estado.humedad),
        estado.clima,
        bisect_right(_CORTES_SALUD, estado.salud),
    )
