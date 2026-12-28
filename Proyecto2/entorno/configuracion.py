"""Parámetros del entorno agrícola."""

from typing import Final

DIAS_EPISODIO: Final = 90
HUMEDAD_INICIAL: Final = 50
SALUD_INICIAL: Final = 80

CLIMAS: Final = (0, 1, 2, 3)
PESOS_CLIMATICOS: Final = (45, 30, 15, 10)
PRECIPITACION: Final = (0, 0, 5, 10)
PERDIDA_HUMEDAD: Final = (8, 5, 3, 2)
RIEGOS: Final = (0, 5, 10, 15)

HUMEDAD_OPTIMA: Final = range(45, 76)
HUMEDAD_ACEPTABLE: Final = range(30, 86)
HUMEDAD_MODERADA: Final = range(20, 96)
