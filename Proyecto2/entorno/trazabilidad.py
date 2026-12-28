"""Trazabilidad diaria de una temporada sin duplicar la dinámica del entorno."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass

from .simulador import Estado, ResultadoPaso, Simulador


@dataclass(frozen=True, slots=True)
class RegistroDiario:
    estado_inicial: Estado
    accion: int
    resultado: ResultadoPaso

    @property
    def riego_mm(self) -> int:
        return self.resultado.estado.agua_acumulada - self.estado_inicial.agua_acumulada


def trazar_temporada(
    simulador: Simulador, seleccionar_accion: Callable[[Estado], int]
) -> Iterator[RegistroDiario]:
    """Avanza el simulador dado hasta terminar, sin pedir una acción tras el cierre.

    El clima utilizado está en estado_inicial; resultado.estado es la observación
    posterior y puede contener el clima del día siguiente.
    """
    while not simulador.estado.terminado:
        estado = simulador.estado
        accion = seleccionar_accion(estado)
        yield RegistroDiario(estado, accion, simulador.paso(accion))
