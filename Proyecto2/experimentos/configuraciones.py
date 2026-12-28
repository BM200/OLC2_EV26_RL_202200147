"""Configuraciones y semillas del protocolo de la sección G."""

from typing import Final

from .entrenamiento import Algoritmo, ConfiguracionEntrenamiento, Hiperparametros

ALGORITMOS: Final[tuple[Algoritmo, ...]] = ("q_learning", "sarsa")
SEMILLA_AGENTE: Final = 202200147
SEMILLAS_VALIDACION: Final = range(100_000, 100_100)


def configuraciones_experimentales(episodios: int = 2000) -> tuple[ConfiguracionEntrenamiento, ...]:
    """El valor reducido de episodios se reserva para pruebas y exploración."""
    variantes = (("C1", 0.1, 0.95), ("C2", 0.2, 0.95), ("C3", 0.1, 0.99))
    return tuple(
        ConfiguracionEntrenamiento(
            algoritmo, identificador, episodios, SEMILLA_AGENTE,
            Hiperparametros(alpha=alpha, gamma=gamma),
        )
        for algoritmo in ALGORITMOS
        for identificador, alpha, gamma in variantes
    )
