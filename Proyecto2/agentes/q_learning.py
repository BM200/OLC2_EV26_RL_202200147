"""Agente tabular Q-Learning con exploración epsilon-greedy."""

from math import isfinite
from numbers import Real
from random import Random

import numpy as np
from numpy.typing import NDArray

from entorno import DIMENSIONES_ESTADO_ACCION, Estado, discretizar_estado
from entorno.configuracion import RIEGOS


class _AgenteTabular:
    """Estado y política epsilon-greedy compartidos por los agentes tabulares."""

    def __init__(
        self,
        *,
        alpha: float = 0.1,
        gamma: float = 0.95,
        epsilon_inicial: float = 1.0,
        epsilon_minimo: float = 0.05,
        decaimiento: float = 0.995,
        semilla: int | None = None,
    ) -> None:
        for nombre, valor in (
            ("alpha", alpha),
            ("gamma", gamma),
            ("epsilon_inicial", epsilon_inicial),
            ("epsilon_minimo", epsilon_minimo),
            ("decaimiento", decaimiento),
        ):
            if isinstance(valor, bool) or not isinstance(valor, Real) or not 0 <= valor <= 1:
                raise ValueError(f"{nombre} debe ser un número entre 0 y 1.")
        if alpha == 0 or decaimiento == 0:
            raise ValueError("alpha y decaimiento deben ser mayores que cero.")
        if epsilon_minimo > epsilon_inicial:
            raise ValueError("epsilon_minimo no puede superar a epsilon_inicial.")

        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon_inicial
        self.epsilon_minimo = epsilon_minimo
        self.decaimiento = decaimiento
        self.tabla_q: NDArray[np.float64] = np.zeros(DIMENSIONES_ESTADO_ACCION)
        self._generador = Random(semilla)

    def seleccionar_accion(self, estado: Estado, *, entrenamiento: bool = True) -> int:
        """Explora y desempata al entrenar; evalúa sin consumir aleatoriedad."""
        valores = self.tabla_q[discretizar_estado(estado)]
        if not entrenamiento:
            return int(np.argmax(valores))
        if self._generador.random() < self.epsilon:
            return self._generador.randrange(len(RIEGOS))

        acciones_maximas = np.flatnonzero(valores == valores.max())
        return int(self._generador.choice(acciones_maximas))

    @staticmethod
    def _validar_accion(accion: int | None) -> None:
        if type(accion) is not int or not 0 <= accion < len(RIEGOS):
            raise ValueError("La acción debe ser un entero del 0 al 3.")

    def _indice_actual(
        self, estado: Estado, accion: int, recompensa: float
    ) -> tuple[int, int, int, int, int]:
        self._validar_accion(accion)
        if (
            isinstance(recompensa, bool)
            or not isinstance(recompensa, Real)
            or not isfinite(recompensa)
        ):
            raise ValueError("La recompensa debe ser un número finito.")

        return (*discretizar_estado(estado), accion)

    def _actualizar_valor(self, indice: tuple[int, int, int, int, int], objetivo: float) -> None:
        valor_actual = self.tabla_q[indice]
        self.tabla_q[indice] = valor_actual + self.alpha * (objetivo - valor_actual)

    def finalizar_episodio(self) -> None:
        """Reduce epsilon después de un episodio de entrenamiento."""
        self.epsilon = max(self.epsilon_minimo, self.epsilon * self.decaimiento)


class AgenteQLearning(_AgenteTabular):
    """Actualiza Q utilizando el máximo valor del estado siguiente."""

    def actualizar(
        self, estado: Estado, accion: int, recompensa: float, siguiente_estado: Estado | None
    ) -> None:
        """Actualiza una entrada Q; un sucesor terminal o None no aporta valor futuro."""
        indice = self._indice_actual(estado, accion, recompensa)
        objetivo = recompensa
        if siguiente_estado is not None and not (
            siguiente_estado.terminado or siguiente_estado.salud == 0
        ):
            valores_siguientes = self.tabla_q[discretizar_estado(siguiente_estado)]
            objetivo += self.gamma * float(valores_siguientes.max())
        self._actualizar_valor(indice, objetivo)
