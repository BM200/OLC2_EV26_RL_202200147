"""Adaptadores de la interfaz; las reglas agrícolas pertenecen al entorno."""

from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory
from uuid import uuid4

from agentes import AgenteAleatorio, AgenteRiegoFijo, AgenteRiegoPorUmbral
from entorno import Estado, Simulador
from entorno.trazabilidad import RegistroDiario, trazar_temporada
from experimentos import ResultadoEntrenamiento, exportar_registros_csv
from experimentos.prueba_final import ejecutar_prueba_final
from servicios import ModeloEntrenado, cargar_modelo, guardar_modelo

RAIZ = Path(__file__).resolve().parents[1]
MODELOS_USUARIO = RAIZ / "modelos_usuario"
AGENTES = ("Riego por umbral", "Riego fijo", "Aleatorio", "Q-Learning", "SARSA")


@dataclass(slots=True)
class TemporadaInteractiva:
    nombre: str
    semilla: int
    modelo: ModeloEntrenado | None = None
    simulador: Simulador = field(init=False)
    historial: list[RegistroDiario] = field(init=False, default_factory=list)
    _politica: Callable[[Estado], int] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self.reiniciar()

    def reiniciar(self) -> None:
        if self.nombre == "Aleatorio":
            politica = AgenteAleatorio(self.semilla + 300_000).seleccionar_accion
        elif self.nombre == "Riego fijo":
            politica = AgenteRiegoFijo().seleccionar_accion
        elif self.nombre == "Riego por umbral":
            politica = AgenteRiegoPorUmbral().seleccionar_accion
        else:
            algoritmo = {"Q-Learning": "q_learning", "SARSA": "sarsa"}.get(self.nombre)
            if algoritmo is None or self.modelo is None or self.modelo.configuracion.algoritmo != algoritmo:
                raise ValueError("Selecciona un modelo compatible con el agente.")
            politica = partial(self.modelo.agente.seleccionar_accion, entrenamiento=False)
        self._politica = politica
        self.simulador = Simulador(self.semilla)
        self.historial.clear()

    def avanzar(self) -> None:
        dia = next(trazar_temporada(self.simulador, self._politica), None)
        if dia is not None:
            self.historial.append(dia)

    def completar(self) -> None:
        self.historial.extend(trazar_temporada(self.simulador, self._politica))


def cargar_modelo_subido(contenido: bytes) -> ModeloEntrenado:
    if len(contenido) > 1_000_000:
        raise ValueError("El archivo del modelo no debe superar 1 MB.")
    with TemporaryDirectory(prefix="agromind-modelo-") as temporal:
        ruta = Path(temporal) / "modelo.json"
        ruta.write_bytes(contenido)
        return cargar_modelo(ruta)


def guardar_en_biblioteca(resultado: ResultadoEntrenamiento) -> Path:
    MODELOS_USUARIO.mkdir(exist_ok=True)
    ruta = MODELOS_USUARIO / f"{resultado.configuracion.algoritmo}_{uuid4().hex[:12]}.json"
    guardar_modelo(ruta, resultado)
    return ruta


def exportar_entrenamiento(resultado: ResultadoEntrenamiento) -> bytes:
    with TemporaryDirectory(prefix="agromind-csv-") as temporal:
        ruta = Path(temporal) / "episodios.csv"
        exportar_registros_csv(ruta, resultado.registros)
        return ruta.read_bytes()


def repetir_prueba_aislada() -> dict[str, bytes]:
    """Entrega una réplica a la sesión, sin escribir sobre los resultados oficiales."""
    with TemporaryDirectory(prefix="agromind-evaluacion-") as temporal:
        raiz = Path(temporal)
        modelos = raiz / "modelos"
        modelos.mkdir()
        for nombre in ("seleccionados.json", "q_learning_C2.json", "sarsa_C2.json"):
            copy2(RAIZ / "modelos" / nombre, modelos / nombre)
        ejecutar_prueba_final(raiz)
        return {
            ruta.name: ruta.read_bytes() for ruta in (raiz / "resultados" / "prueba_final").iterdir()
        }
