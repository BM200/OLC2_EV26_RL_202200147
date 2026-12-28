"""Simulación diaria de una parcela, sin agentes ni discretización."""

from collections.abc import Sequence
from dataclasses import dataclass
from random import Random
from typing import Literal

from .configuracion import (
    CLIMAS,
    DIAS_EPISODIO,
    HUMEDAD_ACEPTABLE,
    HUMEDAD_INICIAL,
    HUMEDAD_MODERADA,
    HUMEDAD_OPTIMA,
    PERDIDA_HUMEDAD,
    PESOS_CLIMATICOS,
    PRECIPITACION,
    RIEGOS,
    SALUD_INICIAL,
)


@dataclass(frozen=True, slots=True)
class Estado:
    """Observación para decidir el riego del día indicado."""

    dia: int
    clima: int
    humedad: int = HUMEDAD_INICIAL
    salud: int = SALUD_INICIAL
    crecimiento: float = 0.0
    agua_acumulada: int = 0
    recompensa_acumulada: float = 0.0
    dias_humedad_optima: int = 0
    terminado: bool = False

    @property
    def fase(self) -> Literal["temprana", "media", "tardía"]:
        if self.dia <= 30:
            return "temprana"
        if self.dia <= 60:
            return "media"
        return "tardía"


@dataclass(frozen=True, slots=True)
class ResultadoPaso:
    """Resultado del día procesado y observación devuelta por el paso."""

    dia_procesado: int
    recompensa: float
    estado: Estado


class Simulador:
    """Mantiene el calendario privado y expone solo el clima observable."""

    def __init__(
        self, semilla: int | None = None, *, climas: Sequence[int] | None = None
    ) -> None:
        self.reiniciar(semilla, climas=climas)

    @property
    def estado(self) -> Estado:
        return self._estado

    def reiniciar(
        self, semilla: int | None = None, *, climas: Sequence[int] | None = None
    ) -> Estado:
        """Inicia un episodio nuevo con 90 climas generados o inyectados."""
        if climas is None:
            calendario = tuple(
                Random(semilla).choices(CLIMAS, weights=PESOS_CLIMATICOS, k=DIAS_EPISODIO)
            )
        else:
            calendario = tuple(climas)
            if len(calendario) != DIAS_EPISODIO or any(
                type(clima) is not int or clima not in CLIMAS for clima in calendario
            ):
                raise ValueError("Se requieren 90 códigos climáticos enteros del 0 al 3.")

        self._calendario = calendario
        self._estado = Estado(dia=1, clima=calendario[0])
        return self._estado

    def paso(self, accion: int) -> ResultadoPaso:
        """Procesa un día; el estado terminal conserva el día y clima procesados."""
        anterior = self._estado
        if anterior.terminado:
            raise RuntimeError("El episodio ha terminado; reinícielo antes de actuar.")
        if type(accion) is not int or not 0 <= accion < len(RIEGOS):
            raise ValueError("La acción debe ser un entero del 0 al 3.")

        riego = RIEGOS[accion]
        clima = anterior.clima
        humedad = _limitar(
            anterior.humedad + riego + PRECIPITACION[clima] - PERDIDA_HUMEDAD[clima]
        )
        cambio_salud, recompensa_humedad = _efectos_humedad(humedad)
        salud = _limitar(anterior.salud + cambio_salud)
        crecimiento = anterior.crecimiento + _incremento_crecimiento(humedad, salud)

        signo_salud = (salud > anterior.salud) - (salud < anterior.salud)
        recompensa = recompensa_humedad + 2 * signo_salud - riego / 5
        ultimo_dia = anterior.dia == DIAS_EPISODIO
        if salud == 0:
            recompensa -= 30
        elif ultimo_dia:
            recompensa += 20 + 0.5 * crecimiento

        terminado = salud == 0 or ultimo_dia
        dia = anterior.dia if terminado else anterior.dia + 1
        self._estado = Estado(
            dia=dia,
            clima=self._calendario[dia - 1],
            humedad=humedad,
            salud=salud,
            crecimiento=crecimiento,
            agua_acumulada=anterior.agua_acumulada + riego,
            recompensa_acumulada=anterior.recompensa_acumulada + recompensa,
            dias_humedad_optima=anterior.dias_humedad_optima + (humedad in HUMEDAD_OPTIMA),
            terminado=terminado,
        )
        return ResultadoPaso(anterior.dia, recompensa, self._estado)


def _limitar(valor: int) -> int:
    return max(0, min(valor, 100))


def _efectos_humedad(humedad: int) -> tuple[int, int]:
    if humedad in HUMEDAD_OPTIMA:
        return 3, 5
    if humedad in HUMEDAD_ACEPTABLE:
        return 1, 2
    if humedad in HUMEDAD_MODERADA:
        return -3, -3
    return -6, -8


def _incremento_crecimiento(humedad: int, salud: int) -> float:
    if salud == 0:
        return 0.0
    if humedad in HUMEDAD_OPTIMA and salud >= 70:
        return 2.0
    if humedad in HUMEDAD_ACEPTABLE and salud >= 40:
        return 1.0
    return 0.2
