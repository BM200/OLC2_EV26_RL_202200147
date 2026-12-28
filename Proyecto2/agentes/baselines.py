"""Políticas de referencia sin aprendizaje para el simulador agrícola."""

from random import Random
from typing import Protocol

from entorno import Estado
from entorno.configuracion import HUMEDAD_OPTIMA, RIEGOS


class Agente(Protocol):
    """Selecciona una acción a partir de la observación actual del simulador."""

    def seleccionar_accion(self, estado: Estado) -> int:
        """Devuelve un código de acción para un estado no terminal."""
        ...


class AgenteAleatorio:
    """Elige entre las acciones válidas con un generador privado."""

    def __init__(self, semilla: int | None = None) -> None:
        self._generador = Random(semilla)

    def seleccionar_accion(self, estado: Estado) -> int:
        return self._generador.randrange(len(RIEGOS))


class AgenteRiegoFijo:
    """Aplica 5 mm de riego cada día."""

    def seleccionar_accion(self, estado: Estado) -> int:
        return 1


class AgenteRiegoPorUmbral:
    """Aplica 10 mm solo cuando la humedad exacta es inferior a 45."""

    def seleccionar_accion(self, estado: Estado) -> int:
        return 2 if estado.humedad < HUMEDAD_OPTIMA.start else 0
