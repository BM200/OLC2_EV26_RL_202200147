"""Ejecución y registro de episodios de entrenamiento tabular."""

from collections.abc import Callable, Iterable
from csv import DictWriter
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Literal

from agentes import AgenteQLearning, AgenteSARSA
from entorno import Estado, Simulador

type Algoritmo = Literal["q_learning", "sarsa"]
type AgenteEntrenable = AgenteQLearning | AgenteSARSA


@dataclass(frozen=True, slots=True)
class Hiperparametros:
    alpha: float = 0.1
    gamma: float = 0.95
    epsilon_inicial: float = 1.0
    epsilon_minimo: float = 0.05
    decaimiento: float = 0.995


@dataclass(frozen=True, slots=True)
class ConfiguracionEntrenamiento:
    algoritmo: Algoritmo
    identificador: str
    episodios: int = 2000
    semilla_agente: int = 0
    hiperparametros: Hiperparametros = Hiperparametros()

    def __post_init__(self) -> None:
        if self.algoritmo not in ("q_learning", "sarsa"):
            raise ValueError("Algoritmo no reconocido.")
        if not isinstance(self.identificador, str) or not self.identificador.strip():
            raise ValueError("Se requiere un identificador de configuración.")
        if type(self.episodios) is not int or not 1 <= self.episodios <= 100_000:
            raise ValueError("La cantidad de episodios debe estar entre 1 y 100000.")
        if type(self.semilla_agente) is not int:
            raise ValueError("La semilla del agente debe ser un entero.")
        if not isinstance(self.hiperparametros, Hiperparametros):
            raise ValueError("Se requieren hiperparámetros de entrenamiento.")

    def crear_agente(self) -> AgenteEntrenable:
        clase = AgenteQLearning if self.algoritmo == "q_learning" else AgenteSARSA
        return clase(semilla=self.semilla_agente, **asdict(self.hiperparametros))


@dataclass(frozen=True, slots=True)
class RegistroEpisodio:
    algoritmo: Algoritmo
    identificador: str
    episodio: int
    semilla_climatica: int
    semilla_agente: int
    hiperparametros: Hiperparametros
    epsilon: float
    dias_ejecutados: int
    recompensa_total: float
    crecimiento_final: float
    salud_final: int
    agua_acumulada: int
    supervivencia: bool
    dias_humedad_optima: int


@dataclass(frozen=True, slots=True)
class ResultadoEntrenamiento:
    configuracion: ConfiguracionEntrenamiento
    agente: AgenteEntrenable
    registros: tuple[RegistroEpisodio, ...]


def entrenar(
    configuracion: ConfiguracionEntrenamiento,
    *,
    al_finalizar_episodio: Callable[[RegistroEpisodio], None] | None = None,
) -> ResultadoEntrenamiento:
    """Entrena desde cero; cantidades menores a 2000 son para exploración o pruebas."""
    agente = configuracion.crear_agente()
    simulador = Simulador(semilla=0)
    registros: list[RegistroEpisodio] = []
    for episodio in range(configuracion.episodios):
        if episodio > 0:
            simulador.reiniciar(semilla=episodio)
        epsilon = agente.epsilon
        final = _entrenar_episodio(simulador, agente)
        agente.finalizar_episodio()
        registro = RegistroEpisodio(
            algoritmo=configuracion.algoritmo,
            identificador=configuracion.identificador,
            episodio=episodio,
            semilla_climatica=episodio,
            semilla_agente=configuracion.semilla_agente,
            hiperparametros=configuracion.hiperparametros,
            epsilon=epsilon,
            dias_ejecutados=final.dia,
            recompensa_total=final.recompensa_acumulada,
            crecimiento_final=final.crecimiento,
            salud_final=final.salud,
            agua_acumulada=final.agua_acumulada,
            supervivencia=final.salud > 0,
            dias_humedad_optima=final.dias_humedad_optima,
        )
        registros.append(registro)
        if al_finalizar_episodio is not None:
            al_finalizar_episodio(registro)
    return ResultadoEntrenamiento(configuracion, agente, tuple(registros))


def _entrenar_episodio(simulador: Simulador, agente: AgenteEntrenable) -> Estado:
    estado = simulador.estado
    accion = agente.seleccionar_accion(estado)
    while True:
        paso = simulador.paso(accion)
        if paso.estado.terminado:
            agente.actualizar(estado, accion, paso.recompensa, None)
            return paso.estado

        siguiente = paso.estado
        if isinstance(agente, AgenteSARSA):
            siguiente_accion = agente.seleccionar_accion(siguiente)
            agente.actualizar(estado, accion, paso.recompensa, siguiente, siguiente_accion)
        else:
            agente.actualizar(estado, accion, paso.recompensa, siguiente)
            siguiente_accion = agente.seleccionar_accion(siguiente)
        estado, accion = siguiente, siguiente_accion


def exportar_registros_csv(ruta: str | Path, registros: Iterable[RegistroEpisodio]) -> None:
    """Exporta una fila por episodio y una columna por hiperparámetro."""
    columnas = [campo.name for campo in fields(RegistroEpisodio) if campo.name != "hiperparametros"]
    columnas.extend(campo.name for campo in fields(Hiperparametros))
    with Path(ruta).open("w", encoding="utf-8", newline="") as archivo:
        escritor = DictWriter(archivo, fieldnames=columnas)
        escritor.writeheader()
        for registro in registros:
            fila = asdict(registro)
            fila.update(fila.pop("hiperparametros"))
            escritor.writerow(fila)
